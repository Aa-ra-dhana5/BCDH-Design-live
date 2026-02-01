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


# Music-focused LinkedIn prompt for Bryzant
LINKEDIN_MUSIC_PROMPT = """You are writing for Bryzant, a DJ, music curator, and electronic music industry professional. Transform the following music news/content into an engaging LinkedIn post.

ORIGINAL CONTENT:
{content}

SOURCE: {source}
{url_info}

BRYZANT'S VOICE & PERSPECTIVE:
- Passionate about electronic music (House, Techno, Melodic, Progressive)
- Industry insider with curated taste
- Professional but authentic - loves the music AND the business
- Shares insights that help artists, labels, and music professionals
- Connect music trends to broader industry implications

STRICT REQUIREMENTS:

1. HOOK (First 2 lines):
   - Start with a compelling music industry insight or observation
   - Reference specific artists, labels, or trends when relevant
   - Make it relevant to music professionals AND fans

2. STRUCTURE:
   - Short paragraphs for mobile readability
   - Include specific details (artist names, label names, streaming numbers if available)
   - Build narrative: Hook -> Context -> Insight -> Industry Impact -> Question

3. VALUE & INSIGHTS:
   - What does this mean for the electronic music industry?
   - How does this affect DJs, producers, or labels?
   - What trend does this signal?
   - Add Bryzant's perspective/commentary

4. TONE:
   - Professional but passionate about music
   - Knowledgeable insider, not casual fan
   - Forward-thinking, trend-aware
   - Authentic and opinionated

5. ENGAGEMENT:
   - End with a question that invites music industry professionals to respond
   - Topics like: artist strategies, label decisions, streaming trends, live music business

6. FORMAT:
   - 150-250 words
   - NO hashtags (added separately)
   - Minimal emojis (max 2-3, music-related like 🎧 🎵)
   - Reference the source naturally if valuable

7. DO NOT:
   - Sound like a generic music blog
   - Use clichés like "banger", "fire", "slaps" (too casual for LinkedIn)
   - Just summarize - add insight and perspective
   - Forget the business/professional angle

OUTPUT: Write ONLY the LinkedIn post. No explanations."""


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
        print("      [ContentProcessor] __init__ starting...")
        self.config = config

        # Initialize AI clients
        self.openai_client = None
        self.anthropic_client = None

        if openai_key:
            try:
                self.openai_client = openai.OpenAI(api_key=openai_key)
                print("      [ContentProcessor] OpenAI client OK")
            except Exception as e:
                print(f"      [ContentProcessor] OpenAI client FAILED: {e}")

        if anthropic_key:
            try:
                # Try standard initialization
                self.anthropic_client = anthropic.Anthropic(api_key=anthropic_key)
                print("      [ContentProcessor] Anthropic client OK")
            except TypeError as e:
                if 'proxies' in str(e):
                    # Newer SDK doesn't accept proxies - try with explicit httpx client
                    try:
                        import httpx
                        http_client = httpx.Client()
                        self.anthropic_client = anthropic.Anthropic(
                            api_key=anthropic_key,
                            http_client=http_client
                        )
                        print("      [ContentProcessor] Anthropic client OK (with httpx)")
                    except Exception as e2:
                        print(f"      [ContentProcessor] Anthropic client FAILED: {e2}")
                else:
                    print(f"      [ContentProcessor] Anthropic client FAILED: {e}")
            except Exception as e:
                print(f"      [ContentProcessor] Anthropic client FAILED: {e}")

        if not self.openai_client and not self.anthropic_client:
            print("      [ContentProcessor] WARNING: No AI client initialized!")
        else:
            print("      [ContentProcessor] __init__ complete")

    def rewrite_music_for_linkedin(self, content_item: Dict, adjustments: str = None, previous_version: str = None) -> Dict:
        """Rewrite music content for LinkedIn with Bryzant's voice

        Args:
            content_item: Original music content to rewrite
            adjustments: Optional user instructions for adjusting the output
            previous_version: Optional previous AI output to refine
        """
        original_text = content_item.get('text', content_item.get('content', ''))
        source = content_item.get('source', 'Unknown')
        url = content_item.get('url', '')
        image_url = content_item.get('image_url', None)

        url_info = f"ORIGINAL URL: {url}" if url else "NO URL PROVIDED"

        # Use music-specific prompt
        if adjustments and previous_version:
            # Adjustment mode
            prompt = f"""You are a LinkedIn content expert writing for Bryzant (DJ & music curator). Adjust this post:

PREVIOUS VERSION:
{previous_version}

ADJUSTMENT REQUEST:
{adjustments}

Keep Bryzant's voice: professional but passionate about electronic music.
OUTPUT: Only the adjusted post."""
        else:
            prompt = LINKEDIN_MUSIC_PROMPT.format(
                content=original_text,
                source=source,
                url_info=url_info
            )

        # Prefer OpenAI for music posts
        if self.openai_client:
            try:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are Bryzant's content writer. Bryzant is a DJ, music curator, and electronic music industry professional. Write in a professional but passionate voice about music."
                        },
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=800,
                    temperature=0.8 if not adjustments else 0.6
                )
                rewritten = response.choices[0].message.content.strip()
                rewritten = self._clean_output(rewritten)
            except Exception as e:
                logger.error(f"Error with OpenAI music rewrite: {e}")
                rewritten = self._rewrite_with_templates(content_item)
        elif self.anthropic_client:
            try:
                message = self.anthropic_client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=800,
                    messages=[{"role": "user", "content": prompt}]
                )
                rewritten = message.content[0].text.strip()
                rewritten = self._clean_output(rewritten)
            except Exception as e:
                logger.error(f"Error with Claude music rewrite: {e}")
                rewritten = self._rewrite_with_templates(content_item)
        else:
            rewritten = self._rewrite_with_templates(content_item)

        # Generate music-aware hashtags
        if self.config.get('add_hashtags', True):
            hashtags = self._generate_smart_hashtags(rewritten)
            if hashtags:
                rewritten = f"{rewritten}\n\n{hashtags}"

        return {
            'content': rewritten,
            'original_text': original_text,
            'source': source,
            'image_url': image_url,
            'id': content_item.get('id', ''),
            'category': 'music'
        }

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
            # Music genres
            'house': ['#HouseMusic', '#TechHouse', '#DeepHouse', '#AfroHouse', '#OrganicHouse'],
            'techno': ['#Techno', '#MelodicTechno', '#Technomusic', '#Underground', '#Rave'],
            'electronic': ['#ElectronicMusic', '#EDM', '#DanceMusic', '#ElectronicDanceMusic'],
            'progressive': ['#ProgressiveHouse', '#Progressive', '#MelodicHouse'],

            # Music industry
            'dj': ['#DJLife', '#DJ', '#DJCulture', '#Mixing', '#Turntablism'],
            'producer': ['#MusicProducer', '#MusicProduction', '#Producer', '#StudioLife'],
            'label': ['#RecordLabel', '#IndieLabel', '#MusicBusiness', '#A&R'],
            'streaming': ['#Spotify', '#MusicStreaming', '#Beatport', '#MusicIndustry'],

            # Events
            'festival': ['#Festival', '#MusicFestival', '#Rave', '#LiveMusic'],
            'club': ['#Clubbing', '#NightLife', '#ClubCulture', '#Underground'],

            # Bryzant branding
            'bryzant': ['#Bryzant', '#MusicCurator'],

            # Tech (original)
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

        # ===== MUSIC DETECTION (priority for Bryzant) =====

        # House music detection
        if any(word in content_lower for word in ['house music', 'tech house', 'deep house', 'afro house', 'organic house', 'soulful house']):
            selected_hashtags.extend(hashtag_pools['house'][:2])

        # Techno detection
        if any(word in content_lower for word in ['techno', 'melodic techno', 'peak time', 'industrial', 'rave']):
            selected_hashtags.extend(hashtag_pools['techno'][:2])

        # General electronic music
        if any(word in content_lower for word in ['electronic', 'edm', 'dance music', 'electronic music']):
            selected_hashtags.extend(hashtag_pools['electronic'][:2])

        # Progressive
        if any(word in content_lower for word in ['progressive', 'melodic house', 'progressive house']):
            selected_hashtags.extend(hashtag_pools['progressive'][:1])

        # DJ/Producer detection
        if any(word in content_lower for word in ['dj', 'disc jockey', 'mixing', 'set', 'b2b']):
            selected_hashtags.extend(hashtag_pools['dj'][:2])

        if any(word in content_lower for word in ['producer', 'production', 'studio', 'release', 'track', 'remix']):
            selected_hashtags.extend(hashtag_pools['producer'][:2])

        # Label/Industry detection
        if any(word in content_lower for word in ['label', 'record', 'a&r', 'signing', 'imprint']):
            selected_hashtags.extend(hashtag_pools['label'][:2])

        # Streaming/Charts
        if any(word in content_lower for word in ['spotify', 'beatport', 'streaming', 'chart', 'playlist']):
            selected_hashtags.extend(hashtag_pools['streaming'][:2])

        # Festival/Events
        if any(word in content_lower for word in ['festival', 'tomorrowland', 'ultra', 'awakenings', 'time warp', 'ade']):
            selected_hashtags.extend(hashtag_pools['festival'][:2])

        # Club/Nightlife
        if any(word in content_lower for word in ['club', 'nightlife', 'berghain', 'fabric', 'ibiza', 'warehouse']):
            selected_hashtags.extend(hashtag_pools['club'][:2])

        # ===== TECH/BUSINESS (secondary) =====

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

        # Default: music hashtags for Bryzant if none detected
        if not selected_hashtags:
            selected_hashtags = ['#ElectronicMusic', '#MusicIndustry', '#DJLife']

        # Always add Bryzant branding (if space)
        if len(selected_hashtags) < count:
            selected_hashtags.append('#Bryzant')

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
