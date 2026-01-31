#!/usr/bin/env python3
"""
LinkedIn Content Automation System
Aggregates trending content from X (Twitter) followers and posts to LinkedIn
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Optional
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


class LinkedInAutomation:
    """Main automation orchestrator"""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the automation system"""
        # Load environment variables
        load_dotenv()
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize components
        self.twitter_client = None
        self.linkedin_client = None
        self.content_processor = None
        self.database = None
        
        logger.info("LinkedIn Automation System initialized")
    
    def setup(self):
        """Setup all system components"""
        logger.info("Setting up system components...")
        
        # Import components
        from modules.twitter_client import TwitterClient
        from modules.linkedin_client import LinkedInClient
        from modules.content_processor import ContentProcessor
        from modules.database import Database
        
        # Initialize database
        self.database = Database(self.config['storage']['database_path'])
        self.database.initialize()
        
        # Initialize Twitter client
        self.twitter_client = TwitterClient(
            api_key=os.getenv('TWITTER_API_KEY'),
            api_secret=os.getenv('TWITTER_API_SECRET'),
            bearer_token=os.getenv('TWITTER_BEARER_TOKEN'),
            config=self.config['twitter']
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
    
    def collect_content(self) -> List[Dict]:
        """Collect content from Twitter followers"""
        logger.info("Collecting content from Twitter followers...")
        
        # Get list of followers
        followers = self.twitter_client.get_followers()
        logger.info(f"Found {len(followers)} followers")
        
        # Collect recent tweets from followers
        all_tweets = []
        for follower in followers:
            try:
                tweets = self.twitter_client.get_user_tweets(
                    follower['id'],
                    days_back=7
                )
                all_tweets.extend(tweets)
            except Exception as e:
                logger.error(f"Error fetching tweets for {follower['username']}: {e}")
        
        logger.info(f"Collected {len(all_tweets)} tweets total")
        
        # Store in database
        self.database.store_tweets(all_tweets)
        
        return all_tweets
    
    def calculate_trending_score(self, tweet: Dict) -> float:
        """Calculate trending score for a tweet"""
        config = self.config['content']
        
        # Engagement score (likes + retweets + replies)
        engagement = (
            tweet.get('likes', 0) + 
            tweet.get('retweets', 0) * 2 + 
            tweet.get('replies', 0)
        )
        engagement_score = min(engagement / 1000, 1.0)  # Normalize to 0-1
        
        # Recency score (newer = better)
        tweet_age_hours = (datetime.now() - tweet['created_at']).total_seconds() / 3600
        recency_score = max(0, 1 - (tweet_age_hours / 168))  # 168 hours = 1 week
        
        # Follower influence score
        follower_count = tweet.get('author_followers', 0)
        influence_score = min(follower_count / 10000, 1.0)
        
        # Calculate weighted score
        total_score = (
            engagement_score * config['engagement_weight'] +
            recency_score * config['recency_weight'] +
            influence_score * config['follower_influence_weight']
        )
        
        return total_score
    
    def select_trending_content(self, tweets: List[Dict], num_posts: int = 2) -> List[Dict]:
        """Select top trending tweets for posting"""
        logger.info(f"Selecting top {num_posts} trending tweets...")
        
        # Filter tweets based on minimum engagement
        min_engagement = self.config['twitter']['min_engagement']
        filtered_tweets = [
            t for t in tweets 
            if (t.get('likes', 0) + t.get('retweets', 0)) >= min_engagement
        ]
        
        logger.info(f"Filtered to {len(filtered_tweets)} tweets meeting engagement threshold")
        
        # Calculate trending scores
        for tweet in filtered_tweets:
            tweet['trending_score'] = self.calculate_trending_score(tweet)
        
        # Sort by trending score
        sorted_tweets = sorted(
            filtered_tweets,
            key=lambda x: x['trending_score'],
            reverse=True
        )
        
        # Select top N
        selected = sorted_tweets[:num_posts]
        
        logger.info(f"Selected {len(selected)} tweets for posting")
        for i, tweet in enumerate(selected, 1):
            logger.info(f"  {i}. Score: {tweet['trending_score']:.3f} - {tweet['text'][:50]}...")
        
        return selected
    
    def process_and_post(self, tweets: List[Dict]):
        """Process tweets and post to LinkedIn"""
        logger.info(f"Processing {len(tweets)} tweets for LinkedIn posting...")
        
        for tweet in tweets:
            try:
                # Rewrite content for LinkedIn
                linkedin_post = self.content_processor.rewrite_for_linkedin(tweet)
                
                # Safety check
                if self.config['safety']['require_manual_approval']:
                    logger.info("\n" + "="*80)
                    logger.info("MANUAL APPROVAL REQUIRED")
                    logger.info("="*80)
                    logger.info(f"Original Tweet: {tweet['text']}")
                    logger.info(f"LinkedIn Post:\n{linkedin_post['content']}")
                    logger.info("="*80)
                    
                    approval = input("\nApprove this post? (yes/no): ").strip().lower()
                    if approval not in ['yes', 'y']:
                        logger.info("Post rejected by user")
                        continue
                
                # Post to LinkedIn
                result = self.linkedin_client.create_post(linkedin_post['content'])
                
                if result['success']:
                    logger.info(f"Successfully posted to LinkedIn: {result['post_id']}")
                    
                    # Store in database
                    self.database.store_posted_content(
                        tweet_id=tweet['id'],
                        linkedin_post_id=result['post_id'],
                        content=linkedin_post['content']
                    )
                else:
                    logger.error(f"Failed to post to LinkedIn: {result.get('error')}")
                    
            except Exception as e:
                logger.error(f"Error processing tweet {tweet['id']}: {e}")
    
    def run_cycle(self):
        """Run a complete automation cycle"""
        logger.info("Starting automation cycle...")
        
        try:
            # Step 1: Collect content
            tweets = self.collect_content()
            
            # Step 2: Select trending content
            trending = self.select_trending_content(tweets)
            
            # Step 3: Process and post
            self.process_and_post(trending)
            
            logger.info("Automation cycle completed successfully")
            
        except Exception as e:
            logger.error(f"Error in automation cycle: {e}", exc_info=True)
    
    def run_scheduler(self):
        """Run the automation on a schedule"""
        import schedule
        import time
        
        config = self.config['scheduling']
        post_config = self.config['linkedin']
        
        # Schedule posts based on configuration
        for day in post_config['post_days']:
            schedule.every().__getattribute__(day.lower()).at(
                post_config['post_time']
            ).do(self.run_cycle)
        
        logger.info(f"Scheduler started. Posts scheduled for: {', '.join(post_config['post_days'])} at {post_config['post_time']}")
        
        # Run immediately if configured
        if config['run_immediately_on_start']:
            self.run_cycle()
        
        # Main scheduler loop
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute


def main():
    """Main entry point"""
    # Create logs directory
    Path("logs").mkdir(exist_ok=True)
    
    # Initialize automation
    automation = LinkedInAutomation()
    automation.setup()
    
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == 'run-once':
            logger.info("Running single cycle...")
            automation.run_cycle()
        elif sys.argv[1] == 'test-collect':
            logger.info("Testing content collection...")
            tweets = automation.collect_content()
            logger.info(f"Collected {len(tweets)} tweets")
        elif sys.argv[1] == 'test-trending':
            logger.info("Testing trending selection...")
            tweets = automation.collect_content()
            trending = automation.select_trending_content(tweets)
        else:
            print(f"Unknown command: {sys.argv[1]}")
            print("Available commands: run-once, test-collect, test-trending")
    else:
        # Start scheduler
        automation.run_scheduler()


if __name__ == "__main__":
    main()
