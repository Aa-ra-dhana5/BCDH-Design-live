"""
Shorts Renderer Module
FFmpeg-based video rendering for daily mood shorts.

Creates professional 30-second vertical videos with:
- Multiple clips concatenated (1.5-2.5s segments)
- Text overlays at beat points (hook, mood, CTA)
- Audio mixing
- Brand overlays (logo, film grain optional)
"""

import logging
import subprocess
import os
import json
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Default render settings
DEFAULT_SETTINGS = {
    'output_width': 1080,
    'output_height': 1920,
    'fps': 30,
    'duration_sec': 30,
    'clip_min_sec': 1.5,
    'clip_max_sec': 2.5,
    'codec': 'libx264',
    'audio_codec': 'aac',
    'crf': 23,  # Quality (lower = better, 18-28 typical)
    'preset': 'medium',  # Encoding speed vs compression
    'audio_bitrate': '192k',
}

# Text overlay styles
TEXT_STYLES = {
    'dot_brand': {
        'font': 'Arial-Bold',
        'fontsize': 72,
        'fontcolor': 'white',
        'borderw': 3,
        'bordercolor': 'black',
        'shadowcolor': 'black@0.5',
        'shadowx': 4,
        'shadowy': 4,
    },
    'minimal': {
        'font': 'Arial',
        'fontsize': 56,
        'fontcolor': 'white@0.9',
        'borderw': 0,
        'shadowcolor': 'black@0.3',
        'shadowx': 2,
        'shadowy': 2,
    },
    'bold': {
        'font': 'Impact',
        'fontsize': 84,
        'fontcolor': 'white',
        'borderw': 4,
        'bordercolor': 'black',
    }
}

# Beat timing for text overlays (in seconds)
DEFAULT_BEATS = {
    'hook': (0.5, 3.0),      # Beat 1: 0.5s - 3s
    'mood': (10.0, 14.0),    # Beat 2: 10s - 14s
    'cta': (25.0, 29.5),     # Beat 3: 25s - 29.5s
}


@dataclass
class ClipInfo:
    """Information about a video clip to include in render."""
    path: str
    duration: float
    start_time: float = 0.0  # Where to start in the source clip
    use_duration: float = 2.0  # How long to use from this clip


@dataclass
class TextOverlay:
    """Text overlay configuration."""
    text: str
    start_time: float
    end_time: float
    position: str = 'center'  # center, top, bottom
    style: str = 'dot_brand'


class ShortsRenderer:
    """
    FFmpeg-based video renderer for creating daily mood shorts.

    Workflow:
    1. Prepare clips (scale, trim)
    2. Concatenate clips
    3. Add text overlays
    4. Mix audio
    5. Apply final filters (optional grain, color grade)
    6. Output final video
    """

    def __init__(self, output_dir: str = None, settings: Dict = None):
        """
        Initialize ShortsRenderer.

        Args:
            output_dir: Directory for rendered outputs
            settings: Override default render settings
        """
        self.output_dir = output_dir or '/tmp/bryzant_renders'
        self.settings = {**DEFAULT_SETTINGS, **(settings or {})}
        self.temp_dir = tempfile.mkdtemp(prefix='bryzant_render_')

        # FFmpeg executable paths (auto-detect)
        self.ffmpeg_path = self._find_ffmpeg('ffmpeg')
        self.ffprobe_path = self._find_ffmpeg('ffprobe')

        # Ensure output directory exists
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    def _find_ffmpeg(self, executable: str) -> str:
        """Find FFmpeg executable, checking common locations on Windows."""
        import shutil

        # Check if in PATH
        path = shutil.which(executable)
        if path:
            return path

        # Common Windows locations
        common_paths = [
            f'C:/ffmpeg/bin/{executable}.exe',
            f'C:/Program Files/ffmpeg/bin/{executable}.exe',
            f'C:/Program Files (x86)/ffmpeg/bin/{executable}.exe',
            os.path.expanduser(f'~/AppData/Local/Programs/ffmpeg/bin/{executable}.exe'),
            os.path.expanduser(f'~/scoop/apps/ffmpeg/current/bin/{executable}.exe'),
        ]

        for p in common_paths:
            if os.path.exists(p):
                return p

        # Return default (will fail if not in PATH)
        return executable

    def check_ffmpeg(self) -> bool:
        """Check if FFmpeg is available."""
        try:
            result = subprocess.run(
                [self.ffmpeg_path, '-version'],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_video_info(self, video_path: str) -> Dict:
        """Get video metadata using ffprobe."""
        cmd = [
            self.ffprobe_path,
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            video_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                data = json.loads(result.stdout)

                # Extract key info
                info = {
                    'duration': float(data.get('format', {}).get('duration', 0)),
                    'width': None,
                    'height': None,
                    'fps': None,
                    'has_audio': False
                }

                for stream in data.get('streams', []):
                    if stream['codec_type'] == 'video':
                        info['width'] = stream.get('width')
                        info['height'] = stream.get('height')
                        if 'r_frame_rate' in stream:
                            num, den = map(int, stream['r_frame_rate'].split('/'))
                            if den > 0:
                                info['fps'] = num / den
                    elif stream['codec_type'] == 'audio':
                        info['has_audio'] = True

                return info
        except Exception as e:
            logger.error(f"Error getting video info: {e}")

        return {}

    def prepare_clip(self, clip: ClipInfo, index: int) -> str:
        """
        Prepare a single clip: scale to output size, trim to duration.

        Returns path to prepared clip.
        """
        output_path = os.path.join(self.temp_dir, f'clip_{index:03d}.mp4')

        w = self.settings['output_width']
        h = self.settings['output_height']
        fps = self.settings['fps']

        # Build filter for scaling (fit to 9:16, with padding if needed)
        # scale2ref scales to reference, pad adds black bars
        scale_filter = (
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black,"
            f"setsar=1,fps={fps}"
        )

        cmd = [
            self.ffmpeg_path, '-y',
            '-ss', str(clip.start_time),
            '-i', clip.path,
            '-t', str(clip.use_duration),
            '-vf', scale_filter,
            '-an',  # Remove audio (we'll add our own)
            '-c:v', self.settings['codec'],
            '-crf', str(self.settings['crf']),
            '-preset', 'fast',
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=60)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Failed to prepare clip {clip.path}: {result.stderr.decode()}")
        except Exception as e:
            logger.error(f"Error preparing clip: {e}")

        return None

    def concatenate_clips(self, clip_paths: List[str]) -> str:
        """
        Concatenate prepared clips into a single video.

        Returns path to concatenated video.
        """
        if not clip_paths:
            return None

        output_path = os.path.join(self.temp_dir, 'concatenated.mp4')

        # Create concat file
        concat_file = os.path.join(self.temp_dir, 'concat.txt')
        with open(concat_file, 'w') as f:
            for path in clip_paths:
                # Escape single quotes in path
                safe_path = path.replace("'", "'\\''")
                f.write(f"file '{safe_path}'\n")

        cmd = [
            self.ffmpeg_path, '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=120)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Concat failed: {result.stderr.decode()}")
        except Exception as e:
            logger.error(f"Error concatenating: {e}")

        return None

    def build_text_filter(self, overlays: List[TextOverlay]) -> str:
        """Build FFmpeg drawtext filter string for text overlays."""
        filters = []

        for overlay in overlays:
            style = TEXT_STYLES.get(overlay.style, TEXT_STYLES['dot_brand'])

            # Escape special characters in text
            text = overlay.text.replace("'", "'\\\\\\''").replace(":", "\\:")

            # Position
            if overlay.position == 'top':
                y_pos = 'h*0.15'
            elif overlay.position == 'bottom':
                y_pos = 'h*0.85-th'
            else:  # center
                y_pos = '(h-th)/2'

            # Build drawtext filter
            dt = (
                f"drawtext=text='{text}':"
                f"fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                f"fontsize={style['fontsize']}:"
                f"fontcolor={style['fontcolor']}:"
                f"x=(w-tw)/2:y={y_pos}:"
                f"enable='between(t,{overlay.start_time},{overlay.end_time})'"
            )

            # Add border/shadow if specified
            if style.get('borderw'):
                dt += f":borderw={style['borderw']}:bordercolor={style.get('bordercolor', 'black')}"
            if style.get('shadowx'):
                dt += f":shadowx={style['shadowx']}:shadowy={style['shadowy']}"
                if style.get('shadowcolor'):
                    dt += f":shadowcolor={style['shadowcolor']}"

            filters.append(dt)

        return ','.join(filters) if filters else None

    def add_text_overlays(self, video_path: str, overlays: List[TextOverlay]) -> str:
        """
        Add text overlays to video.

        Returns path to video with text.
        """
        if not overlays:
            return video_path

        output_path = os.path.join(self.temp_dir, 'with_text.mp4')

        text_filter = self.build_text_filter(overlays)
        if not text_filter:
            return video_path

        cmd = [
            self.ffmpeg_path, '-y',
            '-i', video_path,
            '-vf', text_filter,
            '-c:v', self.settings['codec'],
            '-crf', str(self.settings['crf']),
            '-preset', self.settings['preset'],
            '-c:a', 'copy',
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=180)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Text overlay failed: {result.stderr.decode()}")
        except Exception as e:
            logger.error(f"Error adding text: {e}")

        return video_path

    def add_audio(self, video_path: str, audio_path: str,
                  fade_in: float = 0.5, fade_out: float = 1.0) -> str:
        """
        Add audio track to video with fade in/out.

        Returns path to video with audio.
        """
        if not audio_path or not os.path.exists(audio_path):
            logger.warning("No audio file provided")
            return video_path

        output_path = os.path.join(self.temp_dir, 'with_audio.mp4')

        # Get video duration
        video_info = self.get_video_info(video_path)
        duration = video_info.get('duration', 30)

        # Audio filter: trim to video length, add fades
        audio_filter = (
            f"atrim=0:{duration},"
            f"afade=t=in:st=0:d={fade_in},"
            f"afade=t=out:st={duration - fade_out}:d={fade_out}"
        )

        cmd = [
            self.ffmpeg_path, '-y',
            '-i', video_path,
            '-i', audio_path,
            '-map', '0:v',
            '-map', '1:a',
            '-c:v', 'copy',
            '-c:a', self.settings['audio_codec'],
            '-b:a', self.settings['audio_bitrate'],
            '-af', audio_filter,
            '-shortest',
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=180)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Audio mix failed: {result.stderr.decode()}")
        except Exception as e:
            logger.error(f"Error adding audio: {e}")

        return video_path

    def add_brand_overlay(self, video_path: str, logo_path: str = None,
                          add_grain: bool = False) -> str:
        """
        Add brand overlay (logo) and optional film grain.

        Returns path to branded video.
        """
        output_path = os.path.join(self.temp_dir, 'branded.mp4')
        filters = []
        inputs = ['-i', video_path]

        # Add logo overlay
        if logo_path and os.path.exists(logo_path):
            inputs.extend(['-i', logo_path])
            # Position logo in bottom right corner, semi-transparent
            filters.append(
                "[0:v][1:v]overlay=W-w-30:H-h-30:format=auto,format=yuv420p"
            )

        # Add film grain effect (subtle)
        if add_grain:
            grain_filter = "noise=alls=5:allf=t+u"
            filters.append(grain_filter)

        if not filters:
            return video_path

        filter_str = ','.join(filters)

        cmd = [
            self.ffmpeg_path, '-y',
            *inputs,
            '-filter_complex', filter_str,
            '-c:v', self.settings['codec'],
            '-crf', str(self.settings['crf']),
            '-preset', self.settings['preset'],
            '-c:a', 'copy',
            output_path
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=180)
            if result.returncode == 0 and os.path.exists(output_path):
                return output_path
            else:
                logger.error(f"Brand overlay failed: {result.stderr.decode()}")
        except Exception as e:
            logger.error(f"Error adding brand: {e}")

        return video_path

    def calculate_clip_segments(self, clips: List[Dict], target_duration: float = 30) -> List[ClipInfo]:
        """
        Calculate how to segment clips to fill target duration.

        Distributes clips evenly with rhythmic cuts (1.5-2.5s each).
        """
        if not clips:
            return []

        clip_min = self.settings['clip_min_sec']
        clip_max = self.settings['clip_max_sec']
        avg_clip = (clip_min + clip_max) / 2

        # How many segments needed
        num_segments = int(target_duration / avg_clip)

        # Distribute clips across segments
        segments = []
        clip_index = 0
        remaining_duration = target_duration

        for i in range(num_segments):
            if remaining_duration <= 0:
                break

            clip = clips[clip_index % len(clips)]
            clip_index += 1

            # Vary segment duration for rhythm
            if i % 3 == 0:
                seg_duration = clip_min
            elif i % 3 == 1:
                seg_duration = clip_max
            else:
                seg_duration = avg_clip

            seg_duration = min(seg_duration, remaining_duration)

            # Random start point in source clip
            source_duration = clip.get('duration_sec', 10)
            max_start = max(0, source_duration - seg_duration - 1)
            start_time = (i * 1.7) % max_start if max_start > 0 else 0

            segments.append(ClipInfo(
                path=clip.get('local_path') or clip.get('drive_path', ''),
                duration=source_duration,
                start_time=start_time,
                use_duration=seg_duration
            ))

            remaining_duration -= seg_duration

        return segments

    def render_daily_short(self, clips: List[Dict], audio: Dict = None,
                           texts: Dict = None, output_name: str = None,
                           style: str = 'dot_brand',
                           logo_path: str = None,
                           add_grain: bool = False) -> Dict:
        """
        Render a complete daily short video.

        Args:
            clips: List of clip dicts with 'local_path', 'duration_sec'
            audio: Audio asset dict with 'local_path'
            texts: Dict with 'hook_text', 'mood_text', 'cta_text'
            output_name: Output filename (without extension)
            style: Text style ('dot_brand', 'minimal', 'bold')
            logo_path: Path to logo image for watermark
            add_grain: Whether to add film grain effect

        Returns:
            Dict with success status and output path
        """
        if not self.check_ffmpeg():
            return {'success': False, 'error': 'FFmpeg not available'}

        if not clips:
            return {'success': False, 'error': 'No clips provided'}

        logger.info(f"Starting render with {len(clips)} clips")

        try:
            # 1. Calculate clip segments
            segments = self.calculate_clip_segments(clips, self.settings['duration_sec'])

            if not segments:
                return {'success': False, 'error': 'Could not create clip segments'}

            logger.info(f"Created {len(segments)} segments")

            # 2. Prepare each clip
            prepared_paths = []
            for i, segment in enumerate(segments):
                if not os.path.exists(segment.path):
                    logger.warning(f"Clip not found: {segment.path}")
                    continue

                prepared = self.prepare_clip(segment, i)
                if prepared:
                    prepared_paths.append(prepared)

            if not prepared_paths:
                return {'success': False, 'error': 'No clips could be prepared'}

            logger.info(f"Prepared {len(prepared_paths)} clips")

            # 3. Concatenate clips
            concat_video = self.concatenate_clips(prepared_paths)
            if not concat_video:
                return {'success': False, 'error': 'Concatenation failed'}

            logger.info("Clips concatenated")

            # 4. Add text overlays
            current_video = concat_video
            if texts:
                overlays = []
                beats = DEFAULT_BEATS

                if texts.get('hook_text'):
                    overlays.append(TextOverlay(
                        text=texts['hook_text'],
                        start_time=beats['hook'][0],
                        end_time=beats['hook'][1],
                        position='center',
                        style=style
                    ))

                if texts.get('mood_text'):
                    overlays.append(TextOverlay(
                        text=texts['mood_text'],
                        start_time=beats['mood'][0],
                        end_time=beats['mood'][1],
                        position='center',
                        style=style
                    ))

                if texts.get('cta_text'):
                    overlays.append(TextOverlay(
                        text=texts['cta_text'],
                        start_time=beats['cta'][0],
                        end_time=beats['cta'][1],
                        position='bottom',
                        style=style
                    ))

                if overlays:
                    current_video = self.add_text_overlays(current_video, overlays)
                    logger.info(f"Added {len(overlays)} text overlays")

            # 5. Add audio
            if audio and audio.get('local_path'):
                current_video = self.add_audio(current_video, audio['local_path'])
                logger.info("Audio added")

            # 6. Add brand overlay
            if logo_path or add_grain:
                current_video = self.add_brand_overlay(
                    current_video,
                    logo_path=logo_path,
                    add_grain=add_grain
                )
                logger.info("Brand overlay added")

            # 7. Copy to output directory
            if not output_name:
                from datetime import datetime
                output_name = f"short_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            output_path = os.path.join(self.output_dir, f"{output_name}.mp4")

            import shutil
            shutil.copy2(current_video, output_path)

            # Get final video info
            final_info = self.get_video_info(output_path)

            logger.info(f"Render complete: {output_path}")

            return {
                'success': True,
                'output_path': output_path,
                'duration_sec': final_info.get('duration'),
                'resolution': f"{final_info.get('width')}x{final_info.get('height')}",
                'clips_used': len(prepared_paths)
            }

        except Exception as e:
            logger.error(f"Render failed: {e}")
            return {'success': False, 'error': str(e)}

        finally:
            # Cleanup temp files
            self._cleanup_temp()

    def _cleanup_temp(self):
        """Clean up temporary files."""
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
            # Recreate for next render
            self.temp_dir = tempfile.mkdtemp(prefix='bryzant_render_')
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")

    def render_from_db_record(self, db, render_id: int,
                               asset_base_path: str = None) -> Dict:
        """
        Render a short from a daily_renders database record.

        Args:
            db: Database instance
            render_id: ID of the daily_render record
            asset_base_path: Base path where assets are stored locally

        Returns:
            Dict with render result
        """
        render = db.get_daily_render(render_id)
        if not render:
            return {'success': False, 'error': f'Render {render_id} not found'}

        if render['status'] not in ['pending', 'failed']:
            return {
                'success': False,
                'error': f"Render status is '{render['status']}', expected 'pending'"
            }

        # Update status to rendering
        db.update_daily_render(render_id, status='rendering')

        try:
            # Get clip assets
            clips = []
            for asset_id in render['selected_asset_ids']:
                asset = db.get_drive_asset(asset_id)
                if asset:
                    # Determine local path
                    local_path = asset.get('local_path')
                    if not local_path and asset_base_path:
                        local_path = os.path.join(asset_base_path, asset['filename'])

                    if local_path and os.path.exists(local_path):
                        clips.append({
                            'local_path': local_path,
                            'duration_sec': asset.get('duration_sec', 10)
                        })

            if not clips:
                db.update_daily_render(render_id, status='failed',
                                       error_message='No clips found locally')
                return {'success': False, 'error': 'No clips found locally'}

            # Get audio asset
            audio = None
            if render.get('audio_asset_id'):
                audio_asset = db.get_drive_asset(render['audio_asset_id'])
                if audio_asset:
                    audio_path = audio_asset.get('local_path')
                    if not audio_path and asset_base_path:
                        audio_path = os.path.join(asset_base_path, audio_asset['filename'])
                    if audio_path and os.path.exists(audio_path):
                        audio = {'local_path': audio_path}

            # Build texts dict
            texts = {
                'hook_text': render.get('hook_text'),
                'mood_text': render.get('mood_text'),
                'cta_text': render.get('cta_text')
            }

            # Render
            output_name = f"short_{render['render_date']}_{render['mood']}"
            result = self.render_daily_short(
                clips=clips,
                audio=audio,
                texts=texts,
                output_name=output_name
            )

            if result['success']:
                # Update database
                db.update_daily_render(
                    render_id,
                    status='ready',
                    output_local_path=result['output_path'],
                    duration_sec=result.get('duration_sec'),
                    error_message=None
                )

                # Mark assets as used
                db.mark_assets_used(render['selected_asset_ids'])

            else:
                db.update_daily_render(
                    render_id,
                    status='failed',
                    error_message=result.get('error')
                )

            return result

        except Exception as e:
            db.update_daily_render(render_id, status='failed', error_message=str(e))
            return {'success': False, 'error': str(e)}
