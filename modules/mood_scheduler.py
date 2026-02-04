"""
Mood Scheduler Module
Orchestrates daily mood-based video short generation and publishing.

This module is the "brain" that:
1. Reads today's mood from the mood calendar
2. Selects appropriate video assets
3. Generates captions/texts
4. Triggers rendering (via ShortsRenderer)
5. Publishes to platforms (via PublicationService + Metricool)
"""

import logging
import uuid
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Mood-specific text templates for hook/mood/CTA beats
MOOD_TEXT_TEMPLATES = {
    'energy': {
        'hooks': [
            'FEEL THE BASS',
            'DROP INCOMING',
            'ENERGY MODE: ON',
            'TURN IT UP',
            'BASS HITS DIFFERENT'
        ],
        'mood_lines': [
            'When the beat takes over',
            'Lost in the rhythm',
            'This is what we live for',
            'Peak hour vibes'
        ],
        'ctas': [
            'Link in bio',
            'Full mix dropping soon',
            'Save this vibe'
        ]
    },
    'chill': {
        'hooks': [
            'SLOW DOWN',
            'BREATHE',
            'CH·LL',
            'UNWIND',
            'EASE INTO IT'
        ],
        'mood_lines': [
            'Sunday morning state of mind',
            'Let the melody carry you',
            'Smooth like butter',
            'Perfect background vibes'
        ],
        'ctas': [
            'Playlist in bio',
            'More chill vibes coming',
            'Save for later'
        ]
    },
    'sunset': {
        'hooks': [
            'GOLDEN HOUR',
            'SUN·SET',
            'MAGIC HOUR',
            'AS THE SUN FALLS',
            'TWILIGHT TONES'
        ],
        'mood_lines': [
            'When day meets night',
            'Chasing the golden light',
            'Perfect ending to the day',
            'Beach bar state of mind'
        ],
        'ctas': [
            'Follow for more',
            'Tag someone who needs this',
            'Link in bio'
        ]
    },
    'afterhour': {
        'hooks': [
            'AFTER·HOUR',
            '4AM THOUGHTS',
            'DEEP·',
            'INTO THE NIGHT',
            'NOCTURNAL'
        ],
        'mood_lines': [
            'When the club gets real',
            'The night is still young',
            'Underground state of mind',
            'Lost in the darkness'
        ],
        'ctas': [
            'More darkness coming',
            'Follow the sound',
            'Link in bio'
        ]
    },
    'deep': {
        'hooks': [
            'DEEP·DIVE',
            'GO DEEPER',
            'SUBMERGE',
            'LAYERS',
            'BENEATH'
        ],
        'mood_lines': [
            'Where music becomes meditation',
            'Layers upon layers',
            'Finding the groove',
            'Hypnotic state'
        ],
        'ctas': [
            'Full track in bio',
            'More deep cuts soon',
            'Save this one'
        ]
    }
}

# Caption templates per mood
MOOD_CAPTION_TEMPLATES = {
    'energy': [
        "When the bass hits just right {emoji} Full energy mode activated.\n\n{hashtags}",
        "Peak hour energy. This is what we came for {emoji}\n\n{hashtags}",
        "Turn it up and let go {emoji} Weekend state of mind.\n\n{hashtags}"
    ],
    'chill': [
        "Slow Sunday vibes {emoji} Let the melody carry you.\n\n{hashtags}",
        "Sometimes you just need to breathe {emoji} Smooth frequencies only.\n\n{hashtags}",
        "Easy listening, easy living {emoji}\n\n{hashtags}"
    ],
    'sunset': [
        "Golden hour hits different {emoji} Chasing that sunset feeling.\n\n{hashtags}",
        "When day meets night, magic happens {emoji}\n\n{hashtags}",
        "Beach bar state of mind {emoji} Perfect ending.\n\n{hashtags}"
    ],
    'afterhour': [
        "4am thoughts {emoji} When the club gets real.\n\n{hashtags}",
        "The night is still young {emoji} Underground frequencies.\n\n{hashtags}",
        "Deep into the night {emoji} No plans to stop.\n\n{hashtags}"
    ],
    'deep': [
        "Dive deeper {emoji} Where music becomes meditation.\n\n{hashtags}",
        "Layers upon layers {emoji} Hypnotic state.\n\n{hashtags}",
        "Finding the groove {emoji} Deep cuts only.\n\n{hashtags}"
    ]
}

# Hashtag pools per mood
MOOD_HASHTAGS = {
    'energy': ['#techno', '#bassmusic', '#electronicmusic', '#peakhour', '#clubbing',
               '#dj', '#producer', '#underground', '#rave', '#festival'],
    'chill': ['#chillvibes', '#lofi', '#ambient', '#downtempo', '#relaxing',
              '#sundayvibes', '#smoothmusic', '#moodmusic', '#studying', '#focus'],
    'sunset': ['#sunsetvibes', '#goldenhour', '#beachvibes', '#ibiza', '#summer',
               '#deephouse', '#melodichouse', '#chilledgrooves', '#barmusic', '#cocktails'],
    'afterhour': ['#afterhour', '#underground', '#darktech', '#warehouse', '#berlin',
                  '#clubculture', '#nightlife', '#technomusic', '#minimal', '#hypnotic'],
    'deep': ['#deephouse', '#deeptech', '#progressivehouse', '#melodictechno',
             '#organic', '#hypnotic', '#groovy', '#dancefloor', '#housemusic', '#electronica']
}


class MoodScheduler:
    """
    Orchestrates daily mood-based video short generation and publishing.
    """

    def __init__(self, db, content_processor=None, publication_service=None):
        """
        Initialize the MoodScheduler.

        Args:
            db: Database instance
            content_processor: ContentProcessor for AI caption generation (optional)
            publication_service: PublicationService for Metricool publishing (optional)
        """
        self.db = db
        self.content_processor = content_processor
        self.publication_service = publication_service

    def get_todays_mood(self) -> Optional[Dict]:
        """
        Get today's mood configuration from the calendar.

        Returns:
            Dict with mood config or None if not configured
        """
        mood_config = self.db.get_todays_mood()

        if not mood_config:
            logger.warning("No mood configured for today, using default")
            # Fallback to 'chill' if no configuration
            return {
                'mood': 'chill',
                'scene_pool': ['nature', 'abstract'],
                'energy_min': 1,
                'energy_max': 3,
                'text_style': 'dot_brand',
                'preferred_orientation': 'vertical'
            }

        return mood_config

    def select_daily_assets(self, mood_config: Dict, clip_count: int = 5) -> Tuple[List[Dict], Optional[Dict]]:
        """
        Select video clips and audio for today's render.

        Args:
            mood_config: Mood configuration from calendar
            clip_count: Number of video clips to select (default 5)

        Returns:
            Tuple of (video_clips list, audio_asset or None)
        """
        mood = mood_config['mood']
        scene_pool = mood_config.get('scene_pool', [])
        energy_min = mood_config.get('energy_min', 1)
        energy_max = mood_config.get('energy_max', 5)
        orientation = mood_config.get('preferred_orientation', 'vertical')

        # Find matching video clips
        clips = self.db.find_assets_for_mood(
            mood=mood,
            energy_min=energy_min,
            energy_max=energy_max,
            orientation=orientation,
            scene_pool=scene_pool if scene_pool else None,
            min_quality=3,
            exclude_recent_days=7,
            limit=clip_count
        )

        if len(clips) < clip_count:
            # Not enough clips with exact mood match - try without scene filter
            logger.warning(f"Only found {len(clips)} clips with mood '{mood}', trying broader search")
            clips = self.db.find_assets_for_mood(
                mood=mood,
                energy_min=energy_min,
                energy_max=energy_max,
                orientation=orientation,
                scene_pool=None,  # Remove scene filter
                min_quality=2,  # Lower quality threshold
                exclude_recent_days=3,  # Allow more recent reuse
                limit=clip_count
            )

        if not clips:
            logger.error(f"No clips found for mood '{mood}'")
            return [], None

        # Find matching audio
        audio_assets = self.db.get_audio_assets(mood=mood, limit=1)
        audio = audio_assets[0] if audio_assets else None

        if not audio:
            # Try any audio
            audio_assets = self.db.get_audio_assets(mood=None, limit=1)
            audio = audio_assets[0] if audio_assets else None

        logger.info(f"Selected {len(clips)} clips and {'1 audio' if audio else 'no audio'} for mood '{mood}'")
        return clips, audio

    def generate_daily_texts(self, mood: str, style: str = 'dot_brand') -> Dict:
        """
        Generate hook, mood line, CTA, and caption for today's short.

        Args:
            mood: The mood for text generation
            style: Text style ('dot_brand', 'minimal', 'bold')

        Returns:
            Dict with hook_text, mood_text, cta_text, caption, hashtags
        """
        import random

        templates = MOOD_TEXT_TEMPLATES.get(mood, MOOD_TEXT_TEMPLATES['chill'])
        caption_templates = MOOD_CAPTION_TEMPLATES.get(mood, MOOD_CAPTION_TEMPLATES['chill'])
        hashtag_pool = MOOD_HASHTAGS.get(mood, MOOD_HASHTAGS['chill'])

        # Select random texts
        hook = random.choice(templates['hooks'])
        mood_line = random.choice(templates['mood_lines'])
        cta = random.choice(templates['ctas'])

        # Apply style modifications
        if style == 'dot_brand':
            # Add dot formatting for brand consistency (e.g., CHILL -> CH·LL)
            pass  # Hook text already uses this style in templates
        elif style == 'minimal':
            hook = hook.lower()
            mood_line = mood_line.lower()
            cta = cta.lower()

        # Select hashtags (5-7 random from pool)
        selected_hashtags = random.sample(hashtag_pool, min(6, len(hashtag_pool)))
        hashtags_str = ' '.join(selected_hashtags)

        # Generate caption
        caption_template = random.choice(caption_templates)
        emoji = random.choice(['🎧', '🎵', '🔊', '✨', '🌊', '🌅', '🎹', '🎶'])
        caption = caption_template.format(emoji=emoji, hashtags=hashtags_str)

        return {
            'hook_text': hook,
            'mood_text': mood_line,
            'cta_text': cta,
            'caption': caption,
            'hashtags': selected_hashtags
        }

    def create_daily_render(self, render_date: str = None) -> Dict:
        """
        Create a daily render record with selected assets and generated texts.

        This is the main orchestration method that:
        1. Gets today's mood
        2. Selects assets
        3. Generates texts
        4. Creates the render record

        Args:
            render_date: Date string (YYYY-MM-DD), defaults to today

        Returns:
            Dict with render details and status
        """
        if render_date is None:
            render_date = date.today().isoformat()

        # Check if render already exists for this date
        existing = self.db.get_daily_render_by_date(render_date)
        if existing:
            logger.info(f"Render already exists for {render_date}: {existing['id']}")
            return {
                'success': True,
                'already_exists': True,
                'render': existing
            }

        # 1. Get mood configuration
        mood_config = self.get_todays_mood()
        mood = mood_config['mood']
        text_style = mood_config.get('text_style', 'dot_brand')

        logger.info(f"Creating daily render for {render_date} with mood: {mood}")

        # 2. Select assets
        clips, audio = self.select_daily_assets(mood_config)

        if not clips:
            error_msg = f"No suitable clips found for mood '{mood}'"
            logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'mood': mood
            }

        # 3. Generate texts
        texts = self.generate_daily_texts(mood, text_style)

        # 4. Create render record
        render_id = str(uuid.uuid4())
        asset_ids = [clip['id'] for clip in clips]
        audio_asset_id = audio['id'] if audio else None

        # Determine primary scene from selected clips
        scenes = [clip.get('scene') for clip in clips if clip.get('scene')]
        primary_scene = max(set(scenes), key=scenes.count) if scenes else None

        render = self.db.create_daily_render(
            render_id=render_id,
            render_date=render_date,
            mood=mood,
            scene=primary_scene,
            selected_asset_ids=asset_ids,
            audio_asset_id=audio_asset_id,
            caption_text=texts['caption'],
            hook_text=texts['hook_text'],
            mood_text=texts['mood_text'],
            cta_text=texts['cta_text']
        )

        logger.info(f"Created render {render['id']} with {len(clips)} clips")

        return {
            'success': True,
            'render': render,
            'clips': clips,
            'audio': audio,
            'texts': texts
        }

    def schedule_render_to_platforms(self, render_id: int,
                                      platforms: List[str] = None,
                                      scheduled_time: datetime = None) -> Dict:
        """
        Schedule a completed render to social platforms via Metricool.

        Args:
            render_id: ID of the daily_render record
            platforms: List of platforms (default: youtube, instagram, tiktok)
            scheduled_time: When to publish (default: now + 1 hour)

        Returns:
            Dict with scheduling results per platform
        """
        if platforms is None:
            platforms = ['youtube', 'instagram', 'tiktok']

        render = self.db.get_daily_render(render_id)
        if not render:
            return {'success': False, 'error': f'Render {render_id} not found'}

        if render['status'] != 'ready':
            return {
                'success': False,
                'error': f"Render status is '{render['status']}', must be 'ready'"
            }

        if not render.get('output_local_path') and not render.get('output_drive_file_id'):
            return {'success': False, 'error': 'Render has no output file'}

        if not self.publication_service:
            return {'success': False, 'error': 'PublicationService not configured'}

        # Default schedule time: 1 hour from now
        if scheduled_time is None:
            from datetime import timedelta
            scheduled_time = datetime.utcnow() + timedelta(hours=1)

        results = {
            'success': True,
            'platforms': {},
            'errors': []
        }

        # Get the video URL (from Drive or local path)
        video_url = render.get('output_local_path')  # TODO: Convert to public URL

        for platform in platforms:
            try:
                # Build platform-specific params
                platform_params = self._build_platform_params(render, platform)

                # Create social post + publication via existing system
                post_result = self._schedule_to_platform(
                    render=render,
                    platform=platform,
                    video_url=video_url,
                    scheduled_time=scheduled_time,
                    **platform_params
                )

                results['platforms'][platform] = post_result

                if not post_result.get('success'):
                    results['errors'].append(f"{platform}: {post_result.get('error')}")

            except Exception as e:
                logger.error(f"Error scheduling to {platform}: {e}")
                results['platforms'][platform] = {'success': False, 'error': str(e)}
                results['errors'].append(f"{platform}: {str(e)}")

        # Update render with Metricool post ID if any succeeded
        if any(r.get('success') for r in results['platforms'].values()):
            metricool_ids = [
                r.get('metricool_post_id')
                for r in results['platforms'].values()
                if r.get('metricool_post_id')
            ]
            self.db.update_daily_render(
                render_id,
                status='scheduled',
                metricool_post_id=metricool_ids[0] if metricool_ids else None
            )
        else:
            results['success'] = False

        return results

    def _build_platform_params(self, render: Dict, platform: str) -> Dict:
        """Build platform-specific parameters for scheduling."""
        params = {}

        if platform == 'youtube':
            params['title'] = render.get('hook_text', 'New Short')
            params['description'] = render.get('caption_text', '')
            params['is_short'] = True
            params['visibility'] = 'PUBLIC'

        elif platform == 'instagram':
            params['instagram_type'] = 'REEL'
            params['first_comment'] = None  # Could add hashtags here

        elif platform == 'tiktok':
            params['privacy'] = 'PUBLIC'
            params['allow_comments'] = True

        return params

    def _schedule_to_platform(self, render: Dict, platform: str,
                               video_url: str, scheduled_time: datetime,
                               **platform_params) -> Dict:
        """
        Schedule a single platform post.

        This integrates with the existing social_posts/publications system.
        """
        # For now, return a placeholder - full integration requires:
        # 1. Creating a social_post
        # 2. Creating a social_publication
        # 3. Calling publication_service.schedule_publication()

        # This will be fully implemented when integrating with existing system
        logger.info(f"Would schedule to {platform}: {render['hook_text']}")

        return {
            'success': True,
            'platform': platform,
            'scheduled_time': scheduled_time.isoformat(),
            'note': 'Integration pending - placeholder response'
        }

    def run_daily_workflow(self, render_date: str = None,
                           auto_schedule: bool = False,
                           schedule_time: datetime = None) -> Dict:
        """
        Run the complete daily workflow:
        1. Create render record
        2. (Rendering happens externally via ShortsRenderer)
        3. Optionally schedule to platforms

        Args:
            render_date: Date string (YYYY-MM-DD)
            auto_schedule: Whether to auto-schedule after render is ready
            schedule_time: When to schedule (if auto_schedule=True)

        Returns:
            Dict with workflow status and details
        """
        logger.info(f"Starting daily mood workflow for {render_date or 'today'}")

        # Step 1: Create render
        result = self.create_daily_render(render_date)

        if not result['success']:
            return result

        render = result['render']

        # Step 2: Rendering is handled externally by ShortsRenderer
        # The render record is now in 'pending' status
        # External process will call update_daily_render() when done

        workflow_result = {
            'success': True,
            'render_id': render['id'],
            'render_date': render['render_date'],
            'mood': render['mood'],
            'status': render['status'],
            'clips_count': len(result.get('clips', [])),
            'has_audio': result.get('audio') is not None,
            'texts': result.get('texts'),
            'next_step': 'render_video'  # Indicates what should happen next
        }

        # Step 3: If render is already complete and auto_schedule is enabled
        if render['status'] == 'ready' and auto_schedule:
            schedule_result = self.schedule_render_to_platforms(
                render['id'],
                scheduled_time=schedule_time
            )
            workflow_result['scheduling'] = schedule_result
            workflow_result['next_step'] = 'monitor_posts'

        return workflow_result

    def get_asset_stats(self) -> Dict:
        """Get statistics about available assets."""
        cursor = self.db.connection.cursor()

        # Count by mood
        cursor.execute('''
            SELECT mood, COUNT(*) as count
            FROM drive_assets
            WHERE mood IS NOT NULL AND needs_review = 0
            GROUP BY mood
        ''')
        by_mood = {row['mood']: row['count'] for row in cursor.fetchall()}

        # Count by scene
        cursor.execute('''
            SELECT scene, COUNT(*) as count
            FROM drive_assets
            WHERE scene IS NOT NULL AND needs_review = 0
            GROUP BY scene
        ''')
        by_scene = {row['scene']: row['count'] for row in cursor.fetchall()}

        # Count needing review
        cursor.execute('SELECT COUNT(*) as count FROM drive_assets WHERE needs_review = 1')
        needs_review = cursor.fetchone()['count']

        # Total tagged
        cursor.execute('SELECT COUNT(*) as count FROM drive_assets WHERE needs_review = 0')
        total_tagged = cursor.fetchone()['count']

        return {
            'by_mood': by_mood,
            'by_scene': by_scene,
            'needs_review': needs_review,
            'total_tagged': total_tagged,
            'total_assets': needs_review + total_tagged
        }

    def estimate_coverage(self) -> Dict:
        """
        Estimate how many days of content can be generated with current assets.

        Returns:
            Dict with coverage estimates per mood
        """
        stats = self.get_asset_stats()
        calendar = self.db.get_all_mood_calendar()

        # Count mood frequency in calendar
        mood_frequency = {}
        for entry in calendar:
            mood = entry['mood']
            mood_frequency[mood] = mood_frequency.get(mood, 0) + 1

        # Estimate days of coverage
        # Assuming 5 clips per day, 7-day reuse cycle
        clips_per_day = 5
        reuse_cycle = 7

        coverage = {}
        for mood, freq_per_week in mood_frequency.items():
            available = stats['by_mood'].get(mood, 0)
            clips_needed_per_week = freq_per_week * clips_per_day

            if clips_needed_per_week > 0:
                # With reuse, effective clips = available * reuse_cycle / 7
                effective_clips = available * reuse_cycle / 7
                weeks_of_coverage = effective_clips / clips_needed_per_week
                coverage[mood] = {
                    'available_clips': available,
                    'needed_per_week': clips_needed_per_week,
                    'weeks_of_coverage': round(weeks_of_coverage, 1),
                    'days_of_coverage': round(weeks_of_coverage * 7, 0)
                }

        return coverage
