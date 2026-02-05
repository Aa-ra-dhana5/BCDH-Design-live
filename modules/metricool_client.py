"""
Metricool API Client for Bryzant CMS
Enables posting to Instagram, YouTube, TikTok, Facebook, LinkedIn, X/Twitter, Pinterest via Metricool's API
Requires Metricool Advanced or Custom plan

Supports:
- Complete platform-specific fields for all major platforms
- Retry logic with exponential backoff for 429/5xx errors
- Idempotency support for safe retries
- Video normalization endpoint
- Media URL validation
"""

import os
import time
import requests
from datetime import datetime
from typing import Optional, Dict, List, Any, Union
from modules.logger import get_logger

logger = get_logger(__name__)

# Platform-specific constants
INSTAGRAM_POST_TYPES = ['FEED', 'REEL', 'STORY', 'CAROUSEL']
YOUTUBE_VISIBILITY = ['PUBLIC', 'PRIVATE', 'UNLISTED']
YOUTUBE_CATEGORIES = [
    'Film & Animation', 'Autos & Vehicles', 'Music', 'Pets & Animals', 'Sports',
    'Travel & Events', 'Gaming', 'People & Blogs', 'Comedy', 'Entertainment',
    'News & Politics', 'Howto & Style', 'Education', 'Science & Technology',
    'Nonprofits & Activism'
]
TIKTOK_PRIVACY = ['PUBLIC', 'FRIENDS', 'PRIVATE', 'SELF_ONLY']
FACEBOOK_POST_TYPES = ['FEED', 'REEL', 'STORY']
X_REPLY_PERMISSIONS = ['EVERYONE', 'SUBSCRIBERS', 'FOLLOWING', 'MENTIONED', 'VERIFIED']
PINTEREST_BOARD_TYPES = ['board_id', 'board_name']


class MetricoolClient:
    """
    Client for Metricool API - Social Media Management

    Supports: Instagram, YouTube, TikTok, Facebook, LinkedIn, X/Twitter, Pinterest

    Features:
    - Automatic retry with exponential backoff for rate limits (429) and server errors (5xx)
    - Idempotency support for safe request retries
    - Platform-specific field validation
    - Media URL normalization and validation
    """

    BASE_URL = "https://app.metricool.com/api"

    # Retry configuration
    MAX_RETRIES = 3
    INITIAL_BACKOFF = 1.0  # seconds
    MAX_BACKOFF = 30.0  # seconds
    BACKOFF_MULTIPLIER = 2.0
    RETRYABLE_STATUS_CODES = [429, 500, 502, 503, 504]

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

    def _calculate_backoff(self, attempt: int, retry_after: int = None) -> float:
        """Calculate backoff time with exponential increase"""
        if retry_after:
            return min(retry_after, self.MAX_BACKOFF)
        backoff = self.INITIAL_BACKOFF * (self.BACKOFF_MULTIPLIER ** attempt)
        return min(backoff, self.MAX_BACKOFF)

    def _should_retry(self, status_code: int, attempt: int) -> bool:
        """Determine if request should be retried"""
        return status_code in self.RETRYABLE_STATUS_CODES and attempt < self.MAX_RETRIES

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: dict = None,
        json_data: dict = None,
        idempotency_key: str = None,
        retry: bool = True
    ) -> Dict:
        """
        Make authenticated request to Metricool API with retry logic

        Args:
            method: HTTP method (GET, POST, DELETE, PUT, HEAD)
            endpoint: API endpoint path
            params: Query parameters
            json_data: JSON body for POST/PUT requests
            idempotency_key: Optional key for safe retries
            retry: Whether to enable retry logic (default True)

        Returns:
            Dict with success status and response data
        """
        if not self.is_configured():
            return {'success': False, 'error': 'Metricool not configured'}

        url = f"{self.BASE_URL}{endpoint}"
        base_params = {'userId': self.user_id, 'blogId': self.blog_id}
        if params:
            base_params.update(params)

        # Add idempotency key to headers if provided
        headers = {}
        if idempotency_key:
            headers['Idempotency-Key'] = idempotency_key

        attempt = 0
        last_error = None

        while attempt <= self.MAX_RETRIES:
            try:
                if method.upper() == 'GET':
                    response = self.session.get(url, params=base_params, headers=headers, timeout=30)
                elif method.upper() == 'POST':
                    response = self.session.post(url, params=base_params, json=json_data, headers=headers, timeout=60)
                elif method.upper() == 'DELETE':
                    response = self.session.delete(url, params=base_params, headers=headers, timeout=30)
                elif method.upper() == 'PUT':
                    response = self.session.put(url, params=base_params, json=json_data, headers=headers, timeout=60)
                elif method.upper() == 'HEAD':
                    response = self.session.head(url, params=base_params, headers=headers, timeout=15)
                else:
                    return {'success': False, 'error': f'Unsupported method: {method}'}

                # Success responses
                if response.status_code in [200, 201, 204]:
                    if response.status_code == 204 or not response.content:
                        return {'success': True, 'data': {}}
                    try:
                        return {'success': True, 'data': response.json()}
                    except ValueError:
                        return {'success': True, 'data': response.text}

                # Check if we should retry
                if retry and self._should_retry(response.status_code, attempt):
                    retry_after = response.headers.get('Retry-After')
                    if retry_after:
                        try:
                            retry_after = int(retry_after)
                        except ValueError:
                            retry_after = None

                    backoff = self._calculate_backoff(attempt, retry_after)
                    logger.warning(
                        f"Metricool API returned {response.status_code}, "
                        f"retrying in {backoff:.1f}s (attempt {attempt + 1}/{self.MAX_RETRIES})"
                    )
                    time.sleep(backoff)
                    attempt += 1
                    continue

                # Non-retryable error
                logger.error(f"Metricool API error: {response.status_code} - {response.text}")
                return {
                    'success': False,
                    'error': response.text,
                    'status_code': response.status_code
                }

            except requests.exceptions.Timeout:
                last_error = 'Request timeout'
                if retry and attempt < self.MAX_RETRIES:
                    backoff = self._calculate_backoff(attempt)
                    logger.warning(f"Request timeout, retrying in {backoff:.1f}s")
                    time.sleep(backoff)
                    attempt += 1
                    continue
                return {'success': False, 'error': last_error}

            except requests.exceptions.RequestException as e:
                last_error = str(e)
                logger.exception("Metricool request failed")
                if retry and attempt < self.MAX_RETRIES:
                    backoff = self._calculate_backoff(attempt)
                    time.sleep(backoff)
                    attempt += 1
                    continue
                return {'success': False, 'error': last_error}

        return {'success': False, 'error': f'Max retries exceeded. Last error: {last_error}'}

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
        Normalize image URL for Metricool (required before posting)
        Converts public URL to Metricool-hosted URL

        Args:
            media_url: Public URL to image file

        Returns:
            Dict with media_id and normalized url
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

    def normalize_video(self, video_url: str) -> Dict:
        """
        Normalize video URL for Metricool (required before posting video content)
        Uses separate video normalization endpoint

        Args:
            video_url: Public URL to video file

        Returns:
            Dict with media_id and normalized url
        """
        if not video_url:
            return {'success': False, 'error': 'No video URL provided'}

        result = self._make_request('GET', '/actions/normalize/video/url', params={'url': video_url})
        if result['success']:
            return {
                'success': True,
                'media_id': result['data'].get('mediaId'),
                'url': result['data'].get('url'),
                'duration': result['data'].get('duration'),
                'width': result['data'].get('width'),
                'height': result['data'].get('height')
            }
        return result

    def validate_media_url(self, url: str, timeout: int = 10) -> Dict:
        """
        Validate that a media URL is accessible via HEAD request

        Args:
            url: URL to validate
            timeout: Request timeout in seconds

        Returns:
            Dict with validation result and content info
        """
        if not url:
            return {'success': False, 'error': 'No URL provided'}

        try:
            response = requests.head(url, timeout=timeout, allow_redirects=True)
            content_type = response.headers.get('Content-Type', '')
            content_length = response.headers.get('Content-Length')

            if response.status_code == 200:
                return {
                    'success': True,
                    'accessible': True,
                    'content_type': content_type,
                    'content_length': int(content_length) if content_length else None,
                    'url': response.url  # Final URL after redirects
                }
            else:
                return {
                    'success': False,
                    'accessible': False,
                    'status_code': response.status_code,
                    'error': f'URL returned status {response.status_code}'
                }

        except requests.exceptions.Timeout:
            return {'success': False, 'accessible': False, 'error': 'Request timeout'}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'accessible': False, 'error': str(e)}

    def get_post_status(self, metricool_post_id: str) -> Dict:
        """
        Get the status of a specific scheduled/published post

        Args:
            metricool_post_id: The Metricool post ID

        Returns:
            Dict with post status and details
        """
        if not metricool_post_id:
            return {'success': False, 'error': 'No post ID provided'}

        result = self._make_request('GET', f'/v2/scheduler/posts/{metricool_post_id}')
        if result['success']:
            data = result.get('data', {})
            # Metricool scheduler uses `text` for the post body. Older code paths may still
            # reference `content`, so keep a backwards-compatible field in our response.
            post_text = data.get('text') if data.get('text') is not None else data.get('content')
            # Metricool API has used both `networks` (older), `platforms` (some clients),
            # and `providers` (v2 scheduler) to describe selected platforms.
            platforms_raw = (
                data.get('providers')
                or data.get('platforms')
                or data.get('networks')
                or []
            )

            # Normalize providers to a simple list of provider names for our callers.
            # Some Metricool backends return providers as objects (ProviderStatus).
            platforms = platforms_raw
            if isinstance(platforms_raw, list) and platforms_raw and isinstance(platforms_raw[0], dict):
                extracted = []
                for item in platforms_raw:
                    if not isinstance(item, dict):
                        continue
                    name = item.get('provider') or item.get('network') or item.get('name')
                    if name:
                        extracted.append(name)
                platforms = extracted

            return {
                'success': True,
                'post_id': metricool_post_id,
                'status': data.get('status'),  # SCHEDULED, PUBLISHED, FAILED, etc.
                'scheduled_time': data.get('publicationDate'),
                'platforms': platforms,
                'content': post_text,
                'platform_results': data.get('platformResults', {}),
                'raw_data': data
            }
        return result

    def get_connected_networks(self) -> Dict:
        """
        Get which social networks are connected for the current blog

        Returns:
            Dict with list of connected networks and their status
        """
        result = self._make_request('GET', '/admin/connected-networks')
        if result['success']:
            networks = result.get('data', [])
            return {
                'success': True,
                'networks': networks,
                'connected': [n.get('network') for n in networks if n.get('connected')],
                'disconnected': [n.get('network') for n in networks if not n.get('connected')]
            }
        return result

    def _build_instagram_payload(self, instagram: Dict, kwargs: Dict) -> Dict:
        """Build Instagram-specific payload from new dict or legacy kwargs"""
        if instagram:
            payload = {
                'postType': instagram.get('type', 'FEED'),  # FEED, REEL, STORY, CAROUSEL
                'firstComment': instagram.get('first_comment', ''),
            }
            if instagram.get('location'):
                payload['location'] = instagram['location']
            if instagram.get('collaborators'):
                payload['collaborators'] = instagram['collaborators']
            if instagram.get('audio'):
                payload['audio'] = instagram['audio']
            if instagram.get('alt_text'):
                payload['altText'] = instagram['alt_text']
            if instagram.get('cover_url'):
                payload['coverUrl'] = instagram['cover_url']
            return payload

        # Legacy kwargs support
        return {
            'postType': kwargs.get('instagram_type', 'FEED'),
            'firstComment': kwargs.get('instagram_first_comment', '')
        }

    def _build_youtube_payload(self, youtube: Dict, kwargs: Dict, content: str) -> Dict:
        """Build YouTube-specific payload from new dict or legacy kwargs"""
        if youtube:
            payload = {
                'title': youtube.get('title', content[:100]),
                'description': youtube.get('description', content),
                'visibility': youtube.get('visibility', 'PUBLIC'),
                'isShort': youtube.get('is_short', False),
                'tags': youtube.get('tags', []),
            }
            if youtube.get('category'):
                payload['category'] = youtube['category']
            if youtube.get('for_kids') is not None:
                payload['forKids'] = youtube['for_kids']
            if youtube.get('thumbnail'):
                payload['thumbnailUrl'] = youtube['thumbnail']
            if youtube.get('playlist_id'):
                payload['playlistId'] = youtube['playlist_id']
            return payload

        # Legacy kwargs support
        return {
            'title': kwargs.get('youtube_title', content[:100]),
            'description': kwargs.get('youtube_description', content),
            'visibility': kwargs.get('youtube_visibility', 'PUBLIC'),
            'isShort': kwargs.get('youtube_short', False),
            'tags': kwargs.get('youtube_tags', [])
        }

    def _build_tiktok_payload(self, tiktok: Dict, kwargs: Dict) -> Dict:
        """Build TikTok-specific payload from new dict or legacy kwargs"""
        if tiktok:
            payload = {
                'privacy': tiktok.get('privacy', 'PUBLIC'),
                'allowComments': tiktok.get('allow_comments', True),
                'allowDuet': tiktok.get('allow_duet', True),
                'allowStitch': tiktok.get('allow_stitch', True),
            }
            if tiktok.get('commercial') is not None:
                payload['declareAsCommercial'] = tiktok['commercial']
            if tiktok.get('branded_content') is not None:
                payload['brandedContent'] = tiktok['branded_content']
            if tiktok.get('music_id'):
                payload['musicId'] = tiktok['music_id']
            return payload

        # Legacy kwargs support
        return {
            'privacy': kwargs.get('tiktok_privacy', 'PUBLIC'),
            'allowComments': kwargs.get('tiktok_comments', True),
            'allowDuet': kwargs.get('tiktok_duet', True),
            'allowStitch': kwargs.get('tiktok_stitch', True)
        }

    def _build_facebook_payload(self, facebook: Dict, kwargs: Dict) -> Dict:
        """Build Facebook-specific payload from new dict or legacy kwargs"""
        if facebook:
            payload = {
                'postToPage': facebook.get('post_to_page', True),
            }
            if facebook.get('post_type'):
                payload['postType'] = facebook['post_type']  # FEED, REEL, STORY
            if facebook.get('first_comment'):
                payload['firstComment'] = facebook['first_comment']
            if facebook.get('location'):
                payload['location'] = facebook['location']
            if facebook.get('alt_text'):
                payload['altText'] = facebook['alt_text']
            if facebook.get('target_audience'):
                payload['targetAudience'] = facebook['target_audience']
            return payload

        # Legacy kwargs support
        return {
            'postToPage': kwargs.get('facebook_page', True)
        }

    def _build_linkedin_payload(self, linkedin: Dict) -> Dict:
        """Build LinkedIn-specific payload"""
        if not linkedin:
            return {}

        payload = {}
        if linkedin.get('first_comment'):
            payload['firstComment'] = linkedin['first_comment']
        if linkedin.get('link_preview') is not None:
            payload['linkPreview'] = linkedin['link_preview']
        if linkedin.get('video_cover_url'):
            payload['videoCoverUrl'] = linkedin['video_cover_url']
        if linkedin.get('alt_text'):
            payload['altText'] = linkedin['alt_text']
        if linkedin.get('mentions'):
            payload['mentions'] = linkedin['mentions']
        if linkedin.get('visibility'):
            payload['visibility'] = linkedin['visibility']  # PUBLIC, CONNECTIONS
        return payload

    def _build_x_payload(self, x: Dict) -> Dict:
        """Build X/Twitter-specific payload"""
        if not x:
            return {}

        payload = {}
        if x.get('reply_permission'):
            if x['reply_permission'] not in X_REPLY_PERMISSIONS:
                logger.warning(
                    f"Invalid reply_permission '{x['reply_permission']}'. "
                    f"Valid options: {X_REPLY_PERMISSIONS}"
                )
            payload['replyPermission'] = x['reply_permission']
        if x.get('alt_text'):
            payload['altText'] = x['alt_text']
        if x.get('thread'):
            # Thread support: list of captions for multi-tweet threads
            if isinstance(x['thread'], list):
                payload['thread'] = [{'content': tweet} for tweet in x['thread']]
            else:
                payload['thread'] = x['thread']
        if x.get('quote_tweet_id'):
            payload['quoteTweetId'] = x['quote_tweet_id']
        if x.get('in_reply_to'):
            payload['inReplyTo'] = x['in_reply_to']
        return payload

    def _build_pinterest_payload(self, pinterest: Dict) -> Dict:
        """Build Pinterest-specific payload"""
        if not pinterest:
            return {}

        payload = {}
        # Board can be specified by ID or name
        if pinterest.get('board_id'):
            payload['boardId'] = pinterest['board_id']
        elif pinterest.get('board_name'):
            payload['boardName'] = pinterest['board_name']
        elif pinterest.get('board'):
            # Generic 'board' parameter - auto-detect if it's ID or name
            board = pinterest['board']
            if board.isdigit() or (isinstance(board, str) and len(board) > 15):
                payload['boardId'] = board
            else:
                payload['boardName'] = board

        if pinterest.get('title'):
            payload['title'] = pinterest['title']
        if pinterest.get('external_link') or pinterest.get('link'):
            payload['externalLink'] = pinterest.get('external_link') or pinterest.get('link')
        if pinterest.get('alt_text'):
            payload['altText'] = pinterest['alt_text']
        if pinterest.get('note'):
            payload['note'] = pinterest['note']
        return payload

    def _format_providers(self, providers: List[str]) -> List[Dict]:
        """
        Format providers for Metricool v2 scheduler.

        Metricool's backend expects `providers` as objects (ProviderStatus), not raw strings.
        Sending `["instagram"]` causes a 400 deserialization error.
        """
        return [{'provider': p} for p in providers]

    def schedule_post(
        self,
        content: str,
        platforms: List[str],
        scheduled_time: datetime,
        media_id: str = None,
        media_url: str = None,
        timezone: str = 'Europe/Berlin',
        idempotency_key: str = None,
        # Platform-specific parameters (new structured approach)
        instagram: Dict = None,
        youtube: Dict = None,
        tiktok: Dict = None,
        facebook: Dict = None,
        linkedin: Dict = None,
        x: Dict = None,
        pinterest: Dict = None,
        # Legacy kwargs support for backward compatibility
        **kwargs
    ) -> Dict:
        """
        Schedule a post to one or more platforms

        Args:
            content: Post text/caption
            platforms: List of platforms ['instagram', 'youtube', 'tiktok', 'facebook', 'linkedin', 'x', 'pinterest']
            scheduled_time: When to publish
            media_id: Pre-normalized Metricool media ID (skips normalization if provided)
            media_url: URL to image/video (will be normalized if media_id not provided)
            timezone: Timezone for scheduling (default: Europe/Berlin)
            idempotency_key: Optional key for safe retries (prevents duplicate posts)

            Platform-specific parameters (Dict):
            instagram: {
                'type': 'FEED'|'REEL'|'STORY'|'CAROUSEL',
                'first_comment': str,
                'location': str,
                'collaborators': List[str],
                'audio': str,
                'alt_text': str,
                'cover_url': str
            }
            youtube: {
                'title': str,
                'description': str,
                'visibility': 'PUBLIC'|'PRIVATE'|'UNLISTED',
                'is_short': bool,
                'tags': List[str],
                'category': str,
                'for_kids': bool,
                'thumbnail': str (URL),
                'playlist_id': str
            }
            tiktok: {
                'privacy': 'PUBLIC'|'FRIENDS'|'PRIVATE'|'SELF_ONLY',
                'allow_comments': bool,
                'allow_duet': bool,
                'allow_stitch': bool,
                'commercial': bool,
                'branded_content': bool,
                'music_id': str
            }
            facebook: {
                'post_type': 'FEED'|'REEL'|'STORY',
                'first_comment': str,
                'location': str,
                'alt_text': str,
                'post_to_page': bool,
                'target_audience': str
            }
            linkedin: {
                'first_comment': str,
                'link_preview': bool,
                'video_cover_url': str (thumbnail),
                'alt_text': str,
                'mentions': List[str],
                'visibility': 'PUBLIC'|'CONNECTIONS'
            }
            x: {
                'reply_permission': 'EVERYONE'|'SUBSCRIBERS'|'FOLLOWING'|'MENTIONED'|'VERIFIED',
                'alt_text': str,
                'thread': List[str] (list of tweet texts for thread),
                'quote_tweet_id': str,
                'in_reply_to': str
            }
            pinterest: {
                'board_id': str,
                'board_name': str,
                'board': str (auto-detect ID or name),
                'title': str,
                'link': str (external link),
                'external_link': str,
                'alt_text': str,
                'note': str
            }

            **kwargs: Legacy keyword arguments for backward compatibility
                instagram_type, instagram_first_comment,
                youtube_title, youtube_description, youtube_visibility, youtube_short, youtube_tags,
                tiktok_privacy, tiktok_comments, tiktok_duet, tiktok_stitch,
                facebook_page

        Returns:
            Dict with success status and post details including metricool_post_id
        """
        # Normalize platform names
        platforms = [p.lower() for p in platforms]
        # Metricool v2 scheduler uses "twitter" naming (not "x")
        providers = ['twitter' if p in ('x', 'twitter') else p for p in platforms]

        post_data = {
            'publicationDate': {
                'dateTime': scheduled_time.strftime('%Y-%m-%dT%H:%M:%S'),
                'timezone': timezone
            },
            # Metricool scheduler API expects the body under `text` (not `content`)
            'text': content,
            # Metricool v2 scheduler expects selected platforms under `providers`.
            # Sending unknown fields (like `platforms`) can cause a 400 deserialization error.
            'providers': self._format_providers(providers)
        }

        # Use pre-normalized media_id if provided, otherwise normalize URL
        if media_id:
            post_data['media'] = {'mediaId': media_id}
        elif media_url:
            # Detect if it's a video or image
            video_extensions = ['.mp4', '.mov', '.avi', '.webm', '.mkv', '.m4v']
            is_video = any(ext in media_url.lower() for ext in video_extensions)

            if is_video:
                media_result = self.normalize_video(media_url)
            else:
                media_result = self.normalize_media(media_url)

            if media_result['success']:
                post_data['media'] = {'mediaId': media_result['media_id']}
            else:
                logger.warning(f"Failed to normalize media: {media_result.get('error')}")

        # Build platform-specific payloads
        if 'instagram' in providers:
            post_data['instagramData'] = self._build_instagram_payload(instagram, kwargs)

        if 'youtube' in providers:
            post_data['youtubeData'] = self._build_youtube_payload(youtube, kwargs, content)

        if 'tiktok' in providers:
            post_data['tiktokData'] = self._build_tiktok_payload(tiktok, kwargs)

        if 'facebook' in providers:
            post_data['facebookData'] = self._build_facebook_payload(facebook, kwargs)

        if 'linkedin' in providers:
            linkedin_payload = self._build_linkedin_payload(linkedin)
            if linkedin_payload:
                post_data['linkedinData'] = linkedin_payload

        if 'twitter' in providers:
            x_payload = self._build_x_payload(x)
            if x_payload:
                post_data['twitterData'] = x_payload

        if 'pinterest' in providers:
            pinterest_payload = self._build_pinterest_payload(pinterest)
            if pinterest_payload:
                post_data['pinterestData'] = pinterest_payload

        result = self._make_request(
            'POST',
            '/v2/scheduler/posts',
            json_data=post_data,
            idempotency_key=idempotency_key
        )

        if result['success']:
            logger.info(f"Scheduled post to {providers} for {scheduled_time}")
            # Extract post ID if available
            if result.get('data', {}).get('id'):
                result['metricool_post_id'] = result['data']['id']
        return result

    def post_now(
        self,
        content: str,
        platforms: List[str],
        media_url: str = None,
        idempotency_key: str = None,
        instagram: Dict = None,
        youtube: Dict = None,
        tiktok: Dict = None,
        facebook: Dict = None,
        linkedin: Dict = None,
        x: Dict = None,
        pinterest: Dict = None,
        **kwargs
    ) -> Dict:
        """
        Post immediately to specified platforms

        Args:
            content: Post text/caption
            platforms: List of platforms
            media_url: URL to image/video
            idempotency_key: Optional key for safe retries
            instagram, youtube, tiktok, facebook, linkedin, x, pinterest: Platform-specific options
            **kwargs: Legacy keyword arguments

        Returns:
            Dict with success status and post details
        """
        return self.schedule_post(
            content=content,
            platforms=platforms,
            scheduled_time=datetime.now(),
            media_url=media_url,
            idempotency_key=idempotency_key,
            instagram=instagram,
            youtube=youtube,
            tiktok=tiktok,
            facebook=facebook,
            linkedin=linkedin,
            x=x,
            pinterest=pinterest,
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
    idempotency_key: str = None,
    instagram: Dict = None,
    youtube: Dict = None,
    tiktok: Dict = None,
    facebook: Dict = None,
    linkedin: Dict = None,
    x: Dict = None,
    pinterest: Dict = None,
    **kwargs
) -> Dict:
    """
    Convenience function to post via Metricool

    Examples:
        # Simple post with legacy kwargs (backward compatible)
        result = post_to_metricool(
            content="Check out this new track!",
            platforms=['instagram', 'tiktok'],
            media_url="https://example.com/video.mp4",
            instagram_type='REEL'
        )

        # New structured approach with platform-specific dicts
        result = post_to_metricool(
            content="New music release!",
            platforms=['instagram', 'youtube', 'tiktok', 'linkedin', 'x', 'pinterest'],
            media_url="https://example.com/video.mp4",
            instagram={'type': 'REEL', 'first_comment': 'Link in bio!'},
            youtube={'title': 'Official Music Video', 'is_short': True, 'tags': ['music', 'new']},
            tiktok={'privacy': 'PUBLIC', 'allow_duet': True},
            linkedin={'first_comment': 'Check out the full version!', 'link_preview': True},
            x={'reply_permission': 'EVERYONE', 'thread': ['First tweet', 'Thread continues...']},
            pinterest={'board_name': 'Music Videos', 'title': 'My New Track', 'link': 'https://spotify.com/...'}
        )

        # Scheduled post
        from datetime import datetime, timedelta
        result = post_to_metricool(
            content="Coming soon!",
            platforms=['instagram'],
            scheduled_time=datetime.now() + timedelta(hours=2),
            instagram={'type': 'STORY'}
        )
    """
    client = MetricoolClient()
    if scheduled_time:
        return client.schedule_post(
            content=content,
            platforms=platforms,
            scheduled_time=scheduled_time,
            media_url=media_url,
            idempotency_key=idempotency_key,
            instagram=instagram,
            youtube=youtube,
            tiktok=tiktok,
            facebook=facebook,
            linkedin=linkedin,
            x=x,
            pinterest=pinterest,
            **kwargs
        )
    return client.post_now(
        content=content,
        platforms=platforms,
        media_url=media_url,
        idempotency_key=idempotency_key,
        instagram=instagram,
        youtube=youtube,
        tiktok=tiktok,
        facebook=facebook,
        linkedin=linkedin,
        x=x,
        pinterest=pinterest,
        **kwargs
    )
