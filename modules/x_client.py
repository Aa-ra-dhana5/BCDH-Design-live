"""
X Client Module (using official XDK)
Handles authentication and data collection from X
"""

import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Try to import XDK
try:
    from xdk import Client as XDKClient
    XDK_AVAILABLE = True
except ImportError:
    XDK_AVAILABLE = False
    logger.warning("XDK not installed. Run: pip install xdk")


class XClient:
    """X API client using official XDK"""

    def __init__(self, api_key: str, api_secret: str, access_token: str = None,
                 access_token_secret: str = None, config: dict = None):
        """
        Initialize X client with credentials.

        Args:
            api_key: X API Key (Consumer Key)
            api_secret: X API Secret (Consumer Secret)
            access_token: OAuth 1.0a Access Token
            access_token_secret: OAuth 1.0a Access Token Secret
            config: Configuration dictionary
        """
        self.config = config or {}

        if not XDK_AVAILABLE:
            raise ImportError("XDK not installed. Run: pip install xdk")

        # Initialize XDK client - try different parameter patterns for compatibility
        try:
            # Try newer XDK with bearer_token
            self.client = XDKClient(
                bearer_token=config.get('bearer_token') if config else None,
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_token_secret
            )
        except TypeError:
            try:
                # Try with just bearer token
                bearer = config.get('bearer_token') if config else None
                if bearer:
                    self.client = XDKClient(bearer_token=bearer)
                else:
                    raise ValueError("No valid authentication method for XDK")
            except Exception as e:
                raise ValueError(f"XDK initialization failed: {e}")

        logger.info("X client initialized with XDK")

    def get_me(self) -> Optional[Dict]:
        """Get authenticated user info"""
        try:
            # XDK method to get current user
            me = self.client.users.me(user_fields=["public_metrics", "description"])
            if me and hasattr(me, 'data'):
                return {
                    'id': me.data.id,
                    'username': me.data.username,
                    'name': getattr(me.data, 'name', ''),
                    'followers_count': me.data.public_metrics.get('followers_count', 0) if hasattr(me.data, 'public_metrics') else 0
                }
            return None
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None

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
            # Filter out retweets and replies - we only want original posts
            search_query = f"{query} -is:retweet -is:reply"
            logger.info(f"Searching X for: {search_query}")

            results = self.client.posts.recent_search(
                query=search_query,
                max_results=min(max_results, 100),
                tweet_fields=["created_at", "public_metrics", "author_id", "lang"],
                expansions=["author_id"],
                user_fields=["username", "public_metrics"]
            )

            posts = []
            users_map = {}

            # Build user map from includes
            if hasattr(results, 'includes') and results.includes:
                for user in getattr(results.includes, 'users', []):
                    users_map[user.id] = {
                        'username': user.username,
                        'followers_count': user.public_metrics.get('followers_count', 0) if hasattr(user, 'public_metrics') else 0
                    }

            # Process posts
            if hasattr(results, 'data') and results.data:
                for post in results.data:
                    author_info = users_map.get(post.author_id, {})
                    metrics = post.public_metrics if hasattr(post, 'public_metrics') else {}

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

    def get_user_posts(self, user_id: str = None, username: str = None, max_results: int = 10) -> List[Dict]:
        """
        Get recent posts from a specific user.

        Args:
            user_id: User ID (preferred)
            username: Username (if user_id not provided)
            max_results: Maximum posts to fetch

        Returns:
            List of post dictionaries
        """
        try:
            # Get user ID from username if needed
            if not user_id and username:
                user = self.client.users.by_username(username=username)
                if user and hasattr(user, 'data'):
                    user_id = user.data.id
                else:
                    logger.error(f"User not found: {username}")
                    return []

            if not user_id:
                logger.error("No user_id or username provided")
                return []

            # Fetch user's posts
            results = self.client.posts.user_posts(
                id=user_id,
                max_results=min(max_results, 100),
                tweet_fields=["created_at", "public_metrics", "lang"]
            )

            posts = []
            if hasattr(results, 'data') and results.data:
                for post in results.data:
                    # Skip posts that start with @ (replies/mentions)
                    if post.text.strip().startswith('@'):
                        continue

                    metrics = post.public_metrics if hasattr(post, 'public_metrics') else {}
                    posts.append({
                        'id': post.id,
                        'text': post.text,
                        'author_id': user_id,
                        'author_username': username or 'unknown',
                        'created_at': getattr(post, 'created_at', None),
                        'likes': metrics.get('like_count', 0),
                        'retweets': metrics.get('retweet_count', 0),
                        'replies': metrics.get('reply_count', 0),
                        'lang': getattr(post, 'lang', 'en')
                    })

            logger.info(f"Got {len(posts)} original posts from user {user_id}")
            return posts

        except Exception as e:
            logger.error(f"Error getting user posts: {e}")
            return []

    def create_post(self, text: str) -> Dict:
        """
        Create a new post on X.

        Args:
            text: Post content

        Returns:
            Dict with success status and post info
        """
        try:
            response = self.client.posts.create(post_data={"text": text})

            if response and hasattr(response, 'data'):
                post_id = response.data.id
                logger.info(f"Successfully created post: {post_id}")
                return {
                    'success': True,
                    'post_id': post_id,
                    'url': f"https://x.com/i/status/{post_id}"
                }
            else:
                return {'success': False, 'error': 'No response data'}

        except Exception as e:
            logger.error(f"Error creating post: {e}")
            return {'success': False, 'error': str(e)}

    # Backwards compatibility aliases
    def get_followers(self, max_results: int = 100) -> List[Dict]:
        """Get followers - requires paid API tier"""
        logger.warning("get_followers requires paid API tier. Use search_posts instead.")
        return []

    def get_user_tweets(self, user_id: str, days_back: int = 7) -> List[Dict]:
        """Alias for get_user_posts"""
        return self.get_user_posts(user_id=user_id, max_results=50)

    def create_tweet(self, content: str, media_urls: Optional[list] = None) -> Dict:
        """Alias for create_post"""
        # TODO: Add media upload support
        return self.create_post(content)
