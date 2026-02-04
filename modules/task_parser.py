"""
Task Parser Module
Uses LLM to extract task data from free-form text

Supports:
- OpenAI GPT-4o-mini for task extraction
- Anthropic Claude as fallback
- Regex-based fallback when no LLM available
"""

import json
import logging
import os
import re
from datetime import datetime, timedelta
from typing import Dict, Optional

logger = logging.getLogger(__name__)


TASK_EXTRACTION_PROMPT = """Extract task information from the following message.
Return a JSON object with these fields:
- title: A clear, concise task title (required, max 100 chars)
- description: Additional details or context (optional)
- priority: "high", "medium", or "low" (default: medium)
- due_date: ISO format date if mentioned (optional, e.g., "2025-02-05")
- assignee: Person's name if mentioned (optional)
- tags: List of relevant tags (optional, max 5)

Examples of due date extraction:
- "by tomorrow" → tomorrow's date
- "next week" → 7 days from now
- "by Friday" → next Friday's date
- "urgent" or "asap" → today's date

Message: {message}

Return ONLY valid JSON, no explanation or markdown. If the message doesn't contain
task-like content, return: {{"error": "No task found"}}"""


class TaskParser:
    """Parse free-form text into structured task data using LLM"""

    def __init__(self, openai_key: str = None, anthropic_key: str = None):
        """Initialize task parser with AI clients

        Args:
            openai_key: OpenAI API key (preferred)
            anthropic_key: Anthropic API key (fallback)
        """
        self.openai_client = None
        self.anthropic_client = None

        # Try to initialize OpenAI
        openai_key = openai_key or os.getenv('OPENAI_API_KEY')
        if openai_key:
            try:
                import openai
                self.openai_client = openai.OpenAI(api_key=openai_key)
                logger.info("Task parser initialized with OpenAI")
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
                logger.info("Task parser initialized with Anthropic")
            except ImportError:
                logger.warning("Anthropic package not installed")
            except Exception as e:
                logger.warning(f"Anthropic init failed: {e}")

        if not self.openai_client and not self.anthropic_client:
            logger.warning("No LLM available, using fallback regex parsing")

    def parse_task(self, message: str, source: str = "manual") -> Dict:
        """Extract task data from free-form message

        Args:
            message: The text to parse
            source: Source of the task (slack, manual, etc.)

        Returns:
            Dict with 'success' and 'task' or 'error'
        """
        if not message or not message.strip():
            return {'success': False, 'error': 'Empty message'}

        message = message.strip()

        try:
            prompt = TASK_EXTRACTION_PROMPT.format(message=message)

            result = None

            # Try OpenAI first
            if self.openai_client:
                try:
                    response = self.openai_client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=500,
                        temperature=0.3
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

            # Use LLM result or fallback to regex
            if result:
                # Clean up potential markdown code blocks
                if result.startswith('```'):
                    result = re.sub(r'^```(?:json)?\n?', '', result)
                    result = re.sub(r'\n?```$', '', result)

                try:
                    task_data = json.loads(result)

                    if 'error' in task_data:
                        return {'success': False, 'error': task_data['error']}

                    # Normalize and validate
                    task_data = self._normalize_task(task_data, source)
                    return {'success': True, 'task': task_data}

                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse LLM JSON: {e}")
                    # Fall through to regex fallback

            # Regex fallback
            return self._fallback_parse(message, source)

        except Exception as e:
            logger.error(f"Error parsing task: {e}")
            return {'success': False, 'error': str(e)}

    def _normalize_task(self, task_data: Dict, source: str) -> Dict:
        """Normalize and validate task data"""
        # Ensure required fields
        if 'title' not in task_data or not task_data['title']:
            task_data['title'] = 'Untitled Task'

        # Truncate title if needed
        task_data['title'] = task_data['title'][:100]

        # Set defaults
        task_data.setdefault('priority', 'medium')
        task_data.setdefault('status', 'pending')
        task_data.setdefault('source', source)
        task_data.setdefault('created_at', datetime.now().isoformat())

        # Validate priority
        if task_data['priority'] not in ['high', 'medium', 'low']:
            task_data['priority'] = 'medium'

        # Validate due_date format
        if task_data.get('due_date'):
            try:
                # Try to parse the date
                if isinstance(task_data['due_date'], str):
                    datetime.fromisoformat(task_data['due_date'].replace('Z', '+00:00'))
            except ValueError:
                # Invalid date, remove it
                task_data['due_date'] = None

        # Ensure tags is a list
        if task_data.get('tags'):
            if isinstance(task_data['tags'], str):
                task_data['tags'] = [task_data['tags']]
            task_data['tags'] = task_data['tags'][:5]  # Max 5 tags
        else:
            task_data['tags'] = []

        return task_data

    def _fallback_parse(self, message: str, source: str) -> Dict:
        """Simple regex-based fallback parsing

        Args:
            message: The text to parse
            source: Source of the task

        Returns:
            Dict with parsed task data
        """
        # Extract potential due dates
        due_date = None
        message_lower = message.lower()

        # Date patterns
        date_patterns = [
            (r'by (\d{4}-\d{2}-\d{2})', lambda m: m.group(1)),
            (r'due[:\s]+(\d{4}-\d{2}-\d{2})', lambda m: m.group(1)),
            (r'deadline[:\s]+(\d{4}-\d{2}-\d{2})', lambda m: m.group(1)),
        ]

        for pattern, extractor in date_patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                due_date = extractor(match)
                break

        # Relative date patterns
        if not due_date:
            today = datetime.now()
            if 'today' in message_lower or 'asap' in message_lower:
                due_date = today.strftime('%Y-%m-%d')
            elif 'tomorrow' in message_lower:
                due_date = (today + timedelta(days=1)).strftime('%Y-%m-%d')
            elif 'next week' in message_lower:
                due_date = (today + timedelta(days=7)).strftime('%Y-%m-%d')

        # Extract priority
        priority = 'medium'
        if any(word in message_lower for word in ['urgent', 'asap', 'high priority', 'critical', 'wichtig']):
            priority = 'high'
        elif any(word in message_lower for word in ['low priority', 'whenever', 'not urgent', 'irgendwann']):
            priority = 'low'

        # Try to extract a cleaner title
        title = message

        # Remove common prefixes
        prefixes_to_remove = [
            r'^todo[:\s]+',
            r'^task[:\s]+',
            r'^aufgabe[:\s]+',
            r'^reminder[:\s]+',
        ]
        for prefix in prefixes_to_remove:
            title = re.sub(prefix, '', title, flags=re.IGNORECASE)

        # Truncate to first line or 100 chars
        title = title.split('\n')[0][:100].strip()

        # Description is the full message if it's longer than the title
        description = message if len(message) > len(title) + 10 else None

        return {
            'success': True,
            'task': {
                'title': title or 'Untitled Task',
                'description': description,
                'priority': priority,
                'due_date': due_date,
                'status': 'pending',
                'source': source,
                'tags': [],
                'created_at': datetime.now().isoformat()
            }
        }

    def parse_status_update(self, message: str) -> Dict:
        """Parse status update from message

        Args:
            message: Message like "done", "in progress", etc.

        Returns:
            Dict with 'success' and 'status' or 'error'
        """
        message_lower = message.lower().strip()

        status_map = {
            # Completed
            'done': 'completed',
            'complete': 'completed',
            'completed': 'completed',
            'finished': 'completed',
            'erledigt': 'completed',
            'fertig': 'completed',

            # In Progress
            'in progress': 'in_progress',
            'in-progress': 'in_progress',
            'working on': 'in_progress',
            'working': 'in_progress',
            'started': 'in_progress',
            'doing': 'in_progress',
            'in arbeit': 'in_progress',

            # Blocked
            'blocked': 'blocked',
            'stuck': 'blocked',
            'waiting': 'blocked',
            'on hold': 'blocked',
            'blockiert': 'blocked',

            # Pending
            'pending': 'pending',
            'todo': 'pending',
            'to do': 'pending',
            'not started': 'pending',
            'offen': 'pending'
        }

        for keyword, status in status_map.items():
            if keyword in message_lower:
                return {'success': True, 'status': status}

        return {'success': False, 'error': 'No status found in message'}

    def extract_task_id(self, message: str) -> Optional[str]:
        """Extract task ID from message if present

        Args:
            message: Message that might contain a task ID

        Returns:
            Task ID string or None
        """
        # Look for patterns like #123, task-123, TASK_abc123
        patterns = [
            r'#(\w+)',
            r'task[_-]?(\w+)',
            r'id[:\s]+(\w+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1)

        return None
