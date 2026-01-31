"""
LinkedIn Client Module
Handles authentication and posting to LinkedIn
"""

import requests
import logging
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class LinkedInClient:
    """LinkedIn API client for posting content"""
    
    def __init__(self, client_id: str, client_secret: str, access_token: str, config: dict):
        """Initialize LinkedIn client"""
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = access_token
        self.config = config
        
        self.base_url = "https://api.linkedin.com/v2"
        self.headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        }
        
        logger.info("LinkedIn client initialized")
    
    def get_user_info(self) -> Optional[Dict]:
        """Get authenticated user information"""
        try:
            response = requests.get(
                f"{self.base_url}/me",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error fetching user info: {e}")
            return None
    
    def create_post(self, content: str, media_urls: Optional[list] = None) -> Dict:
        """Create a LinkedIn post"""
        try:
            # Get user URN
            user_info = self.get_user_info()
            if not user_info:
                return {'success': False, 'error': 'Failed to get user info'}
            
            author_urn = f"urn:li:person:{user_info['id']}"
            
            # Prepare post data
            post_data = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": content
                        },
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }
            
            # Add media if provided
            if media_urls:
                post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "ARTICLE"
                post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                    {
                        "status": "READY",
                        "originalUrl": url
                    }
                    for url in media_urls
                ]
            
            # Create post
            response = requests.post(
                f"{self.base_url}/ugcPosts",
                headers=self.headers,
                json=post_data
            )
            response.raise_for_status()
            
            post_id = response.headers.get('X-RestLi-Id', 'unknown')
            logger.info(f"Successfully created LinkedIn post: {post_id}")
            
            return {
                'success': True,
                'post_id': post_id,
                'response': response.json()
            }
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating LinkedIn post: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_post_analytics(self, post_id: str) -> Optional[Dict]:
        """Get analytics for a specific post"""
        try:
            response = requests.get(
                f"{self.base_url}/socialActions/{post_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error fetching post analytics: {e}")
            return None
    
    def delete_post(self, post_id: str) -> bool:
        """Delete a LinkedIn post"""
        try:
            response = requests.delete(
                f"{self.base_url}/ugcPosts/{post_id}",
                headers=self.headers
            )
            response.raise_for_status()
            logger.info(f"Successfully deleted post: {post_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting post: {e}")
            return False


class LinkedInWebPoster:
    """
    Fallback web-based poster for LinkedIn (if API access is limited)
    Uses Selenium for automated posting
    """
    
    def __init__(self, username: str, password: str, config: dict):
        """Initialize web poster"""
        self.username = username
        self.password = password
        self.config = config
        logger.warning("Using web poster fallback - API is recommended for better reliability")
    
    def login(self):
        """Login to LinkedIn via web"""
        # Would use Selenium WebDriver
        # Placeholder for structure
        pass
    
    def create_post_web(self, content: str) -> Dict:
        """Create post via web interface"""
        # Would use Selenium to:
        # 1. Navigate to LinkedIn
        # 2. Click "Start a post"
        # 3. Enter content
        # 4. Click "Post"
        pass
