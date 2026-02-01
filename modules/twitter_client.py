"""
Twitter/X Client Module
Handles authentication and data collection from Twitter/X
"""

import re
import tweepy
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class TwitterClient:
    """Twitter API client for collecting follower content and posting"""

    def __init__(self, api_key: str, api_secret: str, access_token: str = None,
                 access_token_secret: str = None, bearer_token: str = None, config: dict = None):
        """
        Initialize Twitter client with OAuth 1.0a credentials for posting.

        Args:
            api_key: Twitter API Key (Consumer Key)
            api_secret: Twitter API Secret (Consumer Secret)
            access_token: OAuth 1.0a Access Token (required for posting)
            access_token_secret: OAuth 1.0a Access Token Secret (required for posting)
            bearer_token: Bearer Token (optional, for read-only v2 API)
            config: Configuration dictionary
        """
        self.config = config or {}

        # Initialize Tweepy client with full OAuth 1.0a for posting
        self.client = tweepy.Client(
            bearer_token=bearer_token,
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret,
            wait_on_rate_limit=True
        )

        # Store credentials for media upload (requires v1.1 API)
        self.api_key = api_key
        self.api_secret = api_secret
        self.access_token = access_token
        self.access_token_secret = access_token_secret

        # Initialize v1.1 API for media upload if credentials available
        self.api_v1 = None
        if access_token and access_token_secret:
            try:
                auth = tweepy.OAuth1UserHandler(
                    api_key, api_secret, access_token, access_token_secret
                )
                self.api_v1 = tweepy.API(auth)
                logger.info("Twitter client initialized with full OAuth 1.0a (posting enabled)")
            except Exception as e:
                logger.warning(f"Could not initialize v1.1 API: {e}")
        else:
            logger.warning("Twitter client initialized without access tokens (read-only mode)")
    
    def get_followers(self, max_results: int = 1000) -> List[Dict]:
        """Get list of followers"""
        try:
            # Get authenticated user
            me = self.client.get_me(user_fields=['public_metrics'])
            if not me.data:
                logger.error("Could not get authenticated user info")
                return []

            user_id = me.data.id
            logger.info(f"Fetching followers for user ID: {user_id}")

            followers = []
            min_followers = self.config.get('min_followers', 100)  # Default: 100 followers minimum

            # Fetch followers with pagination
            for response in tweepy.Paginator(
                self.client.get_users_followers,
                id=user_id,
                max_results=100,
                user_fields=['username', 'public_metrics', 'description']
            ).flatten(limit=max_results):

                # Filter by minimum followers
                follower_count = response.public_metrics.get('followers_count', 0) if response.public_metrics else 0
                if follower_count >= min_followers:
                    followers.append({
                        'id': response.id,
                        'username': response.username,
                        'followers_count': follower_count,
                        'description': response.description or ''
                    })

            logger.info(f"Retrieved {len(followers)} followers with >= {min_followers} followers")
            return followers

        except Exception as e:
            logger.error(f"Error fetching followers: {e}")
            return []
    
    def get_user_posts(self, user_id: str, days_back: int = 7, username: str = None) -> List[Dict]:
        """Get recent ORIGINAL posts from a user (no retweets, no replies)"""
        try:
            # Calculate start time
            start_time = datetime.utcnow() - timedelta(days=days_back)

            # Config with defaults
            exclude_retweets = self.config.get('exclude_retweets', True)
            allowed_languages = self.config.get('languages', ['en', 'de'])  # Default: English and German

            # Fetch posts - exclude both retweets AND replies to get only original posts
            posts = []
            exclude_list = []
            if exclude_retweets:
                exclude_list.append('retweets')
            exclude_list.append('replies')  # Always exclude replies - we want original posts only

            response = self.client.get_users_tweets(
                id=user_id,
                max_results=100,
                start_time=start_time,
                tweet_fields=['created_at', 'public_metrics', 'lang', 'entities'],
                exclude=exclude_list if exclude_list else None
            )

            if response.data:
                for post in response.data:
                    # Filter by language (skip if no language or not in allowed list)
                    post_lang = getattr(post, 'lang', None)
                    if post_lang and post_lang not in allowed_languages:
                        continue

                    # Skip posts that look like replies or mentions (not original content)
                    text = post.text.strip()
                    text_lower = text.lower()

                    # Skip if starts with @
                    if text.startswith('@'):
                        continue

                    # Skip common reply patterns
                    skip = False
                    for pattern in ['cc @', 'rt @', 're @', 'hey @', 'hi @', 'hello @']:
                        if text_lower.startswith(pattern):
                            skip = True
                            break

                    # Skip if @ appears very early (addressing someone)
                    if re.match(r'^.{0,10}@\w+', text_lower):
                        skip = True

                    if skip:
                        continue

                    metrics = post.public_metrics or {}
                    posts.append({
                        'id': post.id,
                        'author_id': user_id,
                        'author_username': username or 'unknown',
                        'text': post.text,
                        'created_at': post.created_at,
                        'likes': metrics.get('like_count', 0),
                        'retweets': metrics.get('retweet_count', 0),
                        'replies': metrics.get('reply_count', 0),
                        'lang': post_lang,
                        'entities': post.entities if hasattr(post, 'entities') else None
                    })

            return posts

        except Exception as e:
            logger.error(f"Error fetching posts for user {user_id}: {e}")
            return []

    # Alias for backwards compatibility
    def get_user_tweets(self, user_id: str, days_back: int = 7, username: str = None) -> List[Dict]:
        """Alias for get_user_posts"""
        return self.get_user_posts(user_id, days_back, username)

    def search_posts(self, query: str, max_results: int = 50) -> List[Dict]:
        """
        Search for recent posts matching a query.

        Args:
            query: Search query (keywords, hashtags, mentions)
            max_results: Maximum number of results (10-100)

        Returns:
            List of post dictionaries
        """
        try:
            logger.info(f"Searching X for: {query}")

            # Filter out retweets and replies - we only want original posts
            search_query = f"{query} -is:retweet -is:reply"

            response = self.client.search_recent_tweets(
                query=search_query,
                max_results=min(max_results, 100),
                tweet_fields=['created_at', 'public_metrics', 'author_id', 'lang'],
                expansions=['author_id'],
                user_fields=['username', 'public_metrics']
            )

            posts = []
            users_map = {}

            # Build user map from includes
            if response.includes and 'users' in response.includes:
                for user in response.includes['users']:
                    users_map[user.id] = {
                        'username': user.username,
                        'followers_count': user.public_metrics.get('followers_count', 0) if user.public_metrics else 0
                    }

            # Process posts
            if response.data:
                for post in response.data:
                    author_info = users_map.get(post.author_id, {})
                    metrics = post.public_metrics or {}

                    posts.append({
                        'id': post.id,
                        'text': post.text,
                        'author_id': post.author_id,
                        'author_username': author_info.get('username', 'unknown'),
                        'author_followers': author_info.get('followers_count', 0),
                        'created_at': getattr(post, 'created_at', None),
                        'likes': metrics.get('like_count', 0),
                        'retweets': metrics.get('retweet_count', 0),
                        'replies': metrics.get('reply_count', 0),
                        'lang': getattr(post, 'lang', 'en')
                    })

            logger.info(f"Found {len(posts)} posts for query: {query}")
            return posts

        except Exception as e:
            logger.error(f"Error searching posts: {e}")
            return []

    def search_music_posts(self, max_results: int = 50) -> List[Dict]:
        """
        Search for electronic music related posts.
        Uses predefined queries for music content.
        """
        all_posts = []
        queries = get_music_search_queries()

        for query in queries[:3]:  # Limit to first 3 queries to avoid rate limits
            try:
                posts = self.search_posts(query, max_results=max_results // 3)
                all_posts.extend(posts)
            except Exception as e:
                logger.warning(f"Error searching for '{query}': {e}")

        # Deduplicate by post ID
        seen_ids = set()
        unique_posts = []
        for post in all_posts:
            if post['id'] not in seen_ids:
                seen_ids.add(post['id'])
                unique_posts.append(post)

        logger.info(f"Found {len(unique_posts)} unique music posts")
        return unique_posts

    def get_music_accounts_posts(self, category: str = None, days_back: int = 3) -> List[Dict]:
        """
        Get posts from music industry accounts.

        Args:
            category: 'labels', 'artists', 'media', 'festivals', or None for all
            days_back: How many days back to fetch

        Returns:
            List of posts from music accounts
        """
        all_posts = []
        accounts = []

        if category and category in MUSIC_ACCOUNTS:
            accounts = MUSIC_ACCOUNTS[category]
        else:
            # Get all accounts
            for cat_accounts in MUSIC_ACCOUNTS.values():
                accounts.extend(cat_accounts)

        for username in accounts[:10]:  # Limit to avoid rate limits
            try:
                # Get user ID first
                user = self.client.get_user(username=username)
                if user.data:
                    posts = self.get_user_posts(
                        user_id=user.data.id,
                        days_back=days_back,
                        username=username
                    )
                    all_posts.extend(posts)
            except Exception as e:
                logger.warning(f"Error fetching posts from @{username}: {e}")

        logger.info(f"Fetched {len(all_posts)} posts from {len(accounts)} music accounts")
        return all_posts

    def get_tweet_details(self, tweet_id: str) -> Optional[Dict]:
        """Get detailed information about a specific tweet"""
        try:
            tweet = self.client.get_tweet(
                id=tweet_id,
                tweet_fields=['created_at', 'public_metrics', 'lang', 'entities'],
                expansions=['author_id'],
                user_fields=['username', 'public_metrics']
            )
            
            if tweet.data:
                return {
                    'id': tweet.data.id,
                    'text': tweet.data.text,
                    'created_at': tweet.data.created_at,
                    'likes': tweet.data.public_metrics['like_count'],
                    'retweets': tweet.data.public_metrics['retweet_count'],
                    'author_username': tweet.includes['users'][0].username if tweet.includes else None,
                    'author_followers': tweet.includes['users'][0].public_metrics['followers_count'] if tweet.includes else 0
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error fetching tweet {tweet_id}: {e}")
            return None


    def create_tweet(self, content: str, media_urls: Optional[list] = None) -> Dict:
        """Create a tweet/post on X with optional media"""
        try:
            media_ids = []

            # Upload media if provided and v1.1 API is available
            if media_urls and self.api_v1:
                import requests
                import tempfile
                import os

                for url in media_urls:
                    try:
                        logger.info(f"Downloading media from: {url[:50]}...")
                        response = requests.get(url, timeout=30)
                        response.raise_for_status()

                        # Determine file extension from content type
                        content_type = response.headers.get('Content-Type', 'image/png')
                        if 'video' in content_type:
                            ext = '.mp4'
                        elif 'gif' in content_type:
                            ext = '.gif'
                        else:
                            ext = '.png'

                        # Save to temp file and upload
                        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                            f.write(response.content)
                            temp_path = f.name

                        try:
                            if 'video' in content_type:
                                media = self.api_v1.media_upload(temp_path, media_category='tweet_video')
                            else:
                                media = self.api_v1.media_upload(temp_path)
                            media_ids.append(media.media_id)
                            logger.info(f"Media uploaded: {media.media_id}")
                        finally:
                            os.unlink(temp_path)

                    except Exception as e:
                        logger.error(f"Failed to upload media: {e}")

            # Create tweet with v2 API
            if media_ids:
                response = self.client.create_tweet(text=content, media_ids=media_ids)
            else:
                response = self.client.create_tweet(text=content)

            if response.data:
                tweet_id = response.data['id']
                logger.info(f"Successfully created tweet: {tweet_id}")
                return {
                    'success': True,
                    'tweet_id': tweet_id,
                    'url': f"https://x.com/i/status/{tweet_id}"
                }
            else:
                return {'success': False, 'error': 'No response data'}

        except tweepy.errors.Forbidden as e:
            logger.error(f"Twitter API Forbidden: {e}")
            return {'success': False, 'error': f'Twitter API access denied. Check your app permissions: {str(e)}'}
        except tweepy.errors.Unauthorized as e:
            logger.error(f"Twitter API Unauthorized: {e}")
            return {'success': False, 'error': f'Twitter authentication failed. Check your API keys: {str(e)}'}
        except Exception as e:
            logger.error(f"Error creating tweet: {e}")
            return {'success': False, 'error': str(e)}


# ========== MUSIC INDUSTRY ACCOUNTS ==========
MUSIC_ACCOUNTS = {
    'labels': [
        'AnjunaMusic',           # Anjunabeats / Anjunadeep
        'Afterlifeofc',          # Tale Of Us - Afterlife
        'drumaborunning',        # Drumcode
        'InsomniacRecs',         # Insomniac Records
        'Defaborecords',         # Defected Records
        'CircoLoco',             # Circoloco
        'AllDayIDream',          # All Day I Dream
        'dirtyaboron',           # Dirtybird
        'SolaborcSystem',        # Solomun's label
        'KuuzSM',                # KUUKOU
        'thisneverhappens',      # This Never Happened
        'maborbeatport',         # Beatport
    ],
    'artists': [
        'taborofus',             # Tale Of Us
        'Saboramau5',            # deadmau5
        'adamaborr',             # Adam Beyer
        'carlaborx',             # Carl Cox
        'NaborKraviz',           # Nina Kraviz
        'macaborasso',           # Maceo Plex
        'Solabormun',            # Solomun
        'blackaborcoffee',       # Black Coffee
        'benaborler',            # Ben Bohmer
        'staboran',              # Stephan Bodzin
        'RaborSintek',           # Reinier Zonneveld
        'Boraboler',             # Boris Brejcha
    ],
    'media': [
        'residentadvisor',       # Resident Advisor
        'DJmag',                 # DJ Mag
        'mixmag',                # Mixmag
        'beatport',              # Beatport
        'dancingastro',          # Dancing Astronaut
        'EDMcom',                # EDM.com
        'youredm',               # Your EDM
        'datatransmiss',         # Data Transmission
    ],
    'festivals': [
        'Tomorrowland',          # Tomorrowland
        'ultra',                 # Ultra
        'awakenings',            # Awakenings
        'timewarpofficial',      # Time Warp
        'soaborfestival',        # Sonar
        'ADE_NL',                # Amsterdam Dance Event
        'EDC_LasVegas',          # EDC
    ],
}


def get_music_search_queries():
    """Get search queries for electronic music content"""
    return [
        # Genres
        '"tech house" OR "melodic techno" OR "deep house"',
        '"progressive house" OR "afro house" OR "organic house"',

        # Industry
        'new release electronic music',
        'beatport top 100',
        'spotify playlist electronic',

        # Events
        'festival lineup 2025',
        'club night techno house',

        # General music news
        '#electronicmusic OR #techno OR #house',
        '#djlife OR #musicproducer',
    ]


class TwitterWebScraper:
    """
    Fallback web scraper for Twitter (if API access is limited)
    Uses Selenium for scraping
    """
    
    def __init__(self, username: str, password: str, config: dict):
        """Initialize web scraper"""
        self.username = username
        self.password = password
        self.config = config
        logger.warning("Using web scraper fallback - API is recommended for better reliability")
    
    def login(self):
        """Login to Twitter"""
        # Implementation would use Selenium WebDriver
        # This is a placeholder for the structure
        pass
    
    def scrape_followers(self) -> List[Dict]:
        """Scrape followers list"""
        # Implementation would use Selenium
        pass
    
    def scrape_user_tweets(self, username: str) -> List[Dict]:
        """Scrape tweets from a user"""
        # Implementation would use Selenium
        pass
