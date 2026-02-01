"""
Metricool API Client for Bryzant CMS
Enables posting to Instagram, YouTube, TikTok, Facebook via Metricool's API
Requires Metricool Advanced or Custom plan
"""

import os
import requests
from datetime import datetime
from typing import Optional, Dict, List, Any
from modules.logger import get_logger

logger = get_logger(__name__)


class MetricoolClient:
    """Client for Metricool API - Social Media Management"""

    BASE_URL = "https://app.metricool.com/api"

    def __init__(self, api_token: str = None, user_id: str = None, blog_id: str = None):
        self.api_token = api_token or os.getenv('METRICOOL_API_TOKEN')
        self.user_id = user_id or os.getenv('METRICOOL_USER_ID')
        self.blog_id = blog_id or os.getenv('METRICOOL_BLOG_ID')
        self.session = requests.Session()
        self.session.headers.update({
            'X-Mc-Auth': self.api_token or '',
            'Content-Type': 'application/json'
        })

    def is_configured(self) -> bool:
        """Check if Metricool credentials are configured"""
        return all([self.api_token, self.user_id, self.blog_id])

    def _make_request(self, method: str, endpoint: str, params: dict = None, json_data: dict = None) -> Dict:
        """Make authenticated request to Metricool API"""
        if not self.is_configured():
            return {'success': False, 'error': 'Metricool not configured'}

        url = f"{self.BASE_URL}{endpoint}"
        base_params = {'userId': self.user_id, 'blogId': self.blog_id}
        if params:
            base_params.update(params)

        try:
            if method.upper() == 'GET':
                response = self.session.get(url, params=base_params, timeout=30)
            elif method.upper() == 'POST':
                response = self.session.post(url, params=base_params, json=json_data, timeout=60)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url, params=base_params, timeout=30)
            else:
                return {'success': False, 'error': f'Unsupported method: {method}'}

            if response.status_code == 200:
                return {'success': True, 'data': response.json()}
            else:
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return {'success': False, 'error': response.text, 'status_code': response.status_code}

        except requests.exceptions.Timeout:
            return {'success': False, 'error': 'Request timeout'}
        except requests.exceptions.RequestException as e:
            logger.exception("Metricool request failed")
            return {'success': False, 'error': str(e)}

    def test_connection(self) -> Dict:
        """Test API connection and return account info"""
        result = self._make_request('GET', '/admin/simpleProfiles')
        if result['success']:
            return {'success': True, 'message': 'Connected to Metricool', 'profiles': result.get('data', [])}
        return result

    def get_brands(self) -> Dict:
        """Get all brands/profiles associated with account"""
        return self._make_request('GET', '/admin/simpleProfiles')

    def normalize_media(self, media_url: str) -> Dict:
        """
        Normalize media URL for Metricool (required before posting)
        Converts public URL to Metricool-hosted URL
        """
        if not media_url:
            return {'success': False, 'error': 'No media URL provided'}

        result = self._make_request('GET', '/actions/normalize/image/url', params={'url': media_url})
        if result['success']:
            return {
                'success': True,
                'media_id': result['data'].get('mediaId'),
                'url': result['data'].get('url')
            }
        return result

    def schedule_post(
        self,
        content: str,
        platforms: List[str],
        scheduled_time: datetime,
        media_url: str = None,
        timezone: str = 'Europe/Berlin',
        **kwargs
    ) -> Dict:
        """
        Schedule a post to one or more platforms

        Args:
            content: Post text/caption
            platforms: List of platforms ['instagram', 'youtube', 'tiktok', 'facebook']
            scheduled_time: When to publish
            media_url: URL to image/video (will be normalized)
            timezone: Timezone for scheduling
            **kwargs: Platform-specific options

        Returns:
            Dict with success status and post details
        """
        post_data = {
            'publicationDate': {
                'dateTime': scheduled_time.strftime('%Y-%m-%dT%H:%M:%S'),
                'timezone': timezone
            },
            'content': content,
            'networks': platforms
        }

        # Normalize media if provided
        if media_url:
            media_result = self.normalize_media(media_url)
            if media_result['success']:
                post_data['media'] = {'mediaId': media_result['media_id']}
            else:
                logger.warning(f"Failed to normalize media: {media_result.get('error')}")

        # Instagram-specific options
        if 'instagram' in platforms:
            post_data['instagram'] = {
                'postType': kwargs.get('instagram_type', 'FEED'),  # FEED, REEL, STORY
                'firstComment': kwargs.get('instagram_first_comment', '')
            }

        # TikTok-specific options
        if 'tiktok' in platforms:
            post_data['tiktok'] = {
                'privacy': kwargs.get('tiktok_privacy', 'PUBLIC'),  # PUBLIC, FRIENDS, PRIVATE
                'allowComments': kwargs.get('tiktok_comments', True),
                'allowDuet': kwargs.get('tiktok_duet', True),
                'allowStitch': kwargs.get('tiktok_stitch', True)
            }

        # YouTube-specific options
        if 'youtube' in platforms:
            post_data['youtube'] = {
                'title': kwargs.get('youtube_title', content[:100]),
                'description': kwargs.get('youtube_description', content),
                'visibility': kwargs.get('youtube_visibility', 'PUBLIC'),  # PUBLIC, PRIVATE, UNLISTED
                'isShort': kwargs.get('youtube_short', False),
                'tags': kwargs.get('youtube_tags', [])
            }

        # Facebook-specific options
        if 'facebook' in platforms:
            post_data['facebook'] = {
                'postToPage': kwargs.get('facebook_page', True)
            }

        result = self._make_request('POST', '/v2/scheduler/posts', json_data=post_data)
        if result['success']:
            logger.info(f"Scheduled post to {platforms} for {scheduled_time}")
        return result

    def post_now(
        self,
        content: str,
        platforms: List[str],
        media_url: str = None,
        **kwargs
    ) -> Dict:
        """Post immediately to specified platforms"""
        return self.schedule_post(
            content=content,
            platforms=platforms,
            scheduled_time=datetime.now(),
            media_url=media_url,
            **kwargs
        )

    def get_scheduled_posts(self, limit: int = 50) -> Dict:
        """Get all scheduled posts"""
        return self._make_request('GET', '/v2/scheduler/posts', params={'limit': limit})

    def delete_scheduled_post(self, post_id: str) -> Dict:
        """Delete a scheduled post"""
        return self._make_request('DELETE', f'/v2/scheduler/posts/{post_id}')

    def get_analytics(self, platform: str, days: int = 30) -> Dict:
        """
        Get analytics for a platform

        Args:
            platform: 'instagram', 'youtube', 'tiktok'
            days: Number of days to fetch
        """
        endpoint_map = {
            'instagram': '/instagram/analytics',
            'youtube': '/youtube/analytics',
            'tiktok': '/tiktok/analytics'
        }
        endpoint = endpoint_map.get(platform.lower())
        if not endpoint:
            return {'success': False, 'error': f'Unknown platform: {platform}'}

        return self._make_request('GET', endpoint, params={'days': days})

    def get_best_times(self, platform: str) -> Dict:
        """Get best times to post for a platform"""
        return self._make_request('GET', f'/actions/best-time-to-post', params={'network': platform})

    def get_instagram_posts(self, limit: int = 20) -> Dict:
        """Get recent Instagram posts with metrics"""
        return self._make_request('GET', '/instagram/posts', params={'limit': limit})

    def get_instagram_reels(self, limit: int = 20) -> Dict:
        """Get recent Instagram Reels with metrics"""
        return self._make_request('GET', '/instagram/reels', params={'limit': limit})

    def get_youtube_videos(self, limit: int = 20) -> Dict:
        """Get recent YouTube videos with metrics"""
        return self._make_request('GET', '/youtube/videos', params={'limit': limit})

    def get_tiktok_videos(self, limit: int = 20) -> Dict:
        """Get recent TikTok videos with metrics"""
        return self._make_request('GET', '/tiktok/videos', params={'limit': limit})

    def get_required_instagram_scopes(self) -> Dict:
        """Get required Instagram permissions for posting"""
        return self._make_request('GET', '/actions/instagram/required-scopes-to-post')


# Convenience function for quick posting
def post_to_metricool(
    content: str,
    platforms: List[str],
    media_url: str = None,
    scheduled_time: datetime = None,
    **kwargs
) -> Dict:
    """
    Convenience function to post via Metricool

    Example:
        result = post_to_metricool(
            content="Check out this new track!",
            platforms=['instagram', 'tiktok'],
            media_url="https://example.com/video.mp4",
            instagram_type='REEL'
        )
    """
    client = MetricoolClient()
    if scheduled_time:
        return client.schedule_post(content, platforms, scheduled_time, media_url, **kwargs)
    return client.post_now(content, platforms, media_url, **kwargs)
