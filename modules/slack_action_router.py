"""
Slack Action Router Module
Routes parsed commands to appropriate CMS modules and returns Slack-formatted responses

Handles:
- Task operations
- RSS feed management
- Content processing
- Scheduling
- Analytics
"""

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable

logger = logging.getLogger(__name__)

from modules.database import Database


class SlackActionRouter:
    """Route commands to CMS modules and format responses for Slack"""

    def __init__(
        self,
        db_path: str = None,
        task_parser=None,
        content_processor=None,
        rss_client=None
    ):
        """Initialize action router

        Args:
            db_path: Postgres database URL (or env:DATABASE_URL)
            task_parser: TaskParser instance for creating tasks
            content_processor: ContentProcessor for rewrites
            rss_client: RSSClient for feed management
        """
        self.db_path = db_path or 'env:DATABASE_URL'
        self.db = Database(self.db_path)
        # Ensure required tables exist
        self.db.initialize()
        self.task_parser = task_parser
        self.content_processor = content_processor
        self.rss_client = rss_client
        self.config_path = os.path.join('config', 'config.json')

    def _is_postgres(self) -> bool:
        return getattr(self.db, "backend", "") == "postgres"

    def _get_db_connection(self):
        """Get database connection"""
        return self.db.connection

    def _load_config(self) -> Dict:
        """Load configuration file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load config: {e}")
        return {}

    def _save_config(self, config: Dict):
        """Save configuration file"""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            logger.error(f"Could not save config: {e}")

    def route(self, command: Dict) -> Dict:
        """Route a parsed command to the appropriate handler

        Args:
            command: Parsed command with intent, action, parameters

        Returns:
            Dict with 'success', 'message', and optionally 'blocks' for Slack
        """
        intent = command.get('intent', 'unknown')
        action = command.get('action', '')
        params = command.get('parameters', {})

        # Route to handler
        handlers = {
            'task': self._handle_task,
            'rss': self._handle_rss,
            'schedule': self._handle_schedule,
            'analytics': self._handle_analytics,
            'shorts': self._handle_shorts,
            'status': self._handle_status,
            'help': self._handle_help,
            'content': self._handle_content,
            'question': self._handle_question,
        }

        handler = handlers.get(intent)
        if handler:
            try:
                return handler(action, params, command)
            except Exception as e:
                logger.error(f"Error handling {intent}/{action}: {e}")
                return {
                    'success': False,
                    'message': f"Error processing command: {str(e)}"
                }

        return {
            'success': False,
            'message': command.get('suggestion', "I didn't understand that. Try 'help' for available commands.")
        }

    # ==================== TASK HANDLERS ====================

    def _handle_task(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle task-related commands"""

        if action == 'create':
            return self._task_create(params, command)
        elif action == 'list':
            return self._task_list(params)
        elif action == 'complete':
            return self._task_complete(params)
        elif action == 'update':
            return self._task_update(params)
        elif action == 'delete':
            return self._task_delete(params)
        else:
            return {'success': False, 'message': f"Unknown task action: {action}"}

    def _task_create(self, params: Dict, command: Dict) -> Dict:
        """Create a new task"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        title = params.get('title', command.get('original_message', 'Untitled'))[:100]
        description = params.get('description')
        priority = params.get('priority', 'medium')
        due_date = params.get('due_date')
        assignee = params.get('assignee')
        tags = json.dumps(params.get('tags', []))

        if self._is_postgres():
            cursor.execute('''
                INSERT INTO tasks (title, description, priority, due_date, assignee, tags, source, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'slack', 'pending')
                RETURNING id
            ''', (title, description, priority, due_date, assignee, tags))
            task_id = cursor.fetchone()['id']
        else:
            cursor.execute('''
                INSERT INTO tasks (title, description, priority, due_date, assignee, tags, source, status)
                VALUES (?, ?, ?, ?, ?, ?, 'slack', 'pending')
            ''', (title, description, priority, due_date, assignee, tags))
            task_id = cursor.lastrowid

        conn.commit()

        priority_emoji = {'high': ':red_circle:', 'medium': ':large_yellow_circle:', 'low': ':white_circle:'}.get(priority, ':white_circle:')

        return {
            'success': True,
            'message': f"Task created: {title}",
            'blocks': [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f":white_check_mark: *Task Created* (#{task_id})"}
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Title:*\n{title}"},
                        {"type": "mrkdwn", "text": f"*Priority:*\n{priority_emoji} {priority}"},
                        {"type": "mrkdwn", "text": f"*Due:*\n{due_date or 'Not set'}"},
                        {"type": "mrkdwn", "text": f"*Assigned:*\n{assignee or 'Unassigned'}"}
                    ]
                }
            ]
        }

    def _task_list(self, params: Dict) -> Dict:
        """List tasks"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        status = params.get('status')
        due_date = params.get('due_date')

        if due_date:
            cursor.execute('''
                SELECT * FROM tasks WHERE due_date = %s AND status != 'completed'
                ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
                LIMIT 10
            ''' if self._is_postgres() else '''
                SELECT * FROM tasks WHERE due_date = ? AND status != 'completed'
                ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
                LIMIT 10
            ''', (due_date,))
        elif status:
            cursor.execute('''
                SELECT * FROM tasks WHERE status = %s
                ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
                LIMIT 10
            ''' if self._is_postgres() else '''
                SELECT * FROM tasks WHERE status = ?
                ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
                LIMIT 10
            ''', (status,))
        else:
            cursor.execute('''
                SELECT * FROM tasks WHERE status NOT IN ('completed', 'cancelled')
                ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, due_date
                LIMIT 10
            ''')

        tasks = [dict(row) for row in cursor.fetchall()]

        if not tasks:
            return {'success': True, 'message': "No tasks found."}

        blocks = [{"type": "header", "text": {"type": "plain_text", "text": f"Tasks ({len(tasks)})"}}]

        for task in tasks:
            priority_emoji = {'high': ':red_circle:', 'medium': ':large_yellow_circle:', 'low': ':white_circle:'}.get(task.get('priority'), ':white_circle:')
            status_emoji = {'pending': ':white_circle:', 'in_progress': ':large_blue_circle:', 'completed': ':white_check_mark:', 'blocked': ':no_entry:'}.get(task.get('status'), ':white_circle:')

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{status_emoji} {priority_emoji} *{task['title']}*\nDue: {task.get('due_date', 'N/A')} | Assigned: {task.get('assignee', 'N/A')}"
                }
            })

        return {'success': True, 'message': f"Found {len(tasks)} tasks", 'blocks': blocks}

    def _task_complete(self, params: Dict) -> Dict:
        """Mark task as completed"""
        task_id = params.get('task_id')
        if not task_id:
            return {'success': False, 'message': "Please specify a task ID"}

        conn = self._get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE tasks SET status = 'completed', completed_at = CURRENT_TIMESTAMP
            WHERE id = %s
        ''' if self._is_postgres() else '''
            UPDATE tasks SET status = 'completed', completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (task_id,))
        conn.commit()

        if cursor.rowcount == 0:
            return {'success': False, 'message': f"Task #{task_id} not found"}

        return {'success': True, 'message': f":white_check_mark: Task #{task_id} completed!"}

    def _task_update(self, params: Dict) -> Dict:
        """Update a task"""
        task_id = params.get('task_id')
        if not task_id:
            return {'success': False, 'message': "Please specify a task ID"}

        updates = []
        values = []

        for field in ['title', 'description', 'priority', 'due_date', 'assignee', 'status']:
            if field in params and params[field]:
                updates.append(f"{field} = %s" if self._is_postgres() else f"{field} = ?")
                values.append(params[field])

        if not updates:
            return {'success': False, 'message': "No updates specified"}

        values.append(task_id)
        conn = self._get_db_connection()
        cursor = conn.cursor()
        cursor.execute(f'''
            UPDATE tasks SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
            WHERE id = {'%s' if self._is_postgres() else '?'}
        ''', values)
        conn.commit()

        return {'success': True, 'message': f":pencil2: Task #{task_id} updated!"}

    def _task_delete(self, params: Dict) -> Dict:
        """Delete a task"""
        task_id = params.get('task_id')
        if not task_id:
            return {'success': False, 'message': "Please specify a task ID"}

        conn = self._get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM tasks WHERE id = %s' if self._is_postgres() else 'DELETE FROM tasks WHERE id = ?',
            (task_id,)
        )
        conn.commit()

        return {'success': True, 'message': f":wastebasket: Task #{task_id} deleted"}

    # ==================== RSS HANDLERS ====================

    def _handle_rss(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle RSS-related commands"""

        if action == 'add':
            return self._rss_add(params)
        elif action == 'remove':
            return self._rss_remove(params)
        elif action == 'list':
            return self._rss_list()
        elif action == 'top':
            return self._rss_top(params)
        elif action == 'preferences':
            return self._rss_preferences()
        else:
            return {'success': False, 'message': f"Unknown RSS action: {action}"}

    def _rss_add(self, params: Dict) -> Dict:
        """Add a new RSS feed"""
        url = params.get('url')

        if not url or url == 'needs_url':
            return {
                'success': False,
                'message': "Please provide an RSS feed URL.\nExample: `Add RSS feed https://techcrunch.com/feed/`"
            }

        # Validate URL format
        if not url.startswith(('http://', 'https://')):
            return {'success': False, 'message': f"Invalid URL: {url}"}

        # Load and update config
        config = self._load_config()
        rss_config = config.get('rss', {'feeds': []})

        # Check if feed already exists
        existing_urls = [f.get('url') for f in rss_config.get('feeds', [])]
        if url in existing_urls:
            return {'success': False, 'message': f"Feed already exists: {url}"}

        # Try to fetch the feed to get its title
        feed_name = url
        try:
            import feedparser
            feed = feedparser.parse(url)
            if feed.feed.get('title'):
                feed_name = feed.feed.title
        except:
            pass

        # Add to config
        if 'feeds' not in rss_config:
            rss_config['feeds'] = []

        rss_config['feeds'].append({
            'url': url,
            'name': feed_name,
            'enabled': True,
            'added_at': datetime.now().isoformat()
        })

        config['rss'] = rss_config
        self._save_config(config)

        return {
            'success': True,
            'message': f":white_check_mark: RSS feed added!",
            'blocks': [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f":newspaper: *RSS Feed Added*"}
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Name:*\n{feed_name}"},
                        {"type": "mrkdwn", "text": f"*URL:*\n{url}"}
                    ]
                }
            ]
        }

    def _rss_remove(self, params: Dict) -> Dict:
        """Remove an RSS feed"""
        url = params.get('url')
        feed_id = params.get('feed_id')

        config = self._load_config()
        rss_config = config.get('rss', {'feeds': []})
        feeds = rss_config.get('feeds', [])

        # Find and remove feed
        removed = None
        for i, feed in enumerate(feeds):
            if (url and feed.get('url') == url) or (feed_id and str(i) == str(feed_id)):
                removed = feeds.pop(i)
                break

        if not removed:
            return {'success': False, 'message': "Feed not found"}

        config['rss'] = rss_config
        self._save_config(config)

        return {'success': True, 'message': f":wastebasket: Removed feed: {removed.get('name', removed.get('url'))}"}

    def _rss_list(self) -> Dict:
        """List all RSS feeds"""
        config = self._load_config()
        feeds = config.get('rss', {}).get('feeds', [])

        if not feeds:
            return {'success': True, 'message': "No RSS feeds configured. Add one with: `Add RSS feed <url>`"}

        blocks = [{"type": "header", "text": {"type": "plain_text", "text": f"RSS Feeds ({len(feeds)})"}}]

        for i, feed in enumerate(feeds):
            status = ":white_check_mark:" if feed.get('enabled', True) else ":no_entry:"
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{status} *{feed.get('name', 'Unnamed')}*\n`{feed.get('url')}`"
                }
            })

        return {'success': True, 'message': f"Found {len(feeds)} feeds", 'blocks': blocks}

    def _rss_top(self, params: Dict) -> Dict:
        """Show top trending RSS articles"""
        count = params.get('count', 5)

        conn = self._get_db_connection()
        cursor = conn.cursor()

        # Get highly-rated articles from RSS ratings
        cursor.execute('''
            SELECT entry_title, entry_url, source, rating, rated_at
            FROM rss_ratings
            WHERE rating > 0
            ORDER BY rated_at DESC
            LIMIT %s
        ''' if self._is_postgres() else '''
            SELECT entry_title, entry_url, source, rating, rated_at
            FROM rss_ratings
            WHERE rating > 0
            ORDER BY rated_at DESC
            LIMIT ?
        ''', (count,))

        articles = [dict(row) for row in cursor.fetchall()]

        if not articles:
            return {'success': True, 'message': "No rated articles yet. Rate some RSS items to see top picks!"}

        blocks = [{"type": "header", "text": {"type": "plain_text", "text": f"Top {len(articles)} Articles"}}]

        for article in articles:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":star: *{article.get('entry_title', 'No title')}*\nSource: {article.get('source', 'Unknown')}"
                },
                "accessory": {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Read"},
                    "url": article.get('entry_url', '#')
                }
            })

        return {'success': True, 'message': f"Top {len(articles)} articles", 'blocks': blocks}

    def _rss_preferences(self) -> Dict:
        """Show RSS preferences"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT preference_type, preference_key, score
            FROM rss_preferences
            ORDER BY score DESC
            LIMIT 10
        ''')

        prefs = [dict(row) for row in cursor.fetchall()]

        if not prefs:
            return {'success': True, 'message': "No preferences learned yet. Rate some articles!"}

        blocks = [{"type": "header", "text": {"type": "plain_text", "text": "Your RSS Preferences"}}]

        for pref in prefs:
            score_bar = ":star:" * min(5, max(1, int(pref['score'] * 5)))
            blocks.append({
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": f"{score_bar} *{pref['preference_key']}* ({pref['preference_type']})"}
                ]
            })

        return {'success': True, 'message': "Your preferences", 'blocks': blocks}

    # ==================== SCHEDULE HANDLERS ====================

    def _handle_schedule(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle scheduling commands"""

        if action == 'create':
            return self._schedule_create(params)
        elif action == 'list':
            return self._schedule_list()
        elif action == 'cancel':
            return self._schedule_cancel(params)
        else:
            return {'success': False, 'message': f"Unknown schedule action: {action}"}

    def _schedule_create(self, params: Dict) -> Dict:
        """Schedule a new post"""
        content = params.get('content')
        time = params.get('time')
        platform = params.get('platform', 'linkedin')

        if not content:
            return {'success': False, 'message': "Please provide content for the post"}

        if not time:
            time = (datetime.now() + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S')

        conn = self._get_db_connection()
        cursor = conn.cursor()

        if self._is_postgres():
            cursor.execute('''
                INSERT INTO scheduled_posts (content, scheduled_time, platform, status)
                VALUES (%s, %s, %s, 'pending')
                RETURNING id
            ''', (content, time, platform))
            post_id = cursor.fetchone()['id']
        else:
            cursor.execute('''
                INSERT INTO scheduled_posts (content, scheduled_time, platform, status)
                VALUES (?, ?, ?, 'pending')
            ''', (content, time, platform))
            post_id = cursor.lastrowid

        conn.commit()

        return {
            'success': True,
            'message': f"Post scheduled!",
            'blocks': [
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f":calendar: *Post Scheduled* (#{post_id})"}
                },
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Platform:*\n{platform}"},
                        {"type": "mrkdwn", "text": f"*Time:*\n{time}"}
                    ]
                },
                {
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": f"*Content:*\n{content[:200]}{'...' if len(content) > 200 else ''}"}
                }
            ]
        }

    def _schedule_list(self) -> Dict:
        """List scheduled posts"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM scheduled_posts
            WHERE status = 'pending'
            ORDER BY scheduled_time ASC
            LIMIT 10
        ''')

        posts = [dict(row) for row in cursor.fetchall()]

        if not posts:
            return {'success': True, 'message': "No scheduled posts. Schedule one with: `Schedule for tomorrow: Hello world`"}

        blocks = [{"type": "header", "text": {"type": "plain_text", "text": f"Scheduled Posts ({len(posts)})"}}]

        for post in posts:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":clock3: *#{post['id']}* - {post.get('platform', 'linkedin')}\n{post.get('scheduled_time')}\n_{post.get('content', '')[:100]}..._"
                }
            })

        return {'success': True, 'message': f"{len(posts)} scheduled posts", 'blocks': blocks}

    def _schedule_cancel(self, params: Dict) -> Dict:
        """Cancel a scheduled post"""
        post_id = params.get('post_id')
        if not post_id:
            return {'success': False, 'message': "Please specify a post ID"}

        conn = self._get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE scheduled_posts SET status = 'cancelled'
            WHERE id = %s AND status = 'pending'
        ''' if self._is_postgres() else '''
            UPDATE scheduled_posts SET status = 'cancelled'
            WHERE id = ? AND status = 'pending'
        ''', (post_id,))
        conn.commit()

        if cursor.rowcount == 0:
            return {'success': False, 'message': f"Post #{post_id} not found or already processed"}

        return {'success': True, 'message': f":no_entry: Cancelled scheduled post #{post_id}"}

    # ==================== ANALYTICS HANDLERS ====================

    def _handle_analytics(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle analytics commands"""
        days = params.get('days', 7)

        conn = self._get_db_connection()
        cursor = conn.cursor()
        try:
            days_int = int(days)
        except Exception:
            days_int = 7
        cutoff = datetime.utcnow() - timedelta(days=days_int)

        # Get task stats
        cursor.execute('''
            SELECT status, COUNT(*) as count FROM tasks
            WHERE created_at >= %s
            GROUP BY status
        ''' if self._is_postgres() else '''
            SELECT status, COUNT(*) as count FROM tasks
            WHERE created_at >= ?
            GROUP BY status
        ''', (cutoff,))
        task_stats = {row['status']: row['count'] for row in cursor.fetchall()}

        # Get post stats
        cursor.execute('''
            SELECT status, COUNT(*) as count FROM scheduled_posts
            WHERE created_at >= %s
            GROUP BY status
        ''' if self._is_postgres() else '''
            SELECT status, COUNT(*) as count FROM scheduled_posts
            WHERE created_at >= ?
            GROUP BY status
        ''', (cutoff,))
        post_stats = {row['status']: row['count'] for row in cursor.fetchall()}

        total_tasks = sum(task_stats.values())
        completed_tasks = task_stats.get('completed', 0)
        total_posts = sum(post_stats.values())
        posted = post_stats.get('posted', 0)

        return {
            'success': True,
            'message': f"Analytics for last {days} days",
            'blocks': [
                {"type": "header", "text": {"type": "plain_text", "text": f"Analytics (Last {days} Days)"}},
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Tasks Created:*\n{total_tasks}"},
                        {"type": "mrkdwn", "text": f"*Tasks Completed:*\n{completed_tasks}"},
                        {"type": "mrkdwn", "text": f"*Posts Scheduled:*\n{total_posts}"},
                        {"type": "mrkdwn", "text": f"*Posts Published:*\n{posted}"}
                    ]
                }
            ]
        }

    # ==================== OTHER HANDLERS ====================

    def _handle_shorts(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle daily shorts commands"""
        return {'success': True, 'message': ":movie_camera: Shorts feature coming soon!"}

    def _handle_status(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle status commands"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        # Count pending items
        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE status = 'pending'")
        pending_tasks = cursor.fetchone()['c']

        cursor.execute("SELECT COUNT(*) as c FROM scheduled_posts WHERE status = 'pending'")
        pending_posts = cursor.fetchone()['c']

        config = self._load_config()
        feed_count = len(config.get('rss', {}).get('feeds', []))

        return {
            'success': True,
            'message': "System status",
            'blocks': [
                {"type": "header", "text": {"type": "plain_text", "text": "Bryzant CMS Status"}},
                {
                    "type": "section",
                    "fields": [
                        {"type": "mrkdwn", "text": f"*Pending Tasks:*\n{pending_tasks}"},
                        {"type": "mrkdwn", "text": f"*Scheduled Posts:*\n{pending_posts}"},
                        {"type": "mrkdwn", "text": f"*RSS Feeds:*\n{feed_count}"},
                        {"type": "mrkdwn", "text": f"*Status:*\n:white_check_mark: Online"}
                    ]
                }
            ]
        }

    def _handle_content(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle content processing commands"""
        return {'success': True, 'message': ":pencil2: Content processing feature coming soon!"}

    def _handle_question(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle questions about Bryzant CMS"""
        try:
            from modules.knowledge_assistant import KnowledgeAssistant

            query = params.get('query') or command.get('original_message', '')

            if not query:
                return {
                    'success': True,
                    'message': "What would you like to know about Bryzant CMS?",
                    'blocks': [
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": ":bulb: *Ask me anything about Bryzant CMS!*\n\nExamples:\n- \"What features does this system have?\"\n- \"How do I schedule a post?\"\n- \"What is the RSS feature?\"\n- \"How does the task system work?\""
                            }
                        }
                    ]
                }

            assistant = KnowledgeAssistant()
            result = assistant.answer_question(query)

            return result

        except Exception as e:
            logger.error(f"Error handling question: {e}")
            return {
                'success': False,
                'message': f"Sorry, I couldn't answer that question: {str(e)}"
            }

    def _handle_help(self, action: str, params: Dict, command: Dict) -> Dict:
        """Handle help commands"""
        return {
            'success': True,
            'message': "Help",
            'blocks': [
                {"type": "header", "text": {"type": "plain_text", "text": "Bryzant CMS - Slack Commands"}},
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Tasks*\n- `Add task: Review docs by Friday`\n- `Show my tasks`\n- `Complete task #1`"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*RSS Feeds*\n- `Add RSS feed https://example.com/feed`\n- `Show RSS feeds`\n- `Top articles`"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Scheduling*\n- `Schedule for tomorrow 9am: Hello!`\n- `Show scheduled posts`\n- `Cancel post #1`"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Questions*\n- `What features does Bryzant have?`\n- `How do I use the RSS feature?`\n- `What can this system do?`"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Other*\n- `Show analytics`\n- `Status`\n- `Help`"
                    }
                }
            ]
        }
