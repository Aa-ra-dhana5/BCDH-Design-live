"""
Asset Manager Module
Handles Google Drive asset ingestion, FFprobe metadata extraction, and asset cataloging.

This module implements:
- Workflow 01: Drive Ingest + Metadata Scan
- Workflow 02: Tagging Assistant (AI suggestions)
"""

import logging
import subprocess
import json
import uuid
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

# Supported file extensions
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.webm', '.mkv', '.m4v', '.wmv', '.flv'}
AUDIO_EXTENSIONS = {'.mp3', '.wav', '.aac', '.flac', '.ogg', '.m4a'}
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'}


class AssetManager:
    """
    Manages video/audio assets from Google Drive.

    Responsibilities:
    - Scan Drive folders and catalog assets
    - Extract technical metadata via FFprobe
    - Track asset usage and availability
    - Provide AI-assisted tagging
    """

    def __init__(self, db, drive_client=None, cache_dir: str = None):
        """
        Initialize AssetManager.

        Args:
            db: Database instance
            drive_client: GoogleDriveClient instance (optional)
            cache_dir: Local directory for temporary file downloads
        """
        self.db = db
        self.drive_client = drive_client
        self.cache_dir = cache_dir or '/tmp/bryzant_asset_cache'

        # Ensure cache directory exists
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)

    def extract_metadata_ffprobe(self, file_path: str) -> Dict:
        """
        Extract technical metadata from a video/audio file using FFprobe.

        Args:
            file_path: Path to the local file

        Returns:
            Dict with metadata (duration, fps, resolution, orientation, etc.)
        """
        if not os.path.exists(file_path):
            return {'success': False, 'error': f'File not found: {file_path}'}

        try:
            # Run ffprobe
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            if result.returncode != 0:
                return {
                    'success': False,
                    'error': f'FFprobe error: {result.stderr}'
                }

            probe_data = json.loads(result.stdout)

            # Extract relevant info
            metadata = {
                'success': True,
                'duration_sec': None,
                'fps': None,
                'resolution': None,
                'width': None,
                'height': None,
                'orientation': None,
                'codec': None,
                'bitrate': None,
                'has_audio': False,
                'audio_codec': None
            }

            # Get format info
            if 'format' in probe_data:
                fmt = probe_data['format']
                metadata['duration_sec'] = float(fmt.get('duration', 0))
                metadata['bitrate'] = int(fmt.get('bit_rate', 0))

            # Get stream info
            for stream in probe_data.get('streams', []):
                if stream['codec_type'] == 'video':
                    metadata['width'] = stream.get('width')
                    metadata['height'] = stream.get('height')
                    metadata['codec'] = stream.get('codec_name')

                    # Calculate FPS
                    if 'r_frame_rate' in stream:
                        num, den = map(int, stream['r_frame_rate'].split('/'))
                        if den > 0:
                            metadata['fps'] = round(num / den, 2)

                    # Set resolution string
                    if metadata['width'] and metadata['height']:
                        metadata['resolution'] = f"{metadata['width']}x{metadata['height']}"

                        # Determine orientation
                        if metadata['height'] > metadata['width']:
                            metadata['orientation'] = 'vertical'
                        elif metadata['width'] > metadata['height']:
                            metadata['orientation'] = 'horizontal'
                        else:
                            metadata['orientation'] = 'square'

                elif stream['codec_type'] == 'audio':
                    metadata['has_audio'] = True
                    metadata['audio_codec'] = stream.get('codec_name')

            return metadata

        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'FFprobe timeout'}
        except json.JSONDecodeError as e:
            return {'success': False, 'error': f'JSON parse error: {e}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def determine_asset_type(self, filename: str) -> str:
        """Determine asset type from filename extension."""
        ext = Path(filename).suffix.lower()

        if ext in VIDEO_EXTENSIONS:
            return 'video'
        elif ext in AUDIO_EXTENSIONS:
            return 'audio'
        elif ext in IMAGE_EXTENSIONS:
            return 'overlay'
        else:
            return 'unknown'

    def classify_asset_folder(self, drive_path: str) -> str:
        """
        Classify asset type based on Drive folder path.

        Expected folder structure:
        - /BROLL/ -> broll
        - /LOOPS/ -> loop
        - /AUDIO_SNIPPETS/ -> audio
        - /OVERLAYS/ -> overlay
        """
        path_lower = drive_path.lower()

        if 'broll' in path_lower or 'b-roll' in path_lower:
            return 'broll'
        elif 'loop' in path_lower:
            return 'loop'
        elif 'audio' in path_lower or 'snippet' in path_lower:
            return 'audio'
        elif 'overlay' in path_lower or 'template' in path_lower:
            return 'overlay'
        else:
            return 'video'  # Default to video

    def ingest_local_file(self, file_path: str, drive_file_id: str = None,
                          drive_path: str = None) -> Dict:
        """
        Ingest a local file into the asset catalog.

        Args:
            file_path: Path to local file
            drive_file_id: Optional Google Drive file ID
            drive_path: Optional Drive folder path

        Returns:
            Dict with asset record and metadata
        """
        filename = os.path.basename(file_path)

        # Check if already ingested
        if drive_file_id:
            existing = self.db.get_drive_asset_by_file_id(drive_file_id)
            if existing:
                logger.info(f"Asset already exists: {filename} (id={existing['id']})")
                return {
                    'success': True,
                    'already_exists': True,
                    'asset': existing
                }

        # Determine asset type
        file_type = self.determine_asset_type(filename)
        if drive_path:
            folder_type = self.classify_asset_folder(drive_path)
            # Folder classification takes precedence for ambiguous files
            if file_type == 'video' and folder_type in ['broll', 'loop']:
                file_type = folder_type

        # Extract metadata
        metadata = self.extract_metadata_ffprobe(file_path)

        if not metadata['success']:
            logger.warning(f"Failed to extract metadata for {filename}: {metadata.get('error')}")
            # Continue with partial data

        # Generate asset ID
        asset_id = str(uuid.uuid4())

        # Create asset record
        asset = self.db.create_drive_asset(
            asset_id=asset_id,
            drive_file_id=drive_file_id or f"local-{uuid.uuid4().hex[:8]}",
            drive_path=drive_path,
            filename=filename,
            asset_type=file_type,
            duration_sec=metadata.get('duration_sec'),
            fps=metadata.get('fps'),
            resolution=metadata.get('resolution'),
            orientation=metadata.get('orientation')
        )

        logger.info(f"Ingested asset: {filename} (type={file_type}, duration={metadata.get('duration_sec')}s)")

        return {
            'success': True,
            'asset': asset,
            'metadata': metadata
        }

    def scan_local_folder(self, folder_path: str, drive_path: str = None,
                           recursive: bool = True) -> Dict:
        """
        Scan a local folder and ingest all supported media files.

        Args:
            folder_path: Path to local folder
            drive_path: Optional Drive path prefix for classification
            recursive: Whether to scan subfolders

        Returns:
            Dict with scan results
        """
        folder = Path(folder_path)
        if not folder.exists():
            return {'success': False, 'error': f'Folder not found: {folder_path}'}

        results = {
            'success': True,
            'scanned': 0,
            'ingested': 0,
            'skipped': 0,
            'errors': [],
            'assets': []
        }

        # Get all files
        if recursive:
            files = list(folder.rglob('*'))
        else:
            files = list(folder.glob('*'))

        # Filter to supported extensions
        supported_extensions = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS | IMAGE_EXTENSIONS
        media_files = [f for f in files if f.is_file() and f.suffix.lower() in supported_extensions]

        logger.info(f"Found {len(media_files)} media files in {folder_path}")

        for file_path in media_files:
            results['scanned'] += 1

            # Determine relative drive path
            rel_path = file_path.relative_to(folder)
            current_drive_path = f"{drive_path}/{rel_path.parent}" if drive_path else str(rel_path.parent)

            try:
                ingest_result = self.ingest_local_file(
                    file_path=str(file_path),
                    drive_path=current_drive_path
                )

                if ingest_result['success']:
                    if ingest_result.get('already_exists'):
                        results['skipped'] += 1
                    else:
                        results['ingested'] += 1
                        results['assets'].append(ingest_result['asset'])
                else:
                    results['errors'].append({
                        'file': str(file_path),
                        'error': ingest_result.get('error')
                    })

            except Exception as e:
                logger.error(f"Error ingesting {file_path}: {e}")
                results['errors'].append({
                    'file': str(file_path),
                    'error': str(e)
                })

        logger.info(f"Scan complete: {results['ingested']} ingested, {results['skipped']} skipped, {len(results['errors'])} errors")

        return results

    def approve_tags(self, asset_id: int, mood: str = None, scene: str = None,
                     energy: int = None, color_temp: str = None,
                     has_people: str = None, quality_score: int = None) -> Dict:
        """
        Approve or set tags for an asset.

        Args:
            asset_id: Database ID of the asset
            mood: Mood tag (sunset, afterhour, chill, energy, deep)
            scene: Scene tag (beach, club, city, nature, abstract)
            energy: Energy level 1-5
            color_temp: Color temperature (warm, cold, neutral)
            has_people: Whether people are visible (yes, no, unknown)
            quality_score: Quality rating 1-5

        Returns:
            Updated asset record
        """
        update_data = {}

        if mood is not None:
            update_data['mood'] = mood
        if scene is not None:
            update_data['scene'] = scene
        if energy is not None:
            update_data['energy'] = energy
        if color_temp is not None:
            update_data['color_temp'] = color_temp
        if has_people is not None:
            update_data['has_people'] = has_people
        if quality_score is not None:
            update_data['quality_score'] = quality_score

        # If we have minimum required tags, mark as reviewed
        if mood and scene and energy:
            update_data['needs_review'] = 0

        asset = self.db.update_drive_asset(asset_id, **update_data)

        logger.info(f"Updated tags for asset {asset_id}: mood={mood}, scene={scene}, energy={energy}")

        return {
            'success': True,
            'asset': asset
        }

    def batch_approve_from_suggestions(self, asset_ids: List[int]) -> Dict:
        """
        Batch approve AI suggestions for multiple assets.

        Args:
            asset_ids: List of asset IDs to approve

        Returns:
            Dict with approval results
        """
        approved = 0
        skipped = 0
        errors = []

        for asset_id in asset_ids:
            asset = self.db.get_drive_asset(asset_id)
            if not asset:
                errors.append(f"Asset {asset_id} not found")
                continue

            # Check if has suggestions
            if not asset.get('mood_suggested'):
                skipped += 1
                continue

            # Apply suggestions
            update_data = {
                'needs_review': 0
            }
            if asset.get('mood_suggested'):
                update_data['mood'] = asset['mood_suggested']
            if asset.get('scene_suggested'):
                update_data['scene'] = asset['scene_suggested']
            if asset.get('energy_suggested'):
                update_data['energy'] = asset['energy_suggested']

            try:
                self.db.update_drive_asset(asset_id, **update_data)
                approved += 1
            except Exception as e:
                errors.append(f"Asset {asset_id}: {str(e)}")

        return {
            'success': len(errors) == 0,
            'approved': approved,
            'skipped': skipped,
            'errors': errors
        }

    def get_tagging_queue(self, limit: int = 30) -> List[Dict]:
        """
        Get assets that need human review/tagging.

        Returns assets with AI suggestions first, then untagged assets.
        """
        return self.db.get_drive_assets_needing_review(limit)

    def get_asset_summary(self) -> Dict:
        """Get summary statistics of all assets."""
        cursor = self.db.connection.cursor()

        # Total counts by type
        cursor.execute('''
            SELECT asset_type, COUNT(*) as count
            FROM drive_assets
            GROUP BY asset_type
        ''')
        by_type = {row['asset_type']: row['count'] for row in cursor.fetchall()}

        # Counts by orientation
        cursor.execute('''
            SELECT orientation, COUNT(*) as count
            FROM drive_assets
            WHERE orientation IS NOT NULL
            GROUP BY orientation
        ''')
        by_orientation = {row['orientation']: row['count'] for row in cursor.fetchall()}

        # Tagged vs untagged
        cursor.execute('''
            SELECT
                SUM(CASE WHEN needs_review = 0 THEN 1 ELSE 0 END) as tagged,
                SUM(CASE WHEN needs_review = 1 THEN 1 ELSE 0 END) as untagged
            FROM drive_assets
        ''')
        row = cursor.fetchone()
        tagged = row['tagged'] or 0
        untagged = row['untagged'] or 0

        # Total duration
        cursor.execute('SELECT SUM(duration_sec) as total FROM drive_assets')
        total_duration = cursor.fetchone()['total'] or 0

        return {
            'total_assets': tagged + untagged,
            'by_type': by_type,
            'by_orientation': by_orientation,
            'tagged': tagged,
            'untagged': untagged,
            'tagging_progress_pct': round(tagged / (tagged + untagged) * 100, 1) if (tagged + untagged) > 0 else 0,
            'total_duration_sec': total_duration,
            'total_duration_min': round(total_duration / 60, 1)
        }


class MoodTagger:
    """
    AI-assisted mood/scene tagging for video assets.

    Uses AI vision models to analyze video frames and suggest tags.
    """

    def __init__(self, content_processor=None):
        """
        Initialize MoodTagger.

        Args:
            content_processor: ContentProcessor instance for AI calls
        """
        self.content_processor = content_processor

    def extract_preview_frames(self, video_path: str, count: int = 4) -> List[str]:
        """
        Extract preview frames from a video for AI analysis.

        Args:
            video_path: Path to video file
            count: Number of frames to extract

        Returns:
            List of paths to extracted frame images
        """
        output_dir = Path(video_path).parent / 'frames'
        output_dir.mkdir(exist_ok=True)

        base_name = Path(video_path).stem
        frame_paths = []

        try:
            # Get video duration first
            probe_cmd = [
                'ffprobe', '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ]
            result = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=10)
            duration = float(result.stdout.strip())

            # Calculate frame timestamps (evenly distributed)
            timestamps = [duration * (i + 1) / (count + 1) for i in range(count)]

            for i, ts in enumerate(timestamps):
                output_path = output_dir / f"{base_name}_frame_{i}.jpg"

                cmd = [
                    'ffmpeg', '-y',
                    '-ss', str(ts),
                    '-i', video_path,
                    '-vframes', '1',
                    '-q:v', '2',
                    str(output_path)
                ]

                subprocess.run(cmd, capture_output=True, timeout=10)

                if output_path.exists():
                    frame_paths.append(str(output_path))

        except Exception as e:
            logger.error(f"Error extracting frames from {video_path}: {e}")

        return frame_paths

    def analyze_frames_with_ai(self, frame_paths: List[str]) -> Dict:
        """
        Analyze frames with AI vision model to suggest tags.

        Args:
            frame_paths: List of paths to frame images

        Returns:
            Dict with suggested tags
        """
        if not self.content_processor:
            return {
                'success': False,
                'error': 'ContentProcessor not configured'
            }

        if not frame_paths:
            return {
                'success': False,
                'error': 'No frames to analyze'
            }

        # Build prompt for AI analysis
        prompt = """Analyze these video frames and provide tags for a music video asset library.

Provide your analysis in this exact JSON format:
{
    "mood": "one of: sunset, afterhour, chill, energy, deep",
    "scene": "one of: beach, club, city, nature, abstract",
    "energy": "number 1-5 (1=very calm, 5=very energetic)",
    "color_temp": "one of: warm, cold, neutral",
    "has_people": "one of: yes, no, unknown",
    "confidence": "number 0-100"
}

Mood definitions:
- sunset: golden hour, warm light, relaxing, beach bars
- afterhour: dark, moody, underground, late night club
- chill: calm, peaceful, slow movement, relaxing
- energy: high energy, fast movement, peak hour, crowd
- deep: hypnotic, layered, abstract, meditative

Scene definitions:
- beach: ocean, sand, water, coastal
- club: nightclub, dancefloor, DJ booth, crowd
- city: urban, streets, skyline, buildings
- nature: forests, mountains, landscapes (not beach)
- abstract: patterns, visuals, non-representational

Only respond with the JSON object, no other text."""

        # TODO: Implement actual AI vision call
        # This would use content_processor or a vision API like GPT-4V, Claude Vision
        # For now, return placeholder

        return {
            'success': True,
            'suggested': {
                'mood': 'chill',
                'scene': 'abstract',
                'energy': 2,
                'color_temp': 'neutral',
                'has_people': 'no',
                'confidence': 50
            },
            'note': 'AI tagging not yet implemented - placeholder values'
        }

    def batch_suggest_tags(self, db, asset_ids: List[int]) -> Dict:
        """
        Generate AI tag suggestions for multiple assets.

        Args:
            db: Database instance
            asset_ids: List of asset IDs to process

        Returns:
            Dict with processing results
        """
        processed = 0
        errors = []

        for asset_id in asset_ids:
            asset = db.get_drive_asset(asset_id)
            if not asset:
                errors.append(f"Asset {asset_id} not found")
                continue

            # For now, just mark as needing review with no suggestions
            # Full implementation would:
            # 1. Download/locate file
            # 2. Extract frames
            # 3. Analyze with AI
            # 4. Store suggestions

            try:
                # Placeholder: Set default suggestions based on filename heuristics
                suggestions = self._heuristic_suggestions(asset['filename'])

                db.update_drive_asset(
                    asset_id,
                    mood_suggested=suggestions.get('mood'),
                    scene_suggested=suggestions.get('scene'),
                    energy_suggested=suggestions.get('energy')
                )
                processed += 1

            except Exception as e:
                errors.append(f"Asset {asset_id}: {str(e)}")

        return {
            'success': len(errors) == 0,
            'processed': processed,
            'errors': errors
        }

    def _heuristic_suggestions(self, filename: str) -> Dict:
        """Generate tag suggestions based on filename heuristics."""
        filename_lower = filename.lower()

        suggestions = {
            'mood': 'chill',
            'scene': 'abstract',
            'energy': 2
        }

        # Mood heuristics
        if any(word in filename_lower for word in ['sunset', 'golden', 'dusk', 'dawn']):
            suggestions['mood'] = 'sunset'
            suggestions['energy'] = 3
        elif any(word in filename_lower for word in ['night', 'dark', 'club', 'afterhour']):
            suggestions['mood'] = 'afterhour'
            suggestions['energy'] = 4
        elif any(word in filename_lower for word in ['energy', 'power', 'fast', 'drop']):
            suggestions['mood'] = 'energy'
            suggestions['energy'] = 5
        elif any(word in filename_lower for word in ['deep', 'hypnotic', 'minimal']):
            suggestions['mood'] = 'deep'
            suggestions['energy'] = 3
        elif any(word in filename_lower for word in ['chill', 'calm', 'slow', 'ambient']):
            suggestions['mood'] = 'chill'
            suggestions['energy'] = 1

        # Scene heuristics
        if any(word in filename_lower for word in ['beach', 'ocean', 'sea', 'wave', 'coast']):
            suggestions['scene'] = 'beach'
        elif any(word in filename_lower for word in ['club', 'dj', 'crowd', 'party', 'dance']):
            suggestions['scene'] = 'club'
        elif any(word in filename_lower for word in ['city', 'urban', 'street', 'building']):
            suggestions['scene'] = 'city'
        elif any(word in filename_lower for word in ['nature', 'forest', 'mountain', 'tree']):
            suggestions['scene'] = 'nature'

        return suggestions
