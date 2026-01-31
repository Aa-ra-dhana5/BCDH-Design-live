"""
LinkedIn Automation - Web Interface
Beautiful GUI for managing your automation
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for
import os
import sys
import json
import yaml
from datetime import datetime
from pathlib import Path
import threading
import webbrowser

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.rss_client import RSSClient
from modules.manual_input import ManualInputHandler
from modules.content_processor import ContentProcessor
from modules.linkedin_client import LinkedInClient
from modules.database import Database
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = 'linkedin-automation-secret-key'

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
            self.database = Database('./data/content.db')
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
            
            try:
                self.content_processor = ContentProcessor(
                    config=content_config,
                    openai_key=openai_key,
                    anthropic_key=anthropic_key
                )
                print("[OK] Content processor initialized\n")
            except Exception as e:
                print(f"[X] Content processor failed to initialize: {e}\n")
                self.content_processor = None
            
            linkedin_config = self.config.get('linkedin', {})
            self.linkedin_client = LinkedInClient(
                client_id=os.getenv('LINKEDIN_CLIENT_ID'),
                client_secret=os.getenv('LINKEDIN_CLIENT_SECRET'),
                access_token=os.getenv('LINKEDIN_ACCESS_TOKEN'),
                config=linkedin_config
            )
        except Exception as e:
            print(f"Error setting up components: {e}")
            import traceback
            traceback.print_exc()
    
    def get_all_content(self):
        """Get all available content"""
        content = []
        
        # RSS content
        if self.rss_client:
            try:
                rss_entries = self.rss_client.get_trending_entries(limit=20)
                for entry in rss_entries:
                    content.append({
                        'id': entry['id'],
                        'title': entry['title'],
                        'text': entry['content'],
                        'source': entry['source'],
                        'url': entry['link'],
                        'created_at': entry['published'].isoformat(),
                        'score': entry['trending_score'],
                        'type': 'rss',
                        'image_url': entry.get('image_url')
                    })
            except Exception as e:
                print(f"Error fetching RSS: {e}")
        
        # Manual content
        if self.manual_handler:
            try:
                manual_entries = self.manual_handler.get_unprocessed()
                for entry in manual_entries:
                    content.append({
                        'id': entry['id'],
                        'title': entry.get('source', 'Manual Entry'),
                        'text': entry['content'],
                        'source': entry['source'],
                        'url': entry.get('url'),
                        'image_url': entry.get('image_url'),
                        'created_at': entry['added_at'],
                        'score': entry.get('trending_score', 0.8),
                        'type': 'manual'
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
                error_msg = "Error: content_processor is None. Check terminal for initialization errors."
                print(f"   [X] {error_msg}")
                return error_msg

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
    
    def post_to_linkedin(self, content, image_url=None):
        """Post content to LinkedIn with optional image"""
        try:
            # Include image if provided
            media_urls = [image_url] if image_url else None
            result = self.linkedin_client.create_post(content, media_urls=media_urls)
            return result
        except Exception as e:
            return {'success': False, 'error': str(e)}


# Initialize automation manager
automation = AutomationManager()


@app.route('/')
def index():
    """Main dashboard"""
    return render_template('index.html')


@app.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')


@app.route('/api/content')
def get_content():
    """Get all available content"""
    try:
        content = automation.get_all_content()
        return jsonify({'success': True, 'content': content})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/rewrite', methods=['POST'])
def rewrite():
    """Rewrite content for LinkedIn with optional adjustments"""
    try:
        data = request.json
        content_item = data.get('content')
        adjustments = data.get('adjustments')  # User's adjustment instructions
        previous_version = data.get('previous_version')  # Previous AI output for context

        rewritten = automation.rewrite_content(
            content_item,
            adjustments=adjustments,
            previous_version=previous_version
        )

        # Check if the result is an error message
        if rewritten and rewritten.startswith('Error'):
            return jsonify({'success': False, 'error': rewritten})

        return jsonify({'success': True, 'content': rewritten})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/api/post', methods=['POST'])
def post():
    """Post to LinkedIn with optional image"""
    try:
        data = request.json
        content = data.get('content')
        image_url = data.get('image_url')

        result = automation.post_to_linkedin(content, image_url=image_url)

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
    """Generate an image using DALL-E 3 based on post content"""
    try:
        import openai

        data = request.json
        content = data.get('content', '')
        title = data.get('title', '')

        # Check for OpenAI API key
        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key:
            return jsonify({'success': False, 'error': 'OpenAI API key not configured'})

        client = openai.OpenAI(api_key=openai_key)

        # Create a prompt for DALL-E based on the content
        prompt_text = f"{title}. {content[:500]}" if title else content[:500]

        # Generate image prompt using GPT-4o-mini for better results
        prompt_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert at creating DALL-E image prompts for professional LinkedIn posts.
Create a prompt that will generate a clean, professional, business-appropriate image.

Rules:
- No text or words in the image
- Professional, modern aesthetic
- Suitable for business/LinkedIn context
- Abstract or metaphorical representations work well
- Clean, minimalist style preferred
- High quality, photorealistic or sleek illustration style
- NO faces or identifiable people (use silhouettes or abstract figures if needed)

Output ONLY the image prompt, nothing else. Keep it under 200 characters."""
                },
                {
                    "role": "user",
                    "content": f"Create a DALL-E prompt for a LinkedIn post about: {prompt_text}"
                }
            ],
            max_tokens=100,
            temperature=0.7
        )

        dalle_prompt = prompt_response.choices[0].message.content.strip()
        print(f"[DALL-E] Generated prompt: {dalle_prompt}")

        # Generate image with DALL-E 3
        image_response = client.images.generate(
            model="dall-e-3",
            prompt=dalle_prompt,
            size="1024x1024",
            quality="standard",
            n=1
        )

        image_url = image_response.data[0].url
        print(f"[DALL-E] Generated image URL: {image_url[:100]}...")

        return jsonify({
            'success': True,
            'image_url': image_url,
            'prompt_used': dalle_prompt
        })

    except Exception as e:
        import traceback
        print(f"[DALL-E] Error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})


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


@app.route('/api/status')
def api_status():
    """Check API connection status"""
    try:
        openai_connected = bool(os.getenv('OPENAI_API_KEY'))
        anthropic_connected = bool(os.getenv('ANTHROPIC_API_KEY'))
        linkedin_connected = bool(os.getenv('LINKEDIN_ACCESS_TOKEN'))

        return jsonify({
            'success': True,
            'openai': openai_connected,
            'anthropic': anthropic_connected,
            'linkedin': linkedin_connected
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


def open_browser():
    """Open browser after a short delay"""
    import time
    time.sleep(1.5)
    webbrowser.open('http://localhost:5000')


if __name__ == '__main__':
    print("\n" + "="*70)
    print("  LinkedIn Automation - Web Interface")
    print("="*70)
    print("\n  Starting web server...")
    print("  Opening browser at: http://localhost:5000")
    print("\n  Press Ctrl+C to stop")
    print("="*70 + "\n")
    
    # Open browser in background
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Start Flask server
    app.run(debug=False, host='0.0.0.0', port=5000)
