"""
Platform Constraints Module
Validates social media posts against platform-specific rules
Based on Metricool API documentation
"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    """Result of validation with errors and warnings"""
    valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_error(self, message: str) -> None:
        """Add an error and mark as invalid"""
        self.errors.append(message)
        self.valid = False

    def add_warning(self, message: str) -> None:
        """Add a warning (does not affect validity)"""
        self.warnings.append(message)

    def merge(self, other: 'ValidationResult') -> None:
        """Merge another ValidationResult into this one"""
        if not other.valid:
            self.valid = False
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)


# Platform constraints based on Metricool API docs
PLATFORM_CONSTRAINTS = {
    'instagram': {
        'caption_max_length': 2200,
        'hashtag_max': 30,
        'media_required': True,
        'image_max_size_mb': 8,
        'video_max_size_mb': 500,
        'video_min_duration_sec': 3,
        'video_max_duration_sec': 900,  # 15 min
        'supported_image_formats': ['jpeg', 'jpg', 'png'],
        'supported_video_formats': ['mp4', 'mov'],
        'aspect_ratios': {'min': 0.8, 'max': 1.91},  # 4:5 to 1.91:1
        'post_types': ['FEED', 'REEL', 'STORY', 'CAROUSEL'],
        'first_comment_supported': True,
    },
    'youtube': {
        'title_max_length': 100,
        'title_required': True,
        'description_max_length': 5000,
        'tags_max': 500,  # total characters
        'forbidden_title_chars': ['<', '>'],
        'video_required': True,
        'video_max_size_mb': 500,
        'shorts_max_duration_sec': 180,  # 3 min
        'video_max_duration_sec': 43200,  # 12 hours (verified accounts)
        'supported_video_formats': ['mp4', 'mov'],
        'privacy_options': ['PUBLIC', 'PRIVATE', 'UNLISTED'],
        'first_comment_supported': True,
    },
    'tiktok': {
        'caption_max_length': 4000,
        'video_required': True,
        'video_max_size_mb': 500,
        'video_min_duration_sec': 3,
        'video_max_duration_sec': 600,  # 10 min
        'supported_video_formats': ['mp4', 'mov'],
        'resolution_min': 360,
        'resolution_max': 4096,
        'privacy_options': ['PUBLIC', 'FRIENDS', 'PRIVATE'],
        'first_comment_supported': True,  # Professional accounts only
    },
    'facebook': {
        'caption_max_length': 63206,
        'image_max_size_mb': 30,
        'video_max_size_mb': 500,
        'video_min_duration_sec': 1,
        'video_max_duration_sec': 14400,  # 240 min
        'supported_image_formats': ['jpeg', 'jpg', 'png'],
        'supported_video_formats': ['mp4', 'mov', 'gif'],
        'post_types': ['POST', 'REEL', 'STORY'],
        'first_comment_supported': True,
    },
    'linkedin': {
        'caption_max_length': 3000,
        'image_max_size_mb': 5,
        'video_max_size_mb': 512,
        'video_min_duration_sec': 3,
        'video_max_duration_sec': 900,  # 15 min
        'supported_image_formats': ['jpeg', 'jpg', 'png'],
        'supported_video_formats': ['mp4', 'gif'],
        'aspect_ratios': {'min': 0.67, 'max': 3.0},  # 2:3 to 3:1
        'first_comment_supported': True,
        'carousel_max_slides': 20,
    },
    'x': {  # Twitter
        'caption_max_length': 280,
        'image_max_size_mb': 5,
        'video_max_size_mb': 512,
        'video_max_duration_sec': 140,  # 2:20
        'supported_image_formats': ['jpg', 'jpeg', 'png', 'gif'],
        'supported_video_formats': ['mp4', 'mov', 'gif'],
        'thread_max_posts': 80,
        'reply_permissions': ['EVERYONE', 'SUBSCRIBERS', 'FOLLOWING', 'MENTIONED', 'VERIFIED'],
    },
    'pinterest': {
        'title_max_length': 100,
        'description_max_length': 500,
        'image_max_size_mb': 20,
        'video_max_size_mb': 500,
        'video_min_duration_sec': 4,
        'video_max_duration_sec': 900,  # 15 min
        'supported_image_formats': ['jpeg', 'jpg', 'png'],
        'supported_video_formats': ['mp4'],
        'board_required': True,
    }
}

# Platform name aliases for normalization
PLATFORM_ALIASES = {
    'twitter': 'x',
    'ig': 'instagram',
    'yt': 'youtube',
    'tt': 'tiktok',
    'fb': 'facebook',
    'li': 'linkedin',
    'pin': 'pinterest',
}


class PlatformConstraints:
    """Validates posts against platform-specific constraints"""

    @staticmethod
    def _normalize_platform(platform: str) -> str:
        """Normalize platform name to standard form"""
        platform_lower = platform.lower().strip()
        return PLATFORM_ALIASES.get(platform_lower, platform_lower)

    @staticmethod
    def get_constraints(platform: str) -> Dict:
        """
        Get constraints for a platform

        Args:
            platform: Platform name (e.g., 'instagram', 'youtube', 'x')

        Returns:
            Dict of platform constraints, empty dict if platform unknown
        """
        normalized = PlatformConstraints._normalize_platform(platform)
        return PLATFORM_CONSTRAINTS.get(normalized, {})

    @staticmethod
    def get_supported_platforms() -> List[str]:
        """Get list of all supported platforms"""
        return list(PLATFORM_CONSTRAINTS.keys())

    @staticmethod
    def get_required_fields(platform: str) -> List[str]:
        """
        Get required fields for a platform

        Args:
            platform: Platform name

        Returns:
            List of required field names
        """
        constraints = PlatformConstraints.get_constraints(platform)
        required = []

        if constraints.get('media_required') or constraints.get('video_required'):
            required.append('media')

        if constraints.get('title_required'):
            required.append('title')

        if constraints.get('board_required'):
            required.append('board')

        return required

    @staticmethod
    def validate_caption(platform: str, caption: str) -> ValidationResult:
        """
        Validate caption length and content against platform rules

        Args:
            platform: Platform name
            caption: The caption/text to validate

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            result.add_warning(f"Unknown platform '{platform}', skipping caption validation")
            return result

        if not caption:
            # Caption is optional for most platforms
            return result

        # Check caption length
        max_length = constraints.get('caption_max_length')
        if max_length and len(caption) > max_length:
            result.add_error(
                f"Caption exceeds {platform} maximum length of {max_length} characters "
                f"(current: {len(caption)})"
            )
        elif max_length and len(caption) > max_length * 0.9:
            result.add_warning(
                f"Caption is close to {platform} maximum length ({len(caption)}/{max_length})"
            )

        # Check hashtag count (Instagram specific)
        if platform.lower() == 'instagram':
            hashtag_count = len(re.findall(r'#\w+', caption))
            max_hashtags = constraints.get('hashtag_max', 30)
            if hashtag_count > max_hashtags:
                result.add_error(
                    f"Instagram allows maximum {max_hashtags} hashtags (found: {hashtag_count})"
                )
            elif hashtag_count > max_hashtags * 0.8:
                result.add_warning(
                    f"High hashtag count ({hashtag_count}/{max_hashtags}) - consider reducing"
                )

        # Warn about X/Twitter threading if text is long
        if platform.lower() == 'x' and len(caption) > 280:
            thread_posts_needed = (len(caption) // 280) + 1
            max_thread = constraints.get('thread_max_posts', 80)
            if thread_posts_needed > max_thread:
                result.add_error(
                    f"Caption would require {thread_posts_needed} thread posts, "
                    f"exceeding maximum of {max_thread}"
                )
            else:
                result.add_warning(
                    f"Caption exceeds 280 chars - will need {thread_posts_needed} thread posts"
                )

        return result

    @staticmethod
    def validate_title(platform: str, title: str) -> ValidationResult:
        """
        Validate title for platforms that require it (YouTube, Pinterest)

        Args:
            platform: Platform name
            title: The title to validate

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            result.add_warning(f"Unknown platform '{platform}', skipping title validation")
            return result

        # Check if title is required
        if constraints.get('title_required') and not title:
            result.add_error(f"{platform} requires a title")
            return result

        if not title:
            return result

        # Check title length
        max_length = constraints.get('title_max_length')
        if max_length and len(title) > max_length:
            result.add_error(
                f"Title exceeds {platform} maximum length of {max_length} characters "
                f"(current: {len(title)})"
            )

        # Check for forbidden characters
        forbidden_chars = constraints.get('forbidden_title_chars', [])
        for char in forbidden_chars:
            if char in title:
                result.add_error(
                    f"Title contains forbidden character '{char}' for {platform}"
                )

        return result

    @staticmethod
    def validate_media(platform: str, asset: Dict) -> ValidationResult:
        """
        Validate media against platform requirements

        Args:
            platform: Platform name
            asset: Dict containing media info:
                - type: 'image' or 'video'
                - size_mb: File size in megabytes
                - duration_sec: Video duration in seconds (for videos)
                - format: File format (e.g., 'mp4', 'jpeg')
                - width: Width in pixels (optional)
                - height: Height in pixels (optional)
                - resolution: Resolution (optional, for TikTok)

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            result.add_warning(f"Unknown platform '{platform}', skipping media validation")
            return result

        if not asset:
            # Check if media is required
            if constraints.get('media_required') or constraints.get('video_required'):
                result.add_error(f"{platform} requires media")
            return result

        media_type = asset.get('type', '').lower()
        size_mb = asset.get('size_mb', 0)
        duration_sec = asset.get('duration_sec')
        format_ext = asset.get('format', '').lower().lstrip('.')
        width = asset.get('width')
        height = asset.get('height')
        resolution = asset.get('resolution')

        # Check if video is specifically required
        if constraints.get('video_required') and media_type != 'video':
            result.add_error(f"{platform} requires video content")

        # Validate based on media type
        if media_type == 'image':
            result.merge(PlatformConstraints._validate_image(
                platform, constraints, size_mb, format_ext, width, height
            ))
        elif media_type == 'video':
            result.merge(PlatformConstraints._validate_video(
                platform, constraints, size_mb, duration_sec, format_ext,
                width, height, resolution, asset.get('is_short', False)
            ))
        else:
            result.add_warning(f"Unknown media type '{media_type}'")

        return result

    @staticmethod
    def _validate_image(
        platform: str,
        constraints: Dict,
        size_mb: float,
        format_ext: str,
        width: int = None,
        height: int = None
    ) -> ValidationResult:
        """Validate image-specific constraints"""
        result = ValidationResult(valid=True)

        # Check file size
        max_size = constraints.get('image_max_size_mb')
        if max_size and size_mb > max_size:
            result.add_error(
                f"Image size ({size_mb:.1f}MB) exceeds {platform} maximum of {max_size}MB"
            )

        # Check format
        supported_formats = constraints.get('supported_image_formats', [])
        if supported_formats and format_ext and format_ext not in supported_formats:
            result.add_error(
                f"Image format '{format_ext}' not supported by {platform}. "
                f"Supported: {', '.join(supported_formats)}"
            )

        # Check aspect ratio if dimensions provided
        if width and height and 'aspect_ratios' in constraints:
            aspect_ratio = width / height
            min_ratio = constraints['aspect_ratios'].get('min', 0)
            max_ratio = constraints['aspect_ratios'].get('max', float('inf'))

            if aspect_ratio < min_ratio or aspect_ratio > max_ratio:
                result.add_warning(
                    f"Image aspect ratio ({aspect_ratio:.2f}) outside {platform} "
                    f"recommended range ({min_ratio}-{max_ratio})"
                )

        return result

    @staticmethod
    def _validate_video(
        platform: str,
        constraints: Dict,
        size_mb: float,
        duration_sec: float = None,
        format_ext: str = None,
        width: int = None,
        height: int = None,
        resolution: int = None,
        is_short: bool = False
    ) -> ValidationResult:
        """Validate video-specific constraints"""
        result = ValidationResult(valid=True)

        # Check file size
        max_size = constraints.get('video_max_size_mb')
        if max_size and size_mb > max_size:
            result.add_error(
                f"Video size ({size_mb:.1f}MB) exceeds {platform} maximum of {max_size}MB"
            )

        # Check format
        supported_formats = constraints.get('supported_video_formats', [])
        if supported_formats and format_ext and format_ext not in supported_formats:
            result.add_error(
                f"Video format '{format_ext}' not supported by {platform}. "
                f"Supported: {', '.join(supported_formats)}"
            )

        # Check duration
        if duration_sec is not None:
            min_duration = constraints.get('video_min_duration_sec')

            # Use shorts max duration if applicable
            if is_short and 'shorts_max_duration_sec' in constraints:
                max_duration = constraints.get('shorts_max_duration_sec')
            else:
                max_duration = constraints.get('video_max_duration_sec')

            if min_duration and duration_sec < min_duration:
                result.add_error(
                    f"Video duration ({duration_sec:.1f}s) below {platform} "
                    f"minimum of {min_duration}s"
                )

            if max_duration and duration_sec > max_duration:
                result.add_error(
                    f"Video duration ({duration_sec:.1f}s) exceeds {platform} "
                    f"maximum of {max_duration}s ({max_duration // 60} min)"
                )

        # Check resolution (TikTok specific)
        if resolution is not None:
            min_res = constraints.get('resolution_min')
            max_res = constraints.get('resolution_max')

            if min_res and resolution < min_res:
                result.add_error(
                    f"Video resolution ({resolution}p) below {platform} "
                    f"minimum of {min_res}p"
                )

            if max_res and resolution > max_res:
                result.add_error(
                    f"Video resolution ({resolution}p) exceeds {platform} "
                    f"maximum of {max_res}p"
                )

        # Check aspect ratio if dimensions provided
        if width and height and 'aspect_ratios' in constraints:
            aspect_ratio = width / height
            min_ratio = constraints['aspect_ratios'].get('min', 0)
            max_ratio = constraints['aspect_ratios'].get('max', float('inf'))

            if aspect_ratio < min_ratio or aspect_ratio > max_ratio:
                result.add_warning(
                    f"Video aspect ratio ({aspect_ratio:.2f}) outside {platform} "
                    f"recommended range ({min_ratio}-{max_ratio})"
                )

        return result

    @staticmethod
    def validate_tags(platform: str, tags: List[str]) -> ValidationResult:
        """
        Validate tags/keywords for platforms that support them

        Args:
            platform: Platform name
            tags: List of tags

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            return result

        if not tags:
            return result

        # Check total tag character count (YouTube)
        max_chars = constraints.get('tags_max')
        if max_chars:
            total_chars = sum(len(tag) for tag in tags)
            if total_chars > max_chars:
                result.add_error(
                    f"Total tag characters ({total_chars}) exceeds {platform} "
                    f"maximum of {max_chars}"
                )

        return result

    @staticmethod
    def validate_privacy(platform: str, privacy: str) -> ValidationResult:
        """
        Validate privacy setting for a platform

        Args:
            platform: Platform name
            privacy: Privacy setting (e.g., 'PUBLIC', 'PRIVATE')

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            return result

        valid_options = constraints.get('privacy_options', [])
        if valid_options and privacy and privacy.upper() not in valid_options:
            result.add_error(
                f"Invalid privacy setting '{privacy}' for {platform}. "
                f"Valid options: {', '.join(valid_options)}"
            )

        return result

    @staticmethod
    def validate_post_type(platform: str, post_type: str) -> ValidationResult:
        """
        Validate post type for platforms that support multiple types

        Args:
            platform: Platform name
            post_type: Post type (e.g., 'FEED', 'REEL', 'STORY')

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            return result

        valid_types = constraints.get('post_types', [])
        if valid_types and post_type and post_type.upper() not in valid_types:
            result.add_error(
                f"Invalid post type '{post_type}' for {platform}. "
                f"Valid types: {', '.join(valid_types)}"
            )

        return result

    @staticmethod
    def validate_carousel(platform: str, slide_count: int) -> ValidationResult:
        """
        Validate carousel/multi-image post

        Args:
            platform: Platform name
            slide_count: Number of slides/images

        Returns:
            ValidationResult with any errors or warnings
        """
        result = ValidationResult(valid=True)
        constraints = PlatformConstraints.get_constraints(platform)

        if not constraints:
            return result

        max_slides = constraints.get('carousel_max_slides')
        if max_slides and slide_count > max_slides:
            result.add_error(
                f"Carousel has {slide_count} slides, exceeds {platform} "
                f"maximum of {max_slides}"
            )

        return result

    @staticmethod
    def validate(publication: Dict, asset: Dict = None) -> ValidationResult:
        """
        Validate a complete publication against platform rules

        Args:
            publication: Dict containing publication data:
                - platform: Platform name (required)
                - caption/content: Post text
                - title: Title (for YouTube, Pinterest)
                - tags: List of tags
                - privacy: Privacy setting
                - post_type: Type of post (FEED, REEL, etc.)
                - board: Pinterest board (for Pinterest)
                - slides: Number of carousel slides

            asset: Dict containing media info (optional):
                - type: 'image' or 'video'
                - size_mb: File size in megabytes
                - duration_sec: Video duration in seconds
                - format: File format
                - width: Width in pixels
                - height: Height in pixels

        Returns:
            ValidationResult with all errors and warnings
        """
        result = ValidationResult(valid=True)

        # Get platform from publication
        platform = publication.get('platform', publication.get('network', ''))
        if not platform:
            result.add_error("No platform specified in publication")
            return result

        platform = PlatformConstraints._normalize_platform(platform)

        # Check if platform is supported
        if platform not in PLATFORM_CONSTRAINTS:
            result.add_warning(f"Unknown platform '{platform}', limited validation available")

        constraints = PlatformConstraints.get_constraints(platform)

        # Validate required fields (title is validated separately in validate_title)
        required_fields = PlatformConstraints.get_required_fields(platform)
        for field in required_fields:
            if field == 'media' and not asset:
                result.add_error(f"{platform} requires media content")
            elif field == 'board' and not publication.get('board'):
                result.add_error(f"{platform} requires a board to be specified")

        # Validate caption/content
        caption = publication.get('caption', publication.get('content', ''))
        if caption:
            result.merge(PlatformConstraints.validate_caption(platform, caption))

        # Validate title
        title = publication.get('title')
        if title or constraints.get('title_required'):
            result.merge(PlatformConstraints.validate_title(platform, title))

        # Validate description (Pinterest, YouTube)
        description = publication.get('description')
        if description:
            max_desc_length = constraints.get('description_max_length')
            if max_desc_length and len(description) > max_desc_length:
                result.add_error(
                    f"Description exceeds {platform} maximum of {max_desc_length} "
                    f"characters (current: {len(description)})"
                )

        # Validate media
        if asset:
            result.merge(PlatformConstraints.validate_media(platform, asset))

        # Validate tags
        tags = publication.get('tags')
        if tags:
            result.merge(PlatformConstraints.validate_tags(platform, tags))

        # Validate privacy
        privacy = publication.get('privacy', publication.get('visibility'))
        if privacy:
            result.merge(PlatformConstraints.validate_privacy(platform, privacy))

        # Validate post type
        post_type = publication.get('post_type', publication.get('postType'))
        if post_type:
            result.merge(PlatformConstraints.validate_post_type(platform, post_type))

        # Validate carousel
        slides = publication.get('slides', publication.get('slide_count'))
        if slides:
            result.merge(PlatformConstraints.validate_carousel(platform, slides))

        # Validate reply permissions (X/Twitter)
        reply_permission = publication.get('reply_permission')
        if reply_permission and platform == 'x':
            valid_permissions = constraints.get('reply_permissions', [])
            if valid_permissions and reply_permission.upper() not in valid_permissions:
                result.add_error(
                    f"Invalid reply permission '{reply_permission}' for X. "
                    f"Valid: {', '.join(valid_permissions)}"
                )

        return result


# Convenience functions for quick validation
def validate_post(platform: str, content: str, media: Dict = None, **kwargs) -> ValidationResult:
    """
    Quick validation function for posts

    Args:
        platform: Target platform
        content: Post caption/content
        media: Optional media dict with type, size_mb, duration_sec, format
        **kwargs: Additional publication fields (title, tags, privacy, etc.)

    Returns:
        ValidationResult with errors and warnings

    Example:
        result = validate_post(
            'instagram',
            'Check out my new track! #music #newrelease',
            media={'type': 'video', 'size_mb': 50, 'duration_sec': 60, 'format': 'mp4'}
        )
        if not result.valid:
            print("Errors:", result.errors)
    """
    publication = {
        'platform': platform,
        'content': content,
        **kwargs
    }
    return PlatformConstraints.validate(publication, media)


def get_platform_limits(platform: str) -> Dict:
    """
    Get human-readable limits for a platform

    Args:
        platform: Platform name

    Returns:
        Dict with formatted limit information
    """
    constraints = PlatformConstraints.get_constraints(platform)
    if not constraints:
        return {}

    limits = {}

    if 'caption_max_length' in constraints:
        limits['caption'] = f"{constraints['caption_max_length']} characters"

    if 'title_max_length' in constraints:
        limits['title'] = f"{constraints['title_max_length']} characters"

    if 'description_max_length' in constraints:
        limits['description'] = f"{constraints['description_max_length']} characters"

    if 'hashtag_max' in constraints:
        limits['hashtags'] = f"{constraints['hashtag_max']} max"

    if 'image_max_size_mb' in constraints:
        limits['image_size'] = f"{constraints['image_max_size_mb']}MB max"

    if 'video_max_size_mb' in constraints:
        limits['video_size'] = f"{constraints['video_max_size_mb']}MB max"

    if 'video_max_duration_sec' in constraints:
        duration = constraints['video_max_duration_sec']
        if duration >= 3600:
            limits['video_duration'] = f"{duration // 3600}h max"
        else:
            limits['video_duration'] = f"{duration // 60}min max"

    if 'supported_image_formats' in constraints:
        limits['image_formats'] = ', '.join(constraints['supported_image_formats'])

    if 'supported_video_formats' in constraints:
        limits['video_formats'] = ', '.join(constraints['supported_video_formats'])

    if 'post_types' in constraints:
        limits['post_types'] = ', '.join(constraints['post_types'])

    return limits
