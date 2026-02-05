"""
Apify API Client for Bryzant CMS
Enables web scraping and content extraction from any website
"""

import os
import requests
import time
from datetime import datetime
from typing import Optional, Dict, List, Any
from modules.logger import get_logger

logger = get_logger(__name__)


class ApifyClient:
    """Client for Apify Web Scraping API"""

    BASE_URL = "https://api.apify.com/v2"

    # Popular actors for different use cases
    ACTORS = {
        # NOTE: Apify API expects actor identifiers to be a single URL path segment.
        # The most reliable form is "username~actor-name" (not "username/actor-name").
        'website_crawler': 'apify~website-content-crawler',
        'web_scraper': 'apify~web-scraper',
        'cheerio_scraper': 'apify~cheerio-scraper',
        'article_extractor': 'lukaskrivka~article-extractor-smart',
        'news_crawler': 'xtech~news-source-crawler',
        'rss_generator': 'constant_quadruped~website-to-rss',
        'rss_aggregator': 'eloquent_mountain~rss-feed-aggregator',
    }

    def __init__(self, api_token: str = None):
        self.api_token = api_token or os.getenv('APIFY_API_TOKEN')
        self.session = requests.Session()
        if self.api_token:
            self.session.headers.update({
                'Authorization': f'Bearer {self.api_token}',
                'Content-Type': 'application/json'
            })

    def is_configured(self) -> bool:
        """Check if Apify is configured"""
        return bool(self.api_token)

    @staticmethod
    def _normalize_actor_id(actor_id: str) -> str:
        """
        Normalize a human-friendly actor reference into a valid Apify API actor identifier.

        Apify Console commonly displays actors as "username/actor-name", but the REST API path
        segment must not contain "/" or it will be interpreted as multiple path parts.
        The documented API-friendly format is "username~actor-name".
        """
        if not actor_id:
            return actor_id

        # If user passes console-style "username/actor-name", convert to API style.
        if "/" in actor_id and "~" not in actor_id:
            parts = [p for p in actor_id.split("/") if p]
            if len(parts) == 2:
                return f"{parts[0]}~{parts[1]}"
            # Fallback: best-effort replace remaining slashes.
            return actor_id.replace("/", "~")

        return actor_id

    def _make_request(self, method: str, endpoint: str, json_data: dict = None, params: dict = None, timeout: int = 60) -> Dict:
        """Make authenticated request to Apify API"""
        if not self.is_configured():
            return {'success': False, 'error': 'Apify not configured - set APIFY_API_TOKEN'}

        url = f"{self.BASE_URL}{endpoint}"

        try:
            if method.upper() == 'GET':
                response = self.session.get(url, params=params, timeout=timeout)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=json_data, params=params, timeout=timeout)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url, params=params, timeout=timeout)
            else:
                return {'success': False, 'error': f'Unsupported method: {method}'}

            if response.status_code in [200, 201]:
                # Some endpoints return a list (dataset items) while others return {"data": {...}}
                return {'success': True, 'data': response.json()}
            elif response.status_code == 408:
                return {'success': False, 'error': 'Request timeout - task took too long', 'status_code': 408}
            else:
                # Try to extract a readable error message from Apify JSON errors.
                err_text = response.text
                try:
                    err_json = response.json()
                    if isinstance(err_json, dict):
                        err_obj = err_json.get("error")
                        if isinstance(err_obj, dict):
                            err_text = err_obj.get("message") or err_obj.get("type") or err_text
                        elif err_obj:
                            err_text = str(err_obj)
                except Exception:
                    pass

                logger.error(f"Apify API error: {response.status_code} - {response.text}")
                return {'success': False, 'error': err_text, 'status_code': response.status_code}

        except requests.exceptions.Timeout:
            return {'success': False, 'error': 'Request timeout'}
        except requests.exceptions.RequestException as e:
            logger.exception("Apify request failed")
            return {'success': False, 'error': str(e)}

    def test_connection(self) -> Dict:
        """Test API connection"""
        # Correct endpoint is /users/me (not /user/me)
        result = self._make_request('GET', '/users/me')
        if result['success']:
            # Apify returns {"data": {...}} structure
            data = result.get('data', {})
            return {
                'success': True,
                'message': 'Connected to Apify',
                'username': data.get('username'),
                'plan': data.get('plan', {}).get('id') if isinstance(data.get('plan'), dict) else data.get('plan')
            }
        return result

    def run_actor_async(self, actor_id: str, input_data: dict, memory_mb: int = 4096) -> Dict:
        """
        Run an actor asynchronously

        Args:
            actor_id: Actor ID (e.g., 'apify/website-content-crawler')
            input_data: Input configuration for the actor
            memory_mb: Memory allocation in MB

        Returns:
            Dict with run_id for tracking
        """
        # Convert friendly name to actor ID if needed
        actor_id = self._normalize_actor_id(self.ACTORS.get(actor_id, actor_id))

        result = self._make_request(
            'POST',
            f'/acts/{actor_id}/runs',
            json_data=input_data,
            params={'memory': memory_mb}
        )

        if result['success']:
            run_data = result['data'].get('data', {})
            logger.info(f"Started Apify actor {actor_id}, run_id: {run_data.get('id')}")
            return {
                'success': True,
                'run_id': run_data.get('id'),
                'dataset_id': run_data.get('defaultDatasetId'),
                'status': run_data.get('status')
            }
        return result

    def run_actor_sync(self, actor_id: str, input_data: dict, timeout_secs: int = 300) -> Dict:
        """
        Run an actor synchronously and get results directly
        Max timeout is 300 seconds (5 minutes)

        Args:
            actor_id: Actor ID or friendly name
            input_data: Input configuration
            timeout_secs: Max wait time (max 300)

        Returns:
            Dict with results array
        """
        actor_id = self._normalize_actor_id(self.ACTORS.get(actor_id, actor_id))

        result = self._make_request(
            'POST',
            f'/acts/{actor_id}/run-sync-get-dataset-items',
            json_data=input_data,
            timeout=timeout_secs + 10  # Add buffer for network
        )

        if result['success']:
            return {'success': True, 'items': result.get('data', [])}
        return result

    def get_run_status(self, actor_id: str, run_id: str) -> Dict:
        """Check status of an actor run"""
        actor_id = self._normalize_actor_id(self.ACTORS.get(actor_id, actor_id))

        result = self._make_request('GET', f'/acts/{actor_id}/runs/{run_id}')
        if result['success']:
            run_data = result['data'].get('data', {})
            return {
                'success': True,
                'status': run_data.get('status'),
                'dataset_id': run_data.get('defaultDatasetId'),
                'started_at': run_data.get('startedAt'),
                'finished_at': run_data.get('finishedAt')
            }
        return result

    def get_dataset_items(self, dataset_id: str, limit: int = 1000, format: str = 'json') -> Dict:
        """
        Get items from a dataset

        Args:
            dataset_id: Dataset ID from actor run
            limit: Max items to fetch
            format: Output format (json, csv, xml, rss)
        """
        result = self._make_request(
            'GET',
            f'/datasets/{dataset_id}/items',
            params={'limit': limit, 'format': format, 'clean': 'true'}
        )

        if result['success']:
            return {'success': True, 'items': result.get('data', [])}
        return result

    def wait_for_run(self, actor_id: str, run_id: str, poll_interval: int = 5, max_wait: int = 600) -> Dict:
        """
        Wait for an actor run to complete

        Args:
            actor_id: Actor ID
            run_id: Run ID to wait for
            poll_interval: Seconds between status checks
            max_wait: Maximum seconds to wait
        """
        elapsed = 0
        while elapsed < max_wait:
            status_result = self.get_run_status(actor_id, run_id)
            if not status_result['success']:
                return status_result

            status = status_result.get('status')
            if status == 'SUCCEEDED':
                return {
                    'success': True,
                    'status': 'SUCCEEDED',
                    'dataset_id': status_result.get('dataset_id')
                }
            elif status in ['FAILED', 'ABORTED', 'TIMED-OUT']:
                return {'success': False, 'error': f'Run {status}', 'status': status}

            time.sleep(poll_interval)
            elapsed += poll_interval

        return {'success': False, 'error': 'Timeout waiting for run completion'}

    # =====================
    # High-Level Functions
    # =====================

    def scrape_website(self, url: str, max_pages: int = 20, max_depth: int = 1) -> Dict:
        """
        Scrape a website for content (synchronous)

        Args:
            url: Website URL to scrape
            max_pages: Maximum pages to crawl
            max_depth: How deep to follow links

        Returns:
            Dict with scraped content
        """
        input_data = {
            'startUrls': [{'url': url}],
            'maxCrawlDepth': max_depth,
            'maxCrawlPages': max_pages,
            'saveMarkdown': True,
            'saveHtml': False,
            'proxyConfiguration': {'useApifyProxy': True}
        }

        return self.run_actor_sync('website_crawler', input_data)

    def extract_articles(self, url: str, max_articles: int = 20, days_back: int = 7) -> Dict:
        """
        Extract news articles from a website

        Args:
            url: News website URL
            max_articles: Maximum articles to extract
            days_back: Only get articles from last N days

        Returns:
            Dict with extracted articles (title, date, author, text, image)
        """
        input_data = {
            'startUrls': [{'url': url}],
            'maxCrawlPages': max_articles,
            'isUrlArticleDefinition': {
                'minDashes': 2,
                'hasDate': True,
                'linkIncludes': ['article', 'news', 'story', 'post', 'blog']
            },
            'onlyNewArticles': True,
            'onlyArticlesInPeriod': True,
            'periodInDays': days_back,
            'proxyConfiguration': {'useApifyProxy': True}
        }

        return self.run_actor_sync('article_extractor', input_data)

    def generate_rss_from_website(self, url: str) -> Dict:
        """
        Generate an RSS feed from any website

        Args:
            url: Website URL to convert to RSS

        Returns:
            Dict with RSS feed items
        """
        input_data = {
            'startUrls': [{'url': url}],
            'maxPages': 20
        }

        return self.run_actor_sync('rss_generator', input_data)

    def scrape_multiple_sites(self, urls: List[str], max_pages_per_site: int = 10) -> Dict:
        """
        Scrape multiple websites asynchronously

        Args:
            urls: List of website URLs
            max_pages_per_site: Max pages per site

        Returns:
            Dict with run_id for tracking
        """
        input_data = {
            'startUrls': [{'url': url} for url in urls],
            'maxCrawlDepth': 1,
            'maxCrawlPages': max_pages_per_site * len(urls),
            'saveMarkdown': True,
            'proxyConfiguration': {'useApifyProxy': True}
        }

        return self.run_actor_async('website_crawler', input_data)

    def quick_scrape(self, url: str, selector: str = None) -> Dict:
        """
        Quick scrape using Cheerio (fast, for static pages)

        Args:
            url: URL to scrape
            selector: Optional CSS selector for specific content

        Returns:
            Dict with scraped data
        """
        input_data = {
            'startUrls': [{'url': url}],
            'pageFunction': '''
                async function pageFunction(context) {
                    const { $, request, log } = context;
                    const title = $('title').text();
                    const h1 = $('h1').first().text();
                    const description = $('meta[name="description"]').attr('content') || '';
                    const content = $('article').text() || $('main').text() || $('body').text();
                    const images = $('img').map((i, el) => $(el).attr('src')).get().slice(0, 5);

                    return {
                        url: request.url,
                        title,
                        h1,
                        description,
                        content: content.substring(0, 5000),
                        images
                    };
                }
            '''
        }

        return self.run_actor_sync('cheerio_scraper', input_data, timeout_secs=60)


def scrape_news_site(url: str, max_articles: int = 20) -> List[Dict]:
    """
    Convenience function to scrape a news site

    Example:
        articles = scrape_news_site('https://www.residentadvisor.net/news')
        for article in articles:
            print(article['title'], article['url'])
    """
    client = ApifyClient()
    result = client.extract_articles(url, max_articles)

    if result['success']:
        return result.get('items', [])
    return []


def convert_site_to_rss(url: str) -> List[Dict]:
    """
    Convert any website to RSS-like feed items

    Example:
        items = convert_site_to_rss('https://beatport.com/news')
    """
    client = ApifyClient()
    result = client.generate_rss_from_website(url)

    if result['success']:
        return result.get('items', [])
    return []
