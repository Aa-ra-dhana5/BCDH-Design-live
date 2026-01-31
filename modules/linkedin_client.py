"""
LinkedIn Client Module
Handles authentication and posting to LinkedIn
"""

import requests
import logging
import os
import time
import tempfile
from typing import Dict, Optional, List
from datetime import datetime
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def log_request(method: str, url: str, response: requests.Response):
    """Log HTTP request details for debugging"""
    logger.info(f"API: {method} {url} -> {response.status_code}")
    if response.status_code >= 400:
        try:
            logger.error(f"API Error Response: {response.text[:1000]}")
        except:
            pass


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
        logger.info("Attempting to get LinkedIn user info...")
        logger.debug(f"Access token (first 20 chars): {self.access_token[:20] if self.access_token else 'NONE'}...")

        try:
            # First try the OpenID Connect userinfo endpoint (newer)
            try:
                url = "https://api.linkedin.com/v2/userinfo"
                logger.debug(f"Trying userinfo endpoint: {url}")
                response = requests.get(url, headers=self.headers)
                log_request("GET", url, response)
                response.raise_for_status()
                data = response.json()
                # userinfo returns 'sub' instead of 'id'
                if 'sub' in data:
                    data['id'] = data['sub']
                logger.info(f"SUCCESS: Got user info via userinfo endpoint: {data.get('id', 'unknown')}")
                return data
            except requests.exceptions.HTTPError as e:
                logger.warning(f"userinfo endpoint failed ({e.response.status_code}), trying /me endpoint...")

            # Fall back to legacy /me endpoint
            url = f"{self.base_url}/me"
            logger.debug(f"Trying /me endpoint: {url}")
            response = requests.get(url, headers=self.headers)
            log_request("GET", url, response)
            response.raise_for_status()
            data = response.json()
            logger.info(f"SUCCESS: Got user info via /me endpoint: {data.get('id', 'unknown')}")
            return data

        except requests.exceptions.HTTPError as e:
            error_text = ""
            try:
                error_text = e.response.text
            except:
                pass
            logger.error(f"FAILED: Error fetching user info: {e}")
            logger.error(f"Response body: {error_text}")
            logger.error(f"Status code: {e.response.status_code}")

            # Check if token might be expired
            if e.response.status_code == 401:
                logger.error("="*50)
                logger.error("ACCESS TOKEN EXPIRED OR INVALID!")
                logger.error("Please get a new LinkedIn access token:")
                logger.error("1. Go to LinkedIn Developer Portal")
                logger.error("2. Generate new access token")
                logger.error("3. Update LINKEDIN_ACCESS_TOKEN in .env file")
                logger.error("="*50)
            return None
        except Exception as e:
            logger.error(f"FAILED: Unexpected error fetching user info: {e}", exc_info=True)
            return None
    
    def _upload_image(self, image_url: str, author_urn: str) -> Optional[str]:
        """
        Upload an image to LinkedIn and return the asset URN.

        Steps:
        1. Download image from URL
        2. Register upload with LinkedIn
        3. Upload image binary
        4. Return asset URN
        """
        logger.info(f"Uploading image to LinkedIn: {image_url[:100]}...")

        try:
            # Step 1: Download image from URL
            logger.info("Downloading image...")
            img_response = requests.get(image_url, timeout=30)
            img_response.raise_for_status()
            image_data = img_response.content

            # Detect content type
            content_type = img_response.headers.get('Content-Type', 'image/png')
            logger.info(f"Image downloaded: {len(image_data)} bytes, type: {content_type}")

            # Step 2: Register upload with LinkedIn
            logger.info("Registering upload with LinkedIn...")
            register_url = f"{self.base_url}/assets?action=registerUpload"

            register_data = {
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                    "owner": author_urn,
                    "serviceRelationships": [
                        {
                            "relationshipType": "OWNER",
                            "identifier": "urn:li:userGeneratedContent"
                        }
                    ]
                }
            }

            register_response = requests.post(
                register_url,
                headers=self.headers,
                json=register_data
            )
            log_request("POST", register_url, register_response)
            register_response.raise_for_status()

            register_result = register_response.json()
            upload_url = register_result['value']['uploadMechanism']['com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest']['uploadUrl']
            asset_urn = register_result['value']['asset']

            logger.info(f"Got asset URN: {asset_urn}")

            # Step 3: Upload the image binary
            logger.info("Uploading image binary...")
            upload_headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': content_type,
            }

            upload_response = requests.put(
                upload_url,
                headers=upload_headers,
                data=image_data
            )
            log_request("PUT", upload_url.split('?')[0], upload_response)
            upload_response.raise_for_status()

            logger.info(f"Image uploaded successfully: {asset_urn}")
            return asset_urn

        except Exception as e:
            logger.error(f"Failed to upload image: {e}")
            return None

    def _is_image_url(self, url: str) -> bool:
        """Check if URL points to an image"""
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.webp']
        parsed = urlparse(url)
        path_lower = parsed.path.lower()

        # Check file extension
        if any(path_lower.endswith(ext) for ext in image_extensions):
            return True

        # Check for common image hosting patterns
        if 'blob.core.windows.net' in url and 'image' in url:  # Azure/DALL-E
            return True
        if 'oaidalleapiprodscus' in url:  # DALL-E specific
            return True

        return False

    def _upload_video(self, video_url: str, author_urn: str) -> Optional[str]:
        """
        Upload a video to LinkedIn and return the asset URN.

        Steps:
        1. Download video from URL
        2. Register upload with LinkedIn (VIDEO recipe)
        3. Upload video binary
        4. Wait for processing
        5. Return asset URN
        """
        logger.info(f"Uploading video to LinkedIn: {video_url[:100]}...")

        try:
            # Step 1: Download video from URL
            logger.info("Downloading video...")
            video_response = requests.get(video_url, timeout=120, stream=True)
            video_response.raise_for_status()
            video_data = video_response.content

            content_type = video_response.headers.get('Content-Type', 'video/mp4')
            logger.info(f"Video downloaded: {len(video_data)} bytes, type: {content_type}")

            # Step 2: Register upload with LinkedIn for VIDEO
            logger.info("Registering video upload with LinkedIn...")
            register_url = f"{self.base_url}/assets?action=registerUpload"

            register_data = {
                "registerUploadRequest": {
                    "recipes": ["urn:li:digitalmediaRecipe:feedshare-video"],
                    "owner": author_urn,
                    "serviceRelationships": [
                        {
                            "relationshipType": "OWNER",
                            "identifier": "urn:li:userGeneratedContent"
                        }
                    ]
                }
            }

            register_response = requests.post(
                register_url,
                headers=self.headers,
                json=register_data
            )
            log_request("POST", register_url, register_response)
            register_response.raise_for_status()

            register_result = register_response.json()
            upload_url = register_result['value']['uploadMechanism']['com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest']['uploadUrl']
            asset_urn = register_result['value']['asset']

            logger.info(f"Got video asset URN: {asset_urn}")

            # Step 3: Upload the video binary
            logger.info("Uploading video binary...")
            upload_headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/octet-stream',
            }

            upload_response = requests.put(
                upload_url,
                headers=upload_headers,
                data=video_data,
                timeout=300  # Videos can take longer to upload
            )
            log_request("PUT", upload_url.split('?')[0], upload_response)
            upload_response.raise_for_status()

            logger.info(f"Video uploaded successfully: {asset_urn}")

            # Step 4: Wait for video processing (poll status)
            # LinkedIn needs time to process the video
            for attempt in range(30):  # Max 5 minutes
                time.sleep(10)
                status_url = f"{self.base_url}/assets/{asset_urn.split(':')[-1]}"
                status_response = requests.get(status_url, headers=self.headers)

                if status_response.status_code == 200:
                    status_data = status_response.json()
                    recipes = status_data.get('recipes', [])
                    for recipe in recipes:
                        if recipe.get('recipe') == 'urn:li:digitalmediaRecipe:feedshare-video':
                            status = recipe.get('status')
                            logger.info(f"Video processing status: {status}")
                            if status == 'AVAILABLE':
                                logger.info("Video processing complete!")
                                return asset_urn
                            elif status == 'PROCESSING':
                                continue
                            elif status in ['FAILED', 'WAITIN_UPLOAD']:
                                logger.error(f"Video processing failed: {status}")
                                return None

                logger.info(f"Waiting for video processing... attempt {attempt + 1}/30")

            logger.warning("Video processing timed out, attempting to use anyway")
            return asset_urn

        except Exception as e:
            logger.error(f"Failed to upload video: {e}")
            return None

    def create_post_with_video(self, content: str, video_url: str) -> Dict:
        """Create a LinkedIn post with a video"""
        logger.info("=" * 50)
        logger.info("Creating LinkedIn post with VIDEO...")
        logger.info(f"Content length: {len(content)} chars")
        logger.info(f"Video URL: {video_url[:100]}...")

        try:
            if not self.access_token:
                return {'success': False, 'error': 'LinkedIn access token not configured.'}

            user_info = self.get_user_info()
            if not user_info:
                return {'success': False, 'error': 'Failed to get user info.'}

            author_urn = f"urn:li:person:{user_info['id']}"

            # Upload video
            video_asset = self._upload_video(video_url, author_urn)
            if not video_asset:
                logger.error("Video upload failed, posting without video")
                return self.create_post(content)  # Fallback to text-only

            # Create post with video
            post_data = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {
                            "text": content
                        },
                        "shareMediaCategory": "VIDEO",
                        "media": [
                            {
                                "status": "READY",
                                "media": video_asset
                            }
                        ]
                    }
                },
                "visibility": {
                    "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
                }
            }

            logger.info("Creating post with video...")
            response = requests.post(
                f"{self.base_url}/ugcPosts",
                headers=self.headers,
                json=post_data
            )
            log_request("POST", f"{self.base_url}/ugcPosts", response)
            response.raise_for_status()

            post_id = response.headers.get('X-RestLi-Id', 'unknown')
            logger.info(f"Successfully created LinkedIn post with video: {post_id}")

            return {
                'success': True,
                'post_id': post_id,
                'response': response.json()
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating LinkedIn post with video: {e}")
            return {'success': False, 'error': str(e)}

    def create_post(self, content: str, media_urls: Optional[list] = None) -> Dict:
        """Create a LinkedIn post with optional images"""
        logger.info("="*50)
        logger.info("Creating LinkedIn post...")
        logger.info(f"Content length: {len(content)} chars")
        logger.info(f"Media URLs: {media_urls}")

        try:
            # Check if access token is configured
            if not self.access_token:
                logger.error("No access token configured!")
                return {'success': False, 'error': 'LinkedIn access token not configured. Please add LINKEDIN_ACCESS_TOKEN to .env file.'}

            # Get user URN
            user_info = self.get_user_info()
            if not user_info:
                logger.error("Failed to get user info - cannot post")
                return {'success': False, 'error': 'Failed to get user info. Please check your LinkedIn access token - it may be expired or invalid. Check logs/app.log for details.'}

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

            # Handle media uploads
            if media_urls:
                image_urls = [url for url in media_urls if self._is_image_url(url)]
                other_urls = [url for url in media_urls if not self._is_image_url(url)]

                # Upload images to LinkedIn
                if image_urls:
                    logger.info(f"Uploading {len(image_urls)} image(s) to LinkedIn...")
                    uploaded_assets = []

                    for img_url in image_urls:
                        asset_urn = self._upload_image(img_url, author_urn)
                        if asset_urn:
                            uploaded_assets.append(asset_urn)

                    if uploaded_assets:
                        post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "IMAGE"
                        post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                            {
                                "status": "READY",
                                "media": asset_urn
                            }
                            for asset_urn in uploaded_assets
                        ]
                        logger.info(f"Added {len(uploaded_assets)} image(s) to post")

                # Handle non-image URLs as articles
                elif other_urls:
                    post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["shareMediaCategory"] = "ARTICLE"
                    post_data["specificContent"]["com.linkedin.ugc.ShareContent"]["media"] = [
                        {
                            "status": "READY",
                            "originalUrl": url
                        }
                        for url in other_urls
                    ]

            # Create post
            logger.info("Creating post...")
            response = requests.post(
                f"{self.base_url}/ugcPosts",
                headers=self.headers,
                json=post_data
            )
            log_request("POST", f"{self.base_url}/ugcPosts", response)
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
