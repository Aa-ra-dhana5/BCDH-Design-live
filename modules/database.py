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

        # Tasks table for task management
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                priority TEXT DEFAULT 'medium',
                due_date DATE,
                assignee TEXT,
                tags TEXT,
                source TEXT DEFAULT 'manual',
                slack_message_ts TEXT,
                slack_channel_id TEXT,
                focalboard_card_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')

        # RSS ratings for preference learning
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rss_ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id TEXT NOT NULL,
                entry_title TEXT,
                entry_source TEXT,
                entry_category TEXT,
                rating INTEGER NOT NULL,
                user_id TEXT,
                slack_reaction TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # RSS preferences (Bayesian scoring)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rss_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                preference_type TEXT NOT NULL,
                preference_key TEXT NOT NULL,
                score REAL DEFAULT 0.5,
                positive_count INTEGER DEFAULT 0,
                negative_count INTEGER DEFAULT 0,
                total_count INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(preference_type, preference_key)
            )
        ''')

        # Slack messages log
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS slack_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_ts TEXT NOT NULL,
                channel_id TEXT NOT NULL,
                user_id TEXT,
                text TEXT,
                message_type TEXT DEFAULT 'message',
                processed INTEGER DEFAULT 0,
                task_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            )
        ''')

        # Social media assets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                source TEXT DEFAULT 'url',
                original_url TEXT,
                public_url TEXT,
                metricool_media_id TEXT,
                mime_type TEXT,
                size_bytes INTEGER,
                duration_sec REAL,
                width INTEGER,
                height INTEGER,
                checksum TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Social media posts table (master post)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_internal TEXT,
                default_caption TEXT,
                default_hashtags TEXT,
                default_link TEXT,
                asset_ids TEXT,
                created_by TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Social media publications table (one per platform per post)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_publications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                social_post_id INTEGER NOT NULL,
                platform TEXT NOT NULL,
                metricool_blog_id TEXT,
                caption TEXT,
                title TEXT,
                tags TEXT,
                category TEXT,
                privacy TEXT DEFAULT 'PUBLIC',
                first_comment TEXT,
                link TEXT,
                utm_params TEXT,
                scheduled_at_utc TIMESTAMP,
                status TEXT DEFAULT 'draft',
                metricool_post_id TEXT,
                metricool_payload TEXT,
                metricool_response TEXT,
                last_error TEXT,
                published_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (social_post_id) REFERENCES social_posts(id)
            )
        ''')

        # ==================== MOOD-BASED DAILY SHORTS TABLES ====================

        # Drive assets table (video assets from Google Drive)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drive_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id TEXT UNIQUE,
                drive_file_id TEXT UNIQUE,
                drive_path TEXT,
                filename TEXT,
                asset_type TEXT,
                duration_sec REAL,
                fps REAL,
                resolution TEXT,
                orientation TEXT,
                scene TEXT,
                mood TEXT,
                energy INTEGER,
                color_temp TEXT,
                has_people TEXT,
                quality_score INTEGER,
                scene_suggested TEXT,
                mood_suggested TEXT,
                energy_suggested INTEGER,
                needs_review INTEGER DEFAULT 1,
                safe_to_reuse INTEGER DEFAULT 1,
                use_count INTEGER DEFAULT 0,
                last_used_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT
            )
        ''')

        # Mood calendar table (weekly schedule)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mood_calendar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                weekday INTEGER NOT NULL,
                mood TEXT NOT NULL,
                scene_pool TEXT,
                energy_min INTEGER DEFAULT 1,
                energy_max INTEGER DEFAULT 5,
                text_style TEXT DEFAULT 'dot_brand',
                preferred_orientation TEXT DEFAULT 'vertical',
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Daily renders table (generated shorts)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_renders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                render_id TEXT UNIQUE,
                render_date DATE,
                mood TEXT,
                scene TEXT,
                selected_asset_ids TEXT,
                audio_asset_id INTEGER,
                caption_text TEXT,
                hook_text TEXT,
                mood_text TEXT,
                cta_text TEXT,
                output_drive_file_id TEXT,
                output_local_path TEXT,
                duration_sec REAL,
                status TEXT DEFAULT 'pending',
                error_message TEXT,
                youtube_url TEXT,
                instagram_url TEXT,
                tiktok_url TEXT,
                metricool_post_id TEXT,
                views INTEGER DEFAULT 0,
                likes INTEGER DEFAULT 0,
                shares INTEGER DEFAULT 0,
                avg_watch_pct REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                posted_at TIMESTAMP,
                FOREIGN KEY (audio_asset_id) REFERENCES drive_assets(id)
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

    # ==================== TASK METHODS ====================

    def create_task(self, title: str, description: str = None, priority: str = 'medium',
                    due_date: str = None, assignee: str = None, tags: List[str] = None,
                    source: str = 'manual', slack_message_ts: str = None,
                    slack_channel_id: str = None) -> Dict:
        """Create a new task"""
        cursor = self.connection.cursor()

        tags_json = json.dumps(tags) if tags else '[]'

        cursor.execute('''
            INSERT INTO tasks (title, description, priority, due_date, assignee, tags,
                              source, slack_message_ts, slack_channel_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (title, description, priority, due_date, assignee, tags_json,
              source, slack_message_ts, slack_channel_id))

        self.connection.commit()
        task_id = cursor.lastrowid
        logger.info(f"Created task {task_id}: {title}")

        return self.get_task(task_id)

    def get_task(self, task_id: int) -> Optional[Dict]:
        """Get a task by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
        row = cursor.fetchone()

        if row:
            task = dict(row)
            task['tags'] = json.loads(task.get('tags', '[]'))
            return task
        return None

    def get_tasks(self, status: str = None, limit: int = 100) -> List[Dict]:
        """Get tasks, optionally filtered by status"""
        cursor = self.connection.cursor()

        if status:
            cursor.execute('''
                SELECT * FROM tasks
                WHERE status = ?
                ORDER BY
                    CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                    due_date ASC NULLS LAST,
                    created_at DESC
                LIMIT ?
            ''', (status, limit))
        else:
            cursor.execute('''
                SELECT * FROM tasks
                ORDER BY
                    CASE status WHEN 'in_progress' THEN 1 WHEN 'pending' THEN 2 WHEN 'blocked' THEN 3 ELSE 4 END,
                    CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                    due_date ASC NULLS LAST,
                    created_at DESC
                LIMIT ?
            ''', (limit,))

        rows = cursor.fetchall()
        tasks = []
        for row in rows:
            task = dict(row)
            task['tags'] = json.loads(task.get('tags', '[]'))
            tasks.append(task)
        return tasks

    def update_task(self, task_id: int, **kwargs) -> Optional[Dict]:
        """Update a task"""
        cursor = self.connection.cursor()

        allowed_fields = ['title', 'description', 'status', 'priority', 'due_date',
                          'assignee', 'tags', 'focalboard_card_id']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'tags' and isinstance(value, list):
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_task(task_id)

        # Always update updated_at
        updates.append("updated_at = CURRENT_TIMESTAMP")

        # Set completed_at if status changed to completed
        if kwargs.get('status') == 'completed':
            updates.append("completed_at = CURRENT_TIMESTAMP")

        values.append(task_id)
        query = f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated task {task_id}")

        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        """Delete a task"""
        cursor = self.connection.cursor()
        cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info(f"Deleted task {task_id}")
        return deleted

    def get_task_by_focalboard_id(self, card_id: str) -> Optional[Dict]:
        """Get task by Focalboard card ID"""
        cursor = self.connection.cursor()
        cursor.execute('SELECT * FROM tasks WHERE focalboard_card_id = ?', (card_id,))
        row = cursor.fetchone()
        if row:
            task = dict(row)
            task['tags'] = json.loads(task.get('tags', '[]'))
            return task
        return None

    def get_task_by_slack_ts(self, message_ts: str, channel_id: str) -> Optional[Dict]:
        """Get task by Slack message timestamp"""
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT * FROM tasks
            WHERE slack_message_ts = ? AND slack_channel_id = ?
        ''', (message_ts, channel_id))
        row = cursor.fetchone()
        if row:
            task = dict(row)
            task['tags'] = json.loads(task.get('tags', '[]'))
            return task
        return None

    # ==================== RSS RATING METHODS ====================

    def add_rss_rating(self, entry_id: str, rating: int, entry_title: str = None,
                       entry_source: str = None, entry_category: str = None,
                       user_id: str = None, slack_reaction: str = None) -> Dict:
        """Add an RSS rating (1 = positive, -1 = negative)"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO rss_ratings (entry_id, entry_title, entry_source, entry_category,
                                     rating, user_id, slack_reaction)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (entry_id, entry_title, entry_source, entry_category,
              rating, user_id, slack_reaction))

        self.connection.commit()
        rating_id = cursor.lastrowid

        # Update preferences
        self._update_rss_preference('source', entry_source, rating)
        if entry_category:
            self._update_rss_preference('category', entry_category, rating)

        logger.info(f"Added RSS rating: {entry_source} -> {rating}")
        return {'id': rating_id, 'entry_id': entry_id, 'rating': rating}

    def _update_rss_preference(self, pref_type: str, pref_key: str, rating: int):
        """Update RSS preference using Bayesian scoring"""
        if not pref_key:
            return

        cursor = self.connection.cursor()

        # Get current preference
        cursor.execute('''
            SELECT * FROM rss_preferences
            WHERE preference_type = ? AND preference_key = ?
        ''', (pref_type, pref_key))

        row = cursor.fetchone()

        if row:
            # Update existing
            positive = row['positive_count'] + (1 if rating > 0 else 0)
            negative = row['negative_count'] + (1 if rating < 0 else 0)
            total = row['total_count'] + 1
            # Bayesian score: (positive + 2.5) / (total + 5)
            score = (positive + 2.5) / (total + 5)

            cursor.execute('''
                UPDATE rss_preferences
                SET positive_count = ?, negative_count = ?, total_count = ?,
                    score = ?, updated_at = CURRENT_TIMESTAMP
                WHERE preference_type = ? AND preference_key = ?
            ''', (positive, negative, total, score, pref_type, pref_key))
        else:
            # Create new
            positive = 1 if rating > 0 else 0
            negative = 1 if rating < 0 else 0
            total = 1
            score = (positive + 2.5) / (total + 5)

            cursor.execute('''
                INSERT INTO rss_preferences (preference_type, preference_key,
                                             positive_count, negative_count, total_count, score)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (pref_type, pref_key, positive, negative, total, score))

        self.connection.commit()

    def get_rss_preference_score(self, pref_type: str, pref_key: str) -> float:
        """Get preference score for a source/category (0.0 to 1.0)"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT score, total_count FROM rss_preferences
            WHERE preference_type = ? AND preference_key = ?
        ''', (pref_type, pref_key))

        row = cursor.fetchone()

        if row and row['total_count'] >= 10:
            # Only use learned preference after 10+ ratings
            return row['score']

        # Default neutral score
        return 0.5

    def get_all_rss_preferences(self) -> List[Dict]:
        """Get all RSS preferences"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM rss_preferences
            ORDER BY preference_type, score DESC
        ''')

        return [dict(row) for row in cursor.fetchall()]

    def get_rss_ratings(self, limit: int = 100) -> List[Dict]:
        """Get recent RSS ratings"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM rss_ratings
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))

        return [dict(row) for row in cursor.fetchall()]

    # ==================== SLACK MESSAGE METHODS ====================

    def log_slack_message(self, message_ts: str, channel_id: str, user_id: str = None,
                          text: str = None, message_type: str = 'message',
                          task_id: int = None) -> Dict:
        """Log a Slack message"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO slack_messages (message_ts, channel_id, user_id, text,
                                        message_type, task_id)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (message_ts, channel_id, user_id, text, message_type, task_id))

        self.connection.commit()
        msg_id = cursor.lastrowid

        return {'id': msg_id, 'message_ts': message_ts, 'channel_id': channel_id}

    def get_slack_message(self, message_ts: str, channel_id: str) -> Optional[Dict]:
        """Get a Slack message by timestamp and channel"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM slack_messages
            WHERE message_ts = ? AND channel_id = ?
        ''', (message_ts, channel_id))

        row = cursor.fetchone()
        return dict(row) if row else None

    def mark_slack_message_processed(self, message_ts: str, channel_id: str,
                                      task_id: int = None):
        """Mark a Slack message as processed"""
        cursor = self.connection.cursor()

        cursor.execute('''
            UPDATE slack_messages
            SET processed = 1, task_id = ?
            WHERE message_ts = ? AND channel_id = ?
        ''', (task_id, message_ts, channel_id))

        self.connection.commit()

    def get_unprocessed_slack_messages(self, channel_id: str = None) -> List[Dict]:
        """Get unprocessed Slack messages"""
        cursor = self.connection.cursor()

        if channel_id:
            cursor.execute('''
                SELECT * FROM slack_messages
                WHERE processed = 0 AND channel_id = ?
                ORDER BY created_at ASC
            ''', (channel_id,))
        else:
            cursor.execute('''
                SELECT * FROM slack_messages
                WHERE processed = 0
                ORDER BY created_at ASC
            ''')

        return [dict(row) for row in cursor.fetchall()]

    # ==================== SOCIAL ASSET METHODS ====================

    def create_social_asset(self, asset_type: str, source: str = 'url',
                            original_url: str = None, public_url: str = None,
                            metricool_media_id: str = None, mime_type: str = None,
                            size_bytes: int = None, duration_sec: float = None,
                            width: int = None, height: int = None,
                            checksum: str = None) -> Dict:
        """Create a new social media asset"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO social_assets (type, source, original_url, public_url,
                                       metricool_media_id, mime_type, size_bytes,
                                       duration_sec, width, height, checksum)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (asset_type, source, original_url, public_url, metricool_media_id,
              mime_type, size_bytes, duration_sec, width, height, checksum))

        self.connection.commit()
        asset_id = cursor.lastrowid
        logger.info(f"Created social asset {asset_id}: {asset_type}")

        return self.get_social_asset(asset_id)

    def get_social_asset(self, asset_id: int) -> Optional[Dict]:
        """Get a social asset by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM social_assets WHERE id = ?', (asset_id,))
        row = cursor.fetchone()

        if row:
            return dict(row)
        return None

    def update_social_asset(self, asset_id: int, **kwargs) -> Optional[Dict]:
        """Update a social asset"""
        cursor = self.connection.cursor()

        allowed_fields = ['type', 'source', 'original_url', 'public_url',
                          'metricool_media_id', 'mime_type', 'size_bytes',
                          'duration_sec', 'width', 'height', 'checksum']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_social_asset(asset_id)

        values.append(asset_id)
        query = f"UPDATE social_assets SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated social asset {asset_id}")

        return self.get_social_asset(asset_id)

    # ==================== SOCIAL POST METHODS ====================

    def create_social_post(self, title_internal: str = None, default_caption: str = None,
                           default_hashtags: List[str] = None, default_link: str = None,
                           asset_ids: List[int] = None, created_by: str = None) -> Dict:
        """Create a new social media post"""
        cursor = self.connection.cursor()

        hashtags_json = json.dumps(default_hashtags) if default_hashtags else '[]'
        asset_ids_json = json.dumps(asset_ids) if asset_ids else '[]'

        cursor.execute('''
            INSERT INTO social_posts (title_internal, default_caption, default_hashtags,
                                      default_link, asset_ids, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title_internal, default_caption, hashtags_json, default_link,
              asset_ids_json, created_by))

        self.connection.commit()
        post_id = cursor.lastrowid
        logger.info(f"Created social post {post_id}: {title_internal}")

        return self.get_social_post(post_id)

    def get_social_post(self, post_id: int) -> Optional[Dict]:
        """Get a social post by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM social_posts WHERE id = ?', (post_id,))
        row = cursor.fetchone()

        if row:
            post = dict(row)
            post['default_hashtags'] = json.loads(post.get('default_hashtags', '[]') or '[]')
            post['asset_ids'] = json.loads(post.get('asset_ids', '[]') or '[]')
            return post
        return None

    def get_social_posts(self, limit: int = 100) -> List[Dict]:
        """Get all social posts"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM social_posts
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))

        rows = cursor.fetchall()
        posts = []
        for row in rows:
            post = dict(row)
            post['default_hashtags'] = json.loads(post.get('default_hashtags', '[]') or '[]')
            post['asset_ids'] = json.loads(post.get('asset_ids', '[]') or '[]')
            posts.append(post)
        return posts

    def update_social_post(self, post_id: int, **kwargs) -> Optional[Dict]:
        """Update a social post"""
        cursor = self.connection.cursor()

        allowed_fields = ['title_internal', 'default_caption', 'default_hashtags',
                          'default_link', 'asset_ids', 'created_by']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                if field in ['default_hashtags', 'asset_ids'] and isinstance(value, list):
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_social_post(post_id)

        # Always update updated_at
        updates.append("updated_at = CURRENT_TIMESTAMP")

        values.append(post_id)
        query = f"UPDATE social_posts SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated social post {post_id}")

        return self.get_social_post(post_id)

    def delete_social_post(self, post_id: int) -> bool:
        """Delete a social post"""
        cursor = self.connection.cursor()
        cursor.execute('DELETE FROM social_posts WHERE id = ?', (post_id,))
        self.connection.commit()
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info(f"Deleted social post {post_id}")
        return deleted

    # ==================== SOCIAL PUBLICATION METHODS ====================

    def create_social_publication(self, social_post_id: int, platform: str,
                                   metricool_blog_id: str = None, caption: str = None,
                                   title: str = None, tags: List[str] = None,
                                   category: str = None, privacy: str = 'PUBLIC',
                                   first_comment: str = None, link: str = None,
                                   utm_params: Dict = None, scheduled_at_utc: str = None,
                                   status: str = 'draft', metricool_post_id: str = None,
                                   metricool_payload: Dict = None,
                                   metricool_response: Dict = None,
                                   last_error: str = None) -> Dict:
        """Create a new social publication (one per platform per post)"""
        cursor = self.connection.cursor()

        tags_json = json.dumps(tags) if tags else None
        utm_params_json = json.dumps(utm_params) if utm_params else None
        payload_json = json.dumps(metricool_payload) if metricool_payload else None
        response_json = json.dumps(metricool_response) if metricool_response else None

        cursor.execute('''
            INSERT INTO social_publications (social_post_id, platform, metricool_blog_id,
                                             caption, title, tags, category, privacy,
                                             first_comment, link, utm_params, scheduled_at_utc,
                                             status, metricool_post_id, metricool_payload,
                                             metricool_response, last_error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (social_post_id, platform, metricool_blog_id, caption, title,
              tags_json, category, privacy, first_comment, link, utm_params_json,
              scheduled_at_utc, status, metricool_post_id, payload_json,
              response_json, last_error))

        self.connection.commit()
        pub_id = cursor.lastrowid
        logger.info(f"Created social publication {pub_id}: {platform} for post {social_post_id}")

        return self.get_social_publication(pub_id)

    def get_social_publication(self, publication_id: int) -> Optional[Dict]:
        """Get a social publication by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM social_publications WHERE id = ?', (publication_id,))
        row = cursor.fetchone()

        if row:
            pub = dict(row)
            pub['tags'] = json.loads(pub.get('tags') or '[]')
            pub['utm_params'] = json.loads(pub.get('utm_params') or '{}')
            pub['metricool_payload'] = json.loads(pub.get('metricool_payload') or '{}')
            pub['metricool_response'] = json.loads(pub.get('metricool_response') or '{}')
            return pub
        return None

    def get_publications_for_post(self, social_post_id: int) -> List[Dict]:
        """Get all publications for a specific social post"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM social_publications
            WHERE social_post_id = ?
            ORDER BY platform ASC
        ''', (social_post_id,))

        rows = cursor.fetchall()
        publications = []
        for row in rows:
            pub = dict(row)
            pub['tags'] = json.loads(pub.get('tags') or '[]')
            pub['utm_params'] = json.loads(pub.get('utm_params') or '{}')
            pub['metricool_payload'] = json.loads(pub.get('metricool_payload') or '{}')
            pub['metricool_response'] = json.loads(pub.get('metricool_response') or '{}')
            publications.append(pub)
        return publications

    def update_social_publication(self, publication_id: int, **kwargs) -> Optional[Dict]:
        """Update a social publication"""
        cursor = self.connection.cursor()

        allowed_fields = ['metricool_blog_id', 'caption', 'title', 'tags', 'category',
                          'privacy', 'first_comment', 'link', 'utm_params',
                          'scheduled_at_utc', 'status', 'metricool_post_id',
                          'metricool_payload', 'metricool_response', 'last_error',
                          'published_at']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'tags' and isinstance(value, list):
                    value = json.dumps(value)
                elif field in ['utm_params', 'metricool_payload', 'metricool_response'] and isinstance(value, dict):
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_social_publication(publication_id)

        # Always update updated_at
        updates.append("updated_at = CURRENT_TIMESTAMP")

        values.append(publication_id)
        query = f"UPDATE social_publications SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated social publication {publication_id}")

        return self.get_social_publication(publication_id)

    def get_publications_by_status(self, status: str, limit: int = 100) -> List[Dict]:
        """Get all publications with a specific status"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM social_publications
            WHERE status = ?
            ORDER BY scheduled_at_utc ASC
            LIMIT ?
        ''', (status, limit))

        rows = cursor.fetchall()
        publications = []
        for row in rows:
            pub = dict(row)
            pub['tags'] = json.loads(pub.get('tags') or '[]')
            pub['utm_params'] = json.loads(pub.get('utm_params') or '{}')
            pub['metricool_payload'] = json.loads(pub.get('metricool_payload') or '{}')
            pub['metricool_response'] = json.loads(pub.get('metricool_response') or '{}')
            publications.append(pub)
        return publications

    # ==================== DRIVE ASSET METHODS ====================

    def create_drive_asset(self, asset_id: str, drive_file_id: str, filename: str,
                           asset_type: str, drive_path: str = None,
                           duration_sec: float = None, fps: float = None,
                           resolution: str = None, orientation: str = None,
                           scene: str = None, mood: str = None, energy: int = None,
                           color_temp: str = None, has_people: str = 'unknown',
                           quality_score: int = None, notes: str = None) -> Dict:
        """Create a new drive asset"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO drive_assets (asset_id, drive_file_id, drive_path, filename,
                                      asset_type, duration_sec, fps, resolution,
                                      orientation, scene, mood, energy, color_temp,
                                      has_people, quality_score, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (asset_id, drive_file_id, drive_path, filename, asset_type,
              duration_sec, fps, resolution, orientation, scene, mood, energy,
              color_temp, has_people, quality_score, notes))

        self.connection.commit()
        db_id = cursor.lastrowid
        logger.info(f"Created drive asset {db_id}: {filename}")

        return self.get_drive_asset(db_id)

    def get_drive_asset(self, asset_id: int) -> Optional[Dict]:
        """Get a drive asset by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM drive_assets WHERE id = ?', (asset_id,))
        row = cursor.fetchone()

        return dict(row) if row else None

    def get_drive_asset_by_file_id(self, drive_file_id: str) -> Optional[Dict]:
        """Get a drive asset by Drive file ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM drive_assets WHERE drive_file_id = ?', (drive_file_id,))
        row = cursor.fetchone()

        return dict(row) if row else None

    def update_drive_asset(self, asset_id: int, **kwargs) -> Optional[Dict]:
        """Update a drive asset"""
        cursor = self.connection.cursor()

        allowed_fields = ['drive_path', 'filename', 'asset_type', 'duration_sec', 'fps',
                          'resolution', 'orientation', 'scene', 'mood', 'energy',
                          'color_temp', 'has_people', 'quality_score', 'scene_suggested',
                          'mood_suggested', 'energy_suggested', 'needs_review',
                          'safe_to_reuse', 'use_count', 'last_used_at', 'notes']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_drive_asset(asset_id)

        values.append(asset_id)
        query = f"UPDATE drive_assets SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated drive asset {asset_id}")

        return self.get_drive_asset(asset_id)

    def get_drive_assets_needing_review(self, limit: int = 30) -> List[Dict]:
        """Get assets that need mood/scene tagging review"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM drive_assets
            WHERE needs_review = 1
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))

        return [dict(row) for row in cursor.fetchall()]

    def find_assets_for_mood(self, mood: str, energy_min: int = 1, energy_max: int = 5,
                              orientation: str = None, scene_pool: List[str] = None,
                              min_quality: int = 3, exclude_recent_days: int = 7,
                              limit: int = 10) -> List[Dict]:
        """Find assets matching mood criteria for daily render selection"""
        cursor = self.connection.cursor()

        query = '''
            SELECT * FROM drive_assets
            WHERE mood = ?
            AND energy >= ? AND energy <= ?
            AND quality_score >= ?
            AND safe_to_reuse = 1
            AND needs_review = 0
            AND (last_used_at IS NULL OR last_used_at < datetime('now', '-' || ? || ' days'))
        '''
        params = [mood, energy_min, energy_max, min_quality, exclude_recent_days]

        if orientation:
            query += ' AND orientation = ?'
            params.append(orientation)

        if scene_pool:
            placeholders = ','.join(['?' for _ in scene_pool])
            query += f' AND scene IN ({placeholders})'
            params.extend(scene_pool)

        query += ' ORDER BY RANDOM() LIMIT ?'
        params.append(limit)

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_audio_assets(self, mood: str = None, limit: int = 5) -> List[Dict]:
        """Get audio assets, optionally filtered by mood"""
        cursor = self.connection.cursor()

        if mood:
            cursor.execute('''
                SELECT * FROM drive_assets
                WHERE asset_type = 'audio'
                AND (mood = ? OR mood IS NULL)
                AND safe_to_reuse = 1
                ORDER BY RANDOM()
                LIMIT ?
            ''', (mood, limit))
        else:
            cursor.execute('''
                SELECT * FROM drive_assets
                WHERE asset_type = 'audio'
                AND safe_to_reuse = 1
                ORDER BY RANDOM()
                LIMIT ?
            ''', (limit,))

        return [dict(row) for row in cursor.fetchall()]

    def mark_assets_used(self, asset_ids: List[int]):
        """Mark assets as used (update last_used_at and increment use_count)"""
        cursor = self.connection.cursor()

        for asset_id in asset_ids:
            cursor.execute('''
                UPDATE drive_assets
                SET last_used_at = CURRENT_TIMESTAMP,
                    use_count = use_count + 1
                WHERE id = ?
            ''', (asset_id,))

        self.connection.commit()
        logger.info(f"Marked {len(asset_ids)} assets as used")

    # ==================== MOOD CALENDAR METHODS ====================

    def get_mood_for_weekday(self, weekday: int) -> Optional[Dict]:
        """Get mood configuration for a specific weekday (0=Monday, 6=Sunday)"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM mood_calendar
            WHERE weekday = ? AND is_active = 1
        ''', (weekday,))

        row = cursor.fetchone()
        if row:
            mood = dict(row)
            mood['scene_pool'] = json.loads(mood.get('scene_pool') or '[]')
            return mood
        return None

    def get_todays_mood(self) -> Optional[Dict]:
        """Get mood configuration for today"""
        today_weekday = datetime.now().weekday()
        return self.get_mood_for_weekday(today_weekday)

    def get_all_mood_calendar(self) -> List[Dict]:
        """Get full mood calendar"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM mood_calendar
            ORDER BY weekday ASC
        ''')

        moods = []
        for row in cursor.fetchall():
            mood = dict(row)
            mood['scene_pool'] = json.loads(mood.get('scene_pool') or '[]')
            moods.append(mood)
        return moods

    def upsert_mood_calendar(self, weekday: int, mood: str, scene_pool: List[str] = None,
                              energy_min: int = 1, energy_max: int = 5,
                              text_style: str = 'dot_brand',
                              preferred_orientation: str = 'vertical',
                              is_active: bool = True) -> Dict:
        """Create or update mood calendar entry"""
        cursor = self.connection.cursor()

        scene_pool_json = json.dumps(scene_pool) if scene_pool else '[]'

        # Check if exists
        cursor.execute('SELECT id FROM mood_calendar WHERE weekday = ?', (weekday,))
        existing = cursor.fetchone()

        if existing:
            cursor.execute('''
                UPDATE mood_calendar
                SET mood = ?, scene_pool = ?, energy_min = ?, energy_max = ?,
                    text_style = ?, preferred_orientation = ?, is_active = ?
                WHERE weekday = ?
            ''', (mood, scene_pool_json, energy_min, energy_max,
                  text_style, preferred_orientation, 1 if is_active else 0, weekday))
        else:
            cursor.execute('''
                INSERT INTO mood_calendar (weekday, mood, scene_pool, energy_min, energy_max,
                                           text_style, preferred_orientation, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (weekday, mood, scene_pool_json, energy_min, energy_max,
                  text_style, preferred_orientation, 1 if is_active else 0))

        self.connection.commit()
        return self.get_mood_for_weekday(weekday)

    def initialize_default_mood_calendar(self):
        """Initialize mood calendar with default values"""
        defaults = [
            {'weekday': 0, 'mood': 'energy', 'scene_pool': ['club', 'city'], 'energy_min': 4, 'energy_max': 5},
            {'weekday': 1, 'mood': 'chill', 'scene_pool': ['nature', 'beach'], 'energy_min': 1, 'energy_max': 3},
            {'weekday': 2, 'mood': 'sunset', 'scene_pool': ['beach', 'nature'], 'energy_min': 2, 'energy_max': 4},
            {'weekday': 3, 'mood': 'afterhour', 'scene_pool': ['club', 'abstract'], 'energy_min': 3, 'energy_max': 5},
            {'weekday': 4, 'mood': 'deep', 'scene_pool': ['abstract', 'city'], 'energy_min': 2, 'energy_max': 4},
            {'weekday': 5, 'mood': 'energy', 'scene_pool': ['club', 'city'], 'energy_min': 4, 'energy_max': 5},
            {'weekday': 6, 'mood': 'chill', 'scene_pool': ['beach', 'nature'], 'energy_min': 1, 'energy_max': 3},
        ]

        for entry in defaults:
            self.upsert_mood_calendar(**entry)

        logger.info("Initialized default mood calendar")

    # ==================== DAILY RENDER METHODS ====================

    def create_daily_render(self, render_id: str, render_date: str, mood: str,
                            selected_asset_ids: List[int], audio_asset_id: int = None,
                            scene: str = None, caption_text: str = None,
                            hook_text: str = None, mood_text: str = None,
                            cta_text: str = None) -> Dict:
        """Create a new daily render record"""
        cursor = self.connection.cursor()

        asset_ids_json = json.dumps(selected_asset_ids)

        cursor.execute('''
            INSERT INTO daily_renders (render_id, render_date, mood, scene,
                                       selected_asset_ids, audio_asset_id,
                                       caption_text, hook_text, mood_text, cta_text,
                                       status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        ''', (render_id, render_date, mood, scene, asset_ids_json, audio_asset_id,
              caption_text, hook_text, mood_text, cta_text))

        self.connection.commit()
        db_id = cursor.lastrowid
        logger.info(f"Created daily render {db_id} for {render_date}")

        return self.get_daily_render(db_id)

    def get_daily_render(self, render_id: int) -> Optional[Dict]:
        """Get a daily render by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM daily_renders WHERE id = ?', (render_id,))
        row = cursor.fetchone()

        if row:
            render = dict(row)
            render['selected_asset_ids'] = json.loads(render.get('selected_asset_ids') or '[]')
            return render
        return None

    def get_daily_render_by_date(self, render_date: str) -> Optional[Dict]:
        """Get daily render for a specific date"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM daily_renders WHERE render_date = ?', (render_date,))
        row = cursor.fetchone()

        if row:
            render = dict(row)
            render['selected_asset_ids'] = json.loads(render.get('selected_asset_ids') or '[]')
            return render
        return None

    def update_daily_render(self, render_id: int, **kwargs) -> Optional[Dict]:
        """Update a daily render"""
        cursor = self.connection.cursor()

        allowed_fields = ['mood', 'scene', 'selected_asset_ids', 'audio_asset_id',
                          'caption_text', 'hook_text', 'mood_text', 'cta_text',
                          'output_drive_file_id', 'output_local_path', 'duration_sec',
                          'status', 'error_message', 'youtube_url', 'instagram_url',
                          'tiktok_url', 'metricool_post_id', 'views', 'likes',
                          'shares', 'avg_watch_pct', 'posted_at']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                if field == 'selected_asset_ids' and isinstance(value, list):
                    value = json.dumps(value)
                updates.append(f"{field} = ?")
                values.append(value)

        if not updates:
            return self.get_daily_render(render_id)

        values.append(render_id)
        query = f"UPDATE daily_renders SET {', '.join(updates)} WHERE id = ?"

        cursor.execute(query, values)
        self.connection.commit()
        logger.info(f"Updated daily render {render_id}")

        return self.get_daily_render(render_id)

    def get_renders_by_status(self, status: str, limit: int = 50) -> List[Dict]:
        """Get renders by status"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM daily_renders
            WHERE status = ?
            ORDER BY render_date DESC
            LIMIT ?
        ''', (status, limit))

        renders = []
        for row in cursor.fetchall():
            render = dict(row)
            render['selected_asset_ids'] = json.loads(render.get('selected_asset_ids') or '[]')
            renders.append(render)
        return renders

    def get_recent_renders(self, days: int = 30) -> List[Dict]:
        """Get recent renders"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM daily_renders
            WHERE created_at >= datetime('now', '-' || ? || ' days')
            ORDER BY render_date DESC
        ''', (days,))

        renders = []
        for row in cursor.fetchall():
            render = dict(row)
            render['selected_asset_ids'] = json.loads(render.get('selected_asset_ids') or '[]')
            renders.append(render)
        return renders

    def get_render_analytics(self, days: int = 30) -> Dict:
        """Get render analytics summary"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT
                COUNT(*) as total_renders,
                SUM(CASE WHEN status = 'posted' THEN 1 ELSE 0 END) as posted_count,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_count,
                SUM(views) as total_views,
                SUM(likes) as total_likes,
                SUM(shares) as total_shares,
                AVG(avg_watch_pct) as avg_retention
            FROM daily_renders
            WHERE created_at >= datetime('now', '-' || ? || ' days')
        ''', (days,))

        row = cursor.fetchone()
        return dict(row) if row else {}

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
