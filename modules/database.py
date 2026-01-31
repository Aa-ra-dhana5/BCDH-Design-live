"""
Database Module
Handles storage of tweets, processed content, and posting history
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class Database:
    """SQLite database for content storage and tracking"""

    def __init__(self, db_path: str):
        """Initialize database connection"""
        self.db_path = db_path

        # Ensure directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        self.conn = None
        self._local = None  # Thread-local storage
        logger.info(f"Database initialized at: {db_path}")

    def _get_connection(self):
        """Get a thread-safe database connection"""
        import threading
        if self._local is None:
            self._local = threading.local()

        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row

        return self._local.conn

    @property
    def connection(self):
        """Thread-safe connection property"""
        return self._get_connection()

    def initialize(self):
        """Create database tables"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        
        # Tweets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tweets (
                id TEXT PRIMARY KEY,
                author_id TEXT,
                author_username TEXT,
                author_followers INTEGER,
                text TEXT,
                created_at TIMESTAMP,
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                likes INTEGER,
                retweets INTEGER,
                replies INTEGER,
                lang TEXT,
                trending_score REAL,
                entities TEXT
            )
        ''')
        
        # Posted content table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posted_content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tweet_id TEXT,
                linkedin_post_id TEXT,
                content TEXT,
                posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                likes INTEGER DEFAULT 0,
                comments INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                FOREIGN KEY (tweet_id) REFERENCES tweets(id)
            )
        ''')
        
        # Followers tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS followers (
                id TEXT PRIMARY KEY,
                username TEXT,
                followers_count INTEGER,
                description TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Analytics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE,
                tweets_collected INTEGER,
                posts_created INTEGER,
                total_engagement INTEGER,
                notes TEXT
            )
        ''')

        # Scheduled posts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scheduled_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                image_url TEXT,
                scheduled_time TIMESTAMP NOT NULL,
                original_id TEXT,
                platform TEXT DEFAULT 'linkedin',
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                posted_at TIMESTAMP,
                error_message TEXT
            )
        ''')

        self.conn.commit()
        logger.info("Database tables initialized")
    
    def store_tweets(self, tweets: List[Dict]):
        """Store tweets in database"""
        cursor = self.connection.cursor()
        
        for tweet in tweets:
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO tweets 
                    (id, author_id, author_username, author_followers, text, created_at, 
                     likes, retweets, replies, lang, entities)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    tweet['id'],
                    tweet.get('author_id'),
                    tweet.get('author_username'),
                    tweet.get('author_followers', 0),
                    tweet['text'],
                    tweet['created_at'],
                    tweet.get('likes', 0),
                    tweet.get('retweets', 0),
                    tweet.get('replies', 0),
                    tweet.get('lang'),
                    json.dumps(tweet.get('entities'))
                ))
            except Exception as e:
                logger.error(f"Error storing tweet {tweet['id']}: {e}")

        self.connection.commit()
        logger.info(f"Stored {len(tweets)} tweets")
    
    def store_posted_content(self, tweet_id: str, linkedin_post_id: str, content: str):
        """Store posted content"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            INSERT INTO posted_content (tweet_id, linkedin_post_id, content)
            VALUES (?, ?, ?)
        ''', (tweet_id, linkedin_post_id, content))

        self.connection.commit()
        logger.info(f"Stored posted content for tweet {tweet_id}")
    
    def get_unposted_tweets(self, limit: int = 100) -> List[Dict]:
        """Get tweets that haven't been posted yet"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            SELECT t.* FROM tweets t
            LEFT JOIN posted_content p ON t.id = p.tweet_id
            WHERE p.id IS NULL
            ORDER BY t.trending_score DESC
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_posted_content(self, days: int = 30) -> List[Dict]:
        """Get recently posted content"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            SELECT * FROM posted_content
            WHERE posted_at >= datetime('now', '-' || ? || ' days')
            ORDER BY posted_at DESC
        ''', (days,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def update_post_analytics(self, linkedin_post_id: str, likes: int, comments: int, shares: int):
        """Update analytics for a posted content"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            UPDATE posted_content
            SET likes = ?, comments = ?, shares = ?
            WHERE linkedin_post_id = ?
        ''', (likes, comments, shares, linkedin_post_id))

        self.connection.commit()
    
    def store_followers(self, followers: List[Dict]):
        """Store or update followers"""
        cursor = self.connection.cursor()
        
        for follower in followers:
            cursor.execute('''
                INSERT OR REPLACE INTO followers (id, username, followers_count, description)
                VALUES (?, ?, ?, ?)
            ''', (
                follower['id'],
                follower['username'],
                follower['followers_count'],
                follower.get('description')
            ))

        self.connection.commit()
        logger.info(f"Stored {len(followers)} followers")
    
    def get_trending_tweets(self, limit: int = 10, min_score: float = 0.5) -> List[Dict]:
        """Get top trending tweets"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            SELECT * FROM tweets
            WHERE trending_score >= ?
            ORDER BY trending_score DESC
            LIMIT ?
        ''', (min_score, limit))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def log_analytics(self, tweets_collected: int, posts_created: int, total_engagement: int, notes: str = ""):
        """Log daily analytics"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            INSERT INTO analytics (date, tweets_collected, posts_created, total_engagement, notes)
            VALUES (DATE('now'), ?, ?, ?, ?)
        ''', (tweets_collected, posts_created, total_engagement, notes))

        self.connection.commit()
    
    def get_analytics_summary(self, days: int = 30) -> Dict:
        """Get analytics summary"""
        cursor = self.connection.cursor()
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_days,
                SUM(tweets_collected) as total_tweets,
                SUM(posts_created) as total_posts,
                SUM(total_engagement) as total_engagement,
                AVG(tweets_collected) as avg_tweets_per_day,
                AVG(posts_created) as avg_posts_per_day
            FROM analytics
            WHERE date >= DATE('now', '-' || ? || ' days')
        ''', (days,))
        
        row = cursor.fetchone()
        return dict(row) if row else {}
    
    def cleanup_old_data(self, days: int = 90):
        """Clean up old data"""
        cursor = self.connection.cursor()
        
        # Delete old tweets
        cursor.execute('''
            DELETE FROM tweets
            WHERE collected_at < datetime('now', '-' || ? || ' days')
        ''', (days,))
        
        deleted_tweets = cursor.rowcount

        self.connection.commit()
        logger.info(f"Cleaned up {deleted_tweets} old tweets")
    
    def add_scheduled_post(self, content: str, scheduled_time, image_url: str = None,
                           original_id: str = None, platform: str = 'linkedin') -> Dict:
        """Add a scheduled post"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO scheduled_posts (content, image_url, scheduled_time, original_id, platform)
            VALUES (?, ?, ?, ?, ?)
        ''', (content, image_url, scheduled_time, original_id, platform))

        self.connection.commit()
        post_id = cursor.lastrowid
        logger.info(f"Scheduled post {post_id} for {scheduled_time}")

        return {
            'id': post_id,
            'content': content,
            'image_url': image_url,
            'scheduled_time': str(scheduled_time),
            'platform': platform,
            'status': 'pending'
        }

    def get_scheduled_posts(self, status: str = None) -> List[Dict]:
        """Get scheduled posts, optionally filtered by status"""
        cursor = self.connection.cursor()

        if status:
            cursor.execute('''
                SELECT * FROM scheduled_posts
                WHERE status = ?
                ORDER BY scheduled_time ASC
            ''', (status,))
        else:
            cursor.execute('''
                SELECT * FROM scheduled_posts
                ORDER BY scheduled_time ASC
            ''')

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def get_due_scheduled_posts(self) -> List[Dict]:
        """Get posts that are due to be published"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM scheduled_posts
            WHERE status = 'pending'
            AND scheduled_time <= datetime('now')
            ORDER BY scheduled_time ASC
        ''')

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def update_scheduled_post_status(self, post_id: int, status: str, error_message: str = None):
        """Update the status of a scheduled post"""
        cursor = self.connection.cursor()

        if status == 'posted':
            cursor.execute('''
                UPDATE scheduled_posts
                SET status = ?, posted_at = datetime('now'), error_message = ?
                WHERE id = ?
            ''', (status, error_message, post_id))
        else:
            cursor.execute('''
                UPDATE scheduled_posts
                SET status = ?, error_message = ?
                WHERE id = ?
            ''', (status, error_message, post_id))

        self.connection.commit()
        logger.info(f"Updated scheduled post {post_id} to status: {status}")

    def delete_scheduled_post(self, post_id: int):
        """Delete a scheduled post"""
        cursor = self.connection.cursor()

        cursor.execute('DELETE FROM scheduled_posts WHERE id = ?', (post_id,))
        self.connection.commit()
        logger.info(f"Deleted scheduled post {post_id}")

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
