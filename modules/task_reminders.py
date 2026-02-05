"""
Task Reminder Module
Sends Slack notifications for upcoming and overdue tasks

Features:
- Morning digest of today's tasks
- Overdue task alerts
- Configurable reminder times
- Slack integration
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

from modules.database import Database

# Check if slack_sdk is available
try:
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False
    logger.warning("slack_sdk not installed. Run: pip install slack_sdk")


class TaskReminders:
    """Send task reminders via Slack"""

    def __init__(
        self,
        db_path: str = None,
        slack_token: str = None,
        default_channel: str = None
    ):
        """Initialize task reminders

        Args:
            db_path: Path to SQLite database
            slack_token: Slack Bot Token
            default_channel: Default channel for notifications
        """
        self.db_path = db_path or 'env:DATABASE_URL'
        self.db = Database(self.db_path)
        self.db.initialize()
        self.slack_token = slack_token or os.getenv('SLACK_BOT_TOKEN')
        self.default_channel = default_channel or os.getenv('SLACK_TASK_CHANNEL', 'general')

        self.slack_client = None
        if SLACK_AVAILABLE and self.slack_token:
            self.slack_client = WebClient(token=self.slack_token)
            logger.info("Task reminders initialized with Slack")
        else:
            logger.warning("Slack not available for task reminders")

    def _is_postgres(self) -> bool:
        return getattr(self.db, "backend", "") == "postgres"

    def _get_db_connection(self):
        """Get database connection"""
        return self.db.connection

    def get_tasks_due_today(self) -> List[Dict]:
        """Get all tasks due today"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        today = datetime.now().strftime('%Y-%m-%d')

        cursor.execute('''
            SELECT * FROM tasks
            WHERE due_date = %s AND status NOT IN ('completed', 'cancelled')
            ORDER BY
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''' if self._is_postgres() else '''
            SELECT * FROM tasks
            WHERE due_date = ? AND status NOT IN ('completed', 'cancelled')
            ORDER BY
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''', (today,))

        tasks = [dict(row) for row in cursor.fetchall()]
        return tasks

    def get_overdue_tasks(self) -> List[Dict]:
        """Get all overdue tasks"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        today = datetime.now().strftime('%Y-%m-%d')

        cursor.execute('''
            SELECT * FROM tasks
            WHERE due_date < %s AND status NOT IN ('completed', 'cancelled')
            ORDER BY due_date ASC,
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''' if self._is_postgres() else '''
            SELECT * FROM tasks
            WHERE due_date < ? AND status NOT IN ('completed', 'cancelled')
            ORDER BY due_date ASC,
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''', (today,))

        tasks = [dict(row) for row in cursor.fetchall()]
        return tasks

    def get_upcoming_tasks(self, days: int = 7) -> List[Dict]:
        """Get tasks due in the next N days"""
        conn = self._get_db_connection()
        cursor = conn.cursor()

        today = datetime.now().strftime('%Y-%m-%d')
        future = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')

        cursor.execute('''
            SELECT * FROM tasks
            WHERE due_date > %s AND due_date <= %s AND status NOT IN ('completed', 'cancelled')
            ORDER BY due_date ASC,
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''' if self._is_postgres() else '''
            SELECT * FROM tasks
            WHERE due_date > ? AND due_date <= ? AND status NOT IN ('completed', 'cancelled')
            ORDER BY due_date ASC,
                CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END
        ''', (today, future))

        tasks = [dict(row) for row in cursor.fetchall()]
        return tasks

    def _find_channel(self, channel_name: str = None) -> Optional[str]:
        """Find channel ID by name or return a channel the bot is in"""
        if not self.slack_client:
            return None

        try:
            result = self.slack_client.conversations_list(types='public_channel,private_channel')
            channels = result['channels']

            # Try to find the specified channel
            if channel_name:
                for ch in channels:
                    if ch['name'] == channel_name.lstrip('#'):
                        if ch.get('is_member'):
                            return ch['id']
                        # Try to join the channel
                        try:
                            self.slack_client.conversations_join(channel=ch['id'])
                            return ch['id']
                        except SlackApiError:
                            pass

            # Fall back to any channel the bot is a member of
            for ch in channels:
                if ch.get('is_member'):
                    return ch['id']

            return None

        except SlackApiError as e:
            logger.error(f"Error finding channel: {e}")
            return None

    def send_morning_digest(self, channel: str = None) -> Dict:
        """Send morning task digest to Slack

        Args:
            channel: Channel name or ID (uses default if not specified)

        Returns:
            Dict with success status
        """
        if not self.slack_client:
            return {'success': False, 'error': 'Slack not configured'}

        channel_id = self._find_channel(channel or self.default_channel)
        if not channel_id:
            return {'success': False, 'error': 'No channel available'}

        # Get tasks
        overdue = self.get_overdue_tasks()
        today = self.get_tasks_due_today()
        upcoming = self.get_upcoming_tasks(days=3)

        # Build message blocks
        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "Good Morning! Here's your task digest"}
            }
        ]

        # Overdue tasks
        if overdue:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":warning: *{len(overdue)} Overdue Task{'s' if len(overdue) > 1 else ''}*"
                }
            })
            for task in overdue[:5]:
                priority_emoji = ':red_circle:' if task.get('priority') == 'high' else ':large_yellow_circle:'
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{priority_emoji} *{task['title']}*\nDue: {task.get('due_date', 'N/A')} | Assigned: {task.get('assignee', 'Unassigned')}"
                    }
                })
            blocks.append({"type": "divider"})

        # Today's tasks
        if today:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":calendar: *{len(today)} Task{'s' if len(today) > 1 else ''} Due Today*"
                }
            })
            for task in today[:5]:
                priority_emoji = {
                    'high': ':red_circle:',
                    'medium': ':large_yellow_circle:',
                    'low': ':white_circle:'
                }.get(task.get('priority', 'medium'), ':white_circle:')

                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{priority_emoji} *{task['title']}*\nAssigned: {task.get('assignee', 'Unassigned')}"
                    }
                })
            blocks.append({"type": "divider"})

        # Upcoming tasks
        if upcoming:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":soon: *{len(upcoming)} Task{'s' if len(upcoming) > 1 else ''} Coming Up*"
                }
            })
            for task in upcoming[:3]:
                blocks.append({
                    "type": "context",
                    "elements": [
                        {"type": "mrkdwn", "text": f"*{task['title']}* - Due: {task.get('due_date', 'N/A')}"}
                    ]
                })

        # No tasks message
        if not overdue and not today and not upcoming:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": ":white_check_mark: No pending tasks! Enjoy your day."
                }
            })

        # Send message
        try:
            response = self.slack_client.chat_postMessage(
                channel=channel_id,
                text="Good morning! Here's your task digest.",
                blocks=blocks
            )
            logger.info(f"Morning digest sent to {channel_id}")
            return {'success': True, 'channel': channel_id, 'ts': response['ts']}

        except SlackApiError as e:
            logger.error(f"Error sending morning digest: {e}")
            return {'success': False, 'error': str(e)}

    def send_task_reminder(self, task_id: int, channel: str = None) -> Dict:
        """Send reminder for a specific task

        Args:
            task_id: Task ID to remind about
            channel: Channel to send to

        Returns:
            Dict with success status
        """
        if not self.slack_client:
            return {'success': False, 'error': 'Slack not configured'}

        # Get the task
        conn = self._get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM tasks WHERE id = %s' if self._is_postgres() else 'SELECT * FROM tasks WHERE id = ?',
            (task_id,)
        )
        row = cursor.fetchone()

        if not row:
            return {'success': False, 'error': 'Task not found'}

        task = dict(row)

        channel_id = self._find_channel(channel or self.default_channel)
        if not channel_id:
            return {'success': False, 'error': 'No channel available'}

        # Build reminder message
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
                    "text": f":bell: *Task Reminder*\n{priority_emoji} *{task['title']}*"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Due:* {task.get('due_date', 'Not set')}"},
                    {"type": "mrkdwn", "text": f"*Assigned:* {task.get('assignee', 'Unassigned')}"},
                    {"type": "mrkdwn", "text": f"*Status:* {task.get('status', 'pending')}"},
                    {"type": "mrkdwn", "text": f"*Priority:* {task.get('priority', 'medium')}"}
                ]
            }
        ]

        if task.get('description'):
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Description:*\n{task['description'][:300]}"}
            })

        try:
            response = self.slack_client.chat_postMessage(
                channel=channel_id,
                text=f"Reminder: {task['title']}",
                blocks=blocks
            )
            logger.info(f"Reminder sent for task {task_id}")
            return {'success': True, 'channel': channel_id, 'ts': response['ts']}

        except SlackApiError as e:
            logger.error(f"Error sending task reminder: {e}")
            return {'success': False, 'error': str(e)}

    def check_and_send_reminders(self) -> Dict:
        """Check for tasks needing reminders and send them

        This should be called periodically (e.g., by a scheduler)

        Returns:
            Dict with results
        """
        results = {
            'overdue_notified': 0,
            'today_notified': 0,
            'errors': []
        }

        if not self.slack_client:
            return {'success': False, 'error': 'Slack not configured'}

        # Send reminders for high-priority overdue tasks
        overdue = self.get_overdue_tasks()
        for task in overdue:
            if task.get('priority') == 'high':
                result = self.send_task_reminder(task['id'])
                if result.get('success'):
                    results['overdue_notified'] += 1
                else:
                    results['errors'].append(f"Task {task['id']}: {result.get('error')}")

        # Send reminders for today's high-priority tasks
        today = self.get_tasks_due_today()
        for task in today:
            if task.get('priority') == 'high':
                result = self.send_task_reminder(task['id'])
                if result.get('success'):
                    results['today_notified'] += 1
                else:
                    results['errors'].append(f"Task {task['id']}: {result.get('error')}")

        results['success'] = True
        return results


# CLI interface for testing
if __name__ == '__main__':
    import sys

    reminders = TaskReminders()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == 'digest':
            result = reminders.send_morning_digest()
            print(f"Morning digest: {result}")

        elif command == 'remind' and len(sys.argv) > 2:
            task_id = int(sys.argv[2])
            result = reminders.send_task_reminder(task_id)
            print(f"Reminder: {result}")

        elif command == 'check':
            result = reminders.check_and_send_reminders()
            print(f"Check results: {result}")

        elif command == 'today':
            tasks = reminders.get_tasks_due_today()
            print(f"Tasks due today: {len(tasks)}")
            for t in tasks:
                print(f"  - {t['title']} ({t.get('priority', 'medium')})")

        elif command == 'overdue':
            tasks = reminders.get_overdue_tasks()
            print(f"Overdue tasks: {len(tasks)}")
            for t in tasks:
                print(f"  - {t['title']} (due: {t.get('due_date')})")

        else:
            print("Usage: python task_reminders.py [digest|remind <id>|check|today|overdue]")
    else:
        print("Usage: python task_reminders.py [digest|remind <id>|check|today|overdue]")
