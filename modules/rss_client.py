"""
RSS Feed Client Module
Monitors RSS feeds from blogs, news sites, and publications
FREE alternative to Twitter API
"""

import feedparser
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class RSSClient:
    """RSS feed monitoring client"""
    
    def __init__(self, config: dict):
        """Initialize RSS client"""
        self.config = config
        self.feeds = config.get('feeds', [])
        logger.info(f"RSS client initialized with {len(self.feeds)} feeds")
    
    def fetch_feed(self, feed_url: str, days_back: int = 7) -> List[Dict]:
        """Fetch entries from a single RSS feed"""
        try:
            logger.info(f"Fetching feed: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            if feed.bozo:
                logger.warning(f"Feed may have issues: {feed_url}")
            
            entries = []
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            for entry in feed.entries:
                # Parse publication date
                pub_date = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    pub_date = datetime(*entry.updated_parsed[:6])
                
                # Skip old entries
                if pub_date and pub_date < cutoff_date:
                    continue
                
                # Extract content
                content = ""
                if hasattr(entry, 'summary'):
                    content = entry.summary
                elif hasattr(entry, 'description'):
                    content = entry.description
                elif hasattr(entry, 'content'):
                    content = entry.content[0].value if entry.content else ""
                
                # Extract image from various sources
                image_url = None
                import re

                # Try media content (common in RSS feeds)
                if hasattr(entry, 'media_content') and entry.media_content:
                    for media in entry.media_content:
                        if media.get('medium') == 'image' or media.get('type', '').startswith('image/'):
                            image_url = media.get('url')
                            break
                    if not image_url and entry.media_content:
                        image_url = entry.media_content[0].get('url')

                # Try media thumbnail
                if not image_url and hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
                    image_url = entry.media_thumbnail[0].get('url')

                # Try enclosure
                if not image_url and hasattr(entry, 'enclosures') and entry.enclosures:
                    for enclosure in entry.enclosures:
                        enc_type = enclosure.get('type', '')
                        enc_url = enclosure.get('href') or enclosure.get('url', '')
                        if enc_type.startswith('image/') or enc_url.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                            image_url = enc_url
                            break

                # Try to extract from summary/content using regex (before cleaning)
                if not image_url:
                    raw_content = ""
                    if hasattr(entry, 'summary'):
                        raw_content = entry.summary
                    elif hasattr(entry, 'content') and entry.content:
                        raw_content = entry.content[0].value

                    if raw_content:
                        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', raw_content)
                        if img_match:
                            image_url = img_match.group(1)

                # Try links with image extensions
                if not image_url and hasattr(entry, 'links'):
                    for link in entry.links:
                        href = link.get('href', '')
                        link_type = link.get('type', '')
                        if link_type.startswith('image/') or href.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                            image_url = href
                            break
                
                # Clean HTML tags from content
                import re
                content = re.sub(r'<[^>]+>', '', content)
                content = content.strip()[:2000]  # Allow longer content for full display
                
                entries.append({
                    'id': entry.get('id', entry.get('link', '')),
                    'title': entry.get('title', 'No title'),
                    'content': content,
                    'link': entry.get('link', ''),
                    'published': pub_date or datetime.now(),
                    'source': feed.feed.get('title', urlparse(feed_url).netloc),
                    'author': entry.get('author', 'Unknown'),
                    'tags': [tag.term for tag in entry.get('tags', [])],
                    'image_url': image_url
                })
            
            logger.info(f"Fetched {len(entries)} entries from {feed_url}")
            return entries
            
        except Exception as e:
            logger.error(f"Error fetching feed {feed_url}: {e}")
            return []
    
    def fetch_all_feeds(self, days_back: int = 7) -> List[Dict]:
        """Fetch entries from all configured feeds"""
        all_entries = []
        
        for feed in self.feeds:
            feed_url = feed if isinstance(feed, str) else feed.get('url')
            entries = self.fetch_feed(feed_url, days_back)
            all_entries.extend(entries)
        
        logger.info(f"Total entries fetched: {len(all_entries)}")
        return all_entries
    
    def calculate_engagement_score(self, entry: Dict) -> float:
        """
        Estimate engagement score for RSS entry
        (since we don't have real engagement metrics)
        """
        score = 0.0
        
        # Recency score (newer = better)
        age_hours = (datetime.now() - entry['published']).total_seconds() / 3600
        recency_score = max(0, 1 - (age_hours / 168))  # 168 hours = 1 week
        score += recency_score * 0.4
        
        # Source reputation (can be configured)
        source_scores = {
            'TechCrunch': 0.9,
            'Hacker News': 0.95,
            'The Verge': 0.85,
            'MIT Technology Review': 0.95,
            'Ars Technica': 0.9,
        }
        source_score = source_scores.get(entry['source'], 0.5)
        score += source_score * 0.3
        
        # Content quality indicators
        has_good_title = len(entry['title']) > 20
        has_content = len(entry['content']) > 100
        has_tags = len(entry.get('tags', [])) > 0
        
        quality_score = (
            (0.4 if has_good_title else 0) +
            (0.4 if has_content else 0) +
            (0.2 if has_tags else 0)
        )
        score += quality_score * 0.3
        
        return score
    
    def get_trending_entries(self, limit: int = 10) -> List[Dict]:
        """Get top trending entries from all feeds"""
        entries = self.fetch_all_feeds()
        
        # Calculate scores
        for entry in entries:
            entry['trending_score'] = self.calculate_engagement_score(entry)
        
        # Sort by score
        sorted_entries = sorted(
            entries,
            key=lambda x: x['trending_score'],
            reverse=True
        )
        
        return sorted_entries[:limit]


# Recommended RSS feeds by category
RECOMMENDED_FEEDS = {
    'tech_news': [
        'https://techcrunch.com/feed/',
        'https://www.theverge.com/rss/index.xml',
        'https://arstechnica.com/feed/',
        'https://www.wired.com/feed/rss',
        'https://www.technologyreview.com/feed/',
    ],
    'hacker_news': [
        'https://news.ycombinator.com/rss',
    ],
    'ai_ml': [
        'https://blog.openai.com/rss/',
        'https://ai.googleblog.com/feeds/posts/default',
        'https://blogs.microsoft.com/ai/feed/',
        'https://www.deepmind.com/blog/rss.xml',
    ],
    'business': [
        'https://hbr.org/feed',
        'https://www.mckinsey.com/feed/articles',
        'https://sloanreview.mit.edu/feed/',
    ],
    'programming': [
        'https://martinfowler.com/feed.atom',
        'https://stackoverflow.blog/feed/',
        'https://github.blog/feed/',
    ],
    'design': [
        'https://www.nngroup.com/feed/rss/',
        'https://www.smashingmagazine.com/feed/',
    ],
    'marketing': [
        'https://moz.com/blog/feed',
        'https://neilpatel.com/feed/',
    ],
}


def get_feeds_for_interests(interests: List[str]) -> List[str]:
    """Get recommended RSS feeds based on user interests"""
    feeds = []
    for interest in interests:
        interest_lower = interest.lower()
        for category, category_feeds in RECOMMENDED_FEEDS.items():
            if interest_lower in category or category in interest_lower:
                feeds.extend(category_feeds)
    return list(set(feeds))  # Remove duplicates
