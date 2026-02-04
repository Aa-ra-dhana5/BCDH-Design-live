#!/usr/bin/env python3
"""
Bryzant CMS - Slack Bot (Socket Mode)
Run this script to enable real-time Slack message handling.

Usage:
    python slack_bot.py

The bot will listen for messages and respond using the universal command parser.
Press Ctrl+C to stop.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Check for required packages
try:
    from slack_bolt import App
    from slack_bolt.adapter.socket_mode import SocketModeHandler
    from slack_sdk import WebClient
except ImportError:
    print("ERROR: Required packages not installed.")
    print("Run: pip install slack_bolt slack_sdk")
    sys.exit(1)

# Import our modules
from modules.slack_command_parser import SlackCommandParser
from modules.slack_action_router import SlackActionRouter
from modules.task_parser import TaskParser


class BryzantSlackBot:
    """Bryzant CMS Slack Bot with Socket Mode"""

    def __init__(self):
        """Initialize the bot"""
        self.bot_token = os.getenv('SLACK_BOT_TOKEN')
        self.app_token = os.getenv('SLACK_APP_TOKEN')
        self.signing_secret = os.getenv('SLACK_SIGNING_SECRET')

        if not self.bot_token:
            raise ValueError("SLACK_BOT_TOKEN not set in environment")
        if not self.app_token:
            raise ValueError("SLACK_APP_TOKEN not set in environment (required for Socket Mode)")

        # Initialize Slack app (explicitly use token, not OAuth)
        self.app = App(
            token=self.bot_token,
            signing_secret=self.signing_secret,
            # Disable OAuth to use direct token auth
            oauth_settings=None,
            oauth_flow=None
        )

        # Initialize parsers and routers
        self.command_parser = SlackCommandParser()
        self.action_router = SlackActionRouter(db_path=os.path.join('data', 'bryzant.db'))
        self.task_parser = TaskParser()

        # Register handlers
        self._register_handlers()

        logger.info("Bryzant Slack Bot initialized")

    def _register_handlers(self):
        """Register all event handlers"""

        # ==================== MESSAGE HANDLER ====================
        @self.app.event("message")
        def handle_message(event, say, client):
            """Handle incoming messages with LLM-powered command parsing"""
            # Ignore bot messages and message edits
            if event.get('subtype') in ['bot_message', 'message_changed', 'message_deleted']:
                return

            text = event.get('text', '')
            user = event.get('user')
            channel = event.get('channel')

            if not text or not text.strip():
                return

            logger.info(f"Message from {user} in {channel}: {text[:50]}...")

            # Check if message looks like a command or question
            command_indicators = [
                # Actions
                'task', 'todo', 'aufgabe', 'reminder', 'remind', 'assign', 'due', 'deadline',
                'rss', 'feed', 'article', 'news', 'subscribe',
                'schedule', 'post', 'publish', 'queue',
                'rewrite', 'summarize', 'generate',
                'analytics', 'stats', 'performance',
                'add', 'create', 'show', 'list', 'remove', 'delete', 'cancel', 'complete',
                'help', 'status', 'hilfe',
                'tomorrow', 'morgen', 'next week', 'today', 'friday', 'monday',
                'can you', 'kannst du', 'please', 'bitte', 'could you',
                # Questions about the system
                'what is', 'what are', 'what does', 'what can',
                'how do', 'how does', 'how can', 'how to',
                'where is', 'where are',
                'bryzant', 'cms', 'system', 'feature', 'this app'
            ]

            text_lower = text.lower()
            might_be_command = any(indicator in text_lower for indicator in command_indicators)

            if not might_be_command:
                logger.debug(f"Message doesn't look like a command, ignoring")
                return

            # Parse the command
            try:
                command = self.command_parser.parse_command(text)
                logger.info(f"Parsed: intent={command.get('intent')}, confidence={command.get('confidence')}")

                # If confidence is too low, don't respond
                if command.get('confidence', 0) < 0.3:
                    logger.debug("Low confidence, not responding")
                    return

                # If it's an unknown intent, don't respond (might just be chat)
                if command.get('intent') == 'unknown':
                    return

                # Route and execute the command
                result = self.action_router.route(command)

                # Send response
                if result.get('success'):
                    if result.get('blocks'):
                        say(blocks=result['blocks'], text=result.get('message', 'Done'))
                    else:
                        say(result.get('message', 'Done'))
                else:
                    error_msg = result.get('message', 'Something went wrong')
                    say(f":warning: {error_msg}")

            except Exception as e:
                logger.error(f"Error processing message: {e}")
                import traceback
                traceback.print_exc()

        # ==================== SLASH COMMANDS ====================
        @self.app.command("/todo")
        def handle_todo(ack, body, respond):
            """Handle /todo slash command"""
            ack()
            text = body.get('text', '').strip()
            user_id = body.get('user_id')

            if not text:
                respond({
                    "response_type": "ephemeral",
                    "text": "Usage: `/todo <task description>`\nExample: `/todo Review PR by tomorrow - high priority`"
                })
                return

            # Parse and create task
            command = self.command_parser.parse_command(f"Add task: {text}")
            command['intent'] = 'task'
            command['action'] = 'create'
            result = self.action_router.route(command)

            if result.get('success'):
                respond({
                    "response_type": "in_channel",
                    "blocks": result.get('blocks', []),
                    "text": result.get('message', 'Task created')
                })
            else:
                respond({
                    "response_type": "ephemeral",
                    "text": f"Error: {result.get('message', 'Could not create task')}"
                })

        @self.app.command("/status")
        def handle_status(ack, body, respond):
            """Handle /status slash command"""
            ack()
            command = {'intent': 'status', 'action': 'queue', 'parameters': {}}
            result = self.action_router.route(command)
            respond({
                "response_type": "ephemeral",
                "blocks": result.get('blocks', []),
                "text": result.get('message', 'Status')
            })

        @self.app.command("/rss")
        def handle_rss(ack, body, respond):
            """Handle /rss slash command"""
            ack()
            text = body.get('text', '').strip()

            if text.startswith('add '):
                url = text[4:].strip()
                command = {'intent': 'rss', 'action': 'add', 'parameters': {'url': url}}
            elif text.startswith('top'):
                count = 5
                if len(text) > 3:
                    try:
                        count = int(text[3:].strip())
                    except:
                        pass
                command = {'intent': 'rss', 'action': 'top', 'parameters': {'count': count}}
            else:
                command = {'intent': 'rss', 'action': 'list', 'parameters': {}}

            result = self.action_router.route(command)
            respond({
                "response_type": "ephemeral",
                "blocks": result.get('blocks', []),
                "text": result.get('message', 'RSS')
            })

        @self.app.command("/schedule")
        def handle_schedule(ack, body, respond):
            """Handle /schedule slash command"""
            ack()
            text = body.get('text', '').strip()

            if not text:
                command = {'intent': 'schedule', 'action': 'list', 'parameters': {}}
            else:
                command = self.command_parser.parse_command(f"Schedule: {text}")
                command['intent'] = 'schedule'

            result = self.action_router.route(command)
            respond({
                "response_type": "ephemeral",
                "blocks": result.get('blocks', []),
                "text": result.get('message', 'Schedule')
            })

        @self.app.command("/analytics")
        def handle_analytics(ack, body, respond):
            """Handle /analytics slash command"""
            ack()
            text = body.get('text', '').strip()
            days = 7
            if text.isdigit():
                days = int(text)

            command = {'intent': 'analytics', 'action': 'summary', 'parameters': {'days': days}}
            result = self.action_router.route(command)
            respond({
                "response_type": "ephemeral",
                "blocks": result.get('blocks', []),
                "text": result.get('message', 'Analytics')
            })

        @self.app.command("/help")
        def handle_help(ack, body, respond):
            """Handle /help slash command"""
            ack()
            command = {'intent': 'help', 'action': 'general', 'parameters': {}}
            result = self.action_router.route(command)
            respond({
                "response_type": "ephemeral",
                "blocks": result.get('blocks', []),
                "text": result.get('message', 'Help')
            })

        # ==================== REACTION HANDLER ====================
        @self.app.event("reaction_added")
        def handle_reaction(event, client):
            """Handle reactions for quick actions"""
            reaction = event.get('reaction')
            item = event.get('item', {})
            user = event.get('user')

            # Thumbs up/down for RSS rating
            if reaction in ['+1', '-1', 'thumbsup', 'thumbsdown']:
                logger.info(f"Reaction {reaction} from {user}")
                # Could implement RSS rating here

        # ==================== APP MENTION ====================
        @self.app.event("app_mention")
        def handle_mention(event, say):
            """Handle @mentions of the bot"""
            text = event.get('text', '')
            user = event.get('user')

            # Remove the mention from the text
            import re
            text = re.sub(r'<@[A-Z0-9]+>', '', text).strip()

            if not text:
                say(f"Hi <@{user}>! How can I help? Try asking me to:\n- Add a task\n- Show RSS feeds\n- Schedule a post\n- Show analytics")
                return

            # Process as command
            command = self.command_parser.parse_command(text)
            result = self.action_router.route(command)

            if result.get('blocks'):
                say(blocks=result['blocks'], text=result.get('message', 'Done'))
            else:
                say(result.get('message', 'Done'))

    def run(self):
        """Start the bot in Socket Mode"""
        print("\n" + "="*60)
        print("  Bryzant CMS - Slack Bot")
        print("="*60)
        print("\n  Starting Socket Mode connection...")
        print("  Bot is now listening for messages in Slack!")
        print("\n  Commands available:")
        print("    - Natural language in any channel (where bot is invited)")
        print("    - /todo <task>")
        print("    - /status")
        print("    - /rss [add <url> | top | list]")
        print("    - /schedule [<content>]")
        print("    - /analytics [days]")
        print("    - /help")
        print("\n  Press Ctrl+C to stop")
        print("="*60 + "\n")

        handler = SocketModeHandler(self.app, self.app_token)
        handler.start()


if __name__ == '__main__':
    try:
        bot = BryzantSlackBot()
        bot.run()
    except KeyboardInterrupt:
        print("\n\nBot stopped.")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
