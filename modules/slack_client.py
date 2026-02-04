"""
Slack Integration Module
Handles Slack Bot using slack_bolt for Flask

Features:
- Slash commands: /todo, /status, /rss
- Event handling: messages, reactions
- RSS updates with rating buttons
- Task creation from messages
"""

import logging
import os
from typing import Dict, List, Optional, Callable
from datetime import datetime

logger = logging.getLogger(__name__)

# Check if slack_bolt is available
try:
    from slack_bolt import App
    from slack_bolt.adapter.flask import SlackRequestHandler
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False
    logger.warning("slack_bolt not installed. Run: pip install slack_bolt")


class SlackClient:
    """Slack integration client using slack_bolt"""

    def __init__(
        self,
        bot_token: str = None,
        signing_secret: str = None,
        app_token: str = None,
        config: dict = None
    ):
        """Initialize Slack client

        Args:
            bot_token: Slack Bot User OAuth Token (xoxb-...)
            signing_secret: Slack App Signing Secret
            app_token: Slack App-Level Token for Socket Mode (xapp-...) - optional
            config: Configuration dict with channel settings
        """
        self.config = config or {}
        self.bot_token = bot_token or os.getenv('SLACK_BOT_TOKEN')
        self.signing_secret = signing_secret or os.getenv('SLACK_SIGNING_SECRET')
        self.app_token = app_token or os.getenv('SLACK_APP_TOKEN')

        self.app = None
        self.handler = None
        self.client = None

        # Callback functions (set by AutomationManager)
        self._on_task_create: Optional[Callable] = None
        self._on_rss_rating: Optional[Callable] = None
        self._get_tasks: Optional[Callable] = None
        self._get_rss_items: Optional[Callable] = None
        self._on_command: Optional[Callable] = None  # Universal command handler

        if not SLACK_AVAILABLE:
            logger.error("slack_bolt not available")
            return

        if not self.bot_token or not self.signing_secret:
            logger.warning("Slack credentials not configured")
            return

        try:
            # Initialize slack_bolt App
            self.app = App(
                token=self.bot_token,
                signing_secret=self.signing_secret
            )

            # Flask handler for webhooks
            self.handler = SlackRequestHandler(self.app)

            # Direct client for API calls
            self.client = WebClient(token=self.bot_token)

            # Register handlers
            self._register_handlers()

            logger.info("Slack client initialized successfully")

        except Exception as e:
            logger.error(f"Slack client init failed: {e}")
            self.app = None
            self.handler = None

    def _register_handlers(self):
        """Register Slack event and command handlers"""
        if not self.app:
            return

        # ==================== SLASH COMMANDS ====================

        @self.app.command("/todo")
        def handle_todo_command(ack, body, client, respond):
            """Handle /todo slash command - create task from text"""
            ack()  # Acknowledge within 3 seconds
            try:
                text = body.get('text', '').strip()
                user_id = body.get('user_id')
                channel_id = body.get('channel_id')

                if not text:
                    respond({
                        "response_type": "ephemeral",
                        "text": "Usage: `/todo <task description>`\nExample: `/todo Review PR by tomorrow - high priority`"
                    })
                    return

                # Create task via callback
                if self._on_task_create:
                    result = self._on_task_create(
                        text=text,
                        source='slack',
                        slack_user_id=user_id,
                        slack_channel_id=channel_id
                    )

                    if result.get('success'):
                        task = result.get('task', {})
                        respond({
                            "response_type": "in_channel",
                            "blocks": [
                                {
                                    "type": "section",
                                    "text": {
                                        "type": "mrkdwn",
                                        "text": f"*Task Created* by <@{user_id}>"
                                    }
                                },
                                {
                                    "type": "section",
                                    "fields": [
                                        {"type": "mrkdwn", "text": f"*Title:*\n{task.get('title', 'N/A')}"},
                                        {"type": "mrkdwn", "text": f"*Priority:*\n{task.get('priority', 'medium')}"},
                                        {"type": "mrkdwn", "text": f"*Due:*\n{task.get('due_date', 'Not set')}"},
                                        {"type": "mrkdwn", "text": f"*Status:*\n{task.get('status', 'pending')}"}
                                    ]
                                }
                            ]
                        })
                    else:
                        respond({
                            "response_type": "ephemeral",
                            "text": f"Failed to create task: {result.get('error', 'Unknown error')}"
                        })
                else:
                    respond({
                        "response_type": "ephemeral",
                        "text": "Task creation not configured"
                    })

            except Exception as e:
                logger.error(f"Error handling /todo: {e}")
                respond({"response_type": "ephemeral", "text": f"Error: {str(e)}"})

        @self.app.command("/status")
        def handle_status_command(ack, body, respond):
            """Handle /status slash command - show task status"""
            ack()
            try:
                text = body.get('text', '').strip()

                if self._get_tasks:
                    tasks = self._get_tasks(limit=5, status='pending' if not text else None)

                    if not tasks:
                        respond({
                            "response_type": "ephemeral",
                            "text": "No tasks found"
                        })
                        return

                    blocks = [
                        {
                            "type": "header",
                            "text": {"type": "plain_text", "text": "Task Status"}
                        }
                    ]

                    for task in tasks:
                        status_emoji = {
                            'pending': ':white_circle:',
                            'in_progress': ':large_blue_circle:',
                            'completed': ':white_check_mark:',
                            'blocked': ':red_circle:'
                        }.get(task.get('status'), ':white_circle:')

                        blocks.append({
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"{status_emoji} *{task.get('title')}*\nPriority: {task.get('priority')} | Due: {task.get('due_date', 'Not set')}"
                            }
                        })

                    respond({"response_type": "ephemeral", "blocks": blocks})
                else:
                    respond({"response_type": "ephemeral", "text": "Task status not available"})

            except Exception as e:
                logger.error(f"Error handling /status: {e}")
                respond({"response_type": "ephemeral", "text": f"Error: {str(e)}"})

        @self.app.command("/rss")
        def handle_rss_command(ack, body, respond):
            """Handle /rss slash command - show latest RSS items"""
            ack()
            try:
                text = body.get('text', '').strip()
                count = int(text) if text.isdigit() else 5

                if self._get_rss_items:
                    items = self._get_rss_items(limit=count)

                    if not items:
                        respond({
                            "response_type": "ephemeral",
                            "text": "No RSS items available"
                        })
                        return

                    blocks = [
                        {
                            "type": "header",
                            "text": {"type": "plain_text", "text": f"Latest {len(items)} RSS Items"}
                        }
                    ]

                    for item in items:
                        blocks.append({
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*{item.get('title', 'No title')}*\n{item.get('source', 'Unknown')} | Score: {item.get('score', 0):.2f}"
                            },
                            "accessory": {
                                "type": "button",
                                "text": {"type": "plain_text", "text": "View"},
                                "url": item.get('url', item.get('link', '#'))
                            }
                        })

                    respond({"response_type": "ephemeral", "blocks": blocks})
                else:
                    respond({"response_type": "ephemeral", "text": "RSS not available"})

            except Exception as e:
                logger.error(f"Error handling /rss: {e}")
                respond({"response_type": "ephemeral", "text": f"Error: {str(e)}"})

        # ==================== EVENT HANDLERS ====================

        @self.app.event("message")
        def handle_message(event, say):
            """Handle incoming messages with LLM-powered universal command parsing"""
            # Ignore bot messages
            if event.get('subtype') == 'bot_message':
                return

            text = event.get('text', '')
            user = event.get('user')
            channel = event.get('channel')

            # Skip empty messages
            if not text or not text.strip():
                return

            # Check if message looks like a command (has action-oriented keywords)
            command_indicators = [
                # Tasks
                'task', 'todo', 'aufgabe', 'reminder', 'remind', 'assign', 'due', 'deadline',
                # RSS
                'rss', 'feed', 'article', 'news', 'subscribe',
                # Scheduling
                'schedule', 'post', 'publish', 'queue',
                # Content
                'rewrite', 'summarize', 'generate',
                # Analytics
                'analytics', 'stats', 'performance',
                # General actions
                'add', 'create', 'show', 'list', 'remove', 'delete', 'cancel', 'complete',
                'help', 'status',
                # Time-related
                'tomorrow', 'morgen', 'next week', 'today', 'friday', 'monday',
                # Polite requests
                'can you', 'kannst du', 'please', 'bitte', 'could you'
            ]

            text_lower = text.lower()
            might_be_command = any(indicator in text_lower for indicator in command_indicators)

            if might_be_command and self._on_command:
                # Use universal command parser and router
                result = self._on_command(
                    text=text,
                    user_id=user,
                    channel_id=channel
                )

                if result.get('success'):
                    # Send formatted response
                    if result.get('blocks'):
                        say(blocks=result['blocks'], text=result.get('message', 'Done'))
                    else:
                        say(result.get('message', 'Done'))
                elif result.get('intent') == 'unknown':
                    # Don't respond to unrecognized messages (might just be chat)
                    logger.debug(f"Unrecognized command from {user}: {text[:50]}")
                else:
                    # Report errors
                    say(f":warning: {result.get('message', 'Something went wrong')}")

            logger.debug(f"Message in {channel} from {user}")

        @self.app.event("reaction_added")
        def handle_reaction_added(event, client):
            """Handle reactions (for RSS rating)"""
            try:
                reaction = event.get('reaction')
                item = event.get('item', {})
                user = event.get('user')

                # Only handle thumbs up/down
                if reaction not in ['+1', '-1', 'thumbsup', 'thumbsdown']:
                    return

                rating = 1 if reaction in ['+1', 'thumbsup'] else -1

                # Get the message that was reacted to
                channel = item.get('channel')
                ts = item.get('ts')

                if channel and ts and self._on_rss_rating:
                    # Try to get message content
                    try:
                        result = client.conversations_history(
                            channel=channel,
                            latest=ts,
                            limit=1,
                            inclusive=True
                        )
                        messages = result.get('messages', [])
                        if messages:
                            message = messages[0]
                            # Extract entry_id from message blocks if present
                            blocks = message.get('blocks', [])
                            for block in blocks:
                                if block.get('type') == 'actions':
                                    for element in block.get('elements', []):
                                        action_id = element.get('action_id', '')
                                        if action_id.startswith('rss_'):
                                            entry_id = action_id.split('_')[-1]
                                            self._on_rss_rating(
                                                entry_id=entry_id,
                                                rating=rating,
                                                user_id=user,
                                                slack_reaction=reaction
                                            )
                                            return
                    except SlackApiError as e:
                        logger.warning(f"Could not get message for reaction: {e}")

            except Exception as e:
                logger.error(f"Error handling reaction: {e}")

        # ==================== INTERACTIVE COMPONENTS ====================

        @self.app.action("rss_like")
        def handle_rss_like(ack, body, client):
            """Handle RSS thumbs up button"""
            ack()
            self._handle_rss_button(body, 1, client)

        @self.app.action("rss_dislike")
        def handle_rss_dislike(ack, body, client):
            """Handle RSS thumbs down button"""
            ack()
            self._handle_rss_button(body, -1, client)

        # Pattern matching for dynamic action IDs
        @self.app.action({"action_id": "rss_like_"})
        def handle_rss_like_pattern(ack, body, client):
            ack()
            action_id = body.get('actions', [{}])[0].get('action_id', '')
            entry_id = action_id.replace('rss_like_', '')
            self._handle_rss_rating_action(body, entry_id, 1, client)

        @self.app.action({"action_id": "rss_dislike_"})
        def handle_rss_dislike_pattern(ack, body, client):
            ack()
            action_id = body.get('actions', [{}])[0].get('action_id', '')
            entry_id = action_id.replace('rss_dislike_', '')
            self._handle_rss_rating_action(body, entry_id, -1, client)

    def _handle_rss_button(self, body: dict, rating: int, client):
        """Handle RSS rating button click"""
        try:
            action = body.get('actions', [{}])[0]
            action_id = action.get('action_id', '')
            user = body.get('user', {}).get('id')

            # Extract entry_id from action_id (format: rss_like_ENTRYID or rss_dislike_ENTRYID)
            parts = action_id.split('_')
            if len(parts) >= 3:
                entry_id = parts[-1]
                self._handle_rss_rating_action(body, entry_id, rating, client)

        except Exception as e:
            logger.error(f"Error handling RSS button: {e}")

    def _handle_rss_rating_action(self, body: dict, entry_id: str, rating: int, client):
        """Process RSS rating action"""
        try:
            user = body.get('user', {}).get('id')
            channel = body.get('channel', {}).get('id')
            message_ts = body.get('message', {}).get('ts')

            if self._on_rss_rating:
                self._on_rss_rating(
                    entry_id=entry_id,
                    rating=rating,
                    user_id=user,
                    slack_reaction='button'
                )

            # Update the message to show rating was recorded
            rating_text = ":+1: Liked" if rating > 0 else ":-1: Disliked"

            try:
                client.chat_update(
                    channel=channel,
                    ts=message_ts,
                    text=f"Rating recorded: {rating_text}",
                    blocks=[
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"Rating recorded: {rating_text} by <@{user}>"
                            }
                        }
                    ]
                )
            except SlackApiError as e:
                logger.warning(f"Could not update message: {e}")

        except Exception as e:
            logger.error(f"Error handling RSS rating: {e}")

    # ==================== PUBLIC METHODS ====================

    def is_configured(self) -> bool:
        """Check if Slack is properly configured"""
        return bool(self.app and self.handler and self.bot_token)

    def send_message(
        self,
        channel: str,
        text: str,
        blocks: List[Dict] = None,
        thread_ts: str = None
    ) -> Dict:
        """Send a message to a Slack channel

        Args:
            channel: Channel ID or name
            text: Message text (fallback for notifications)
            blocks: Block Kit blocks for rich formatting
            thread_ts: Thread timestamp to reply to

        Returns:
            Dict with success status and message timestamp
        """
        if not self.client:
            return {'success': False, 'error': 'Slack client not initialized'}

        try:
            result = self.client.chat_postMessage(
                channel=channel,
                text=text,
                blocks=blocks,
                thread_ts=thread_ts
            )
            return {'success': True, 'ts': result['ts'], 'channel': result['channel']}

        except SlackApiError as e:
            logger.error(f"Error sending Slack message: {e}")
            return {'success': False, 'error': str(e)}

    def send_rss_update(self, channel: str, entry: Dict) -> Dict:
        """Send RSS feed update with rating buttons

        Args:
            channel: Channel to send to
            entry: RSS entry dict with id, title, content, source, url

        Returns:
            Dict with success status
        """
        entry_id = entry.get('id', 'unknown')
        title = entry.get('title', 'No title')
        content = entry.get('content', entry.get('text', ''))[:200]
        source = entry.get('source', 'Unknown source')
        url = entry.get('url', entry.get('link', '#'))
        score = entry.get('score', entry.get('trending_score', 0))

        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{title}*\n{content}..."
                }
            },
            {
                "type": "context",
                "elements": [
                    {"type": "mrkdwn", "text": f"*Source:* {source} | *Score:* {score:.2f}"}
                ]
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "emoji": True, "text": ":+1: Like"},
                        "style": "primary",
                        "action_id": f"rss_like_{entry_id}"
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "emoji": True, "text": ":-1: Skip"},
                        "style": "danger",
                        "action_id": f"rss_dislike_{entry_id}"
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View Article"},
                        "url": url
                    }
                ]
            }
        ]

        return self.send_message(channel, f"RSS: {title}", blocks)

    def send_task_notification(self, channel: str, task: Dict, action: str = "created") -> Dict:
        """Send task notification to Slack

        Args:
            channel: Channel to send to
            task: Task dict
            action: Action type (created, updated, completed)

        Returns:
            Dict with success status
        """
        action_emoji = {
            'created': ':new:',
            'updated': ':pencil2:',
            'completed': ':white_check_mark:',
            'blocked': ':no_entry:'
        }.get(action, ':information_source:')

        priority_emoji = {
            'high': ':red_circle:',
            'medium': ':large_yellow_circle:',
            'low': ':white_circle:'
        }.get(task.get('priority', 'medium'), ':white_circle:')

        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{action_emoji} *Task {action.title()}*\n{priority_emoji} {task.get('title', 'Untitled')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Status:*\n{task.get('status', 'pending')}"},
                    {"type": "mrkdwn", "text": f"*Due:*\n{task.get('due_date', 'Not set')}"}
                ]
            }
        ]

        if task.get('description'):
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Description:*\n{task['description'][:200]}"}
            })

        return self.send_message(channel, f"Task {action}: {task.get('title')}", blocks)

    # ==================== CALLBACK SETTERS ====================

    def set_task_create_callback(self, callback: Callable):
        """Set callback for task creation"""
        self._on_task_create = callback

    def set_rss_rating_callback(self, callback: Callable):
        """Set callback for RSS rating"""
        self._on_rss_rating = callback

    def set_get_tasks_callback(self, callback: Callable):
        """Set callback for getting tasks"""
        self._get_tasks = callback

    def set_get_rss_items_callback(self, callback: Callable):
        """Set callback for getting RSS items"""
        self._get_rss_items = callback

    def set_command_callback(self, callback: Callable):
        """Set callback for universal command handling"""
        self._on_command = callback
