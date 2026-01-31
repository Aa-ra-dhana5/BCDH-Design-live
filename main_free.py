#!/usr/bin/env python3
"""
LinkedIn Automation - FREE VERSION
Uses RSS feeds + manual input (no expensive Twitter API!)
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import logging
import yaml
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/automation.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class LinkedInAutomationFree:
    """FREE version - RSS + Manual input"""
    
    def __init__(self, config_path: str = "config_free.yaml"):
        """Initialize the automation system"""
        load_dotenv()
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.rss_client = None
        self.manual_handler = None
        self.linkedin_client = None
        self.content_processor = None
        self.database = None
        
        logger.info("LinkedIn Automation FREE initialized")
    
    def setup(self):
        """Setup all system components"""
        logger.info("Setting up system components...")
        
        from modules.rss_client import RSSClient
        from modules.manual_input import ManualInputHandler
        from modules.linkedin_client import LinkedInClient
        from modules.content_processor import ContentProcessor
        from modules.database import Database
        
        # Initialize database
        self.database = Database(self.config['storage']['database_path'])
        self.database.initialize()
        
        # Initialize RSS client (if enabled)
        if self.config['content_sources']['use_rss']:
            self.rss_client = RSSClient(self.config['rss'])
        
        # Initialize manual input handler (if enabled)
        if self.config['content_sources']['use_manual']:
            self.manual_handler = ManualInputHandler(
                self.config['manual']['queue_file']
            )
        
        # Initialize LinkedIn client
        self.linkedin_client = LinkedInClient(
            client_id=os.getenv('LINKEDIN_CLIENT_ID'),
            client_secret=os.getenv('LINKEDIN_CLIENT_SECRET'),
            access_token=os.getenv('LINKEDIN_ACCESS_TOKEN'),
            config=self.config['linkedin']
        )
        
        # Initialize content processor
        self.content_processor = ContentProcessor(
            config=self.config['content'],
            openai_key=os.getenv('OPENAI_API_KEY'),
            anthropic_key=os.getenv('ANTHROPIC_API_KEY')
        )
        
        logger.info("System setup complete")
    
    def collect_content(self):
        """Collect content from all enabled sources"""
        all_content = []
        
        # Collect from RSS feeds
        if self.rss_client:
            logger.info("Collecting from RSS feeds...")
            rss_entries = self.rss_client.get_trending_entries(limit=20)
            
            # Convert to common format
            for entry in rss_entries:
                all_content.append({
                    'id': entry['id'],
                    'text': f"{entry['title']}\n\n{entry['content']}",
                    'source': entry['source'],
                    'url': entry['link'],
                    'created_at': entry['published'],
                    'trending_score': entry['trending_score'],
                    'type': 'rss'
                })
        
        # Collect from manual queue
        if self.manual_handler:
            logger.info("Collecting from manual queue...")
            manual_entries = self.manual_handler.get_unprocessed()
            
            for entry in manual_entries:
                all_content.append({
                    'id': entry['id'],
                    'text': entry['content'],
                    'source': entry['source'],
                    'url': entry.get('url'),
                    'created_at': datetime.fromisoformat(entry['added_at']),
                    'trending_score': entry['trending_score'],
                    'type': 'manual'
                })
        
        logger.info(f"Total content collected: {len(all_content)}")
        return all_content
    
    def select_top_content(self, content_list, num_posts=2):
        """Select top content for posting"""
        if not content_list:
            logger.warning("No content available")
            return []
        
        # Filter by minimum score
        min_score = self.config['rss'].get('min_trending_score', 0.5)
        filtered = [c for c in content_list if c['trending_score'] >= min_score]
        
        # Sort by score
        sorted_content = sorted(
            filtered,
            key=lambda x: x['trending_score'],
            reverse=True
        )
        
        selected = sorted_content[:num_posts]
        logger.info(f"Selected {len(selected)} items for posting")
        
        for i, item in enumerate(selected, 1):
            logger.info(f"  {i}. [{item['type']}] {item['source']} - Score: {item['trending_score']:.3f}")
        
        return selected
    
    def process_and_post(self, content_list):
        """Process content and post to LinkedIn"""
        logger.info(f"Processing {len(content_list)} items...")
        
        for content in content_list:
            try:
                # Rewrite for LinkedIn
                linkedin_post = self.content_processor.rewrite_for_linkedin(content)
                
                # Manual approval if required
                if self.config['safety']['require_manual_approval']:
                    logger.info("\n" + "="*80)
                    logger.info("MANUAL APPROVAL REQUIRED")
                    logger.info("="*80)
                    logger.info(f"Source: {content['source']} ({content['type']})")
                    if content.get('url'):
                        logger.info(f"URL: {content['url']}")
                    logger.info(f"\nOriginal:\n{content['text'][:200]}...")
                    logger.info(f"\nLinkedIn Post:\n{linkedin_post['content']}")
                    logger.info("="*80)
                    
                    approval = input("\nApprove this post? (yes/no): ").strip().lower()
                    if approval not in ['yes', 'y']:
                        logger.info("Post rejected by user")
                        continue
                
                # Post to LinkedIn
                result = self.linkedin_client.create_post(linkedin_post['content'])
                
                if result['success']:
                    logger.info(f"✅ Successfully posted to LinkedIn!")
                    
                    # Mark as processed if from manual queue
                    if content['type'] == 'manual':
                        self.manual_handler.mark_processed(content['id'])
                else:
                    logger.error(f"❌ Failed to post: {result.get('error')}")
                    
            except Exception as e:
                logger.error(f"Error processing content: {e}", exc_info=True)
    
    def run_once(self):
        """Run one complete cycle"""
        logger.info("="*80)
        logger.info("STARTING AUTOMATION CYCLE")
        logger.info("="*80)
        
        try:
            # Collect content
            content = self.collect_content()
            
            # Select top items
            selected = self.select_top_content(content)
            
            # Process and post
            if selected:
                self.process_and_post(selected)
            else:
                logger.info("No content selected for posting")
            
            logger.info("="*80)
            logger.info("CYCLE COMPLETE")
            logger.info("="*80)
            
        except Exception as e:
            logger.error(f"Error in automation cycle: {e}", exc_info=True)
    
    def add_content_interactive(self):
        """Interactive mode for adding manual content"""
        if not self.manual_handler:
            logger.error("Manual input is not enabled in config")
            return
        
        self.manual_handler.add_interactive()
    
    def view_queue(self):
        """View the manual content queue"""
        if not self.manual_handler:
            logger.error("Manual input is not enabled in config")
            return
        
        self.manual_handler.view_queue()


def main():
    """Main entry point"""
    Path("logs").mkdir(exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    
    automation = LinkedInAutomationFree()
    automation.setup()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'run-once':
            logger.info("Running single cycle...")
            automation.run_once()
        
        elif command == 'add-content':
            logger.info("Opening interactive content input...")
            automation.add_content_interactive()
        
        elif command == 'view-queue':
            logger.info("Viewing content queue...")
            automation.view_queue()
        
        elif command == 'test-rss':
            logger.info("Testing RSS feed collection...")
            content = automation.collect_content()
            logger.info(f"✅ Collected {len(content)} items")
            
            # Show top 5
            logger.info("\n📊 Top 5 items:")
            for i, item in enumerate(content[:5], 1):
                logger.info(f"\n{i}. {item['source']}")
                logger.info(f"   Score: {item['trending_score']:.3f}")
                logger.info(f"   {item['text'][:100]}...")
        
        else:
            print(f"Unknown command: {command}")
            print("\nAvailable commands:")
            print("  run-once      - Run one posting cycle")
            print("  add-content   - Add content to manual queue (interactive)")
            print("  view-queue    - View manual content queue")
            print("  test-rss      - Test RSS feed collection")
    
    else:
        print("\n" + "="*80)
        print("LinkedIn Automation - FREE VERSION")
        print("="*80)
        print("\n📋 Quick Start:")
        print("\n1. Add your API keys to .env file")
        print("   - LinkedIn API (required)")
        print("   - OpenAI or Anthropic API (required for rewriting)")
        print("\n2. Choose your workflow:")
        print("\n   Option A: Fully Automated (RSS only)")
        print("   python main_free.py run-once")
        print("\n   Option B: Hybrid (RSS + Manual)")
        print("   python main_free.py add-content    # Add content when you find something good")
        print("   python main_free.py run-once       # Process and post")
        print("\n3. Test it first:")
        print("   python main_free.py test-rss       # See what RSS feeds find")
        print("   python main_free.py view-queue     # See your manual queue")
        print("\n" + "="*80)


if __name__ == "__main__":
    main()
