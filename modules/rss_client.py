"""
RSS Feed Client Module
Monitors RSS feeds from blogs, news sites, and publications
FREE alternative to Twitter API
"""

import feedparser
import logging
import socket
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class RSSClient:
    """RSS feed monitoring client"""

    def __init__(self, config: dict):
        """Initialize RSS client"""
        self.config = config
        self.feeds = config.get('feeds', [])
        self.timeout = config.get('timeout_seconds', 10)
        logger.info(f"RSS client initialized with {len(self.feeds)} feeds (timeout: {self.timeout}s)")
    
    def fetch_feed(self, feed_url: str, days_back: int = 7) -> List[Dict]:
        """Fetch entries from a single RSS feed"""
        old_timeout = socket.getdefaulttimeout()
        try:
            socket.setdefaulttimeout(self.timeout)
            logger.info(f"Fetching feed: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            if feed.bozo:
                logger.warning(f"Feed may have issues: {feed_url}")
            
            entries = []
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            for entry in feed.entries:
                # Parse publication date
                pub_date = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    pub_date = datetime(*entry.published_parsed[:6])
                elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                    pub_date = datetime(*entry.updated_parsed[:6])
                
                # Skip old entries
                if pub_date and pub_date < cutoff_date:
                    continue
                
                # Extract content - prioritize full content over summaries
                content = ""
                # Try content field first (often contains full article HTML)
                if hasattr(entry, 'content') and entry.content:
                    # Combine all content items if multiple exist
                    content_parts = []
                    for content_item in entry.content:
                        if hasattr(content_item, 'value'):
                            content_parts.append(content_item.value)
                    if content_parts:
                        content = ' '.join(content_parts)
                
                # Fall back to summary/description if content field is empty or too short
                if not content or len(content.strip()) < 100:
                    if hasattr(entry, 'summary') and entry.summary:
                        content = entry.summary
                    elif hasattr(entry, 'description') and entry.description:
                        content = entry.description
                
                # Extract image from various sources
                image_url = None
                import re

                # Try media content (common in RSS feeds)
                if hasattr(entry, 'media_content') and entry.media_content:
                    for media in entry.media_content:
                        if media.get('medium') == 'image' or media.get('type', '').startswith('image/'):
                            image_url = media.get('url')
                            break
                    if not image_url and entry.media_content:
                        image_url = entry.media_content[0].get('url')

                # Try media thumbnail
                if not image_url and hasattr(entry, 'media_thumbnail') and entry.media_thumbnail:
                    image_url = entry.media_thumbnail[0].get('url')

                # Try enclosure
                if not image_url and hasattr(entry, 'enclosures') and entry.enclosures:
                    for enclosure in entry.enclosures:
                        enc_type = enclosure.get('type', '')
                        enc_url = enclosure.get('href') or enclosure.get('url', '')
                        if enc_type.startswith('image/') or enc_url.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                            image_url = enc_url
                            break

                # Try to extract from summary/content using regex (before cleaning)
                if not image_url:
                    raw_content = ""
                    if hasattr(entry, 'summary'):
                        raw_content = entry.summary
                    elif hasattr(entry, 'content') and entry.content:
                        raw_content = entry.content[0].value

                    if raw_content:
                        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', raw_content)
                        if img_match:
                            image_url = img_match.group(1)

                # Try links with image extensions
                if not image_url and hasattr(entry, 'links'):
                    for link in entry.links:
                        href = link.get('href', '')
                        link_type = link.get('type', '')
                        if link_type.startswith('image/') or href.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                            image_url = href
                            break
                
                # Clean HTML - strip all tags and convert to plain text for dashboard display
                import re
                from html import unescape
                
                # Convert block-level HTML tags to newlines before stripping
                # This preserves paragraph structure as line breaks
                block_tags = ['p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote', 'article', 'section']
                for tag in block_tags:
                    # Replace opening block tags with newline
                    content = re.sub(rf'<{tag}[^>]*>', '\n', content, flags=re.IGNORECASE)
                    # Replace closing block tags with newline
                    content = re.sub(rf'</{tag}>', '\n', content, flags=re.IGNORECASE)
                
                # Convert <br> and <br/> to newlines
                content = re.sub(r'<br\s*/?>', '\n', content, flags=re.IGNORECASE)
                
                # Remove all remaining HTML tags completely
                content = re.sub(r'<[^>]+>', '', content)
                
                # Decode HTML entities (like &amp;, &lt;, &gt;, &quot;, etc.)
                content = unescape(content)
                
                # Clean up excessive whitespace
                content = re.sub(r'\n\s*\n\s*\n+', '\n\n', content)  # Max 2 consecutive newlines
                content = re.sub(r'[ \t]+', ' ', content)  # Multiple spaces to single space
                content = content.strip()
                
                entries.append({
                    'id': entry.get('id', entry.get('link', '')),
                    'title': entry.get('title', 'No title'),
                    'content': content,
                    'link': entry.get('link', ''),
                    'published': pub_date or datetime.now(),
                    'source': feed.feed.get('title', urlparse(feed_url).netloc),
                    'author': entry.get('author', 'Unknown'),
                    'tags': [tag.term for tag in entry.get('tags', [])],
                    'image_url': image_url
                })
            
            logger.info(f"Fetched {len(entries)} entries from {feed_url}")
            return entries

        except socket.timeout:
            logger.warning(f"Timeout fetching feed {feed_url} (>{self.timeout}s)")
            return []
        except Exception as e:
            logger.error(f"Error fetching feed {feed_url}: {e}")
            return []
        finally:
            socket.setdefaulttimeout(old_timeout)
    
    def fetch_all_feeds(self, days_back: int = 7) -> List[Dict]:
        """Fetch entries from all configured feeds"""
        all_entries = []
        
        for feed in self.feeds:
            feed_url = feed if isinstance(feed, str) else feed.get('url')
            entries = self.fetch_feed(feed_url, days_back)
            all_entries.extend(entries)
        
        logger.info(f"Total entries fetched: {len(all_entries)}")
        return all_entries
    
    def calculate_engagement_score(self, entry: Dict) -> float:
        """
        Estimate engagement score for RSS entry
        (since we don't have real engagement metrics)
        """
        score = 0.0
        
        # Recency score (newer = better)
        age_hours = (datetime.now() - entry['published']).total_seconds() / 3600
        recency_score = max(0, 1 - (age_hours / 168))  # 168 hours = 1 week
        score += recency_score * 0.4
        
        # Source reputation (can be configured)
        source_scores = {
            # Tech (original)
            'TechCrunch': 0.9,
            'Hacker News': 0.95,
            'The Verge': 0.85,
            'MIT Technology Review': 0.95,
            'Ars Technica': 0.9,
            # Electronic Music Sources
            'Resident Advisor': 1.0,
            'RA': 1.0,
            'DJ Mag': 0.95,
            'DJMag': 0.95,
            'Mixmag': 0.95,
            'EDM.com': 0.85,
            'Dancing Astronaut': 0.9,
            'Your EDM': 0.8,
            'Beatport News': 0.9,
            'Beatport': 0.9,
            'Data Transmission': 0.85,
            'Deep House Amsterdam': 0.85,
            'When We Dip': 0.85,
            'Magnetic Magazine': 0.8,
            'Decoded Magazine': 0.8,
            'Attack Magazine': 0.85,
            'DJ TechTools': 0.8,
            'Electronic Beats': 0.85,
        }
        source_score = source_scores.get(entry['source'], 0.5)
        score += source_score * 0.3
        
        # Content quality indicators
        has_good_title = len(entry['title']) > 20
        has_content = len(entry['content']) > 100
        has_tags = len(entry.get('tags', [])) > 0
        
        quality_score = (
            (0.4 if has_good_title else 0) +
            (0.4 if has_content else 0) +
            (0.2 if has_tags else 0)
        )
        score += quality_score * 0.3
        
        return score
    
    def get_trending_entries(self, limit: int = 10) -> List[Dict]:
        """Get top trending entries from all feeds"""
        entries = self.fetch_all_feeds()
        
        # Calculate scores
        for entry in entries:
            entry['trending_score'] = self.calculate_engagement_score(entry)
        
        # Sort by score
        sorted_entries = sorted(
            entries,
            key=lambda x: x['trending_score'],
            reverse=True
        )
        
        return sorted_entries[:limit]


# Recommended RSS feeds by category
RECOMMENDED_FEEDS = {
    # ========== ELECTRONIC MUSIC ==========
    'electronic_music': [
        'https://ra.co/feed',                           # Resident Advisor
        'https://djmag.com/feed',                       # DJ Mag
        'https://mixmag.net/feed',                      # Mixmag
        'https://www.edm.com/feed/',                    # EDM.com
        'https://dancingastronaut.com/feed/',           # Dancing Astronaut
        'https://www.youredm.com/feed/',                # Your EDM
        'https://news.beatport.com/feed/',              # Beatport News
        'https://datatransmission.co/feed/',            # Data Transmission
        'https://magneticmag.com/feed/',                # Magnetic Magazine
        'https://attackmagazine.com/feed/',             # Attack Magazine
        'https://electronicbeats.net/feed/',            # Electronic Beats
        'https://www.decodedmagazine.com/feed/',        # Decoded Magazine
        'https://djtechtools.com/feed/',                # DJ TechTools
    ],
    'house_techno': [
        'https://deephouse.amsterdam/feed/',            # Deep House Amsterdam
        'https://whenwedip.com/feed/',                  # When We Dip
        'https://www.technostation.tv/feed/',           # Techno Station
        'https://housemusicwithlove.com/feed/',         # House Music With Love
    ],
    'festivals_events': [
        'https://www.festicket.com/magazine/feed/',     # Festicket
        'https://edmidentity.com/feed/',                # EDM Identity
    ],
    'music_production': [
        'https://www.attackmagazine.com/feed/',         # Attack Magazine
        'https://www.musicradar.com/feeds/all',         # MusicRadar
        'https://www.soundonsound.com/news/feed',       # Sound on Sound
    ],
    # ========== TECH (original) ==========
    'tech_news': [
        'https://techcrunch.com/feed/',
        'https://www.theverge.com/rss/index.xml',
        'https://arstechnica.com/feed/',
        'https://www.wired.com/feed/rss',
        'https://www.technologyreview.com/feed/',
    ],
    'hacker_news': [
        'https://news.ycombinator.com/rss',
    ],
    'ai_ml': [
        'https://blog.openai.com/rss/',
        'https://ai.googleblog.com/feeds/posts/default',
        'https://blogs.microsoft.com/ai/feed/',
        'https://www.deepmind.com/blog/rss.xml',
    ],
    'business': [
        'https://hbr.org/feed',
        'https://www.mckinsey.com/feed/articles',
        'https://sloanreview.mit.edu/feed/',
    ],
    'programming': [
        'https://martinfowler.com/feed.atom',
        'https://stackoverflow.blog/feed/',
        'https://github.blog/feed/',
    ],
    'design': [
        'https://www.nngroup.com/feed/rss/',
        'https://www.smashingmagazine.com/feed/',
    ],
    'marketing': [
        'https://moz.com/blog/feed',
        'https://neilpatel.com/feed/',
    ],
}


# Music category detection keywords
MUSIC_KEYWORDS = {
    'release': ['release', 'album', 'ep', 'single', 'track', 'premiere', 'out now', 'drops'],
    'event': ['festival', 'tour', 'show', 'concert', 'club', 'party', 'event', 'lineup'],
    'chart': ['chart', 'top 10', 'top 100', 'trending', 'beatport', 'spotify', 'playlist'],
    'artist': ['dj', 'producer', 'artist', 'remix', 'collab', 'interview'],
    'industry': ['label', 'record', 'streaming', 'industry', 'news'],
}


def get_feeds_for_interests(interests: List[str]) -> List[str]:
    """Get recommended RSS feeds based on user interests"""
    feeds = []
    for interest in interests:
        interest_lower = interest.lower()
        for category, category_feeds in RECOMMENDED_FEEDS.items():
            if interest_lower in category or category in interest_lower:
                feeds.extend(category_feeds)
    return list(set(feeds))  # Remove duplicates


def get_music_feeds() -> List[str]:
    """Get all electronic music RSS feeds"""
    music_feeds = []
    music_categories = ['electronic_music', 'house_techno', 'festivals_events', 'music_production']
    for category in music_categories:
        if category in RECOMMENDED_FEEDS:
            music_feeds.extend(RECOMMENDED_FEEDS[category])
    return music_feeds


def categorize_music_content(entry: Dict) -> str:
    """Categorize music content based on keywords"""
    text = f"{entry.get('title', '')} {entry.get('content', '')}".lower()

    for category, keywords in MUSIC_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            return category

    return 'news'  # Default category


def calculate_music_trending_score(entry: Dict) -> float:
    """
    Calculate trending score specifically for music content
    """
    score = 0.0

    # Recency score (40%) - newer is better
    age_hours = (datetime.now() - entry['published']).total_seconds() / 3600
    recency_score = max(0, 1 - (age_hours / 72))  # 72 hours = 3 days (music news is fast)
    score += recency_score * 0.4

    # Source authority (30%)
    music_source_scores = {
        'Resident Advisor': 1.0,
        'RA': 1.0,
        'DJ Mag': 0.95,
        'Mixmag': 0.95,
        'Beatport': 0.9,
        'Dancing Astronaut': 0.9,
        'Data Transmission': 0.85,
        'Deep House Amsterdam': 0.85,
        'When We Dip': 0.85,
        'Your EDM': 0.8,
        'EDM.com': 0.8,
    }
    source_score = music_source_scores.get(entry.get('source', ''), 0.5)
    score += source_score * 0.3

    # Category relevance (20%)
    category = categorize_music_content(entry)
    category_scores = {
        'release': 1.0,   # New releases are highly relevant
        'chart': 0.9,     # Charts are timely
        'artist': 0.85,   # Artist news
        'event': 0.8,     # Events/festivals
        'industry': 0.7,  # Industry news
        'news': 0.6,      # General news
    }
    category_score = category_scores.get(category, 0.5)
    score += category_score * 0.2

    # Content quality (10%)
    has_good_title = len(entry.get('title', '')) > 20
    has_content = len(entry.get('content', '')) > 100
    has_image = entry.get('image_url') is not None

    quality_score = (
        (0.3 if has_good_title else 0) +
        (0.4 if has_content else 0) +
        (0.3 if has_image else 0)
    )
    score += quality_score * 0.1

    return score
