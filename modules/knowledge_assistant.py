"""
Knowledge Assistant Module
Answers questions about Bryzant CMS using LLM with system knowledge context

Features:
- Loads system documentation as context
- Answers questions about features, usage, architecture
- Provides how-to guidance
- Explains what the system can do
"""

import logging
import os
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# System knowledge prompt
KNOWLEDGE_PROMPT = """You are the Bryzant CMS assistant. Answer questions about the system based on the knowledge provided below.

## System Knowledge
{knowledge}

## Guidelines
- Be concise but helpful
- If you don't know something specific, say so
- Suggest relevant Slack commands when applicable
- Use Slack formatting (bold with *, code with `)

## User Question
{question}

Provide a helpful, concise answer:"""


class KnowledgeAssistant:
    """Answer questions about Bryzant CMS"""

    def __init__(self, openai_key: str = None, anthropic_key: str = None):
        """Initialize knowledge assistant"""
        self.openai_client = None
        self.anthropic_client = None
        self.knowledge = self._load_knowledge()

        # Try OpenAI
        openai_key = openai_key or os.getenv('OPENAI_API_KEY')
        if openai_key:
            try:
                import openai
                self.openai_client = openai.OpenAI(api_key=openai_key)
                logger.info("Knowledge assistant initialized with OpenAI")
            except Exception as e:
                logger.warning(f"OpenAI init failed: {e}")

        # Try Anthropic as fallback
        anthropic_key = anthropic_key or os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key and not self.openai_client:
            try:
                import anthropic
                self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key)
                logger.info("Knowledge assistant initialized with Anthropic")
            except Exception as e:
                logger.warning(f"Anthropic init failed: {e}")

    def _load_knowledge(self) -> str:
        """Load system knowledge from documentation"""
        knowledge_paths = [
            os.path.join('docs', 'SYSTEM_KNOWLEDGE.md'),
            os.path.join('docs', 'SLACK_INTEGRATION_STRATEGY.md'),
        ]

        knowledge_parts = []
        for path in knowledge_paths:
            try:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Truncate if too long
                        if len(content) > 8000:
                            content = content[:8000] + "\n...[truncated]"
                        knowledge_parts.append(content)
            except Exception as e:
                logger.warning(f"Could not load {path}: {e}")

        if not knowledge_parts:
            return self._get_fallback_knowledge()

        return "\n\n---\n\n".join(knowledge_parts)

    def _get_fallback_knowledge(self) -> str:
        """Fallback knowledge if files not found"""
        return """
Bryzant CMS is a content management system with these features:
- Task management (create, list, complete tasks)
- RSS feed monitoring and curation
- Social media scheduling (LinkedIn, Twitter, Instagram)
- Content rewriting with AI
- Daily mood shorts video generation
- Slack integration for natural language commands

Slack Commands:
- "Add task..." or /todo - Create tasks
- "Show tasks" or /status - List tasks
- "Add RSS feed..." or /rss - Manage feeds
- "Schedule post..." or /schedule - Schedule content
- "Show analytics" or /analytics - View stats
- "Help" or /help - Show help

Web Interface runs at http://localhost:5050
"""

    def answer_question(self, question: str) -> Dict:
        """Answer a question about the system

        Args:
            question: User's question

        Returns:
            Dict with 'success', 'answer', and optionally 'blocks'
        """
        if not question or not question.strip():
            return {
                'success': False,
                'answer': "Please ask a question about Bryzant CMS."
            }

        prompt = KNOWLEDGE_PROMPT.format(
            knowledge=self.knowledge,
            question=question.strip()
        )

        answer = None

        # Try OpenAI
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=0.3
                )
                answer = response.choices[0].message.content.strip()
            except Exception as e:
                logger.warning(f"OpenAI failed: {e}")

        # Try Anthropic
        if not answer and self.anthropic_client:
            try:
                response = self.anthropic_client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=500,
                    messages=[{"role": "user", "content": prompt}]
                )
                answer = response.content[0].text.strip()
            except Exception as e:
                logger.warning(f"Anthropic failed: {e}")

        if not answer:
            return {
                'success': False,
                'answer': "Sorry, I couldn't process your question. Please try again."
            }

        # Format for Slack
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f":bulb: *About Bryzant CMS*\n\n{answer}"
                }
            }
        ]

        return {
            'success': True,
            'answer': answer,
            'blocks': blocks
        }

    def is_question_about_system(self, text: str) -> bool:
        """Check if text is a question about the CMS

        Args:
            text: User message

        Returns:
            True if likely a system question
        """
        text_lower = text.lower()

        # Question indicators
        question_words = ['what', 'how', 'where', 'when', 'why', 'can', 'does', 'is', 'are', 'which']
        has_question = any(text_lower.startswith(w) or f' {w} ' in text_lower for w in question_words)
        has_question_mark = '?' in text

        # System-related keywords
        system_keywords = [
            'bryzant', 'cms', 'system', 'feature', 'work', 'function',
            'api', 'endpoint', 'database', 'module', 'config',
            'slack', 'bot', 'command', 'integration',
            'rss', 'feed', 'task', 'schedule', 'post', 'content',
            'shorts', 'video', 'mood', 'render',
            'linkedin', 'twitter', 'instagram', 'metricool',
            'web', 'interface', 'page', 'url', 'route',
            'start', 'run', 'setup', 'install', 'configure',
            'this', 'app', 'application', 'tool', 'platform'
        ]
        has_system_keyword = any(kw in text_lower for kw in system_keywords)

        # Likely a system question if:
        # 1. Has question structure AND system keyword
        # 2. Explicitly asks about "this" or "bryzant"
        return (has_question or has_question_mark) and has_system_keyword


def is_system_question(text: str) -> bool:
    """Quick check if text is asking about the system"""
    text_lower = text.lower()

    patterns = [
        'what is', 'what are', 'what does', 'what can',
        'how do', 'how does', 'how can', 'how to',
        'where is', 'where are', 'where do',
        'can i', 'can you', 'can this', 'can the',
        'does this', 'does the', 'does bryzant',
        'is there', 'is this', 'is the',
        'tell me about', 'explain', 'describe',
        'show me how', 'help me'
    ]

    system_refs = [
        'bryzant', 'cms', 'system', 'app', 'this',
        'feature', 'function', 'module', 'api',
        'slack bot', 'web interface'
    ]

    has_pattern = any(p in text_lower for p in patterns)
    has_system_ref = any(s in text_lower for s in system_refs)

    return has_pattern and has_system_ref
