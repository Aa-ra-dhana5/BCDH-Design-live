"""
Content Processor Module
Handles AI-powered content rewriting and optimization for LinkedIn
Optimized for professional business-style posts with image support
"""

import logging
import re
from typing import Dict, List, Optional
import anthropic
import openai

logger = logging.getLogger(__name__)

# Optimized LinkedIn Business Prompt
LINKEDIN_BUSINESS_PROMPT = """You are an expert LinkedIn content strategist and professional copywriter. Transform the following content into a highly engaging LinkedIn post that drives engagement and establishes thought leadership.

ORIGINAL CONTENT:
{content}

SOURCE: {source}
{url_info}

STRICT REQUIREMENTS:

1. HOOK (First 2 lines - CRITICAL for mobile preview):
   - Start with a powerful, attention-grabbing statement or provocative question
   - Use pattern interrupts: numbers, bold claims, or counterintuitive insights
   - NO emojis in the first line
   - Make readers STOP scrolling

2. STRUCTURE (Easy to scan):
   - Short paragraphs (2-3 sentences max)
   - Use line breaks between paragraphs for readability
   - Include 1-2 relevant statistics or specific examples if possible
   - Build a narrative arc: Hook -> Context -> Insight -> Value -> CTA

3. VALUE & INSIGHTS:
   - Extract the KEY business insight or lesson
   - Add YOUR perspective/commentary (write as if you're a thought leader)
   - Connect to broader industry trends
   - Make it actionable - what can readers DO with this information?

4. TONE & STYLE:
   - Professional yet conversational (not corporate jargon)
   - Confident and authoritative
   - Write in first person where appropriate ("I've noticed...", "Here's what I think...")
   - Avoid buzzwords like "synergy", "leverage", "paradigm shift"

5. ENGAGEMENT DRIVERS:
   - End with a thought-provoking question or clear call-to-action
   - Invite discussion ("What's your experience with this?", "Do you agree?")
   - Create FOMO or urgency where appropriate

6. FORMAT:
   - Target length: 150-250 words (optimal for LinkedIn engagement)
   - NO hashtags (they will be added separately)
   - NO emojis except sparingly for emphasis (max 2-3 total)
   - NO "Read more:" or "Source:" links in the text

7. DO NOT:
   - Start with "I just read..." or "This article says..."
   - Use generic phrases like "In today's fast-paced world..."
   - Copy the original text verbatim
   - Include meta-commentary about the post itself
   - Use more than one question in the hook

OUTPUT: Write ONLY the LinkedIn post. No explanations, no formatting notes, no hashtags."""


HASHTAG_GENERATION_PROMPT = """Based on this LinkedIn post, generate exactly {count} highly relevant hashtags.

POST:
{content}

RULES:
- Mix popular hashtags (high reach) with niche ones (high relevance)
- Include 1-2 industry-specific hashtags
- No generic hashtags like #Success or #Motivation
- Format: #HashtagName (CamelCase)
- Prioritize hashtags that decision-makers and professionals follow

OUTPUT: Return ONLY the hashtags, space-separated, nothing else."""


class ContentProcessor:
    """Process and rewrite content for LinkedIn with professional business style"""

    def __init__(self, config: dict, openai_key: Optional[str] = None, anthropic_key: Optional[str] = None):
        """Initialize content processor"""
        self.config = config

        # Initialize AI clients
        self.openai_client = None
        self.anthropic_client = None

        if openai_key:
            self.openai_client = openai.OpenAI(api_key=openai_key)
            logger.info("OpenAI client initialized")

        if anthropic_key:
            self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key)
            logger.info("Anthropic client initialized")

        if not self.openai_client and not self.anthropic_client:
            logger.warning("No AI client initialized - falling back to template-based rewriting")

    def rewrite_for_linkedin(self, content_item: Dict, adjustments: str = None, previous_version: str = None) -> Dict:
        """Rewrite content for LinkedIn format with professional business style

        Args:
            content_item: Original content to rewrite
            adjustments: Optional user instructions for adjusting the output
            previous_version: Optional previous AI output to refine
        """
        original_text = content_item.get('text', content_item.get('content', ''))
        source = content_item.get('source', 'Unknown')
        url = content_item.get('url', '')
        image_url = content_item.get('image_url', None)

        # Prefer OpenAI (ChatGPT) for LinkedIn posts as requested
        if self.openai_client:
            rewritten = self._rewrite_with_chatgpt(original_text, source, url, adjustments, previous_version)
        elif self.anthropic_client:
            rewritten = self._rewrite_with_claude(original_text, source, url, adjustments, previous_version)
        else:
            rewritten = self._rewrite_with_templates(content_item)

        # Generate smart hashtags if configured
        if self.config.get('add_hashtags', True):
            hashtags = self._generate_smart_hashtags(rewritten)
            if hashtags:
                rewritten = f"{rewritten}\n\n{hashtags}"

        # Add source credit if configured (subtle, professional way)
        if self.config.get('add_source_credit', False) and url:
            rewritten = f"{rewritten}\n\n---\nSource: {url}"

        return {
            'content': rewritten,
            'original_text': original_text,
            'source': source,
            'image_url': image_url,  # Preserve image URL for posting
            'id': content_item.get('id', '')
        }

    def _rewrite_with_chatgpt(self, text: str, source: str, url: str, adjustments: str = None, previous_version: str = None) -> str:
        """Rewrite content using ChatGPT (GPT-4o) with optimized business prompt"""
        try:
            url_info = f"ORIGINAL URL: {url}" if url else "NO URL PROVIDED"

            # Build the prompt based on whether we're adjusting or creating fresh
            if adjustments and previous_version:
                # Adjustment mode - refine the previous version
                prompt = f"""You are a LinkedIn content expert. The user wants you to ADJUST their LinkedIn post.

ORIGINAL CONTENT (for reference):
{text}

PREVIOUS AI-GENERATED VERSION:
{previous_version}

USER'S ADJUSTMENT REQUEST:
{adjustments}

INSTRUCTIONS:
- Apply the user's requested changes to the previous version
- Keep the overall structure and message intact unless the user asks to change it
- Maintain professional LinkedIn style
- Output ONLY the revised LinkedIn post, no explanations

OUTPUT: Write ONLY the adjusted LinkedIn post."""
            else:
                # Initial generation
                prompt = LINKEDIN_BUSINESS_PROMPT.format(
                    content=text,
                    source=source,
                    url_info=url_info
                )

            response = self.openai_client.chat.completions.create(
                model="gpt-4o",  # Using GPT-4o for best quality
                messages=[
                    {
                        "role": "system",
                        "content": "You are a LinkedIn content expert who creates viral, professional posts that drive engagement and establish thought leadership. You write in a confident, authoritative voice. When adjusting content, follow user instructions precisely."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=800,
                temperature=0.8 if not adjustments else 0.6,  # Lower temperature for adjustments
                presence_penalty=0.3,
                frequency_penalty=0.3
            )

            result = response.choices[0].message.content.strip()

            # Clean up any unwanted artifacts
            result = self._clean_output(result)

            return result

        except Exception as e:
            logger.error(f"Error rewriting with ChatGPT: {e}")
            if self.anthropic_client:
                return self._rewrite_with_claude(text, source, url, adjustments, previous_version)
            return self._rewrite_with_templates({'text': text, 'source': source})

    def _rewrite_with_claude(self, text: str, source: str, url: str, adjustments: str = None, previous_version: str = None) -> str:
        """Rewrite content using Claude with optimized business prompt"""
        try:
            url_info = f"ORIGINAL URL: {url}" if url else "NO URL PROVIDED"

            # Build the prompt based on whether we're adjusting or creating fresh
            if adjustments and previous_version:
                # Adjustment mode - refine the previous version
                prompt = f"""You are a LinkedIn content expert. The user wants you to ADJUST their LinkedIn post.

ORIGINAL CONTENT (for reference):
{text}

PREVIOUS AI-GENERATED VERSION:
{previous_version}

USER'S ADJUSTMENT REQUEST:
{adjustments}

INSTRUCTIONS:
- Apply the user's requested changes to the previous version
- Keep the overall structure and message intact unless the user asks to change it
- Maintain professional LinkedIn style
- Output ONLY the revised LinkedIn post, no explanations

OUTPUT: Write ONLY the adjusted LinkedIn post."""
            else:
                # Initial generation
                prompt = LINKEDIN_BUSINESS_PROMPT.format(
                    content=text,
                    source=source,
                    url_info=url_info
                )

            message = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )

            result = message.content[0].text.strip()
            result = self._clean_output(result)

            return result

        except Exception as e:
            logger.error(f"Error rewriting with Claude: {e}")
            return self._rewrite_with_templates({'text': text, 'source': source})

    def _rewrite_with_templates(self, content_item: Dict) -> str:
        """Fallback: Rewrite using professional templates"""
        text = content_item.get('text', content_item.get('content', ''))

        # Clean up Twitter/social media specific elements
        text = re.sub(r'@\w+', '', text)  # Remove mentions
        text = re.sub(r'#(\w+)', r'\1', text)  # Remove hashtag symbols
        text = re.sub(r'RT\s*:', '', text)  # Remove retweet markers
        text = ' '.join(text.split())  # Clean whitespace

        # Professional LinkedIn templates
        templates = [
            f"""Something caught my attention today.

{text}

This is exactly the kind of insight that separates good strategies from great ones.

The question isn't whether this matters - it's how quickly you can adapt.

What's your take?""",

            f"""Let's talk about something important.

{text}

Here's the thing most people miss:

It's not about having all the answers. It's about asking better questions and being willing to challenge assumptions.

I'd love to hear your perspective on this.""",

            f"""This stopped me in my tracks.

{text}

Why does this matter?

Because the companies that pay attention to these signals are the ones that stay ahead.

Are you seeing similar patterns in your industry?""",

            f"""A thought worth considering:

{text}

The most successful professionals I know have one thing in common - they're constantly learning and adapting.

What would you add to this?"""
        ]

        import random
        return random.choice(templates)

    def _generate_smart_hashtags(self, content: str) -> str:
        """Generate relevant hashtags using AI or smart fallback"""
        max_tags = min(self.config.get('max_hashtags', 5), 5)

        # Try AI-powered hashtag generation
        if self.openai_client:
            try:
                prompt = HASHTAG_GENERATION_PROMPT.format(
                    count=max_tags,
                    content=content[:500]  # Limit content length
                )

                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",  # Faster model for hashtags
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=100,
                    temperature=0.5
                )

                hashtags = response.choices[0].message.content.strip()
                # Validate hashtags format
                if hashtags and all(tag.startswith('#') for tag in hashtags.split()):
                    return hashtags

            except Exception as e:
                logger.warning(f"AI hashtag generation failed: {e}")

        # Smart fallback: context-aware hashtags
        return self._generate_contextual_hashtags(content, max_tags)

    def _generate_contextual_hashtags(self, content: str, count: int) -> str:
        """Generate contextually relevant hashtags based on content analysis"""
        content_lower = content.lower()

        # Category-based hashtag pools
        hashtag_pools = {
            'tech': ['#TechInnovation', '#DigitalTransformation', '#FutureTech', '#TechTrends', '#Innovation'],
            'ai': ['#ArtificialIntelligence', '#MachineLearning', '#AIStrategy', '#GenerativeAI', '#AIinBusiness'],
            'business': ['#BusinessStrategy', '#Entrepreneurship', '#BusinessGrowth', '#StartupLife', '#ScaleUp'],
            'leadership': ['#LeadershipDevelopment', '#ExecutiveInsights', '#ThoughtLeadership', '#ManagementTips'],
            'marketing': ['#DigitalMarketing', '#MarketingStrategy', '#BrandBuilding', '#ContentMarketing', '#GrowthMarketing'],
            'career': ['#CareerGrowth', '#ProfessionalDevelopment', '#CareerAdvice', '#WorkplaceCulture'],
            'data': ['#DataDriven', '#Analytics', '#DataScience', '#BusinessIntelligence'],
            'productivity': ['#Productivity', '#WorkSmarter', '#TimeManagement', '#Efficiency'],
        }

        # Detect relevant categories
        selected_hashtags = []

        # Tech/AI detection
        if any(word in content_lower for word in ['ai', 'artificial intelligence', 'machine learning', 'gpt', 'algorithm', 'automation']):
            selected_hashtags.extend(hashtag_pools['ai'][:2])
        elif any(word in content_lower for word in ['tech', 'software', 'digital', 'app', 'platform', 'cloud']):
            selected_hashtags.extend(hashtag_pools['tech'][:2])

        # Business detection
        if any(word in content_lower for word in ['business', 'company', 'startup', 'enterprise', 'revenue', 'growth']):
            selected_hashtags.extend(hashtag_pools['business'][:2])

        # Leadership detection
        if any(word in content_lower for word in ['leader', 'management', 'team', 'culture', 'executive']):
            selected_hashtags.extend(hashtag_pools['leadership'][:1])

        # Marketing detection
        if any(word in content_lower for word in ['marketing', 'brand', 'customer', 'audience', 'content']):
            selected_hashtags.extend(hashtag_pools['marketing'][:2])

        # Data detection
        if any(word in content_lower for word in ['data', 'analytics', 'metrics', 'insights', 'numbers']):
            selected_hashtags.extend(hashtag_pools['data'][:1])

        # Default professional hashtags if none detected
        if not selected_hashtags:
            selected_hashtags = ['#ProfessionalInsights', '#BusinessTips', '#IndustryTrends']

        # Deduplicate and limit
        unique_hashtags = list(dict.fromkeys(selected_hashtags))[:count]

        return ' '.join(unique_hashtags)

    def _clean_output(self, text: str) -> str:
        """Clean up AI output artifacts"""
        # Remove any markdown formatting
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)  # Bold
        text = re.sub(r'\*([^*]+)\*', r'\1', text)  # Italic

        # Remove any "Here's" or meta-commentary at the start
        meta_patterns = [
            r'^Here\'s the LinkedIn post[:\s]*\n*',
            r'^Here is the LinkedIn post[:\s]*\n*',
            r'^LinkedIn Post[:\s]*\n*',
            r'^\[Post\][:\s]*\n*',
        ]
        for pattern in meta_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)

        # Remove trailing hashtags if they were included despite instructions
        lines = text.strip().split('\n')
        cleaned_lines = []
        for line in lines:
            # Keep line if it's not just hashtags
            if not re.match(r'^[#\w\s]+$', line.strip()) or not line.strip().startswith('#'):
                cleaned_lines.append(line)
            elif not all(word.startswith('#') for word in line.strip().split()):
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines).strip()

    def check_content_safety(self, text: str) -> Dict:
        """Check if content is safe to post"""
        result = {
            'safe': True,
            'issues': []
        }

        # Check for sensitive keywords
        sensitive_patterns = [
            r'\b(password|credential|secret|api[_\s]?key)\b',
            r'\b(hack|exploit|vulnerability)\b',
        ]

        if self.config.get('avoid_politics', True):
            political_patterns = [
                r'\b(democrat|republican|liberal|conservative|election)\b'
            ]
            sensitive_patterns.extend(political_patterns)

        if self.config.get('avoid_controversial', True):
            controversial_patterns = [
                r'\b(religion|religious|abortion|gun control)\b'
            ]
            sensitive_patterns.extend(controversial_patterns)

        for pattern in sensitive_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                result['safe'] = False
                result['issues'].append(f'Contains sensitive content matching: {pattern}')

        return result

    def extract_urls(self, text: str) -> List[str]:
        """Extract URLs from text"""
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        return re.findall(url_pattern, text)
