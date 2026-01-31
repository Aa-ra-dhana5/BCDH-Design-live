"""
Manual Input Handler
Allows users to manually add content for processing
Hybrid mode for FREE automation
"""

import json
import logging
import uuid
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class ManualInputHandler:
    """Handle manually curated content"""
    
    def __init__(self, queue_file: str = "content_queue.json"):
        """Initialize manual input handler"""
        self.queue_file = Path(queue_file)
        self.queue_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Create queue file if it doesn't exist
        if not self.queue_file.exists():
            self._save_queue([])
        
        logger.info(f"Manual input handler initialized: {queue_file}")
    
    def _load_queue(self) -> List[Dict]:
        """Load content queue from file"""
        try:
            with open(self.queue_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading queue: {e}")
            return []
    
    def _save_queue(self, queue: List[Dict]):
        """Save content queue to file"""
        try:
            with open(self.queue_file, 'w', encoding='utf-8') as f:
                json.dump(queue, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error saving queue: {e}")
    
    def add_content(self, content: str, source: str = "manual",
                   url: Optional[str] = None, tags: Optional[List[str]] = None,
                   image_url: Optional[str] = None, metadata: Optional[Dict] = None) -> Dict:
        """Add content to the queue"""
        entry = {
            'id': f"manual_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}",
            'content': content,
            'source': source,
            'url': url,
            'image_url': image_url,
            'tags': tags or [],
            'added_at': datetime.now().isoformat(),
            'processed': False,
            'trending_score': metadata.get('score', 0.8) if metadata else 0.8,
            'metadata': metadata or {}
        }
        
        queue = self._load_queue()
        queue.append(entry)
        self._save_queue(queue)
        
        logger.info(f"Added manual entry: {entry['id']}")
        return entry
    
    def add_from_twitter_url(self, tweet_url: str) -> Dict:
        """
        Add content from a Twitter URL
        Note: This requires manual copy-paste of tweet content
        """
        print(f"\n📋 Adding content from: {tweet_url}")
        print("Please paste the tweet content below:")
        print("(Press Enter twice when done)\n")
        
        lines = []
        while True:
            line = input()
            if not line and lines:  # Empty line after content
                break
            if line:
                lines.append(line)
        
        content = "\n".join(lines)
        
        if not content:
            logger.warning("No content provided")
            return None
        
        # Ask for optional metadata
        print("\nOptional - Tweet author (press Enter to skip): ")
        author = input().strip() or "Unknown"
        
        return self.add_content(
            content=content,
            source=f"Twitter - {author}",
            url=tweet_url,
            tags=['twitter', 'manual']
        )
    
    def add_from_article_url(self, article_url: str) -> Dict:
        """Add content from an article URL"""
        print(f"\n📰 Adding content from article: {article_url}")
        print("Please paste key excerpts or your summary:\n")
        
        lines = []
        while True:
            line = input()
            if not line and lines:
                break
            if line:
                lines.append(line)
        
        content = "\n".join(lines)
        
        if not content:
            logger.warning("No content provided")
            return None
        
        print("\nArticle title (press Enter to skip): ")
        title = input().strip() or "Article"
        
        return self.add_content(
            content=content,
            source=f"Article - {title}",
            url=article_url,
            tags=['article', 'manual']
        )
    
    def add_interactive(self):
        """Interactive mode for adding content"""
        print("\n" + "="*60)
        print("📝 MANUAL CONTENT INPUT")
        print("="*60)
        print("\nWhat would you like to add?")
        print("1. Tweet URL")
        print("2. Article URL")
        print("3. Free-form text")
        print("4. Exit")
        
        choice = input("\nChoice (1-4): ").strip()
        
        if choice == '1':
            url = input("Tweet URL: ").strip()
            if url:
                self.add_from_twitter_url(url)
        
        elif choice == '2':
            url = input("Article URL: ").strip()
            if url:
                self.add_from_article_url(url)
        
        elif choice == '3':
            print("\nEnter your content (press Enter twice when done):\n")
            lines = []
            while True:
                line = input()
                if not line and lines:
                    break
                if line:
                    lines.append(line)
            
            content = "\n".join(lines)
            if content:
                source = input("\nSource name (optional): ").strip() or "Manual"
                self.add_content(content=content, source=source, tags=['manual'])
        
        elif choice == '4':
            return
        
        # Ask if they want to add more
        if input("\nAdd another? (y/n): ").strip().lower() == 'y':
            self.add_interactive()
    
    def get_unprocessed(self) -> List[Dict]:
        """Get all unprocessed content from queue"""
        queue = self._load_queue()
        return [item for item in queue if not item.get('processed', False)]
    
    def mark_processed(self, entry_id: str):
        """Mark an entry as processed"""
        queue = self._load_queue()
        for item in queue:
            if item['id'] == entry_id:
                item['processed'] = True
                item['processed_at'] = datetime.now().isoformat()
        self._save_queue(queue)
        logger.info(f"Marked as processed: {entry_id}")
    
    def clear_processed(self):
        """Remove all processed items from queue"""
        queue = self._load_queue()
        unprocessed = [item for item in queue if not item.get('processed', False)]
        self._save_queue(unprocessed)
        removed = len(queue) - len(unprocessed)
        logger.info(f"Removed {removed} processed items")
        return removed
    
    def view_queue(self):
        """Display current queue"""
        queue = self._load_queue()
        unprocessed = [item for item in queue if not item.get('processed', False)]
        
        print("\n" + "="*60)
        print(f"📋 CONTENT QUEUE ({len(unprocessed)} unprocessed)")
        print("="*60)
        
        if not unprocessed:
            print("\nQueue is empty. Add content using 'python main.py add-content'")
            return
        
        for i, item in enumerate(unprocessed, 1):
            print(f"\n--- Item {i} ---")
            print(f"Source: {item['source']}")
            print(f"Added: {item['added_at']}")
            if item.get('url'):
                print(f"URL: {item['url']}")
            print(f"Content: {item['content'][:100]}...")
            if item.get('tags'):
                print(f"Tags: {', '.join(item['tags'])}")
        
        print("\n" + "="*60)
    
    def import_from_file(self, filepath: str):
        """Import content from a text file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Split by double newlines for multiple entries
            entries = content.split('\n\n')
            
            added = 0
            for entry in entries:
                entry = entry.strip()
                if entry:
                    self.add_content(
                        content=entry,
                        source="Imported from file",
                        tags=['imported']
                    )
                    added += 1
            
            logger.info(f"Imported {added} entries from {filepath}")
            print(f"✅ Imported {added} entries")
            
        except Exception as e:
            logger.error(f"Error importing file: {e}")
            print(f"❌ Error: {e}")
