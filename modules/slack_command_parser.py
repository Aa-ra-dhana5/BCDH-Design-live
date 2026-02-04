"""
Slack Command Parser Module
Uses LLM to understand natural language commands and route to appropriate CMS actions

Supported Intents:
- task: Create, update, list, complete tasks
- rss: Add, remove, list feeds, show articles
- content: Rewrite, summarize content
- schedule: Schedule, cancel, list posts
- analytics: Show stats, reports
- status: System status, queue info
"""

import json
import logging
import os
import re
from datetime import datetime, timedelta
from typing import Dict, Optional, List

logger = logging.getLogger(__name__)

COMMAND_PARSE_PROMPT = """You are a command parser for Bryzant CMS. Parse the user's natural language message into a structured command.

Available intents and their parameters:

1. **question** - Questions about Bryzant CMS itself
   - action: answer
   - query: the user's question
   - Use this for: "What can this system do?", "How does the RSS feature work?", "What is Bryzant CMS?", "How do I schedule a post?", "What features are available?"

2. **task** - Task management (NOT for questions about the task feature - use "question" for that)
   - action: create, update, complete, delete, list, search
   - title: task title (for create)
   - description: task details
   - priority: high, medium, low
   - due_date: ISO date (YYYY-MM-DD)
   - assignee: person's name
   - task_id: for update/complete/delete
   - status: pending, in_progress, completed, blocked

2. **rss** - RSS feed management
   - action: add, remove, list, top, preferences
   - url: feed URL (for add)
   - feed_id: feed identifier (for remove)
   - count: number of items (for top, default 5)

3. **content** - Content processing
   - action: rewrite, summarize, generate
   - text: the content to process
   - platform: linkedin, twitter, instagram
   - tone: professional, casual, engaging
   - length: short, medium, long

4. **schedule** - Post scheduling
   - action: create, cancel, list, update
   - content: post content
   - time: ISO datetime or relative (tomorrow 9am)
   - platform: linkedin, twitter, all
   - post_id: for cancel/update

5. **analytics** - View statistics
   - action: summary, posts, engagement, trending
   - days: number of days to look back (default 7)
   - platform: specific platform or all

6. **shorts** - Daily mood shorts
   - action: today, generate, list, mood
   - days: for list (default 7)

7. **help** - Show help
   - topic: optional specific topic

8. **status** - System status
   - action: queue, health, feeds

Current date: {current_date}

User message: {message}

Return ONLY valid JSON with this structure:
{{
    "intent": "<intent>",
    "action": "<action>",
    "parameters": {{ ... }},
    "confidence": 0.0-1.0,
    "original_message": "<message>"
}}

If the message is unclear or not a command, return:
{{
    "intent": "unknown",
    "confidence": 0.0,
    "suggestion": "Did you mean...?"
}}

Examples:
- "Add TechCrunch RSS" -> {{"intent": "rss", "action": "add", "parameters": {{"url": "needs_url"}}, "confidence": 0.7}}
- "What tasks are due tomorrow?" -> {{"intent": "task", "action": "list", "parameters": {{"due_date": "2025-02-04"}}, "confidence": 0.9}}
- "Schedule for LinkedIn tomorrow: Hello world" -> {{"intent": "schedule", "action": "create", "parameters": {{"platform": "linkedin", "time": "2025-02-04T09:00:00", "content": "Hello world"}}, "confidence": 0.95}}
"""


class SlackCommandParser:
    """Parse natural language into structured CMS commands"""

    def __init__(self, openai_key: str = None, anthropic_key: str = None):
        """Initialize command parser with AI clients"""
        self.openai_client = None
        self.anthropic_client = None

        # Try to initialize OpenAI
        openai_key = openai_key or os.getenv('OPENAI_API_KEY')
        if openai_key:
            try:
                import openai
                self.openai_client = openai.OpenAI(api_key=openai_key)
                logger.info("Command parser initialized with OpenAI")
            except ImportError:
                logger.warning("OpenAI package not installed")
            except Exception as e:
                logger.warning(f"OpenAI init failed: {e}")

        # Try to initialize Anthropic as fallback
        anthropic_key = anthropic_key or os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key and not self.openai_client:
            try:
                import anthropic
                self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key)
                logger.info("Command parser initialized with Anthropic")
            except ImportError:
                logger.warning("Anthropic package not installed")
            except Exception as e:
                logger.warning(f"Anthropic init failed: {e}")

    def parse_command(self, message: str) -> Dict:
        """Parse natural language message into structured command

        Args:
            message: User's natural language message

        Returns:
            Dict with intent, action, parameters, confidence
        """
        if not message or not message.strip():
            return {
                'intent': 'unknown',
                'confidence': 0.0,
                'error': 'Empty message'
            }

        message = message.strip()
        current_date = datetime.now().strftime('%Y-%m-%d')
        prompt = COMMAND_PARSE_PROMPT.format(
            current_date=current_date,
            message=message
        )

        result = None

        # Try OpenAI first
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=0.2
                )
                result = response.choices[0].message.content.strip()
            except Exception as e:
                logger.warning(f"OpenAI parsing failed: {e}")

        # Fallback to Anthropic
        if not result and self.anthropic_client:
            try:
                response = self.anthropic_client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=500,
                    messages=[{"role": "user", "content": prompt}]
                )
                result = response.content[0].text.strip()
            except Exception as e:
                logger.warning(f"Anthropic parsing failed: {e}")

        # Parse the result
        if result:
            # Clean up potential markdown code blocks
            if result.startswith('```'):
                result = re.sub(r'^```(?:json)?\n?', '', result)
                result = re.sub(r'\n?```$', '', result)

            try:
                parsed = json.loads(result)
                parsed['original_message'] = message
                return self._normalize_command(parsed)
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse LLM JSON: {e}")

        # Fallback to keyword-based parsing
        return self._fallback_parse(message)

    def _normalize_command(self, command: Dict) -> Dict:
        """Normalize and validate parsed command"""
        intent = command.get('intent', 'unknown')
        action = command.get('action', '')
        params = command.get('parameters', {})

        # Fix relative dates in parameters
        if params.get('due_date'):
            params['due_date'] = self._resolve_date(params['due_date'])
        if params.get('time'):
            params['time'] = self._resolve_datetime(params['time'])

        # Ensure confidence is a float
        confidence = command.get('confidence', 0.5)
        if isinstance(confidence, str):
            try:
                confidence = float(confidence)
            except:
                confidence = 0.5

        return {
            'intent': intent,
            'action': action,
            'parameters': params,
            'confidence': min(1.0, max(0.0, confidence)),
            'original_message': command.get('original_message', '')
        }

    def _resolve_date(self, date_str: str) -> str:
        """Resolve relative date strings to ISO format"""
        if not date_str:
            return None

        date_str_lower = date_str.lower()
        today = datetime.now()

        # Already ISO format
        if re.match(r'\d{4}-\d{2}-\d{2}', date_str):
            return date_str

        # Relative dates
        if 'today' in date_str_lower:
            return today.strftime('%Y-%m-%d')
        if 'tomorrow' in date_str_lower:
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        if 'next week' in date_str_lower:
            return (today + timedelta(days=7)).strftime('%Y-%m-%d')

        # Weekday names
        weekdays = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
        for i, day in enumerate(weekdays):
            if day in date_str_lower:
                days_ahead = i - today.weekday()
                if days_ahead <= 0:
                    days_ahead += 7
                return (today + timedelta(days=days_ahead)).strftime('%Y-%m-%d')

        return date_str

    def _resolve_datetime(self, dt_str: str) -> str:
        """Resolve relative datetime strings to ISO format"""
        if not dt_str:
            return None

        # Already ISO format
        if re.match(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', dt_str):
            return dt_str

        # Parse date part
        date_part = self._resolve_date(dt_str)

        # Extract time if present
        time_match = re.search(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', dt_str.lower())
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2) or 0)
            ampm = time_match.group(3)

            if ampm == 'pm' and hour < 12:
                hour += 12
            elif ampm == 'am' and hour == 12:
                hour = 0

            return f"{date_part}T{hour:02d}:{minute:02d}:00"

        # Default to 9:00 AM
        return f"{date_part}T09:00:00"

    def _fallback_parse(self, message: str) -> Dict:
        """Simple keyword-based fallback parsing"""
        message_lower = message.lower()

        # Check for system questions first
        question_patterns = ['what is', 'what are', 'what does', 'what can', 'how do', 'how does',
                           'how can', 'how to', 'where is', 'can i', 'can this', 'does this',
                           'tell me about', 'explain', 'describe']
        system_refs = ['bryzant', 'cms', 'system', 'app', 'this', 'feature', 'function',
                      'module', 'api', 'slack bot', 'work', 'available']

        has_question = any(p in message_lower for p in question_patterns) or '?' in message
        has_system_ref = any(s in message_lower for s in system_refs)

        if has_question and has_system_ref:
            return {
                'intent': 'question',
                'action': 'answer',
                'parameters': {'query': message},
                'confidence': 0.8,
                'original_message': message
            }

        # Task keywords
        if any(word in message_lower for word in ['task', 'todo', 'aufgabe', 'reminder', 'remind']):
            if any(word in message_lower for word in ['list', 'show', 'what', 'due']):
                return {
                    'intent': 'task',
                    'action': 'list',
                    'parameters': {},
                    'confidence': 0.6,
                    'original_message': message
                }
            return {
                'intent': 'task',
                'action': 'create',
                'parameters': {'title': message},
                'confidence': 0.5,
                'original_message': message
            }

        # RSS keywords
        if any(word in message_lower for word in ['rss', 'feed', 'article', 'news']):
            if 'add' in message_lower or 'http' in message_lower:
                url_match = re.search(r'https?://[^\s]+', message)
                return {
                    'intent': 'rss',
                    'action': 'add',
                    'parameters': {'url': url_match.group(0) if url_match else 'needs_url'},
                    'confidence': 0.7 if url_match else 0.5,
                    'original_message': message
                }
            if any(word in message_lower for word in ['top', 'trending', 'best']):
                return {
                    'intent': 'rss',
                    'action': 'top',
                    'parameters': {'count': 5},
                    'confidence': 0.7,
                    'original_message': message
                }
            return {
                'intent': 'rss',
                'action': 'list',
                'parameters': {},
                'confidence': 0.6,
                'original_message': message
            }

        # Schedule keywords
        if any(word in message_lower for word in ['schedule', 'post', 'publish']):
            return {
                'intent': 'schedule',
                'action': 'list' if 'list' in message_lower or 'queue' in message_lower else 'create',
                'parameters': {},
                'confidence': 0.5,
                'original_message': message
            }

        # Analytics keywords
        if any(word in message_lower for word in ['analytics', 'stats', 'performance', 'engagement']):
            return {
                'intent': 'analytics',
                'action': 'summary',
                'parameters': {'days': 7},
                'confidence': 0.7,
                'original_message': message
            }

        # Help keywords
        if any(word in message_lower for word in ['help', 'hilfe', 'how', 'what can']):
            return {
                'intent': 'help',
                'action': 'general',
                'parameters': {},
                'confidence': 0.8,
                'original_message': message
            }

        return {
            'intent': 'unknown',
            'confidence': 0.0,
            'original_message': message,
            'suggestion': 'Try: "Add a task", "Show RSS feeds", "Schedule a post", or "Show analytics"'
        }


# Quick intent checkers for use in slack_client
def is_task_intent(message: str) -> bool:
    """Quick check if message might be task-related"""
    keywords = ['task', 'todo', 'aufgabe', 'reminder', 'remind', 'due', 'deadline', 'assign']
    return any(kw in message.lower() for kw in keywords)


def is_rss_intent(message: str) -> bool:
    """Quick check if message might be RSS-related"""
    keywords = ['rss', 'feed', 'article', 'news', 'subscribe', 'unsubscribe']
    return any(kw in message.lower() for kw in keywords)


def is_schedule_intent(message: str) -> bool:
    """Quick check if message might be scheduling-related"""
    keywords = ['schedule', 'post', 'publish', 'queue', 'draft']
    return any(kw in message.lower() for kw in keywords)


def is_analytics_intent(message: str) -> bool:
    """Quick check if message might be analytics-related"""
    keywords = ['analytics', 'stats', 'performance', 'engagement', 'metrics']
    return any(kw in message.lower() for kw in keywords)
