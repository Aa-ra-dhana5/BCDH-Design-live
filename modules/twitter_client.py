"""
Twitter/X Client Module
Handles authentication and data collection from Twitter/X
"""

import tweepy
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class TwitterClient:
    """Twitter API client for collecting follower content"""
    
    def __init__(self, api_key: str, api_secret: str, bearer_token: str, config: dict):
        """Initialize Twitter client"""
        self.config = config
        
        # Initialize Tweepy client
        self.client = tweepy.Client(
            bearer_token=bearer_token,
            consumer_key=api_key,
            consumer_secret=api_secret,
            wait_on_rate_limit=True
        )
        
        logger.info("Twitter client initialized")
    
    def get_followers(self, max_results: int = 1000) -> List[Dict]:
        """Get list of followers"""
        try:
            # Get authenticated user
            me = self.client.get_me(user_fields=['public_metrics'])
            user_id = me.data.id
            
            followers = []
            
            # Fetch followers with pagination
            for response in tweepy.Paginator(
                self.client.get_users_followers,
                id=user_id,
                max_results=100,
                user_fields=['username', 'public_metrics', 'description']
            ).flatten(limit=max_results):
                
                # Filter by minimum followers
                if response.public_metrics['followers_count'] >= self.config['min_followers']:
                    followers.append({
                        'id': response.id,
                        'username': response.username,
                        'followers_count': response.public_metrics['followers_count'],
                        'description': response.description
                    })
            
            logger.info(f"Retrieved {len(followers)} followers meeting criteria")
            return followers
            
        except Exception as e:
            logger.error(f"Error fetching followers: {e}")
            return []
    
    def get_user_tweets(self, user_id: str, days_back: int = 7) -> List[Dict]:
        """Get recent tweets from a user"""
        try:
            # Calculate start time
            start_time = datetime.utcnow() - timedelta(days=days_back)
            
            # Fetch tweets
            tweets = []
            response = self.client.get_users_tweets(
                id=user_id,
                max_results=100,
                start_time=start_time,
                tweet_fields=['created_at', 'public_metrics', 'lang', 'entities'],
                exclude=['retweets'] if self.config['exclude_retweets'] else None
            )
            
            if response.data:
                for tweet in response.data:
                    # Filter by language
                    if tweet.lang not in self.config['languages']:
                        continue
                    
                    tweets.append({
                        'id': tweet.id,
                        'author_id': user_id,
                        'text': tweet.text,
                        'created_at': tweet.created_at,
                        'likes': tweet.public_metrics['like_count'],
                        'retweets': tweet.public_metrics['retweet_count'],
                        'replies': tweet.public_metrics['reply_count'],
                        'lang': tweet.lang,
                        'entities': tweet.entities if hasattr(tweet, 'entities') else None
                    })
            
            return tweets
            
        except Exception as e:
            logger.error(f"Error fetching tweets for user {user_id}: {e}")
            return []
    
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
        """Create a tweet/post on X"""
        try:
            # For posting, we need OAuth 1.0a with access token
            # Note: Tweepy Client uses v2 API which has limited posting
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

        except Exception as e:
            logger.error(f"Error creating tweet: {e}")
            return {'success': False, 'error': str(e)}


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
