"""
LinkedIn Automation - Web Interface
Beautiful GUI for managing your automation
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import requests as http_requests  # For OAuth
import os
import sys
import json
import yaml
from datetime import datetime
from pathlib import Path
import threading
import webbrowser
import logging
from google import genai

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup centralized logging FIRST
from modules.logger import setup_logging, get_logger
LOG_FILE = setup_logging()
logger = get_logger(__name__)

from modules.rss_client import RSSClient, categorize_music_content
from modules.manual_input import ManualInputHandler
from modules.content_processor import ContentProcessor
from modules.linkedin_client import LinkedInClient
from modules.twitter_client import TwitterClient
from modules.x_client import XClient
from modules.veo_client import VeoClient
from modules.database import Database
from modules.metricool_client import MetricoolClient
from modules.apify_client import ApifyClient
from modules.feature_logger import FeatureLogger, log_feature
from modules.task_parser import TaskParser
from modules.slack_client import SlackClient
from modules.focalboard_client import FocalboardClient
try:
    from modules.publication_service import PublicationService
except ImportError:
    PublicationService = None

# Daily Mood Shorts modules
try:
    from modules.mood_scheduler import MoodScheduler
    from modules.asset_manager import AssetManager, MoodTagger
    from modules.shorts_renderer import ShortsRenderer
except ImportError as e:
    print(f"[!] Mood shorts modules not available: {e}")
    MoodScheduler = None
    AssetManager = None
    MoodTagger = None
    ShortsRenderer = None

from dotenv import load_dotenv

load_dotenv(override=True)  # Always use .env file values

app = Flask(__name__)
app.secret_key = 'linkedin-automation-secret-key'
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable caching for static files

# Global state
automation = None
current_config = None


class AutomationManager:
    """Manages the automation system"""

    def __init__(self):
        self.load_config()
        self.setup_components()
    
    def load_config(self):
        """Load configuration"""
        try:
            with open('config_free.yaml', 'r') as f:
                self.config = yaml.safe_load(f)
        except FileNotFoundError:
            self.config = self.get_default_config()
    
    def get_default_config(self):
        """Get default configuration"""
        return {
            'content_sources': {'use_rss': True, 'use_manual': True},
            'rss': {'enabled': True, 'feeds': []},
            'manual': {'enabled': True, 'queue_file': './data/content_queue.json'},
            'linkedin': {'post_days': ['Tuesday', 'Thursday'], 'post_time': '09:00'},
            'safety': {'require_manual_approval': True}
        }
    
    def setup_components(self):
        """Initialize all components"""
        try:
            db_path = (self.config.get('storage', {}) or {}).get('database_path', 'env:DATABASE_URL')
            self.database = Database(db_path)
            self.database.initialize()
            
            if self.config['content_sources'].get('use_rss'):
                self.rss_client = RSSClient(self.config['rss'])
            else:
                self.rss_client = None
            
            if self.config['content_sources'].get('use_manual'):
                self.manual_handler = ManualInputHandler(
                    self.config['manual']['queue_file']
                )
            else:
                self.manual_handler = None
            
            # Make sure content config exists with ALL required fields
            content_config = self.config.get('content', {
                'rewrite_style': 'professional_insights',
                'target_length': 300,
                'preserve_links': True,
                'add_personal_commentary': True,
                'add_hashtags': True,
                'add_source_credit': False,
                'max_hashtags': 3
            })
            
            # Ensure all required keys exist (in case config file is incomplete)
            content_config.setdefault('rewrite_style', 'professional_insights')
            content_config.setdefault('target_length', 300)
            content_config.setdefault('preserve_links', True)
            content_config.setdefault('add_personal_commentary', True)
            content_config.setdefault('add_hashtags', True)
            content_config.setdefault('add_source_credit', False)
            content_config.setdefault('max_hashtags', 3)
            
            # Check API keys
            anthropic_key = os.getenv('ANTHROPIC_API_KEY')
            openai_key = os.getenv('OPENAI_API_KEY')

            print(f"\n[KEY] API Keys Check:")
            print(f"   Anthropic: {'[OK] Found' if anthropic_key else '[X] Missing'}")
            print(f"   OpenAI: {'[OK] Found' if openai_key else '[X] Missing'}")

            if not anthropic_key and not openai_key:
                print("\n[!] WARNING: No AI API keys found in .env file!")
                print("   Content rewriting will not work without API keys.")
                print("   Please add ANTHROPIC_API_KEY or OPENAI_API_KEY to .env\n")
            
            self._init_content_processor(content_config, openai_key, anthropic_key)

            # Initialize LinkedIn client
            linkedin_config = self.config.get('linkedin', {})
            self.linkedin_client = LinkedInClient(
                client_id=os.getenv('LINKEDIN_CLIENT_ID'),
                client_secret=os.getenv('LINKEDIN_CLIENT_SECRET'),
                access_token=os.getenv('LINKEDIN_ACCESS_TOKEN'),
                config=linkedin_config
            )

            # Initialize Twitter/X client if credentials available
            twitter_api_key = os.getenv('TWITTER_API_KEY')
            twitter_api_secret = os.getenv('TWITTER_API_SECRET')
            twitter_access_token = os.getenv('TWITTER_ACCESS_TOKEN')
            twitter_access_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
            twitter_bearer = os.getenv('TWITTER_BEARER_TOKEN')

            if twitter_api_key and twitter_api_secret and twitter_access_token and twitter_access_secret:
                twitter_config = self.config.get('x', self.config.get('twitter', {}))
                self.x_client = None
                try:
                    self.x_client = XClient(
                        api_key=twitter_api_key,
                        api_secret=twitter_api_secret,
                        access_token=twitter_access_token,
                        access_token_secret=twitter_access_secret,
                        config=twitter_config
                    )
                    print("[OK] X client initialized (XDK)")
                except Exception as e:
                    self.x_client = None
                    print(f"[!] XDK client failed: {e}")

                self.twitter_client = None
                try:
                    self.twitter_client = TwitterClient(
                        api_key=twitter_api_key,
                        api_secret=twitter_api_secret,
                        access_token=twitter_access_token,
                        access_token_secret=twitter_access_secret,
                        bearer_token=twitter_bearer,
                        config=twitter_config
                    )
                    print("[OK] X client initialized (tweepy)")
                except Exception as e:
                    print(f"[!] Tweepy client failed: {e}")
                    self.twitter_client = None
            else:
                self.twitter_client = None
                self.x_client = None
                print("[!] X credentials not configured")

            # Initialize Google Veo client
            google_api_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
            if google_api_key:
                try:
                    self.veo_client = VeoClient(api_key=google_api_key)
                    print("[OK] Google Veo client initialized")
                except Exception as e:
                    print(f"[X] Veo client failed: {e}")
                    self.veo_client = None
            else:
                self.veo_client = None
                print("[!] Google API key not configured")

            # Initialize Metricool client
            metricool_token = os.getenv('METRICOOL_API_TOKEN')
            if metricool_token:
                try:
                    self.metricool_client = MetricoolClient(
                        api_token=metricool_token,
                        user_id=os.getenv('METRICOOL_USER_ID'),
                        blog_id=os.getenv('METRICOOL_BLOG_ID')
                    )
                    print("[OK] Metricool client initialized")
                except Exception as e:
                    print(f"[X] Metricool client failed: {e}")
                    self.metricool_client = None
            else:
                self.metricool_client = None
                print("[!] Metricool not configured")

            # Initialize Publication Service (depends on Metricool)
            if self.metricool_client and PublicationService:
                try:
                    self.publication_service = PublicationService(self.database, self.metricool_client)
                    print("[OK] Publication service initialized")
                except Exception as e:
                    print(f"[X] Publication service failed: {e}")
                    self.publication_service = None
            else:
                self.publication_service = None
                if not PublicationService:
                    print("[!] Publication service module not available")
                elif not self.metricool_client:
                    print("[!] Publication service not configured (requires Metricool)")

            # Initialize Apify client
            apify_token = os.getenv('APIFY_API_TOKEN')
            if apify_token:
                try:
                    self.apify_client = ApifyClient(api_token=apify_token)
                    print("[OK] Apify client initialized")
                except Exception as e:
                    print(f"[X] Apify client failed: {e}")
                    self.apify_client = None
            else:
                self.apify_client = None
                print("[!] Apify not configured")

            # Initialize Feature Logger
            try:
                self.feature_logger = FeatureLogger()
                print("[OK] Feature logger initialized")
            except Exception as e:
                print(f"[X] Feature logger failed: {e}")
                self.feature_logger = None

            # Initialize Task Parser (uses OpenAI/Anthropic for LLM parsing)
            try:
                self.task_parser = TaskParser(
                    openai_key=openai_key,
                    anthropic_key=anthropic_key
                )
                print("[OK] Task parser initialized")
            except Exception as e:
                print(f"[X] Task parser failed: {e}")
                self.task_parser = None

            # Initialize Slack client
            slack_token = os.getenv('SLACK_BOT_TOKEN')
            slack_secret = os.getenv('SLACK_SIGNING_SECRET')
            if slack_token:
                try:
                    slack_config = self.config.get('slack', {})
                    self.slack_client = SlackClient(
                        bot_token=slack_token,
                        signing_secret=slack_secret,
                        config=slack_config
                    )
                    # Set up callbacks for Slack messages
                    self.slack_client.set_task_create_callback(self._handle_slack_task_create)
                    self.slack_client.set_command_callback(self._handle_slack_command)
                    print("[OK] Slack client initialized with universal command handler")
                except Exception as e:
                    print(f"[X] Slack client failed: {e}")
                    self.slack_client = None
            else:
                self.slack_client = None
                print("[!] Slack not configured")

            # Initialize Focalboard client
            focalboard_url = os.getenv('FOCALBOARD_SERVER_URL')
            focalboard_token = os.getenv('FOCALBOARD_TOKEN')
            if focalboard_url and focalboard_token:
                try:
                    focalboard_config = self.config.get('focalboard', {})
                    self.focalboard_client = FocalboardClient(
                        server_url=focalboard_url,
                        token=focalboard_token,
                        board_id=os.getenv('FOCALBOARD_BOARD_ID'),
                        team_id=os.getenv('FOCALBOARD_TEAM_ID'),
                        config=focalboard_config
                    )
                    print("[OK] Focalboard client initialized")
                except Exception as e:
                    print(f"[X] Focalboard client failed: {e}")
                    self.focalboard_client = None
            else:
                self.focalboard_client = None
                print("[!] Focalboard not configured")

            # Initialize Daily Mood Shorts components
            if MoodScheduler and AssetManager:
                try:
                    shorts_config = self.config.get('shorts', {})

                    # Use the same database for everything (content + tasks + shorts)
                    self.shorts_db = self.database

                    # Initialize mood calendar if empty
                    if not self.shorts_db.get_all_mood_calendar():
                        self.shorts_db.initialize_default_mood_calendar()

                    self.mood_scheduler = MoodScheduler(
                        self.shorts_db,
                        content_processor=self.content_processor,
                        publication_service=self.publication_service
                    )

                    cache_dir = shorts_config.get('cache_dir', '/tmp/bryzant_cache')
                    self.asset_manager = AssetManager(self.shorts_db, cache_dir=cache_dir)

                    output_dir = shorts_config.get('output_dir', './exports/shorts')
                    self.shorts_renderer = ShortsRenderer(output_dir=output_dir)

                    print("[OK] Daily Mood Shorts initialized")
                except Exception as e:
                    print(f"[X] Daily Mood Shorts failed: {e}")
                    self.mood_scheduler = None
                    self.asset_manager = None
                    self.shorts_renderer = None
                    self.shorts_db = None
            else:
                self.mood_scheduler = None
                self.asset_manager = None
                self.shorts_renderer = None
                self.shorts_db = None
                print("[!] Daily Mood Shorts modules not available")

        except Exception as e:
            print(f"[X] Error in setup_components: {e}")
            import traceback
            traceback.print_exc()

    def _handle_slack_task_create(self, text: str, source: str = 'slack',
                                   slack_user_id: str = None, slack_channel_id: str = None,
                                   use_llm: bool = True) -> dict:
        """Handle task creation from Slack messages using LLM parsing

        Args:
            text: The message text to parse
            source: Source identifier
            slack_user_id: Slack user ID who sent the message
            slack_channel_id: Slack channel ID where message was sent
            use_llm: Whether to use LLM for parsing (default True)

        Returns:
            Dict with 'success' and 'task' or 'error'
        """
        try:
            # Use LLM to parse natural language into structured task
            if use_llm and self.task_parser:
                result = self.task_parser.parse_task(text, source=source)
                if not result.get('success'):
                    return result
                task_data = result['task']
            else:
                # Fallback to direct task creation
                task_data = {
                    'title': text[:100],
                    'description': text if len(text) > 100 else None,
                    'priority': 'medium',
                    'status': 'pending',
                    'source': source
                }

            # Add Slack metadata
            task_data['slack_channel_id'] = slack_channel_id

            # Save to database
            task = self.database.create_task(
                title=task_data.get('title', 'Untitled Task'),
                description=task_data.get('description'),
                priority=task_data.get('priority', 'medium'),
                due_date=task_data.get('due_date'),
                assignee=task_data.get('assignee'),
                tags=task_data.get('tags', []),
                source=source,
                slack_channel_id=slack_channel_id,
                status=task_data.get('status', 'pending')
            )

            return {'success': True, 'task': task}

        except Exception as e:
            logger.error(f"Error creating task from Slack: {e}")
            return {'success': False, 'error': str(e)}

    def _handle_slack_command(self, text: str, user_id: str = None, channel_id: str = None) -> dict:
        """Handle universal commands from Slack using LLM parsing

        Args:
            text: The message text to parse
            user_id: Slack user ID who sent the message
            channel_id: Slack channel ID where message was sent

        Returns:
            Dict with 'success', 'message', and optionally 'blocks' for Slack formatting
        """
        try:
            # Import the command parser and router
            from modules.slack_command_parser import SlackCommandParser
            from modules.slack_action_router import SlackActionRouter

            # Initialize parser (uses OpenAI/Anthropic)
            parser = SlackCommandParser()

            # Parse the natural language command
            command = parser.parse_command(text)
            logger.info(f"Parsed command: intent={command.get('intent')}, action={command.get('action')}, confidence={command.get('confidence')}")

            # If confidence is too low, don't respond (might just be chat)
            if command.get('confidence', 0) < 0.3:
                return {'intent': 'unknown', 'success': False}

            # Initialize router with database
            router = SlackActionRouter(
                db_path=os.getenv('DATABASE_URL') or 'env:DATABASE_URL',
                task_parser=self.task_parser,
                content_processor=self.content_processor,
                rss_client=getattr(self, 'rss_client', None)
            )

            # Route and execute the command
            result = router.route(command)
            return result

        except Exception as e:
            logger.error(f"Error handling Slack command: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'message': f"Error: {str(e)}"}

    def _init_content_processor(self, content_config=None, openai_key=None, anthropic_key=None):
        """Initialize or reinitialize the content processor"""
        print("\n[DEBUG] _init_content_processor called")

        if content_config is None:
            content_config = self.config.get('content', {})
        if openai_key is None:
            openai_key = os.getenv('OPENAI_API_KEY')
        if anthropic_key is None:
            anthropic_key = os.getenv('ANTHROPIC_API_KEY')

        print(f"   Config: {content_config}")
        print(f"   OpenAI key: {'Yes (' + openai_key[:15] + '...)' if openai_key else 'NO'}")
        print(f"   Anthropic key: {'Yes (' + anthropic_key[:15] + '...)' if anthropic_key else 'NO'}")

        try:
            print("   Creating ContentProcessor...")
            self.content_processor = ContentProcessor(
                config=content_config,
                openai_key=openai_key,
                anthropic_key=anthropic_key
            )
            print("[OK] Content processor initialized\n")
        except Exception as e:
            import traceback
            print(f"[X] Content processor failed to initialize: {e}")
            print(f"    Full traceback:\n{traceback.format_exc()}")
            self.content_processor = None

    def ensure_content_processor(self):
        """Ensure content processor is available, reinitialize if needed"""
        if self.content_processor is None:
            print("\n[!] Content processor is None, attempting to reinitialize...")
            # Reload .env and try again
            load_dotenv(override=True)

            # Debug: show loaded keys
            anthropic_key = os.getenv('ANTHROPIC_API_KEY')
            openai_key = os.getenv('OPENAI_API_KEY')
            print(f"   Anthropic key: {'Found (' + anthropic_key[:20] + '...)' if anthropic_key else 'MISSING'}")
            print(f"   OpenAI key: {'Found (' + openai_key[:20] + '...)' if openai_key else 'MISSING'}")

            self._init_content_processor()

            if self.content_processor is None:
                print("   [X] Reinitialization FAILED")
            else:
                print("   [OK] Reinitialization SUCCESS")

        return self.content_processor is not None

    def get_all_content(self):
        """Get all available content"""
        content = []

        # RSS content
        if self.rss_client:
            try:
                rss_entries = self.rss_client.get_trending_entries(limit=20)
                for entry in rss_entries:
                    category = categorize_music_content(entry)
                    content.append({
                        'id': entry['id'],
                        'title': entry['title'],
                        'text': entry['content'],
                        'source': entry['source'],
                        'url': entry['link'],
                        'created_at': entry['published'].isoformat(),
                        'score': entry['trending_score'],
                        'type': 'rss',
                        'category': category,
                        'image_url': entry.get('image_url')
                    })
            except Exception as e:
                print(f"Error fetching RSS: {e}")

        # Manual content (includes X posts stored via manual handler)
        if self.manual_handler:
            try:
                manual_entries = self.manual_handler.get_unprocessed()
                for entry in manual_entries:
                    metadata = entry.get('metadata', {})
                    content_type = metadata.get('type', 'manual')
                    if content_type == 'twitter':
                        content_type = 'x'
                    if content_type not in ['x', 'manual', 'research']:
                        content_type = 'manual'

                    content.append({
                        'id': entry['id'],
                        'title': entry.get('source', 'Manual Entry'),
                        'text': entry['content'],
                        'source': entry['source'],
                        'url': entry.get('url'),
                        'image_url': entry.get('image_url'),
                        'created_at': entry['added_at'],
                        'score': entry.get('trending_score', 0.8),
                        'type': content_type
                    })
            except Exception as e:
                print(f"Error fetching manual content: {e}")

        # Sort by score
        content.sort(key=lambda x: x['score'], reverse=True)
        return content
    
    def rewrite_content(self, content_item, adjustments=None, previous_version=None):
        """Rewrite content for LinkedIn with optional user adjustments"""
        try:
            # Debug: Print processor status
            print(f"\n[DEBUG] Rewrite Debug:")
            print(f"   Has content_processor: {hasattr(self, 'content_processor')}")
            print(f"   Processor is None: {getattr(self, 'content_processor', None) is None}")
            print(f"   Content item keys: {content_item.keys() if isinstance(content_item, dict) else 'Not a dict'}")
            print(f"   Adjustments: {adjustments[:50] if adjustments else 'None'}...")

            # Check if content_processor exists
            if not hasattr(self, 'content_processor'):
                error_msg = "Error: content_processor attribute not found on AutomationManager"
                print(f"   [X] {error_msg}")
                return error_msg

            if self.content_processor is None:
                print(f"   [!] content_processor is None, attempting to reinitialize...")
                if not self.ensure_content_processor():
                    error_msg = "Error: Could not initialize content processor. Check API keys in Settings."
                    print(f"   [X] {error_msg}")
                    return error_msg
                print(f"   [OK] Content processor reinitialized!")

            print(f"   [OK] Content processor looks good, calling rewrite...")
            result = self.content_processor.rewrite_for_linkedin(
                content_item,
                adjustments=adjustments,
                previous_version=previous_version
            )
            print(f"   [OK] Rewrite successful!")
            return result['content']

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            print(f"\n[X] Error in rewrite_content:")
            print(error_detail)
            return f"Error rewriting: {str(e)}"
    
    def post_to_linkedin(self, content, image_url=None, video_url=None):
        """Post content to LinkedIn with optional image or video"""
        try:
            # Video takes priority over image
            if video_url:
                result = self.linkedin_client.create_post_with_video(content, video_url=video_url)
            elif image_url:
                media_urls = [image_url]
                result = self.linkedin_client.create_post(content, media_urls=media_urls)
            else:
                result = self.linkedin_client.create_post(content)
            return result
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def post_to_twitter(self, content, image_url=None):
        """Post content to X/Twitter"""
        try:
            if not self.twitter_client:
                return {'success': False, 'error': 'Twitter/X client not configured. Add API keys to .env file.'}

            # Twitter has character limit - truncate if needed
            if len(content) > 280:
                content = content[:277] + '...'

            result = self.twitter_client.create_tweet(content)
            return result
        except Exception as e:
            return {'success': False, 'error': str(e)}


# Initialize automation manager
automation = AutomationManager()


# =============================================================================
# LinkedIn OAuth Helper Routes
# =============================================================================

@app.route('/oauth/linkedin')
def linkedin_oauth_start():
    """Start LinkedIn OAuth flow"""
    client_id = os.getenv('LINKEDIN_CLIENT_ID')
    if not client_id:
        return "Error: LINKEDIN_CLIENT_ID not set in .env file", 400

    # Use the callback URL
    redirect_uri = request.url_root.rstrip('/') + '/oauth/linkedin/callback'

    # LinkedIn OAuth scopes for posting
    scopes = 'openid profile w_member_social'

    auth_url = (
        f"https://www.linkedin.com/oauth/v2/authorization?"
        f"response_type=code&"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"scope={scopes}"
    )

    logger.info(f"Starting LinkedIn OAuth flow, redirect to: {auth_url}")
    return redirect(auth_url)


@app.route('/oauth/linkedin/callback')
def linkedin_oauth_callback():
    """Handle LinkedIn OAuth callback"""
    code = request.args.get('code')
    error = request.args.get('error')
    error_description = request.args.get('error_description')

    if error:
        logger.error(f"LinkedIn OAuth error: {error} - {error_description}")
        return f'''
        <html>
        <head><title>OAuth Error</title></head>
        <body style="font-family: sans-serif; padding: 40px; background: #1a1a2e; color: #fff;">
            <h1 style="color: #ff6b6b;">OAuth Error</h1>
            <p><strong>Error:</strong> {error}</p>
            <p><strong>Description:</strong> {error_description}</p>
            <p><a href="/" style="color: #0077b5;">Back to Dashboard</a></p>
        </body>
        </html>
        ''', 400

    if not code:
        return "No authorization code received", 400

    # Exchange code for access token
    client_id = os.getenv('LINKEDIN_CLIENT_ID')
    client_secret = os.getenv('LINKEDIN_CLIENT_SECRET')
    redirect_uri = request.url_root.rstrip('/') + '/oauth/linkedin/callback'

    token_url = 'https://www.linkedin.com/oauth/v2/accessToken'
    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': redirect_uri,
        'client_id': client_id,
        'client_secret': client_secret
    }

    try:
        response = http_requests.post(token_url, data=token_data)
        response.raise_for_status()
        token_info = response.json()

        access_token = token_info.get('access_token')
        expires_in = token_info.get('expires_in', 0)
        expires_days = expires_in // 86400

        logger.info(f"LinkedIn OAuth success! Token expires in {expires_days} days")

        # Auto-update .env file
        env_path = Path(__file__).parent / '.env'
        env_updated = False
        try:
            if env_path.exists():
                with open(env_path, 'r') as f:
                    env_content = f.read()

                import re
                if 'LINKEDIN_ACCESS_TOKEN=' in env_content:
                    env_content = re.sub(
                        r'LINKEDIN_ACCESS_TOKEN=.*',
                        f'LINKEDIN_ACCESS_TOKEN={access_token}',
                        env_content
                    )
                else:
                    env_content += f'\nLINKEDIN_ACCESS_TOKEN={access_token}\n'

                with open(env_path, 'w') as f:
                    f.write(env_content)
                env_updated = True
                logger.info("Auto-updated .env file with new token")
        except Exception as e:
            logger.error(f"Failed to auto-update .env: {e}")

        return f'''
        <html>
        <head>
            <title>LinkedIn OAuth Success</title>
            <style>
                body {{ font-family: sans-serif; padding: 40px; background: #1a1a2e; color: #fff; }}
                .success {{ color: #6bcb77; }}
                .token-box {{ background: #0d0d1a; padding: 20px; border-radius: 8px; margin: 20px 0; word-break: break-all; font-family: monospace; font-size: 12px; }}
                .btn {{ background: #0077b5; color: white; padding: 12px 24px; border: none; border-radius: 8px; cursor: pointer; text-decoration: none; display: inline-block; margin: 10px 5px 10px 0; }}
                .btn:hover {{ background: #005885; }}
                .warning {{ background: #ffd93d; color: #000; padding: 15px; border-radius: 8px; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <h1 class="success">LinkedIn OAuth Success!</h1>

            {'<div class="warning"><strong>Token auto-saved to .env file!</strong> Restart the server to use it.</div>' if env_updated else ''}

            <h3>Your new access token:</h3>
            <div class="token-box" id="token">{access_token}</div>

            <p><strong>Expires in:</strong> {expires_days} days ({expires_in} seconds)</p>

            <button class="btn" onclick="copyToken()">Copy Token</button>
            <a href="/" class="btn">Back to Dashboard</a>

            {'<p style="color: #6bcb77;"><strong>Next step:</strong> Restart the web server to use the new token!</p>' if env_updated else '<p><strong>Next step:</strong> Copy the token above and paste it in your .env file as LINKEDIN_ACCESS_TOKEN</p>'}

            <script>
                function copyToken() {{
                    navigator.clipboard.writeText(document.getElementById('token').innerText);
                    alert('Token copied to clipboard!');
                }}
            </script>
        </body>
        </html>
        '''

    except http_requests.exceptions.RequestException as e:
        error_detail = ""
        try:
            error_detail = e.response.text
        except:
            pass
        logger.error(f"LinkedIn token exchange failed: {e} - {error_detail}")
        return f'''
        <html>
        <head><title>Token Exchange Error</title></head>
        <body style="font-family: sans-serif; padding: 40px; background: #1a1a2e; color: #fff;">
            <h1 style="color: #ff6b6b;">Token Exchange Failed</h1>
            <p><strong>Error:</strong> {str(e)}</p>
            <p><strong>Details:</strong> {error_detail}</p>
            <p><a href="/oauth/linkedin" style="color: #0077b5;">Try Again</a> | <a href="/" style="color: #0077b5;">Back to Dashboard</a></p>
        </body>
        </html>
        ''', 400


@app.route('/oauth')
def oauth_page():
    """OAuth management page"""
    client_id = os.getenv('LINKEDIN_CLIENT_ID')
    has_token = bool(os.getenv('LINKEDIN_ACCESS_TOKEN'))

    return f'''
    <html>
    <head>
        <title>OAuth Setup - LinkedIn Automation</title>
        <style>
            body {{ font-family: sans-serif; padding: 40px; background: #1a1a2e; color: #fff; max-width: 800px; margin: 0 auto; }}
            h1 {{ color: #0077b5; }}
            .card {{ background: #0d0d1a; padding: 24px; border-radius: 12px; margin: 20px 0; }}
            .btn {{ background: #0077b5; color: white; padding: 14px 28px; border: none; border-radius: 8px; cursor: pointer; text-decoration: none; display: inline-block; font-size: 16px; }}
            .btn:hover {{ background: #005885; }}
            .status {{ padding: 10px 16px; border-radius: 8px; display: inline-block; margin: 10px 0; }}
            .status-ok {{ background: rgba(16, 185, 129, 0.2); color: #6bcb77; }}
            .status-error {{ background: rgba(239, 68, 68, 0.2); color: #ff6b6b; }}
            ul {{ line-height: 2; }}
            a {{ color: #0077b5; }}
        </style>
    </head>
    <body>
        <h1>LinkedIn OAuth Setup</h1>

        <div class="card">
            <h2>Current Status</h2>
            <p>Client ID: <span class="status {'status-ok' if client_id else 'status-error'}">{'Configured' if client_id else 'Missing'}</span></p>
            <p>Access Token: <span class="status {'status-ok' if has_token else 'status-error'}">{'Present' if has_token else 'Missing'}</span></p>
        </div>

        <div class="card">
            <h2>Get New Access Token</h2>
            <p>Click the button below to authenticate with LinkedIn and get a fresh access token:</p>
            <a href="/oauth/linkedin" class="btn">Authorize with LinkedIn</a>
        </div>

        <div class="card">
            <h2>Required LinkedIn App Settings</h2>
            <p>Make sure your LinkedIn app has these settings:</p>
            <ul>
                <li><strong>Redirect URL:</strong> <code>{request.url_root}oauth/linkedin/callback</code></li>
                <li><strong>Products:</strong> "Share on LinkedIn" and "Sign In with LinkedIn using OpenID Connect"</li>
                <li><strong>Scopes:</strong> openid, profile, w_member_social</li>
            </ul>
        </div>

        <p><a href="/">Back to Dashboard</a> | <a href="/logs">View Logs</a></p>
    </body>
    </html>
    '''


@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')


@app.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')


@app.route('/calendar')
def calendar():
    """Calendar page for scheduled posts"""
    return render_template('calendar.html')


# ==================== DAILY MOOD SHORTS ROUTES ====================

@app.route('/shorts')
def shorts_dashboard():
    """Daily Mood Shorts dashboard"""
    return render_template('shorts.html')


@app.route('/shorts/assets')
def shorts_assets():
    """Asset management page"""
    return render_template('shorts_assets.html')


@app.route('/api/shorts/status')
def api_shorts_status():
    """Get shorts system status"""
    try:
        if not automation.mood_scheduler:
            return jsonify({'success': False, 'error': 'Mood Shorts not configured'})

        # Get today's mood
        mood_config = automation.mood_scheduler.get_todays_mood()

        # Get asset stats
        asset_stats = automation.mood_scheduler.get_asset_stats()

        # Get coverage estimate
        coverage = automation.mood_scheduler.estimate_coverage()

        # Get recent renders
        recent_renders = automation.shorts_db.get_recent_renders(days=7)

        # Check FFmpeg
        ffmpeg_ok = automation.shorts_renderer.check_ffmpeg() if automation.shorts_renderer else False

        return jsonify({
            'success': True,
            'today_mood': mood_config,
            'asset_stats': asset_stats,
            'coverage': coverage,
            'recent_renders': recent_renders[:10],
            'ffmpeg_available': ffmpeg_ok
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/calendar')
def api_shorts_calendar():
    """Get mood calendar"""
    try:
        if not automation.shorts_db:
            return jsonify({'success': False, 'error': 'Shorts DB not configured'})

        calendar = automation.shorts_db.get_all_mood_calendar()
        return jsonify({'success': True, 'calendar': calendar})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/calendar', methods=['POST'])
def api_shorts_calendar_update():
    """Update mood calendar entry"""
    try:
        if not automation.shorts_db:
            return jsonify({'success': False, 'error': 'Shorts DB not configured'})

        data = request.json
        weekday = data.get('weekday')
        mood = data.get('mood')
        scene_pool = data.get('scene_pool', [])
        energy_min = data.get('energy_min', 1)
        energy_max = data.get('energy_max', 5)

        result = automation.shorts_db.upsert_mood_calendar(
            weekday=weekday,
            mood=mood,
            scene_pool=scene_pool,
            energy_min=energy_min,
            energy_max=energy_max
        )

        return jsonify({'success': True, 'entry': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/assets')
def api_shorts_assets():
    """Get assets list"""
    try:
        if not automation.shorts_db:
            return jsonify({'success': False, 'error': 'Shorts DB not configured'})

        # Get query parameters
        needs_review = request.args.get('needs_review', 'false').lower() == 'true'
        mood = request.args.get('mood')
        limit = int(request.args.get('limit', 50))

        cursor = automation.shorts_db.connection.cursor()

        if needs_review:
            cursor.execute('''
                SELECT * FROM drive_assets
                WHERE needs_review = 1
                ORDER BY created_at DESC LIMIT ?
            ''', (limit,))
        elif mood:
            cursor.execute('''
                SELECT * FROM drive_assets
                WHERE mood = ? AND needs_review = 0
                ORDER BY last_used_at ASC NULLS FIRST LIMIT ?
            ''', (mood, limit))
        else:
            cursor.execute('''
                SELECT * FROM drive_assets
                ORDER BY created_at DESC LIMIT ?
            ''', (limit,))

        assets = [dict(row) for row in cursor.fetchall()]
        return jsonify({'success': True, 'assets': assets})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/assets/<int:asset_id>/tag', methods=['POST'])
def api_shorts_asset_tag(asset_id):
    """Tag an asset"""
    try:
        if not automation.asset_manager:
            return jsonify({'success': False, 'error': 'Asset manager not configured'})

        data = request.json
        result = automation.asset_manager.approve_tags(
            asset_id=asset_id,
            mood=data.get('mood'),
            scene=data.get('scene'),
            energy=data.get('energy'),
            color_temp=data.get('color_temp'),
            has_people=data.get('has_people'),
            quality_score=data.get('quality_score')
        )

        return jsonify({'success': True, 'asset': result['asset']})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/scan', methods=['POST'])
def api_shorts_scan():
    """Scan a folder for assets"""
    try:
        if not automation.asset_manager:
            return jsonify({'success': False, 'error': 'Asset manager not configured'})

        data = request.json
        folder_path = data.get('folder_path')
        drive_path = data.get('drive_path', folder_path)

        if not folder_path:
            return jsonify({'success': False, 'error': 'folder_path required'})

        result = automation.asset_manager.scan_local_folder(
            folder_path=folder_path,
            drive_path=drive_path,
            recursive=True
        )

        return jsonify({
            'success': result['success'],
            'scanned': result['scanned'],
            'ingested': result['ingested'],
            'skipped': result['skipped'],
            'errors': result['errors'][:10] if result['errors'] else []
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/renders')
def api_shorts_renders():
    """Get render history"""
    try:
        if not automation.shorts_db:
            return jsonify({'success': False, 'error': 'Shorts DB not configured'})

        status = request.args.get('status')
        limit = int(request.args.get('limit', 30))

        if status:
            renders = automation.shorts_db.get_renders_by_status(status, limit)
        else:
            renders = automation.shorts_db.get_recent_renders(days=30)

        return jsonify({'success': True, 'renders': renders})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/render', methods=['POST'])
def api_shorts_create_render():
    """Create a new daily render"""
    try:
        if not automation.mood_scheduler:
            return jsonify({'success': False, 'error': 'Mood scheduler not configured'})

        data = request.json or {}
        render_date = data.get('render_date')

        result = automation.mood_scheduler.create_daily_render(render_date)

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/render/<int:render_id>/execute', methods=['POST'])
def api_shorts_execute_render(render_id):
    """Execute (render) a pending render"""
    try:
        if not automation.shorts_renderer:
            return jsonify({'success': False, 'error': 'Renderer not configured'})

        if not automation.shorts_renderer.check_ffmpeg():
            return jsonify({'success': False, 'error': 'FFmpeg not available'})

        data = request.json or {}
        asset_base_path = data.get('asset_base_path')

        result = automation.shorts_renderer.render_from_db_record(
            automation.shorts_db,
            render_id,
            asset_base_path=asset_base_path
        )

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/shorts/render/<int:render_id>/publish', methods=['POST'])
def api_shorts_publish_render(render_id):
    """Publish a ready render to platforms"""
    try:
        if not automation.mood_scheduler:
            return jsonify({'success': False, 'error': 'Mood scheduler not configured'})

        data = request.json or {}
        platforms = data.get('platforms', ['youtube', 'instagram', 'tiktok'])

        result = automation.mood_scheduler.schedule_render_to_platforms(
            render_id,
            platforms=platforms
        )

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/preview')
def preview():
    """Full-width preview page for content"""
    return render_template('preview.html')


@app.route('/api/content/by-index/<int:index>')
def get_content_by_index(index):
    """Get a single content item by index"""
    try:
        content = automation.get_all_content()
        if 0 <= index < len(content):
            return jsonify({'success': True, 'content': content[index]})
        return jsonify({'success': False, 'error': 'Content not found'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/content')
def get_content():
    """Get all available content (uses cache)"""
    try:
        content = automation.get_all_content()
        return jsonify({'success': True, 'content': content})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/refresh', methods=['POST'])
def refresh_content():
    """Force refresh content from RSS feeds"""
    try:
        content = automation.refresh_content()
        return jsonify({'success': True, 'content': content, 'message': 'Content refreshed'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/rewrite', methods=['POST'])
def rewrite():
    """Rewrite content for LinkedIn with optional adjustments and model selection"""
    try:
        data = request.json
        content_item = data.get('content')
        adjustments = data.get('adjustments')  # User's adjustment instructions
        previous_version = data.get('previous_version')  # Previous AI output for context
        model = data.get('model', 'claude')  # 'claude' or 'chatgpt'

        if model == 'chatgpt':
            # Use ChatGPT for rewriting
            rewritten = rewrite_with_chatgpt(content_item, adjustments, previous_version)
        else:
            # Use Claude (default)
            rewritten = automation.rewrite_content(
                content_item,
                adjustments=adjustments,
                previous_version=previous_version
            )

        # Check if the result is an error message
        if rewritten and rewritten.startswith('Error'):
            return jsonify({'success': False, 'error': rewritten})

        return jsonify({'success': True, 'content': rewritten, 'model': model})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


def rewrite_with_chatgpt(content_item, adjustments=None, previous_version=None):
    """Rewrite content using ChatGPT"""
    try:
        import openai

        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key:
            return "Error: OpenAI API key not configured"

        client = openai.OpenAI(api_key=openai_key)

        # Extract text from content item
        if isinstance(content_item, dict):
            original_text = content_item.get('text', '') or content_item.get('content', '')
            source = content_item.get('source', 'Unknown')
        else:
            original_text = str(content_item)
            source = 'Unknown'

        system_prompt = """You are a LinkedIn content expert. Rewrite the given content for maximum engagement on LinkedIn.

Guidelines:
- Start with a hook (question, bold statement, or surprising fact)
- Use short paragraphs and line breaks for readability
- Include 2-3 relevant emojis (not excessive)
- Add a call-to-action at the end
- Keep it professional but conversational
- Aim for 150-300 words
- End with 3-5 relevant hashtags

Output ONLY the rewritten post, no explanations."""

        user_message = f"Rewrite this for LinkedIn:\n\n{original_text}"

        if adjustments:
            user_message += f"\n\nAdditional instructions: {adjustments}"

        if previous_version:
            user_message += f"\n\nPrevious version (improve on this): {previous_version}"

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            max_tokens=1000,
            temperature=0.7
        )

        return response.choices[0].message.content.strip()

    except Exception as e:
        logger.error(f"ChatGPT rewrite error: {e}")
        return f"Error: {str(e)}"


@app.route('/api/post', methods=['POST'])
def post():
    """Post to LinkedIn with optional image or video"""
    try:
        data = request.json
        content = data.get('content')
        image_url = data.get('image_url')
        video_url = data.get('video_url')
        platform = data.get('platform', 'linkedin')

        if platform == 'twitter' or platform == 'x':
            result = automation.post_to_twitter(content, image_url=image_url)
        else:
            result = automation.post_to_linkedin(content, image_url=image_url, video_url=video_url)

        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/post-x', methods=['POST'])
def post_to_x():
    """Post to X/Twitter"""
    try:
        data = request.json
        content = data.get('content')
        image_url = data.get('image_url')

        result = automation.post_to_twitter(content, image_url=image_url)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/add-manual', methods=['POST'])
def add_manual():
    """Add manual content"""
    try:
        data = request.json
        content = data.get('content')
        source = data.get('source', 'Manual')
        url = data.get('url')
        image_url = data.get('image_url')

        if automation.manual_handler:
            entry = automation.manual_handler.add_content(
                content=content,
                source=source,
                url=url,
                image_url=image_url
            )
            return jsonify({'success': True, 'entry': entry})
        else:
            return jsonify({'success': False, 'error': 'Manual input not enabled'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/config')
def get_config():
    """Get current configuration"""
    return jsonify({'success': True, 'config': automation.config})


@app.route('/api/generate-image', methods=['POST'])
def generate_image():
    """Generate images using various AI models"""
    try:
        data = request.json
        content = data.get('content', '')
        title = data.get('title', '')
        custom_prompt = data.get('prompt')
        aspect_ratio = data.get('aspect_ratio', '1:1')
        output_count = min(data.get('output_count', 1), 4)
        model = data.get('model', 'dall-e-3')

        logger.info(f"[IMAGE] Generating {output_count} image(s) with model: {model}")

        # Generate or use custom prompt
        image_prompt = custom_prompt
        if not image_prompt:
            image_prompt = generate_image_prompt(content, title)

        # Route to appropriate model
        if model.startswith('imagen'):
            return generate_imagen_image(image_prompt, aspect_ratio, output_count, model)
        elif model.startswith('nano-banana'):
            return generate_nano_banana_image(image_prompt, aspect_ratio, output_count, model)
        else:
            return generate_dalle_image(image_prompt, aspect_ratio, output_count, model)

    except Exception as e:
        import traceback
        logger.error(f"[IMAGE] Error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})


def generate_image_prompt(content: str, title: str) -> str:
    """Generate an optimized image prompt using GPT"""
    import openai

    openai_key = os.getenv('OPENAI_API_KEY')
    if not openai_key:
        # Fallback to simple prompt
        return f"Professional business image about: {title}. {content[:200]}"

    client = openai.OpenAI(api_key=openai_key)
    prompt_text = f"{title}. {content[:500]}" if title else content[:500]

    prompt_response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": """Create an image prompt for a professional LinkedIn post.
Rules: No text in image, professional aesthetic, business context, clean style.
Output ONLY the prompt, under 200 characters."""
            },
            {"role": "user", "content": f"Create image prompt for: {prompt_text}"}
        ],
        max_tokens=100,
        temperature=0.7
    )
    return prompt_response.choices[0].message.content.strip()


def generate_dalle_image(prompt: str, aspect_ratio: str, count: int, model: str):
    """Generate images using DALL-E"""
    import openai

    openai_key = os.getenv('OPENAI_API_KEY')
    if not openai_key:
        return jsonify({'success': False, 'error': 'OpenAI API key not configured'})

    client = openai.OpenAI(api_key=openai_key)

    size_map = {'1:1': '1024x1024', '16:9': '1792x1024', '9:16': '1024x1792'}
    size = size_map.get(aspect_ratio, '1024x1024')

    logger.info(f"[DALL-E] Generating {count} image(s): {prompt[:80]}...")

    images = []
    for i in range(count):
        try:
            response = client.images.generate(
                model="dall-e-3" if model == "dall-e-3" else "dall-e-2",
                prompt=prompt,
                size=size if model == "dall-e-3" else "1024x1024",
                quality="standard",
                n=1
            )
            images.append(response.data[0].url)
            logger.info(f"[DALL-E] Generated image {i+1}/{count}")
        except Exception as e:
            logger.error(f"[DALL-E] Error generating image {i+1}: {e}")
            if not images:
                raise

    return jsonify({
        'success': True,
        'images': images,
        'image_url': images[0] if images else None,
        'prompt_used': prompt
    })


def generate_imagen_image(prompt: str, aspect_ratio: str, count: int, model: str):
    """Generate images using Google Imagen 3 via Generative AI API"""
    google_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
    if not google_key:
        return jsonify({'success': False, 'error': 'Google API key not configured. Add GOOGLE_API_KEY to .env'})

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return jsonify({'success': False, 'error': 'Google GenAI package not installed. Run: pip install google-genai'})

    # Map model names to Imagen models
    model_map = {
        'imagen-3': 'imagen-3.0-generate-002',
        'imagen-3-fast': 'imagen-3.0-fast-generate-001'
    }
    imagen_model = model_map.get(model, 'imagen-3.0-generate-002')

    logger.info(f"[IMAGEN] Generating {count} image(s) with {imagen_model}: {prompt[:80]}...")

    try:
        client = genai.Client(api_key=google_key)

        # Generate images
        response = client.models.generate_images(
            model=imagen_model,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=count,
                aspect_ratio=aspect_ratio,
                safety_filter_level="BLOCK_MEDIUM_AND_ABOVE",
                person_generation="ALLOW_ADULT"
            )
        )

        if not response.generated_images:
            return jsonify({'success': False, 'error': 'No images generated - content may have been blocked by safety filter'})

        # Save images and return URLs
        images = []
        import base64
        import uuid
        from pathlib import Path

        # Create static images folder if it doesn't exist
        images_dir = Path(__file__).parent / 'static' / 'generated_images'
        images_dir.mkdir(parents=True, exist_ok=True)

        for i, img in enumerate(response.generated_images):
            # Save image to file
            filename = f"imagen_{uuid.uuid4().hex[:8]}.png"
            filepath = images_dir / filename
            img.image.save(filepath)

            # Return relative URL
            images.append(f"/static/generated_images/{filename}")
            logger.info(f"[IMAGEN] Generated image {i+1}/{count}")

        return jsonify({
            'success': True,
            'images': images,
            'image_url': images[0] if images else None,
            'prompt_used': prompt
        })

    except Exception as e:
        logger.error(f"[IMAGEN] Error: {e}")
        return jsonify({'success': False, 'error': str(e)})


def generate_nano_banana_image(prompt: str, aspect_ratio: str, count: int, model: str):
    """Generate images using Nano Banana on Replicate (deprecated - use Imagen instead)"""
    replicate_key = os.getenv('REPLICATE_API_TOKEN')
    if not replicate_key:
        return jsonify({'success': False, 'error': 'Replicate API token not configured. Add REPLICATE_API_TOKEN to .env'})

    try:
        import replicate
    except ImportError:
        return jsonify({'success': False, 'error': 'Replicate package not installed. Run: pip install replicate'})

    # Map model names to Replicate model IDs
    model_map = {
        'nano-banana': 'google/nano-banana',
        'nano-banana-pro': 'google/nano-banana-pro'
    }
    replicate_model = model_map.get(model, 'google/nano-banana')

    logger.info(f"[NANO-BANANA] Generating {count} image(s) with {replicate_model}: {prompt[:80]}...")

    images = []
    for i in range(count):
        try:
            output = replicate.run(
                replicate_model,
                input={
                    "prompt": prompt,
                    "aspect_ratio": aspect_ratio,
                    "output_format": "jpg"
                }
            )
            # Output can be a URL string or a list
            if isinstance(output, list):
                images.extend(output)
            else:
                images.append(str(output))
            logger.info(f"[NANO-BANANA] Generated image {i+1}/{count}")
        except Exception as e:
            logger.error(f"[NANO-BANANA] Error generating image {i+1}: {e}")
            if not images:
                raise

    return jsonify({
        'success': True,
        'images': images,
        'image_url': images[0] if images else None,
        'prompt_used': prompt
    })


def build_smart_image_query(keywords):
    """
    Build a smart image search query from keywords using multiple strategies.
    Returns a list of query variations ordered by relevance.
    """
    if not keywords:
        return ['business']
    
    # Strategy 1: Score keywords by importance
    # Longer keywords are often more specific and visual
    # Keywords appearing earlier in the list are typically more important
    scored_keywords = []
    for i, keyword in enumerate(keywords):
        score = 0
        # Longer keywords get higher score (more specific)
        score += len(keyword) * 2
        # Earlier keywords get higher score (more important)
        score += (len(keywords) - i) * 3
        # Prefer keywords that look like nouns (common noun endings)
        if keyword.endswith(('tion', 'sion', 'ment', 'ness', 'ity', 'er', 'or', 'ing')):
            score += 5
        scored_keywords.append((keyword, score))
    
    # Sort by score (highest first)
    scored_keywords.sort(key=lambda x: x[1], reverse=True)
    top_keywords = [kw[0] for kw in scored_keywords]
    
    # Strategy 2: Build multiple query variations
    queries = []
    
    # Variation 1: Top 2-3 most important keywords (most specific)
    if len(top_keywords) >= 2:
        queries.append(' '.join(top_keywords[:2]))
    if len(top_keywords) >= 3:
        queries.append(' '.join(top_keywords[:3]))
    
    # Variation 2: Single most important keyword (if it's substantial)
    if top_keywords and len(top_keywords[0]) >= 5:
        queries.append(top_keywords[0])
    
    # Variation 3: Combine top keyword with second/third (if they complement)
    if len(top_keywords) >= 3:
        # Try combining 1st and 3rd (skip 2nd if it's too similar)
        if len(top_keywords[0]) + len(top_keywords[2]) <= 30:  # Keep query reasonable length
            queries.append(f"{top_keywords[0]} {top_keywords[2]}")
    
    # Variation 4: Use original order if it differs significantly
    if keywords != top_keywords[:len(keywords)]:
        if len(keywords) >= 2:
            queries.append(' '.join(keywords[:2]))
        if len(keywords) >= 3:
            queries.append(' '.join(keywords[:3]))
    
    # Remove duplicates while preserving order
    seen = set()
    unique_queries = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            unique_queries.append(q)
    
    # Ensure we have at least one query
    if not unique_queries:
        unique_queries.append(' '.join(keywords[:2]) if len(keywords) >= 2 else keywords[0] if keywords else 'business')
    
    return unique_queries


@app.route('/api/image-suggestions', methods=['POST'])
def get_image_suggestions():
    """Get image suggestions from the web based on keywords"""
    try:
        data = request.json
        keywords = data.get('keywords', [])
        count = data.get('count', 8)
        page = data.get('page', 0)  # Pagination support

        if not keywords:
            return jsonify({'success': False, 'error': 'No keywords provided'})

        # Build smart query variations
        query_variations = build_smart_image_query(keywords)
        primary_query = query_variations[0]  # Use best query as primary
        logger.info(f"[IMAGE SEARCH] Keywords: {keywords}, Primary query: '{primary_query}', All variations: {query_variations}")
        
        # Use Unsplash API for free stock images
        unsplash_key = os.getenv('UNSPLASH_ACCESS_KEY')

        images = []

        if unsplash_key:
            # Use Unsplash API with pagination - try primary query first
            query = primary_query
            response = http_requests.get(
                'https://api.unsplash.com/search/photos',
                params={
                    'query': query,
                    'per_page': count,
                    'page': page + 1,  # Unsplash pages start at 1
                    'orientation': 'landscape'
                },
                headers={'Authorization': f'Client-ID {unsplash_key}'}
            )

            if response.status_code == 200:
                result = response.json()
                for photo in result.get('results', []):
                    images.append({
                        'url': photo['urls']['regular'],
                        'thumb': photo['urls']['thumb'],
                        'title': photo.get('description') or photo.get('alt_description', ''),
                        'source': 'Unsplash',
                        'author': photo['user']['name'],
                        'author_url': photo['user']['links']['html'],  # Link to photographer
                        'unsplash_url': photo['links']['html'],  # Link to photo on Unsplash
                        'download_location': photo['links']['download_location']  # For download trigger
                    })

        # Fallback: Use Pexels
        if not images:
            pexels_key = os.getenv('PEXELS_API_KEY')
            if pexels_key:
                query = primary_query
                response = http_requests.get(
                    'https://api.pexels.com/v1/search',
                    params={
                        'query': query,
                        'per_page': count,
                        'page': page + 1  # Pexels pages start at 1
                    },
                    headers={'Authorization': pexels_key}
                )

                if response.status_code == 200:
                    result = response.json()
                    for photo in result.get('photos', []):
                        images.append({
                            'url': photo['src']['large'],
                            'thumb': photo['src']['tiny'],
                            'title': photo.get('alt', ''),
                            'source': 'Pexels',
                            'author': photo['photographer']
                        })

        # Fallback: Use Pixabay (free API)
        if not images:
            pixabay_key = os.getenv('PIXABAY_API_KEY')
            if pixabay_key:
                query = primary_query
                response = http_requests.get(
                    'https://pixabay.com/api/',
                    params={
                        'key': pixabay_key,
                        'q': query,
                        'per_page': count,
                        'page': page + 1,  # Pixabay pages start at 1
                        'image_type': 'photo',
                        'safesearch': 'true'
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    for photo in result.get('hits', []):
                        images.append({
                            'url': photo['largeImageURL'],
                            'thumb': photo['previewURL'],
                            'title': photo.get('tags', ''),
                            'source': 'Pixabay',
                            'author': photo['user']
                        })

        # Fallback: Try Wikimedia Commons (free, no API key needed)
        if not images:
            query = primary_query
            try:
                response = http_requests.get(
                    'https://commons.wikimedia.org/w/api.php',
                    params={
                        'action': 'query',
                        'format': 'json',
                        'generator': 'search',
                        'gsrsearch': f'filetype:bitmap {query}',
                        'gsrlimit': count,
                        'gsroffset': page * count,
                        'prop': 'imageinfo',
                        'iiprop': 'url|extmetadata',
                        'iiurlwidth': 800
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    result = response.json()
                    pages = result.get('query', {}).get('pages', {})
                    for page_data in pages.values():
                        imageinfo = page_data.get('imageinfo', [{}])[0]
                        if imageinfo.get('thumburl'):
                            meta = imageinfo.get('extmetadata', {})
                            images.append({
                                'url': imageinfo.get('url', imageinfo.get('thumburl')),
                                'thumb': imageinfo.get('thumburl'),
                                'title': meta.get('ObjectName', {}).get('value', page_data.get('title', '')),
                                'source': 'Wikimedia',
                                'author': meta.get('Artist', {}).get('value', 'Unknown')[:50]
                            })
            except Exception as e:
                logger.warning(f"Wikimedia API failed: {e}")

        # Last resort: Generate placeholder images based on keywords
        if not images:
            logger.info("No image API configured, using placeholder images")
            # Use Lorem Picsum for placeholder images (no API key needed)
            # Include page in seed to get different images on "Load More"
            query = primary_query.replace(' ', '_') if keywords else 'business'
            base_offset = page * count
            for i in range(min(count, 6)):
                # Generate unique seed for each image based on keywords and page
                seed = hash(query + str(base_offset + i)) % 10000
                images.append({
                    'url': f'https://picsum.photos/seed/{seed}/800/600',
                    'thumb': f'https://picsum.photos/seed/{seed}/200/150',
                    'title': f'Stock image (configure API key for relevant images)',
                    'source': 'Placeholder',
                    'author': 'Lorem Picsum'
                })

        return jsonify({
            'success': True,
            'images': images,
            'keywords': keywords,
            'query_used': primary_query,
            'query_variations': query_variations,
            'source': 'placeholder' if images and images[0].get('source') == 'Placeholder' else 'api'
        })

    except Exception as e:
        logger.error(f"Error getting image suggestions: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/unsplash/download', methods=['POST'])
def trigger_unsplash_download():
    """
    Trigger Unsplash download endpoint (required by API guidelines).
    Must be called when a user uses/selects an Unsplash image.
    This is just a tracking ping - doesn't actually download anything.
    """
    try:
        data = request.json
        download_location = data.get('download_location')

        if not download_location:
            return jsonify({'success': False, 'error': 'No download_location provided'})

        unsplash_key = os.getenv('UNSPLASH_ACCESS_KEY')
        if not unsplash_key:
            return jsonify({'success': False, 'error': 'Unsplash not configured'})

        # Trigger the download endpoint (required by Unsplash API guidelines)
        response = http_requests.get(
            download_location,
            headers={'Authorization': f'Client-ID {unsplash_key}'}
        )

        if response.status_code == 200:
            logger.info(f"Unsplash download triggered: {download_location[:50]}...")
            return jsonify({'success': True})
        else:
            logger.warning(f"Unsplash download trigger failed: {response.status_code}")
            return jsonify({'success': False, 'error': f'API returned {response.status_code}'})

    except Exception as e:
        logger.error(f"Error triggering Unsplash download: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/generate-prompt', methods=['POST'])
def generate_prompt():
    """Auto-generate a prompt for video or image based on content"""
    try:
        import openai

        data = request.json
        content = data.get('content', '')
        prompt_type = data.get('type', 'image')  # 'image' or 'video'

        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key:
            return jsonify({'success': False, 'error': 'OpenAI API key not configured'})

        client = openai.OpenAI(api_key=openai_key)

        if prompt_type == 'video':
            system_prompt = """You are an expert at creating video prompts for AI video generation (like Google Veo).
Create a cinematic, visually compelling video prompt based on the content.

Rules:
- Focus on visual storytelling and movement
- Include camera movements (pan, zoom, tracking shot, etc.)
- Describe lighting, mood, and atmosphere
- Keep it professional and suitable for LinkedIn
- No text overlays or UI elements
- 5-10 seconds duration concept

Output ONLY the video prompt, nothing else. Keep it under 250 characters."""
        else:
            system_prompt = """You are an expert at creating DALL-E image prompts for professional LinkedIn posts.
Create a prompt that will generate a clean, professional, business-appropriate image.

Rules:
- No text or words in the image
- Professional, modern aesthetic
- Suitable for business/LinkedIn context
- Abstract or metaphorical representations work well
- High quality, photorealistic or sleek illustration style
- NO faces or identifiable people

Output ONLY the image prompt, nothing else. Keep it under 200 characters."""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Create a {prompt_type} prompt for content about: {content[:500]}"}
            ],
            max_tokens=150,
            temperature=0.7
        )

        generated_prompt = response.choices[0].message.content.strip()

        return jsonify({
            'success': True,
            'prompt': generated_prompt,
            'type': prompt_type
        })

    except Exception as e:
        logger.error(f"Error generating prompt: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/list-models', methods=['GET'])
def list_models():
    """List available Google AI models"""
    try:
        if not automation.veo_client:
            return jsonify({'success': False, 'error': 'Veo client not configured'})

        result = automation.veo_client.list_models()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/generate-video', methods=['POST'])
def generate_video():
    """Generate a video using Google Veo/Flow"""
    try:
        data = request.json
        content = data.get('content', '')
        title = data.get('title', '')
        custom_prompt = data.get('prompt')  # Optional custom prompt
        duration = int(data.get('duration', 5))
        model = data.get('model', 'veo-3.1-generate-preview')
        aspect_ratio = data.get('aspect_ratio', '16:9')
        output_count = data.get('output_count', 1)
        generate_audio = data.get('generate_audio', True)

        if not automation.veo_client:
            return jsonify({
                'success': False,
                'error': 'Video generation not configured. Add GOOGLE_API_KEY or GEMINI_API_KEY to .env file.'
            })

        logger.info(f"Video generation request: model={model}, aspect={aspect_ratio}, count={output_count}, audio={generate_audio}")

        # Use custom prompt if provided, otherwise generate from content
        if custom_prompt:
            result = automation.veo_client.generate_video(
                prompt=custom_prompt,
                duration=duration,
                aspect_ratio=aspect_ratio,
                model=model,
                output_count=output_count,
                generate_audio=generate_audio
            )
        else:
            result = automation.veo_client.generate_video_from_content(
                content=content,
                title=title,
                aspect_ratio=aspect_ratio,
                model=model,
                output_count=output_count,
                generate_audio=generate_audio
            )

        if result.get('success'):
            # Handle base64 video data
            if result.get('is_base64'):
                # For base64 data, we'd need to save it temporarily
                # For now, return the data directly
                return jsonify({
                    'success': True,
                    'video_data': result.get('video_data'),
                    'mime_type': result.get('mime_type', 'video/mp4'),
                    'is_base64': True
                })
            else:
                return jsonify({
                    'success': True,
                    'video_url': result.get('video_url'),
                    'prompt_used': result.get('prompt_used')
                })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Video generation failed')
            })

    except Exception as e:
        import traceback
        print(f"[VEO] Error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/proxy-video')
def proxy_video():
    """Proxy video from Google to avoid CORS issues"""
    try:
        video_url = request.args.get('url')
        logger.info(f"Proxy video request for: {video_url[:100] if video_url else 'None'}...")

        if not video_url:
            return jsonify({'error': 'No URL provided'}), 400

        # Download video from Google
        logger.info(f"Fetching video from Google...")
        response = http_requests.get(video_url, timeout=120, stream=True)
        logger.info(f"Google response status: {response.status_code}")

        if response.status_code != 200:
            logger.error(f"Failed to fetch video: {response.status_code} - {response.text[:200]}")
            return jsonify({'error': f'Failed to fetch video: {response.status_code}'}), response.status_code

        # Stream the video back
        from flask import Response
        return Response(
            response.iter_content(chunk_size=8192),
            content_type=response.headers.get('Content-Type', 'video/mp4'),
            headers={
                'Content-Disposition': 'inline',
                'Cache-Control': 'public, max-age=3600'
            }
        )
    except Exception as e:
        logger.error(f"Error proxying video: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/config', methods=['POST'])
def update_config():
    """Update configuration"""
    try:
        data = request.json

        # Update config file
        with open('config_free.yaml', 'w') as f:
            yaml.dump(data, f)

        # Reload
        automation.load_config()
        automation.setup_components()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/feeds', methods=['GET'])
def get_feeds():
    """Get all configured RSS feeds"""
    try:
        feeds = automation.config.get('rss', {}).get('feeds', [])
        # Normalize feed format
        normalized_feeds = []
        for feed in feeds:
            if isinstance(feed, str):
                normalized_feeds.append({'url': feed, 'name': feed})
            elif isinstance(feed, dict):
                normalized_feeds.append({
                    'url': feed.get('url', ''),
                    'name': feed.get('name', feed.get('url', '')),
                    'category': feed.get('category', '')
                })
        return jsonify({'success': True, 'feeds': normalized_feeds})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/feeds', methods=['POST'])
def add_feed():
    """Add a new RSS feed"""
    try:
        data = request.json
        name = data.get('name', '')
        url = data.get('url', '')
        category = data.get('category', '')

        if not url:
            return jsonify({'success': False, 'error': 'URL is required'})

        # Load current config
        config = automation.config

        # Ensure rss section exists
        if 'rss' not in config:
            config['rss'] = {'enabled': True, 'feeds': []}
        if 'feeds' not in config['rss']:
            config['rss']['feeds'] = []

        # Check if feed already exists
        existing_urls = []
        for feed in config['rss']['feeds']:
            if isinstance(feed, str):
                existing_urls.append(feed.lower())
            elif isinstance(feed, dict):
                existing_urls.append(feed.get('url', '').lower())

        if url.lower() in existing_urls:
            return jsonify({'success': False, 'error': 'Feed bereits vorhanden'})

        # Add new feed
        new_feed = {'url': url, 'name': name}
        if category:
            new_feed['category'] = category

        config['rss']['feeds'].append(new_feed)

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        # Reload
        automation.load_config()
        automation.setup_components()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/feeds', methods=['DELETE'])
def delete_feed():
    """Delete an RSS feed"""
    try:
        data = request.json
        url_to_delete = data.get('url', '').lower()

        if not url_to_delete:
            return jsonify({'success': False, 'error': 'URL is required'})

        # Load current config
        config = automation.config

        if 'rss' not in config or 'feeds' not in config['rss']:
            return jsonify({'success': False, 'error': 'No feeds configured'})

        # Filter out the feed to delete
        new_feeds = []
        for feed in config['rss']['feeds']:
            feed_url = ''
            if isinstance(feed, str):
                feed_url = feed.lower()
            elif isinstance(feed, dict):
                feed_url = feed.get('url', '').lower()

            if feed_url != url_to_delete:
                new_feeds.append(feed)

        config['rss']['feeds'] = new_feeds

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        # Reload
        automation.load_config()
        automation.setup_components()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/feeds/test', methods=['POST'])
def test_feed():
    """Test an RSS feed"""
    try:
        import feedparser

        data = request.json
        url = data.get('url', '')

        if not url:
            return jsonify({'success': False, 'error': 'URL is required'})

        feed = feedparser.parse(url)

        if feed.bozo and not feed.entries:
            return jsonify({'success': False, 'error': 'Feed konnte nicht gelesen werden'})

        return jsonify({
            'success': True,
            'entries': len(feed.entries),
            'title': feed.feed.get('title', 'Unknown')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/settings', methods=['POST'])
def save_settings():
    """Save content settings"""
    try:
        data = request.json
        config = automation.config

        # Update RSS settings
        if 'rss' in data:
            if 'rss' not in config:
                config['rss'] = {}
            config['rss']['days_back'] = data['rss'].get('days_back', 7)
            config['rss']['min_trending_score'] = data['rss'].get('min_trending_score', 0.5)

        # Update content settings
        if 'content' in data:
            if 'content' not in config:
                config['content'] = {}
            config['content']['max_hashtags'] = data['content'].get('max_hashtags', 5)
            config['content']['add_hashtags'] = data['content'].get('add_hashtags', True)
            config['content']['add_source_credit'] = data['content'].get('add_source_credit', False)

            # Also update linkedin section for compatibility
            if 'linkedin' not in config:
                config['linkedin'] = {}
            config['linkedin']['max_hashtags'] = data['content'].get('max_hashtags', 5)
            config['linkedin']['add_hashtags'] = data['content'].get('add_hashtags', True)
            config['linkedin']['add_source_credit'] = data['content'].get('add_source_credit', False)

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        # Reload
        automation.load_config()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/x-keywords', methods=['GET'])
def get_x_keywords():
    """Get X search keywords"""
    try:
        x_config = automation.config.get('x', automation.config.get('twitter', {}))
        keywords = x_config.get('search_keywords', ['AI', 'Machine Learning', 'Tech Innovation'])
        return jsonify({'success': True, 'keywords': keywords})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/x-keywords', methods=['POST'])
def save_x_keywords():
    """Save X search keywords"""
    try:
        data = request.json
        keywords = data.get('keywords', [])

        config = automation.config

        # Ensure x section exists
        if 'x' not in config:
            config['x'] = {}

        config['x']['search_keywords'] = keywords

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        # Reload
        automation.load_config()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/x-settings', methods=['POST'])
def save_x_settings():
    """Save X settings"""
    try:
        data = request.json
        x_settings = data.get('x', {})

        config = automation.config

        # Ensure x section exists
        if 'x' not in config:
            config['x'] = {}

        # Update settings
        if 'min_engagement' in x_settings:
            config['x']['min_engagement'] = x_settings['min_engagement']
        if 'languages' in x_settings:
            config['x']['languages'] = x_settings['languages']
        if 'exclude_retweets' in x_settings:
            config['x']['exclude_retweets'] = x_settings['exclude_retweets']
        if 'search_keywords' in x_settings:
            config['x']['search_keywords'] = x_settings['search_keywords']

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        # Reload
        automation.load_config()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/prompts', methods=['POST'])
def save_prompts():
    """Save default prompts to config"""
    try:
        data = request.json

        config = automation.config

        # Ensure prompts section exists
        if 'prompts' not in config:
            config['prompts'] = {}

        # Update prompts
        if 'default_image_prompt' in data:
            config['prompts']['default_image_prompt'] = data['default_image_prompt']
        if 'default_video_prompt' in data:
            config['prompts']['default_video_prompt'] = data['default_video_prompt']
        if 'default_ai_model' in data:
            config['prompts']['default_ai_model'] = data['default_ai_model']

        # Save config
        with open('config_free.yaml', 'w') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/schedule', methods=['POST'])
def schedule_post():
    """Schedule a post for later"""
    try:
        data = request.json
        content = data.get('content')
        image_url = data.get('image_url')
        scheduled_time = data.get('scheduled_time')
        original_id = data.get('original_id')

        if not content or not scheduled_time:
            return jsonify({'success': False, 'error': 'Content and scheduled_time required'})

        # Parse and validate the scheduled time
        try:
            scheduled_dt = datetime.strptime(scheduled_time, '%Y-%m-%d %H:%M')
        except ValueError:
            return jsonify({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD HH:MM'})

        # Check if time is in the future
        if scheduled_dt <= datetime.now():
            return jsonify({'success': False, 'error': 'Scheduled time must be in the future'})

        # Save to database
        scheduled_post = automation.database.add_scheduled_post(
            content=content,
            scheduled_time=scheduled_dt,
            image_url=image_url,
            original_id=original_id
        )

        return jsonify({
            'success': True,
            'post_id': scheduled_post['id'],
            'scheduled_time': scheduled_time
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/scheduled')
def get_scheduled_posts():
    """Get all scheduled posts"""
    try:
        posts = automation.database.get_scheduled_posts()
        return jsonify({'success': True, 'posts': posts})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/scheduled/<post_id>', methods=['DELETE'])
def delete_scheduled_post(post_id):
    """Delete a scheduled post"""
    try:
        automation.database.delete_scheduled_post(post_id)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/status')
def api_status():
    """Check API connection status"""
    try:
        openai_connected = bool(os.getenv('OPENAI_API_KEY'))
        anthropic_connected = bool(os.getenv('ANTHROPIC_API_KEY'))
        linkedin_connected = bool(os.getenv('LINKEDIN_ACCESS_TOKEN'))
        twitter_connected = bool(
            os.getenv('TWITTER_API_KEY') and
            os.getenv('TWITTER_API_SECRET') and
            os.getenv('TWITTER_ACCESS_TOKEN') and
            os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
        )
        veo_connected = bool(os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY'))

        return jsonify({
            'success': True,
            'openai': openai_connected,
            'anthropic': anthropic_connected,
            'linkedin': linkedin_connected,
            'twitter': twitter_connected,
            'veo': veo_connected
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/keys/status')
def api_keys_status():
    """Check status of all API keys and return masked values"""
    # Reload .env to pick up any changes
    load_dotenv(override=True)

    def mask_key(key):
        """Return masked version of key for display"""
        if not key:
            return None
        if len(key) <= 8:
            return '****'
        return key[:4] + '****' + key[-4:]

    try:
        return jsonify({
            'success': True,
            # Status flags
            'openai': bool(os.getenv('OPENAI_API_KEY')),
            'anthropic': bool(os.getenv('ANTHROPIC_API_KEY')),
            'google': bool(os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')),
            'linkedin': bool(os.getenv('LINKEDIN_ACCESS_TOKEN')),
            'twitter': bool(os.getenv('TWITTER_API_KEY')),
            'unsplash': bool(os.getenv('UNSPLASH_ACCESS_KEY')),
            'pexels': bool(os.getenv('PEXELS_API_KEY')),
            'pixabay': bool(os.getenv('PIXABAY_API_KEY')),
            'replicate': bool(os.getenv('REPLICATE_API_TOKEN')),
            'metricool': bool(os.getenv('METRICOOL_API_TOKEN')),
            'apify': bool(os.getenv('APIFY_API_TOKEN')),
            # Masked values for display
            'values': {
                'openai': mask_key(os.getenv('OPENAI_API_KEY')),
                'anthropic': mask_key(os.getenv('ANTHROPIC_API_KEY')),
                'google': mask_key(os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')),
                'linkedin_client_id': mask_key(os.getenv('LINKEDIN_CLIENT_ID')),
                'linkedin_client_secret': mask_key(os.getenv('LINKEDIN_CLIENT_SECRET')),
                'linkedin_access_token': mask_key(os.getenv('LINKEDIN_ACCESS_TOKEN')),
                'twitter_api_key': mask_key(os.getenv('TWITTER_API_KEY')),
                'twitter_api_secret': mask_key(os.getenv('TWITTER_API_SECRET')),
                'twitter_access_token': mask_key(os.getenv('TWITTER_ACCESS_TOKEN')),
                'twitter_access_secret': mask_key(os.getenv('TWITTER_ACCESS_TOKEN_SECRET')),
                'twitter_bearer': mask_key(os.getenv('TWITTER_BEARER_TOKEN')),
                'unsplash': mask_key(os.getenv('UNSPLASH_ACCESS_KEY')),
                'pexels': mask_key(os.getenv('PEXELS_API_KEY')),
                'pixabay': mask_key(os.getenv('PIXABAY_API_KEY')),
                'replicate': mask_key(os.getenv('REPLICATE_API_TOKEN')),
                'metricool': mask_key(os.getenv('METRICOOL_API_TOKEN')),
                'metricool_user_id': os.getenv('METRICOOL_USER_ID', ''),
                'metricool_blog_id': os.getenv('METRICOOL_BLOG_ID', ''),
                'apify': mask_key(os.getenv('APIFY_API_TOKEN'))
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/keys/save', methods=['POST'])
def save_api_keys():
    """Save API keys to .env file"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'})

        # Map frontend key names to .env variable names
        key_map = {
            'openai': 'OPENAI_API_KEY',
            'anthropic': 'ANTHROPIC_API_KEY',
            'google': 'GOOGLE_API_KEY',
            'linkedin_client_id': 'LINKEDIN_CLIENT_ID',
            'linkedin_client_secret': 'LINKEDIN_CLIENT_SECRET',
            'linkedin_access_token': 'LINKEDIN_ACCESS_TOKEN',
            'twitter_api_key': 'TWITTER_API_KEY',
            'twitter_api_secret': 'TWITTER_API_SECRET',
            'twitter_access_token': 'TWITTER_ACCESS_TOKEN',
            'twitter_access_secret': 'TWITTER_ACCESS_TOKEN_SECRET',
            'twitter_bearer': 'TWITTER_BEARER_TOKEN',
            'unsplash': 'UNSPLASH_ACCESS_KEY',
            'pexels': 'PEXELS_API_KEY',
            'pixabay': 'PIXABAY_API_KEY',
            'replicate': 'REPLICATE_API_TOKEN',
            'metricool': 'METRICOOL_API_TOKEN',
            'metricool_user_id': 'METRICOOL_USER_ID',
            'metricool_blog_id': 'METRICOOL_BLOG_ID',
            'apify': 'APIFY_API_TOKEN'
        }

        # Read existing .env file
        env_path = Path(__file__).parent / '.env'
        env_lines = []
        existing_keys = {}

        if env_path.exists():
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key = line.split('=', 1)[0].strip()
                        existing_keys[key] = line
                    env_lines.append(line)

        # Update or add new keys
        count = 0
        for frontend_key, value in data.items():
            if frontend_key in key_map and value:
                env_key = key_map[frontend_key]
                new_line = f'{env_key}={value}'

                if env_key in existing_keys:
                    # Update existing key
                    for i, line in enumerate(env_lines):
                        if line.startswith(f'{env_key}='):
                            env_lines[i] = new_line
                            break
                else:
                    # Add new key
                    env_lines.append(new_line)

                # Also update in current environment
                os.environ[env_key] = value
                count += 1

        # Write back to .env file
        with open(env_path, 'w') as f:
            f.write('\n'.join(env_lines))
            if not env_lines[-1].endswith('\n'):
                f.write('\n')

        logger.info(f"Saved {count} API keys to .env")
        return jsonify({'success': True, 'count': count})

    except Exception as e:
        logger.error(f"Error saving API keys: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/fetch-x', methods=['POST'])
def fetch_x_content():
    """Fetch ORIGINAL posts from followers on X (no replies, no retweets)"""
    try:
        # Use tweepy client (XDK doesn't support get_followers well)
        x_client = automation.twitter_client

        if not x_client:
            return jsonify({
                'success': False,
                'error': 'X client not configured. Check your API credentials.'
            })

        # Get config
        x_config = automation.config.get('x', automation.config.get('twitter', {}))
        min_followers = x_config.get('min_engagement', 100)  # Minimum followers for a follower to be included
        max_followers_to_check = 50  # Check posts from top N followers
        days_back = 7  # Look back 7 days for posts

        logger.info(f"Fetching followers with at least {min_followers} followers...")

        # Step 1: Get list of followers
        try:
            followers = x_client.get_followers(max_results=500)
            logger.info(f"Found {len(followers)} followers")
        except Exception as e:
            logger.error(f"Error getting followers: {e}")
            return jsonify({
                'success': False,
                'error': f'Could not get followers: {str(e)}'
            })

        if not followers:
            return jsonify({
                'success': False,
                'error': 'No followers found or API access limited.'
            })

        # Sort followers by their follower count (most influential first)
        followers.sort(key=lambda x: x.get('followers_count', 0), reverse=True)
        top_followers = followers[:max_followers_to_check]

        logger.info(f"Checking posts from {len(top_followers)} top followers...")

        # Step 2: Get original posts from each follower
        all_posts = []
        for follower in top_followers:
            try:
                user_id = follower.get('id')
                username = follower.get('username', 'unknown')
                follower_count = follower.get('followers_count', 0)

                # Get original posts (no replies, no retweets)
                posts = x_client.get_user_posts(user_id=user_id, days_back=days_back, username=username)

                for post in posts:
                    post['author_username'] = username
                    post['author_followers'] = follower_count
                    all_posts.append(post)

                if posts:
                    logger.info(f"  @{username}: {len(posts)} original posts")

            except Exception as e:
                logger.warning(f"Error fetching posts from {follower.get('username', 'unknown')}: {e}")
                continue

        if not all_posts:
            return jsonify({
                'success': False,
                'error': 'No original posts found from your followers.'
            })

        logger.info(f"Fetched {len(all_posts)} original posts from followers")

        # Step 3: Score and rank posts
        scored_posts = []
        for post in all_posts:
            # Calculate engagement score
            engagement = post.get('likes', 0) + post.get('retweets', 0) * 2 + post.get('replies', 0)
            follower_count = post.get('author_followers', 1) or 1
            score = min(1.0, engagement / max(follower_count * 0.01, 1))

            author = post.get('author_username', 'unknown')

            scored_posts.append({
                'id': f"x_{post['id']}",
                'title': f"@{author}",
                'text': post.get('text', ''),
                'source': f"@{author}",
                'url': f"https://x.com/{author}/status/{post['id']}",
                'score': max(0.5, score),
                'type': 'x',
                'created_at': str(post.get('created_at', datetime.now().isoformat())),
                'metadata': {
                    'likes': post.get('likes', 0),
                    'retweets': post.get('retweets', 0),
                    'replies': post.get('replies', 0),
                    'author_followers': follower_count
                }
            })

        # Remove duplicates by post ID
        seen_ids = set()
        unique_posts = []
        for post in scored_posts:
            if post['id'] not in seen_ids:
                seen_ids.add(post['id'])
                unique_posts.append(post)

        # Sort by score and take top posts
        unique_posts.sort(key=lambda x: x['score'], reverse=True)
        top_posts = unique_posts[:50]

        # Step 4: Add to queue (with strict reply filtering)
        added_count = 0
        skipped_count = 0

        def is_reply_or_mention(text):
            """Check if text looks like a reply or mention, not an original post"""
            text = text.strip()
            text_lower = text.lower()

            # Starts with @ mention
            if text.startswith('@'):
                return True

            # Common reply patterns
            reply_patterns = [
                'cc @', 'rt @', 're @', 'hey @', 'hi @', 'hello @',
                '@', 'replying to', 'in reply to'
            ]
            for pattern in reply_patterns:
                if text_lower.startswith(pattern):
                    return True

            # Check if first 50 chars contain @ followed by username pattern (addressing someone)
            first_part = text[:50].lower()
            import re
            # If @ appears very early and looks like addressing someone
            if re.match(r'^.{0,10}@\w+', first_part):
                return True

            return False

        if automation.manual_handler:
            for post in top_posts:
                try:
                    text = post['text']

                    # Skip if it looks like a reply
                    if is_reply_or_mention(text):
                        skipped_count += 1
                        logger.debug(f"Skipped reply: {text[:50]}...")
                        continue

                    automation.manual_handler.add_content(
                        content=text,
                        source=post['source'],
                        url=post['url'],
                        metadata={'type': 'x', 'score': post['score'], **post.get('metadata', {})}
                    )
                    added_count += 1
                except Exception as e:
                    logger.warning(f"Could not add post: {e}")

        logger.info(f"Added {added_count} posts, skipped {skipped_count} replies/mentions")

        return jsonify({
            'success': True,
            'count': added_count,
            'added': added_count,
            'skipped': skipped_count,
            'followers_checked': len(top_followers),
            'message': f'{added_count} original posts loaded ({skipped_count} replies filtered out)'
        })

    except Exception as e:
        logger.error(f"Error fetching X content: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/x-posts/clear', methods=['POST'])
def clear_x_posts():
    """Clear all X posts from the queue"""
    try:
        if not automation.manual_handler:
            return jsonify({'success': False, 'error': 'Manual handler not initialized'})

        # Load queue, filter out X posts, save back
        queue = automation.manual_handler._load_queue()
        original_count = len(queue)

        # Keep only non-X posts
        filtered_queue = [
            entry for entry in queue
            if entry.get('metadata', {}).get('type') != 'x'
        ]

        removed_count = original_count - len(filtered_queue)

        # Save filtered queue
        automation.manual_handler._save_queue(filtered_queue)

        logger.info(f"Cleared {removed_count} X posts from queue")
        return jsonify({
            'success': True,
            'removed': removed_count,
            'remaining': len(filtered_queue)
        })

    except Exception as e:
        logger.error(f"Error clearing X posts: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/logs')
def get_logs():
    """Get recent log entries"""
    try:
        lines = request.args.get('lines', 100, type=int)
        log_path = Path(__file__).parent / 'logs' / 'app.log'

        if not log_path.exists():
            return jsonify({'success': True, 'logs': 'No log file yet'})

        with open(log_path, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            return jsonify({'success': True, 'logs': ''.join(recent_lines)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/logs/clear', methods=['POST'])
def clear_logs():
    """Clear log file"""
    try:
        log_path = Path(__file__).parent / 'logs' / 'app.log'
        if log_path.exists():
            with open(log_path, 'w', encoding='utf-8') as f:
                f.write(f"Log cleared at {datetime.now().isoformat()}\n")
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/logs')
def logs_page():
    """Logs viewer page"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Logs - LinkedIn Automation</title>
        <style>
            body { font-family: monospace; background: #1a1a2e; color: #eee; padding: 20px; }
            h1 { color: #0077b5; }
            .controls { margin-bottom: 20px; }
            button { background: #0077b5; color: white; border: none; padding: 10px 20px; cursor: pointer; margin-right: 10px; }
            button:hover { background: #005885; }
            #logs { background: #0d0d1a; padding: 20px; border-radius: 8px; white-space: pre-wrap; font-size: 12px; max-height: 80vh; overflow-y: auto; }
            .error { color: #ff6b6b; }
            .warning { color: #ffd93d; }
            .info { color: #6bcb77; }
            a { color: #0077b5; }
        </style>
    </head>
    <body>
        <h1>Application Logs</h1>
        <div class="controls">
            <button onclick="loadLogs()">Refresh</button>
            <button onclick="clearLogs()">Clear Logs</button>
            <button onclick="autoRefresh()">Auto-Refresh (5s)</button>
            <a href="/">Back to Dashboard</a>
        </div>
        <div id="logs">Loading...</div>
        <script>
            let refreshInterval = null;

            async function loadLogs() {
                const res = await fetch('/api/logs?lines=200');
                const data = await res.json();
                let logs = data.logs || 'No logs';
                // Highlight errors and warnings
                logs = logs.replace(/ERROR/g, '<span class="error">ERROR</span>');
                logs = logs.replace(/WARNING/g, '<span class="warning">WARNING</span>');
                logs = logs.replace(/SUCCESS/g, '<span class="info">SUCCESS</span>');
                document.getElementById('logs').innerHTML = logs;
                document.getElementById('logs').scrollTop = document.getElementById('logs').scrollHeight;
            }

            async function clearLogs() {
                await fetch('/api/logs/clear', {method: 'POST'});
                loadLogs();
            }

            function autoRefresh() {
                if (refreshInterval) {
                    clearInterval(refreshInterval);
                    refreshInterval = null;
                    alert('Auto-refresh stopped');
                } else {
                    refreshInterval = setInterval(loadLogs, 5000);
                    alert('Auto-refresh enabled (5s)');
                }
            }

            loadLogs();
        </script>
    </body>
    </html>
    '''


def open_browser():
    """Open browser after a short delay"""
    import time
    time.sleep(1.5)
    webbrowser.open('http://localhost:5050')

# ============================================
# Deep Research Pro (Google Gemini)
# ============================================

# Store active research interactions
active_research = {}

@app.route('/api/deep-research', methods=['POST'])
def start_deep_research():
    """Start a Deep Research task using Google Gemini"""
    try:
        data = request.json
        topic = data.get('topic', '')
        focus = data.get('focus', '')

        if not topic:
            return jsonify({'success': False, 'error': 'Topic is required'})

        google_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
        if not google_key:
            return jsonify({'success': False, 'error': 'Google API key not configured'})

        # Build research query
        # Build deep research query for content feed generation
        query = f"""
        You are a music industry research assistant.

        Research the topic: "{topic}"
        """

        if focus:
            query += f"""
        Primary focus areas: {focus}
        """

        query += """
        Perform detailed, up-to-date research and identify meaningful insights.

        Requirements:
        - Find 3-5 high-quality insights based on real-world trends, events, or data
        - Insights should be relevant to professionals, artists, DJs, promoters, or music businesses
        - Prefer factual, time-sensitive, or location-based information when applicable

        For EACH insight, return:
        1. A short, catchy headline (max 10 words)
        2. One strong reference point ONLY:
        - A notable event, artist, venue, statistic, or industry signal
        - Written in 1 concise sentence
        3. (Optional) Mention why this insight matters for the music industry

        Output format (strict):
        [
        {
            "headline": "",
            "reference": "",
            "why_it_matters": ""
        }
        ]

        Do NOT write marketing fluff.
        Do NOT speculate.
        Prioritize accuracy, relevance, and usefulness.
        """

        logger.info(f"[DEEP RESEARCH] Starting research: {topic}")

        try:
            # Try the new Interactions API for Deep Research
            from google import genai

            client = genai.Client(api_key=google_key)

            interaction = client.interactions.create(
                input=query,
                agent="deep-research-pro-preview-12-2025",
                background=True,
                store=True
            )

            interaction_id = interaction.id
            active_research[interaction_id] = {
                'topic': topic,
                'focus': focus,
                'started': datetime.now().isoformat()
            }

            logger.info(f"[DEEP RESEARCH] Started interaction: {interaction_id}")
            return jsonify({
                'success': True,
                'interaction_id': interaction_id,
                'message': 'Research started'
            })

        except ImportError:
            # Fallback to simple Gemini chat if google-genai not installed
            logger.warning("[DEEP RESEARCH] google-genai not installed, using fallback")
            return deep_research_fallback(query, topic)

        except Exception as e:
            logger.error(f"[DEEP RESEARCH] Interactions API failed: {e}, using fallback")
            return deep_research_fallback(query, topic)

    except Exception as e:
        logger.error(f"[DEEP RESEARCH] Error: {e}")
        return jsonify({'success': False, 'error': str(e)})


def deep_research_fallback(query: str, topic: str):
    """Fallback to standard Gemini API for research"""
    import requests

    google_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={google_key}"

    payload = {
        "contents": [{
            "parts": [{"text": query}]
        }],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2000
        }
    }

    response = requests.post(url, json=payload, timeout=60)

    if response.status_code == 200:
        result = response.json()
        text = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')

        # Parse results into content items
        content_items = parse_research_results(text, topic)

        # Add to content store
        for item in content_items:
            if automation.manual_handler:
                automation.manual_handler.add_content(
                    content=item['content'],
                    source=f"Research: {topic}",
                    url=None,
                    image_url=None,
                    metadata={'type': 'research'}
                )

        return jsonify({
            'success': True,
            'results': content_items,
            'message': f'Found {len(content_items)} insights'
        })
    else:
        return jsonify({'success': False, 'error': f'API error: {response.status_code}'})


def parse_research_results(text: str, topic: str) -> list:
    """Parse research text into structured content items"""
    items = []

    # Split by numbered items or double newlines
    sections = text.split('\n\n')

    for section in sections:
        section = section.strip()
        if len(section) > 50:  # Only include substantial content
            items.append({
                'title': topic,
                'content': section,
                'type': 'research'
            })

    return items[:5]  # Max 5 items


@app.route('/api/deep-research/status')
def check_research_status():
    """Check status of a deep research task"""
    try:
        interaction_id = request.args.get('id')

        if not interaction_id:
            return jsonify({'success': False, 'error': 'Interaction ID required'})

        google_key = os.getenv('GOOGLE_API_KEY') or os.getenv('GEMINI_API_KEY')

        client = genai.Client(api_key=google_key)
        # Retrieve the latest state of the interaction
        interaction = client.interactions.get(id=interaction_id)

        current_status = interaction.status.lower()

        if current_status == "completed":
            results = []
            # UPDATED: Results are in the 'outputs' list
            if hasattr(interaction, 'outputs') and interaction.outputs:
                # The final report is the last output part
                report_text = interaction.outputs[-1].text
                topic = active_research.get(interaction_id, {}).get('topic', 'Research')
                results = parse_research_results(report_text, topic)

            # Cleanup local tracking
            active_research.pop(interaction_id, None)

            return jsonify({
                'success': True,
                'done': True,
                'results': results
            })
        
        elif current_status == "failed":
            return jsonify({'success': False, 'done': True, 'error': 'Research agent failed'})
            
        else:
            return jsonify({'success': True, 'done': False, 'status': current_status})

    except Exception as e:
        logger.error(f"Status Error: {e}")
        return jsonify({'success': False, 'error': str(e)})

# =====================
# METRICOOL API ROUTES
# =====================

@app.route('/api/metricool/status', methods=['GET'])
def metricool_status():
    """Check Metricool connection status"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'connected': False, 'error': 'Metricool not configured'})

    result = automation.metricool_client.test_connection()
    return jsonify({
        'success': result.get('success', False),
        'connected': result.get('success', False),
        'message': result.get('message', result.get('error', 'Unknown error'))
    })


@app.route('/api/metricool/post', methods=['POST'])
def metricool_post():
    """Post to Instagram/YouTube/TikTok/Facebook via Metricool"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    data = request.get_json()
    content = data.get('content', '')
    platforms = data.get('platforms', [])  # ['instagram', 'youtube', 'tiktok', 'facebook']
    media_url = data.get('media_url')
    scheduled_time = data.get('scheduled_time')  # ISO format or None for immediate

    if not content:
        return jsonify({'success': False, 'error': 'Content is required'})
    if not platforms:
        return jsonify({'success': False, 'error': 'At least one platform is required'})

    # Parse scheduled time if provided
    schedule_dt = None
    if scheduled_time:
        try:
            schedule_dt = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
        except:
            return jsonify({'success': False, 'error': 'Invalid scheduled_time format'})

    # Platform-specific options
    kwargs = {}
    if 'instagram' in platforms:
        kwargs['instagram_type'] = data.get('instagram_type', 'FEED')  # FEED, REEL, STORY
        kwargs['instagram_first_comment'] = data.get('instagram_first_comment', '')
    if 'tiktok' in platforms:
        kwargs['tiktok_privacy'] = data.get('tiktok_privacy', 'PUBLIC')
    if 'youtube' in platforms:
        kwargs['youtube_title'] = data.get('youtube_title', content[:100])
        kwargs['youtube_short'] = data.get('youtube_short', False)
        kwargs['youtube_tags'] = data.get('youtube_tags', [])
    if 'facebook' in platforms:
        kwargs['facebook_page'] = data.get('facebook_page', True)  # Post to page (not personal profile)

    if schedule_dt:
        result = automation.metricool_client.schedule_post(
            content=content,
            platforms=platforms,
            scheduled_time=schedule_dt,
            media_url=media_url,
            **kwargs
        )
    else:
        result = automation.metricool_client.post_now(
            content=content,
            platforms=platforms,
            media_url=media_url,
            **kwargs
        )

    return jsonify(result)


@app.route('/api/metricool/scheduled', methods=['GET'])
def metricool_scheduled():
    """Get scheduled Metricool posts"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    result = automation.metricool_client.get_scheduled_posts()
    return jsonify(result)


@app.route('/api/metricool/analytics/<platform>', methods=['GET'])
def metricool_analytics(platform):
    """Get analytics for a platform"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    days = request.args.get('days', 30, type=int)
    result = automation.metricool_client.get_analytics(platform, days)
    return jsonify(result)


@app.route('/api/metricool/best-times/<platform>', methods=['GET'])
def metricool_best_times(platform):
    """Get best posting times for a platform"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    result = automation.metricool_client.get_best_times(platform)
    return jsonify(result)


# =====================
# APIFY API ROUTES
# =====================

@app.route('/api/apify/status', methods=['GET'])
def apify_status():
    """Check Apify connection status"""
    if not automation.apify_client:
        return jsonify({'success': False, 'connected': False, 'error': 'Apify not configured'})

    if not automation.apify_client.is_configured():
        return jsonify({'success': False, 'connected': False, 'error': 'Apify token not set'})

    try:
        result = automation.apify_client.test_connection()
        return jsonify({
            'success': result.get('success', False),
            'connected': result.get('success', False),
            'username': result.get('username'),
            'plan': result.get('plan'),
            'message': result.get('message', result.get('error', 'Unknown error'))
        })
    except Exception as e:
        logger.exception("Apify status check failed")
        return jsonify({'success': False, 'connected': False, 'error': str(e)})


@app.route('/api/apify/scrape', methods=['POST'])
def apify_scrape():
    """Scrape a website for content"""
    if not automation.apify_client:
        return jsonify({'success': False, 'error': 'Apify not configured'})

    data = request.get_json()
    url = data.get('url')
    scrape_type = data.get('type', 'articles')  # articles, website, rss
    max_pages = data.get('max_pages', 20)
    days_back = data.get('days_back', 7)
    add_to_queue = data.get('add_to_queue', True)

    if not url:
        return jsonify({'success': False, 'error': 'URL is required'})

    try:
        if scrape_type == 'articles':
            result = automation.apify_client.extract_articles(url, max_pages, days_back)
        elif scrape_type == 'rss':
            result = automation.apify_client.generate_rss_from_website(url)
        else:  # website
            result = automation.apify_client.scrape_website(url, max_pages)

        if result['success'] and add_to_queue:
            items = result.get('items', [])
            added_count = 0

            for item in items:
                # Convert to content queue format
                title = item.get('title', item.get('h1', 'Scraped Content'))
                text = item.get('text', item.get('content', item.get('description', '')))
                source_url = item.get('url', url)
                image = item.get('image', item.get('images', [None])[0] if isinstance(item.get('images'), list) else None)

                if text and automation.manual_handler:
                    automation.manual_handler.add_content(
                        content=text[:2000],  # Limit length
                        source=f"Apify: {title[:50]}",
                        url=source_url,
                        image_url=image,
                        metadata={
                            'type': 'rss',  # Treat as RSS content
                            'apify_source': url,
                            'scraped_at': datetime.now().isoformat()
                        }
                    )
                    added_count += 1

            return jsonify({
                'success': True,
                'items_found': len(items),
                'items_added': added_count,
                'items': items[:5]  # Return first 5 as preview
            })

        return jsonify(result)

    except Exception as e:
        logger.exception("Apify scrape failed")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/apify/actors', methods=['GET'])
def apify_actors():
    """Get available Apify actors"""
    if not automation.apify_client:
        return jsonify({'success': False, 'error': 'Apify not configured'})

    return jsonify({
        'success': True,
        'actors': [
            {'id': 'articles', 'name': 'Article Extractor', 'description': 'Extract news articles from any website'},
            {'id': 'website', 'name': 'Website Crawler', 'description': 'Crawl entire websites for content'},
            {'id': 'rss', 'name': 'RSS Generator', 'description': 'Generate RSS feed from any website'},
        ]
    })


@app.route('/api/apify/quick-scrape', methods=['POST'])
def apify_quick_scrape():
    """Quick scrape a single URL (fast, for static pages)"""
    if not automation.apify_client:
        return jsonify({'success': False, 'error': 'Apify not configured'})

    data = request.get_json()
    url = data.get('url')

    if not url:
        return jsonify({'success': False, 'error': 'URL is required'})

    result = automation.apify_client.quick_scrape(url)
    return jsonify(result)


# =====================
# WEBSITE SOURCES MANAGEMENT
# =====================

@app.route('/api/website-sources', methods=['GET'])
def get_website_sources():
    """Get manually added website sources for scraping"""
    try:
        sources_file = Path('./data/website_sources.json')
        if sources_file.exists():
            with open(sources_file, 'r') as f:
                sources = json.load(f)
        else:
            sources = []
        return jsonify({'success': True, 'sources': sources})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/website-sources', methods=['POST'])
def add_website_source():
    """Add a new website source for scraping"""
    data = request.get_json()
    url = data.get('url')
    name = data.get('name', url)
    scrape_type = data.get('type', 'articles')
    schedule = data.get('schedule', 'daily')  # daily, hourly, manual

    if not url:
        return jsonify({'success': False, 'error': 'URL is required'})

    try:
        sources_file = Path('./data/website_sources.json')
        if sources_file.exists():
            with open(sources_file, 'r') as f:
                sources = json.load(f)
        else:
            sources = []

        # Check for duplicates
        if any(s['url'] == url for s in sources):
            return jsonify({'success': False, 'error': 'Source already exists'})

        sources.append({
            'id': f"src_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            'url': url,
            'name': name,
            'type': scrape_type,
            'schedule': schedule,
            'added_at': datetime.now().isoformat(),
            'last_scraped': None
        })

        with open(sources_file, 'w') as f:
            json.dump(sources, f, indent=2)

        return jsonify({'success': True, 'message': f'Added source: {name}'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/website-sources/<source_id>', methods=['DELETE'])
def delete_website_source(source_id):
    """Delete a website source"""
    try:
        sources_file = Path('./data/website_sources.json')
        if sources_file.exists():
            with open(sources_file, 'r') as f:
                sources = json.load(f)

            sources = [s for s in sources if s.get('id') != source_id]

            with open(sources_file, 'w') as f:
                json.dump(sources, f, indent=2)

            return jsonify({'success': True})
        return jsonify({'success': False, 'error': 'Sources file not found'})

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/website-sources/<source_id>/scrape', methods=['POST'])
def scrape_website_source(source_id):
    """Manually trigger scrape for a website source"""
    if not automation.apify_client:
        return jsonify({'success': False, 'error': 'Apify not configured'})

    try:
        sources_file = Path('./data/website_sources.json')
        if not sources_file.exists():
            return jsonify({'success': False, 'error': 'No sources configured'})

        with open(sources_file, 'r') as f:
            sources = json.load(f)

        source = next((s for s in sources if s.get('id') == source_id), None)
        if not source:
            return jsonify({'success': False, 'error': 'Source not found'})

        # Scrape the source
        scrape_type = source.get('type', 'articles')
        url = source['url']

        if scrape_type == 'articles':
            result = automation.apify_client.extract_articles(url, max_articles=20)
        elif scrape_type == 'rss':
            result = automation.apify_client.generate_rss_from_website(url)
        else:
            result = automation.apify_client.scrape_website(url, max_pages=20)

        # Update last_scraped
        for s in sources:
            if s.get('id') == source_id:
                s['last_scraped'] = datetime.now().isoformat()
                break

        with open(sources_file, 'w') as f:
            json.dump(sources, f, indent=2)

        # Add results to content queue
        if result['success']:
            items = result.get('items', [])
            added_count = 0

            for item in items:
                title = item.get('title', item.get('h1', 'Scraped Content'))
                text = item.get('text', item.get('content', item.get('description', '')))
                source_url = item.get('url', url)
                image = item.get('image')

                if text and automation.manual_handler:
                    automation.manual_handler.add_content(
                        content=text[:2000],
                        source=f"{source['name']}: {title[:30]}",
                        url=source_url,
                        image_url=image,
                        metadata={'type': 'rss', 'source_id': source_id}
                    )
                    added_count += 1

            return jsonify({
                'success': True,
                'items_found': len(items),
                'items_added': added_count
            })

        return jsonify(result)

    except Exception as e:
        logger.exception("Website source scrape failed")
        return jsonify({'success': False, 'error': str(e)})


# =====================
# API CONFIGURATION ROUTES
# =====================

def update_env_file(key: str, value: str):
    """Update a key in the .env file"""
    env_path = Path(__file__).parent / '.env'
    if not env_path.exists():
        env_path.write_text('')

    lines = env_path.read_text().splitlines()
    key_found = False
    new_lines = []

    for line in lines:
        if line.startswith(f'{key}='):
            new_lines.append(f'{key}={value}')
            key_found = True
        else:
            new_lines.append(line)

    if not key_found:
        new_lines.append(f'{key}={value}')

    env_path.write_text('\n'.join(new_lines) + '\n')


def get_env_value(key: str) -> str:
    """Get a value from .env file (masked for security)"""
    value = os.getenv(key, '')
    if value and len(value) > 8:
        return value[:4] + '****' + value[-4:]
    return value


@app.route('/api/config/metricool', methods=['GET'])
def get_metricool_config():
    """Get Metricool configuration (masked)"""
    return jsonify({
        'success': True,
        'config': {
            'token': get_env_value('METRICOOL_API_TOKEN'),
            'user_id': os.getenv('METRICOOL_USER_ID', ''),
            'blog_id': os.getenv('METRICOOL_BLOG_ID', '')
        }
    })


@app.route('/api/config/metricool', methods=['POST'])
def save_metricool_config():
    """Save Metricool configuration to .env and reload client"""
    data = request.get_json()
    token = data.get('token', '')
    user_id = data.get('user_id', '')
    blog_id = data.get('blog_id', '')

    try:
        # Only update if value is provided and not masked
        if token and '****' not in token:
            update_env_file('METRICOOL_API_TOKEN', token)
            os.environ['METRICOOL_API_TOKEN'] = token
        if user_id:
            update_env_file('METRICOOL_USER_ID', user_id)
            os.environ['METRICOOL_USER_ID'] = user_id
        if blog_id:
            update_env_file('METRICOOL_BLOG_ID', blog_id)
            os.environ['METRICOOL_BLOG_ID'] = blog_id

        # Reinitialize the client with new credentials
        new_token = os.environ.get('METRICOOL_API_TOKEN', token)
        new_user_id = os.environ.get('METRICOOL_USER_ID', user_id)
        new_blog_id = os.environ.get('METRICOOL_BLOG_ID', blog_id)

        if new_token:
            automation.metricool_client = MetricoolClient(
                api_token=new_token,
                user_id=new_user_id,
                blog_id=new_blog_id
            )
            logger.info("Metricool client reinitialized with new credentials")

        return jsonify({'success': True, 'message': 'Configuration saved and applied!'})
    except Exception as e:
        logger.exception("Failed to save Metricool config")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/config/metricool/test', methods=['POST'])
def test_metricool_config():
    """Test Metricool connection with provided credentials"""
    data = request.get_json()
    token = data.get('token', '')
    user_id = data.get('user_id', '')
    blog_id = data.get('blog_id', '')

    if not token or '****' in token:
        # Use existing token from env
        token = os.getenv('METRICOOL_API_TOKEN', '')

    if not token:
        return jsonify({'success': False, 'error': 'No API token provided'})

    try:
        client = MetricoolClient(api_token=token, user_id=user_id, blog_id=blog_id)
        result = client.test_connection()
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/config/apify', methods=['GET'])
def get_apify_config():
    """Get Apify configuration (masked)"""
    return jsonify({
        'success': True,
        'config': {
            'token': get_env_value('APIFY_API_TOKEN')
        }
    })


@app.route('/api/config/apify', methods=['POST'])
def save_apify_config():
    """Save Apify configuration to .env and reload client"""
    data = request.get_json()
    token = data.get('token', '')

    logger.info(f"[Apify Save] Received token (length: {len(token) if token else 0}, masked: {'****' in token if token else False})")

    try:
        # Get the actual token (either new or from env)
        actual_token = token if (token and '****' not in token) else os.environ.get('APIFY_API_TOKEN', '')

        if token and '****' not in token:
            logger.info("[Apify Save] Updating .env file...")
            update_env_file('APIFY_API_TOKEN', token)
            os.environ['APIFY_API_TOKEN'] = token
            actual_token = token
            logger.info("[Apify Save] .env updated and os.environ set")

        # Always try to reinitialize the client if we have a token
        if actual_token:
            logger.info(f"[Apify Save] Reinitializing client with token length: {len(actual_token)}")
            automation.apify_client = ApifyClient(api_token=actual_token)

            # Verify it works
            if automation.apify_client.is_configured():
                logger.info("[Apify Save] Client reinitialized and configured!")
                return jsonify({'success': True, 'message': 'Configuration saved and applied!'})
            else:
                logger.error("[Apify Save] Client reinitialized but not configured!")
                return jsonify({'success': False, 'error': 'Client initialization failed'})
        else:
            logger.warning("[Apify Save] No valid token provided")
            return jsonify({'success': False, 'error': 'No valid token provided'})

    except Exception as e:
        logger.exception("Failed to save Apify config")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/config/apify/test', methods=['POST'])
def test_apify_config():
    """Test Apify connection with provided credentials"""
    data = request.get_json()
    token = data.get('token', '')

    if not token or '****' in token:
        token = os.getenv('APIFY_API_TOKEN', '')

    if not token:
        return jsonify({'success': False, 'error': 'No API token provided'})

    try:
        client = ApifyClient(api_token=token)
        result = client.test_connection()
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# =====================
# WORDPRESS API ROUTES
# =====================

@app.route('/api/wordpress/post', methods=['POST'])
def wordpress_post():
    """Create a WordPress post (draft by default)"""
    data = request.get_json()
    content = data.get('content', '')
    title = data.get('title', 'Untitled Post')
    status = data.get('status', 'draft')  # draft, publish, pending
    featured_image_url = data.get('featured_image_url')

    if not content:
        return jsonify({'success': False, 'error': 'Content is required'})

    # Get WordPress credentials from environment
    wp_url = os.getenv('WORDPRESS_CF_URL') or os.getenv('WORDPRESS_BRYZANT_URL')
    wp_user = os.getenv('WORDPRESS_CF_USERNAME') or os.getenv('WORDPRESS_BRYZANT_USERNAME')
    wp_password = os.getenv('WORDPRESS_CF_APP_PASSWORD') or os.getenv('WORDPRESS_BRYZANT_APP_PASSWORD')

    if not all([wp_url, wp_user, wp_password]):
        return jsonify({'success': False, 'error': 'WordPress not configured. Add WORDPRESS_CF_URL, WORDPRESS_CF_USERNAME, and WORDPRESS_CF_APP_PASSWORD to your .env file'})

    try:
        import base64

        # WordPress REST API endpoint
        api_url = f"{wp_url.rstrip('/')}/wp-json/wp/v2/posts"

        # Create Basic Auth header
        credentials = base64.b64encode(f"{wp_user}:{wp_password}".encode()).decode()
        headers = {
            'Authorization': f'Basic {credentials}',
            'Content-Type': 'application/json'
        }

        # Create post data
        post_data = {
            'title': title,
            'content': content,
            'status': status
        }

        # Create the post
        response = http_requests.post(api_url, json=post_data, headers=headers, timeout=30)

        if response.status_code in [200, 201]:
            result = response.json()
            logger.info(f"[WordPress] Created post ID: {result.get('id')}")
            return jsonify({
                'success': True,
                'post_id': result.get('id'),
                'link': result.get('link'),
                'status': result.get('status')
            })
        else:
            logger.error(f"[WordPress] Failed: {response.status_code} - {response.text}")
            return jsonify({'success': False, 'error': f"WordPress API error: {response.status_code}"})

    except Exception as e:
        logger.exception("WordPress post failed")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/wordpress/status', methods=['GET'])
def wordpress_status():
    """Check WordPress connection status"""
    wp_url = os.getenv('WORDPRESS_CF_URL') or os.getenv('WORDPRESS_BRYZANT_URL')
    wp_user = os.getenv('WORDPRESS_CF_USERNAME') or os.getenv('WORDPRESS_BRYZANT_USERNAME')
    wp_password = os.getenv('WORDPRESS_CF_APP_PASSWORD') or os.getenv('WORDPRESS_BRYZANT_APP_PASSWORD')

    if not all([wp_url, wp_user, wp_password]):
        return jsonify({'success': False, 'connected': False, 'error': 'WordPress not configured'})

    try:
        import base64
        credentials = base64.b64encode(f"{wp_user}:{wp_password}".encode()).decode()
        headers = {'Authorization': f'Basic {credentials}'}

        response = http_requests.get(f"{wp_url.rstrip('/')}/wp-json/wp/v2/users/me", headers=headers, timeout=10)

        if response.status_code == 200:
            user = response.json()
            return jsonify({
                'success': True,
                'connected': True,
                'site_url': wp_url,
                'username': user.get('name', wp_user)
            })
        else:
            return jsonify({'success': False, 'connected': False, 'error': f'Auth failed: {response.status_code}'})

    except Exception as e:
        return jsonify({'success': False, 'connected': False, 'error': str(e)})


# =====================
# ANALYTICS ROUTES (Metricool)
# =====================

@app.route('/analytics')
def analytics_page():
    """Analytics dashboard page"""
    return render_template('analytics.html')


@app.route('/api/analytics/overview', methods=['GET'])
def analytics_overview():
    """Get analytics overview from Metricool"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    days = request.args.get('days', 30, type=int)

    try:
        data = {
            'instagram': {},
            'linkedin': {},
            'facebook': {},
            'tiktok': {},
            'youtube': {}
        }

        # Fetch posts for each platform
        platforms = {
            'instagram': automation.metricool_client.get_instagram_posts,
            'linkedin': lambda limit=20: automation.metricool_client._make_request('GET', '/stats/linkedin/posts', params={'limit': limit}),
            'facebook': lambda limit=20: automation.metricool_client._make_request('GET', '/stats/facebook/posts', params={'limit': limit}),
        }

        for platform, fetch_func in platforms.items():
            try:
                result = fetch_func(limit=20)
                if result.get('success'):
                    posts = result.get('data', [])
                    if isinstance(posts, list):
                        data[platform] = {
                            'posts': posts[:10],
                            'total_posts': len(posts),
                            'total_engagement': sum(p.get('engagement', 0) or p.get('likes', 0) or 0 for p in posts),
                            'total_impressions': sum(p.get('impressions', 0) or p.get('reach', 0) or 0 for p in posts)
                        }
            except Exception as e:
                logger.warning(f"Failed to fetch {platform} analytics: {e}")
                data[platform] = {'error': str(e)}

        return jsonify({'success': True, 'data': data, 'period_days': days})

    except Exception as e:
        logger.exception("Analytics overview failed")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/analytics/posts/<platform>', methods=['GET'])
def analytics_posts(platform):
    """Get detailed post analytics for a platform"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    limit = request.args.get('limit', 50, type=int)

    try:
        endpoint_map = {
            'instagram': '/stats/instagram/posts',
            'instagram_reels': '/stats/instagram/reels',
            'instagram_stories': '/stats/instagram/stories',
            'linkedin': '/stats/linkedin/posts',
            'facebook': '/stats/facebook/posts',
            'twitter': '/stats/twitter/posts',
            'tiktok': '/stats/tiktok/posts',
            'youtube': '/stats/youtube/videos'
        }

        endpoint = endpoint_map.get(platform.lower())
        if not endpoint:
            return jsonify({'success': False, 'error': f'Unknown platform: {platform}'})

        result = automation.metricool_client._make_request('GET', endpoint, params={'limit': limit})
        return jsonify(result)

    except Exception as e:
        logger.exception(f"Analytics posts for {platform} failed")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/analytics/engagement', methods=['GET'])
def analytics_engagement():
    """Get engagement metrics aggregation"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    try:
        metrics = ['igEngagement', 'fbPostsReach', 'igStoriesReach']
        data = {}

        for metric in metrics:
            result = automation.metricool_client._make_request('GET', f'/stats/aggregation/{metric}')
            if result.get('success'):
                data[metric] = result.get('data')

        return jsonify({'success': True, 'data': data})

    except Exception as e:
        logger.exception("Analytics engagement failed")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/analytics/demographics/<platform>', methods=['GET'])
def analytics_demographics(platform):
    """Get audience demographics for a platform"""
    if not automation.metricool_client:
        return jsonify({'success': False, 'error': 'Metricool not configured'})

    try:
        data = {}

        # Get gender distribution
        gender_result = automation.metricool_client._make_request('GET', f'/stats/gender/{platform}')
        if gender_result.get('success'):
            data['gender'] = gender_result.get('data')

        # Get age distribution
        age_result = automation.metricool_client._make_request('GET', f'/stats/age/{platform}')
        if age_result.get('success'):
            data['age'] = age_result.get('data')

        # Get country distribution
        country_result = automation.metricool_client._make_request('GET', f'/stats/country/{platform}')
        if country_result.get('success'):
            data['country'] = country_result.get('data')

        return jsonify({'success': True, 'data': data, 'platform': platform})

    except Exception as e:
        logger.exception(f"Analytics demographics for {platform} failed")
        return jsonify({'success': False, 'error': str(e)})


# ==================== SOCIAL MEDIA POSTING API ROUTES ====================

@app.route('/api/social/posts', methods=['GET'])
def get_social_posts():
    """Get all social posts with their publications"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        status = request.args.get('status')
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)

        result = automation.publication_service.get_posts(
            status=status,
            limit=limit,
            offset=offset
        )
        return jsonify(result)
    except Exception as e:
        logger.exception("Failed to get social posts")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/posts', methods=['POST'])
def create_social_post():
    """Create a new social post with publications for multiple platforms"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        data = request.get_json()

        # Required fields
        title_internal = data.get('title_internal', 'Untitled Post')
        default_caption = data.get('default_caption', '')
        platforms = data.get('platforms', [])

        # Optional fields
        media_url = data.get('media_url')
        scheduled_time = data.get('scheduled_time')
        platform_overrides = data.get('platform_overrides', {})

        if not platforms:
            return jsonify({'success': False, 'error': 'At least one platform must be selected'})

        result = automation.publication_service.create_post(
            title_internal=title_internal,
            default_caption=default_caption,
            platforms=platforms,
            media_url=media_url,
            scheduled_time=scheduled_time,
            platform_overrides=platform_overrides
        )
        return jsonify(result)
    except Exception as e:
        logger.exception("Failed to create social post")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/posts/<int:post_id>', methods=['GET'])
def get_social_post_detail(post_id):
    """Get detailed view of a post with all publications"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.get_post_detail(post_id)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to get social post {post_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/posts/<int:post_id>', methods=['DELETE'])
def delete_social_post(post_id):
    """Delete a social post and all its publications"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.delete_post(post_id)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to delete social post {post_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/posts/<int:post_id>/validate', methods=['GET'])
def validate_social_post(post_id):
    """Validate all publications for a post"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.validate_post(post_id)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to validate social post {post_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/posts/<int:post_id>/schedule', methods=['POST'])
def schedule_social_post(post_id):
    """Schedule all publications for a post to Metricool"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        data = request.get_json() or {}
        scheduled_time = data.get('scheduled_time')

        result = automation.publication_service.schedule_post(post_id, scheduled_time=scheduled_time)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to schedule social post {post_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/publications/<int:pub_id>', methods=['PATCH'])
def update_social_publication(pub_id):
    """Update a single publication (caption, title, etc.)"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        data = request.get_json()

        result = automation.publication_service.update_publication(pub_id, **data)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to update publication {pub_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/publications/<int:pub_id>/schedule', methods=['POST'])
def schedule_single_publication(pub_id):
    """Schedule a single publication"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        data = request.get_json() or {}
        scheduled_time = data.get('scheduled_time')

        result = automation.publication_service.schedule_publication(pub_id, scheduled_time=scheduled_time)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to schedule publication {pub_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/publications/<int:pub_id>/cancel', methods=['POST'])
def cancel_publication(pub_id):
    """Cancel a scheduled publication"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.cancel_publication(pub_id)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to cancel publication {pub_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/publications/<int:pub_id>/retry', methods=['POST'])
def retry_publication(pub_id):
    """Retry a failed publication"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.retry_publication(pub_id)
        return jsonify(result)
    except Exception as e:
        logger.exception(f"Failed to retry publication {pub_id}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/assets', methods=['POST'])
def upload_social_asset():
    """Upload/register a media asset"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        data = request.get_json()
        media_url = data.get('media_url')

        if not media_url:
            return jsonify({'success': False, 'error': 'media_url is required'})

        result = automation.publication_service.register_asset(media_url)
        return jsonify(result)
    except Exception as e:
        logger.exception("Failed to upload social asset")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/platforms', methods=['GET'])
def get_available_platforms():
    """Get available platforms and their constraints"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.get_platforms()
        return jsonify(result)
    except Exception as e:
        logger.exception("Failed to get available platforms")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/social/sync-status', methods=['POST'])
def sync_publication_statuses():
    """Trigger status sync for all scheduled publications"""
    if not automation.publication_service:
        return jsonify({'success': False, 'error': 'Publication service not configured'})

    try:
        result = automation.publication_service.sync_statuses()
        return jsonify(result)
    except Exception as e:
        logger.exception("Failed to sync publication statuses")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/social')
def social_composer():
    """Social media composer page"""
    return render_template('social_composer.html')


# =====================
# DAILY POSTING SCHEDULE
# =====================

@app.route('/api/schedule/config', methods=['GET'])
def get_schedule_config():
    """Get daily posting schedule configuration"""
    try:
        config = automation.config.get('linkedin', {})
        scheduling = automation.config.get('scheduling', {})

        return jsonify({
            'success': True,
            'config': {
                'post_days': config.get('post_days', ['Tuesday', 'Thursday']),
                'post_time': config.get('post_time', '09:00'),
                'post_frequency': config.get('post_frequency', 'twice_weekly'),
                'timezone': scheduling.get('timezone', 'Europe/Berlin'),
                'auto_post': scheduling.get('run_immediately_on_start', False),
                'max_posts_per_day': automation.config.get('safety', {}).get('max_posts_per_day', 2)
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/schedule/config', methods=['POST'])
def save_schedule_config():
    """Save daily posting schedule configuration"""
    try:
        data = request.get_json()

        # Update config
        if 'linkedin' not in automation.config:
            automation.config['linkedin'] = {}
        if 'scheduling' not in automation.config:
            automation.config['scheduling'] = {}
        if 'safety' not in automation.config:
            automation.config['safety'] = {}

        automation.config['linkedin']['post_days'] = data.get('post_days', ['Tuesday', 'Thursday'])
        automation.config['linkedin']['post_time'] = data.get('post_time', '09:00')
        automation.config['linkedin']['post_frequency'] = data.get('post_frequency', 'twice_weekly')
        automation.config['scheduling']['timezone'] = data.get('timezone', 'Europe/Berlin')
        automation.config['scheduling']['run_immediately_on_start'] = data.get('auto_post', False)
        automation.config['safety']['max_posts_per_day'] = data.get('max_posts_per_day', 2)

        # Save to config file
        with open('config_free.yaml', 'w') as f:
            yaml.dump(automation.config, f, default_flow_style=False)

        return jsonify({'success': True, 'message': 'Schedule configuration saved'})

    except Exception as e:
        logger.exception("Failed to save schedule config")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/schedule/queue', methods=['GET'])
def get_posting_queue():
    """Get content queue for daily posting"""
    try:
        # Get pending scheduled posts from database
        scheduled = automation.database.get_scheduled_posts() if automation.database else []

        # Get top content items ready to post
        content = automation.get_all_content()[:10] if hasattr(automation, 'get_all_content') else []

        return jsonify({
            'success': True,
            'scheduled': scheduled,
            'queue': content,
            'next_post_time': automation.config.get('linkedin', {}).get('post_time', '09:00'),
            'next_post_days': automation.config.get('linkedin', {}).get('post_days', ['Tuesday', 'Thursday'])
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== TASK API ROUTES ====================

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    """Get all tasks, optionally filtered by status"""
    try:
        status = request.args.get('status')
        limit = int(request.args.get('limit', 100))
        tasks = automation.database.get_tasks(status=status, limit=limit)
        return jsonify({'success': True, 'tasks': tasks})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/tasks', methods=['POST'])
def create_task():
    """Create a new task, optionally using LLM parsing"""
    try:
        data = request.json
        use_llm = data.get('use_llm', False)
        message = data.get('message', '')

        if use_llm and message and automation.task_parser:
            # Use LLM to parse free-form text
            result = automation.task_parser.parse_task(message, source='api')
            if not result['success']:
                return jsonify(result)
            task_data = result['task']
        else:
            # Direct task creation
            task_data = {
                'title': data.get('title', 'Untitled Task'),
                'description': data.get('description'),
                'priority': data.get('priority', 'medium'),
                'due_date': data.get('due_date'),
                'assignee': data.get('assignee'),
                'tags': data.get('tags', []),
                'source': data.get('source', 'api')
            }

        # Filter to only include fields accepted by create_task
        accepted_fields = ['title', 'description', 'priority', 'due_date', 'assignee', 
                          'tags', 'source', 'slack_message_ts', 'slack_channel_id', 'status']
        filtered_task_data = {k: v for k, v in task_data.items() if k in accepted_fields}

        task = automation.database.create_task(**filtered_task_data)

        # Sync to Focalboard if configured
        if automation.focalboard_client and automation.focalboard_client.is_configured():
            fb_result = automation.focalboard_client.sync_task_to_focalboard(task)
            if fb_result.get('success') and fb_result.get('card_id'):
                automation.database.update_task(task['id'], focalboard_card_id=fb_result['card_id'])
                task['focalboard_card_id'] = fb_result['card_id']

        return jsonify({'success': True, 'task': task})
    except Exception as e:
        logger.exception("Failed to create task")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    """Get a specific task"""
    try:
        task = automation.database.get_task(task_id)
        if task:
            return jsonify({'success': True, 'task': task})
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/tasks/<int:task_id>', methods=['PATCH'])
def update_task(task_id):
    """Update a task"""
    try:
        data = request.json
        task = automation.database.update_task(task_id, **data)

        if task:
            # Sync to Focalboard if linked
            if task.get('focalboard_card_id') and automation.focalboard_client:
                automation.focalboard_client.sync_task_to_focalboard(task)

            return jsonify({'success': True, 'task': task})
        return jsonify({'success': False, 'error': 'Task not found'}), 404
    except Exception as e:
        logger.exception("Failed to update task")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    """Delete a task"""
    try:
        deleted = automation.database.delete_task(task_id)
        return jsonify({'success': deleted})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== FEATURE LOGGING API ROUTES ====================

@app.route('/api/features/log', methods=['POST'])
def log_feature_route():
    """Log a feature implementation"""
    try:
        data = request.json
        result = automation.feature_logger.log_feature(
            feature_name=data.get('name'),
            description=data.get('description'),
            category=data.get('category', 'general'),
            files_modified=data.get('files_modified'),
            notes=data.get('notes')
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/features/today', methods=['GET'])
def get_features_today():
    """Get today's feature log"""
    try:
        log = automation.feature_logger.get_daily_log()
        return jsonify({'success': True, **log})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/features/review', methods=['GET'])
def get_features_review():
    """Get features for review (2 days ago by default)"""
    try:
        days_ago = int(request.args.get('days_ago', 2))
        log = automation.feature_logger.get_review_items(days_ago)
        return jsonify({'success': True, **log})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/features/summary', methods=['GET'])
def get_features_summary():
    """Get feature summary"""
    try:
        summary = automation.feature_logger.generate_summary()
        return jsonify({'success': True, 'summary': summary})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/features/weekly', methods=['GET'])
def get_features_weekly():
    """Get weekly feature summary"""
    try:
        summary = automation.feature_logger.get_weekly_summary()
        return jsonify({'success': True, 'summary': summary})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== RSS RATING API ROUTES ====================

@app.route('/api/rss/rate', methods=['POST'])
def rate_rss_entry():
    """Rate an RSS entry (for preference learning)"""
    try:
        data = request.json
        rating = 1 if data.get('positive', True) else -1

        result = automation.database.add_rss_rating(
            entry_id=data.get('entry_id'),
            rating=rating,
            entry_title=data.get('entry_title'),
            entry_source=data.get('entry_source'),
            entry_category=data.get('entry_category'),
            user_id=data.get('user_id'),
            slack_reaction=data.get('slack_reaction')
        )
        return jsonify({'success': True, 'rating': result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/rss/preferences', methods=['GET'])
def get_rss_preferences():
    """Get RSS preferences"""
    try:
        preferences = automation.database.get_all_rss_preferences()
        return jsonify({'success': True, 'preferences': preferences})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/rss/ratings', methods=['GET'])
def get_rss_ratings():
    """Get recent RSS ratings"""
    try:
        limit = int(request.args.get('limit', 100))
        ratings = automation.database.get_rss_ratings(limit=limit)
        return jsonify({'success': True, 'ratings': ratings})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


# ==================== SLACK API ROUTES ====================

@app.route('/api/slack/status', methods=['GET'])
def slack_status():
    """Get Slack connection status"""
    try:
        if not automation.slack_client:
            return jsonify({
                'success': True,
                'configured': False,
                'message': 'Slack not configured'
            })

        result = automation.slack_client.test_connection()
        return jsonify({
            'success': True,
            'configured': automation.slack_client.is_configured(),
            **result
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/slack/events', methods=['POST'])
def slack_events():
    """Handle Slack Events API (webhook mode)"""
    try:
        data = request.json

        # Handle URL verification challenge (required for setup)
        if data.get('type') == 'url_verification':
            return jsonify({'challenge': data.get('challenge')})

        # Handle event callbacks
        if data.get('type') == 'event_callback':
            event = data.get('event', {})
            event_type = event.get('type')

            # Handle messages
            if event_type == 'message' and not event.get('subtype'):
                text = event.get('text', '')
                user = event.get('user')
                channel = event.get('channel')

                if text and user:
                    # Process through command handler
                    result = automation._handle_slack_command(
                        text=text,
                        user_id=user,
                        channel_id=channel
                    )

                    # Send response if successful
                    if result.get('success') and automation.slack_client and automation.slack_client.client:
                        try:
                            if result.get('blocks'):
                                automation.slack_client.client.chat_postMessage(
                                    channel=channel,
                                    blocks=result['blocks'],
                                    text=result.get('message', 'Done')
                                )
                            elif result.get('message'):
                                automation.slack_client.client.chat_postMessage(
                                    channel=channel,
                                    text=result['message']
                                )
                        except Exception as e:
                            logger.warning(f"Could not send Slack response: {e}")

            # Handle app mentions
            elif event_type == 'app_mention':
                text = event.get('text', '')
                user = event.get('user')
                channel = event.get('channel')

                # Remove the mention from text
                import re
                text = re.sub(r'<@[A-Z0-9]+>', '', text).strip()

                if text:
                    result = automation._handle_slack_command(
                        text=text,
                        user_id=user,
                        channel_id=channel
                    )

                    if automation.slack_client and automation.slack_client.client:
                        try:
                            if result.get('blocks'):
                                automation.slack_client.client.chat_postMessage(
                                    channel=channel,
                                    blocks=result['blocks'],
                                    text=result.get('message', 'Done')
                                )
                            else:
                                automation.slack_client.client.chat_postMessage(
                                    channel=channel,
                                    text=result.get('message', "Hi! How can I help?")
                                )
                        except Exception as e:
                            logger.warning(f"Could not send Slack response: {e}")

        return jsonify({'ok': True})

    except Exception as e:
        logger.exception("Slack event error")
        return jsonify({'error': str(e)}), 500


@app.route('/slack/commands', methods=['POST'])
def slack_commands():
    """Handle Slack slash commands (webhook mode)"""
    try:
        from modules.slack_command_parser import SlackCommandParser
        from modules.slack_action_router import SlackActionRouter

        # Get form data from Slack
        command = request.form.get('command', '')
        text = request.form.get('text', '')
        user_id = request.form.get('user_id')
        channel_id = request.form.get('channel_id')

        parser = SlackCommandParser()
        router = SlackActionRouter(db_path=os.getenv('DATABASE_URL') or 'env:DATABASE_URL')

        # Map slash commands to intents
        if command == '/todo':
            parsed = parser.parse_command(f"Add task: {text}" if text else "Show tasks")
            if text:
                parsed['intent'] = 'task'
                parsed['action'] = 'create'
        elif command == '/status':
            parsed = {'intent': 'status', 'action': 'queue', 'parameters': {}}
        elif command == '/rss':
            if text.startswith('add '):
                parsed = {'intent': 'rss', 'action': 'add', 'parameters': {'url': text[4:].strip()}}
            elif text.startswith('top'):
                parsed = {'intent': 'rss', 'action': 'top', 'parameters': {'count': 5}}
            else:
                parsed = {'intent': 'rss', 'action': 'list', 'parameters': {}}
        elif command == '/schedule':
            if text:
                parsed = parser.parse_command(f"Schedule: {text}")
                parsed['intent'] = 'schedule'
            else:
                parsed = {'intent': 'schedule', 'action': 'list', 'parameters': {}}
        elif command == '/analytics':
            days = int(text) if text.isdigit() else 7
            parsed = {'intent': 'analytics', 'action': 'summary', 'parameters': {'days': days}}
        elif command == '/help':
            parsed = {'intent': 'help', 'action': 'general', 'parameters': {}}
        else:
            parsed = parser.parse_command(text)

        result = router.route(parsed)

        return jsonify({
            'response_type': 'in_channel' if result.get('success') else 'ephemeral',
            'blocks': result.get('blocks', []),
            'text': result.get('message', 'Done')
        })

    except Exception as e:
        logger.exception("Slack command error")
        return jsonify({'response_type': 'ephemeral', 'text': f'Error: {str(e)}'})


@app.route('/slack/interactions', methods=['POST'])
def slack_interactions():
    """Handle Slack interactive components (buttons, etc.)"""
    try:
        payload = json.loads(request.form.get('payload', '{}'))
        action_type = payload.get('type')

        if action_type == 'block_actions':
            actions = payload.get('actions', [])
            user = payload.get('user', {}).get('id')
            channel = payload.get('channel', {}).get('id')

            for action in actions:
                action_id = action.get('action_id', '')

                # Handle task completion buttons
                if action_id.startswith('complete_task_'):
                    task_id = action_id.replace('complete_task_', '')
                    from modules.slack_action_router import SlackActionRouter
                    router = SlackActionRouter(db_path=os.getenv('DATABASE_URL') or 'env:DATABASE_URL')
                    result = router.route({
                        'intent': 'task',
                        'action': 'complete',
                        'parameters': {'task_id': task_id}
                    })
                    return jsonify({'text': result.get('message', 'Done')})

                # Handle RSS rating buttons
                elif action_id.startswith('rss_like_') or action_id.startswith('rss_dislike_'):
                    rating = 1 if 'like' in action_id else -1
                    entry_id = action_id.split('_')[-1]
                    # Could add RSS rating logic here
                    return jsonify({'text': f'Rating recorded: {"Liked" if rating > 0 else "Disliked"}'})

        return jsonify({'ok': True})

    except Exception as e:
        logger.exception("Slack interaction error")
        return jsonify({'error': str(e)}), 500


# ==================== FOCALBOARD API ROUTES ====================

@app.route('/api/focalboard/status', methods=['GET'])
def focalboard_status():
    """Get Focalboard connection status"""
    try:
        if not automation.focalboard_client:
            return jsonify({
                'success': True,
                'configured': False,
                'message': 'Focalboard not configured'
            })

        result = automation.focalboard_client.test_connection()
        return jsonify({
            'success': True,
            'configured': automation.focalboard_client.is_configured(),
            **result
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/focalboard/boards', methods=['GET'])
def get_focalboard_boards():
    """Get available Focalboard boards"""
    try:
        if not automation.focalboard_client:
            return jsonify({'success': False, 'error': 'Focalboard not configured'})

        boards = automation.focalboard_client.get_boards()
        return jsonify({'success': True, 'boards': boards})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/focalboard/sync', methods=['POST'])
def sync_focalboard():
    """Force sync with Focalboard"""
    try:
        if not automation.focalboard_client:
            return jsonify({'success': False, 'error': 'Focalboard not configured'})

        # Get all tasks without Focalboard IDs and sync them
        tasks = automation.database.get_tasks()
        synced = 0

        for task in tasks:
            if not task.get('focalboard_card_id'):
                result = automation.focalboard_client.sync_task_to_focalboard(task)
                if result.get('success') and result.get('card_id'):
                    automation.database.update_task(task['id'], focalboard_card_id=result['card_id'])
                    synced += 1

        return jsonify({'success': True, 'synced': synced})
    except Exception as e:
        logger.exception("Focalboard sync error")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/focalboard/poll', methods=['POST'])
def poll_focalboard():
    """Poll Focalboard for changes"""
    try:
        if not automation.focalboard_client:
            return jsonify({'success': False, 'error': 'Focalboard not configured'})

        changed = automation.focalboard_client.poll_for_changes()

        # Update local tasks with changes from Focalboard
        updated = 0
        for card_data in changed:
            card_id = card_data.get('focalboard_card_id')
            if card_id:
                task = automation.database.get_task_by_focalboard_id(card_id)
                if task:
                    automation.database.update_task(
                        task['id'],
                        status=card_data.get('status', task['status']),
                        title=card_data.get('title', task['title'])
                    )
                    updated += 1

        return jsonify({'success': True, 'changed': len(changed), 'updated': updated})
    except Exception as e:
        logger.exception("Focalboard poll error")
        return jsonify({'success': False, 'error': str(e)})


# ==================== TASK REMINDERS API ====================

@app.route('/api/reminders/digest', methods=['POST'])
def send_reminder_digest():
    """Send morning task digest to Slack"""
    try:
        from modules.task_reminders import TaskReminders
        reminders = TaskReminders()
        result = reminders.send_morning_digest()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error sending digest: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/reminders/task/<int:task_id>', methods=['POST'])
def send_task_reminder(task_id):
    """Send reminder for a specific task"""
    try:
        from modules.task_reminders import TaskReminders
        reminders = TaskReminders()
        result = reminders.send_task_reminder(task_id)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error sending reminder: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/reminders/check', methods=['POST'])
def check_reminders():
    """Check and send reminders for all due tasks"""
    try:
        from modules.task_reminders import TaskReminders
        reminders = TaskReminders()
        result = reminders.check_and_send_reminders()
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error checking reminders: {e}")
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/reminders/upcoming', methods=['GET'])
def get_upcoming_reminders():
    """Get upcoming tasks for reminder preview"""
    try:
        from modules.task_reminders import TaskReminders
        reminders = TaskReminders()
        days = int(request.args.get('days', 7))
        return jsonify({
            'success': True,
            'today': reminders.get_tasks_due_today(),
            'overdue': reminders.get_overdue_tasks(),
            'upcoming': reminders.get_upcoming_tasks(days=days)
        })
    except Exception as e:
        logger.error(f"Error getting upcoming: {e}")
        return jsonify({'success': False, 'error': str(e)})


# ==================== TASKS UI ROUTE ====================

@app.route('/tasks')
def tasks_page():
    """Tasks management page"""
    return render_template('tasks.html')


# ==================== SOCIAL COMPOSER UI ROUTE ====================

@app.route('/social-composer')
def social_composer_page():
    """Social media composer page for multi-platform posting"""
    return render_template('social_composer.html')


if __name__ == '__main__':
    print("\n" + "="*70)
    print("  Bryzant CMS - Content Management")
    print("="*70)
    print("\n  Starting web server...")
    print("  Opening browser at: http://localhost:5050")
    print(f"  Log file: {LOG_FILE}")
    print("  View logs at: http://localhost:5050/logs")
    print("\n  Press Ctrl+C to stop")
    print("="*70 + "\n")
    logger.info("Web server starting...")

    # Start settings (keep these in sync with app.run(...) below)
    debug_mode = True
    use_reloader = True

    # Open browser in background (avoid duplicate tabs when Flask reloader forks)
    # Werkzeug sets WERKZEUG_RUN_MAIN='true' in the reloader child process.
    # NOTE: app.debug is still False here because debug=True is only applied inside app.run().
    if (not use_reloader) or (os.environ.get('WERKZEUG_RUN_MAIN') == 'true'):
        threading.Thread(target=open_browser, daemon=True).start()

    # Start Flask server (debug=True for auto-reload of templates)
    app.run(debug=debug_mode, host='0.0.0.0', port=5050, use_reloader=use_reloader)
