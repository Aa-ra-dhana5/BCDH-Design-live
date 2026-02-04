"""
Google Drive Client Module
Handles Google Drive API integration for asset management.

Features:
- List files in folders
- Download files for processing
- Upload rendered shorts
- Sync asset metadata
"""

import logging
import os
import io
import mimetypes
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Google Drive API scopes needed
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',  # Read files
    'https://www.googleapis.com/auth/drive.file',       # Write to files created by app
]

# Video MIME types
VIDEO_MIMES = {
    'video/mp4', 'video/quicktime', 'video/x-msvideo',
    'video/webm', 'video/x-matroska', 'video/x-m4v'
}

# Audio MIME types
AUDIO_MIMES = {
    'audio/mpeg', 'audio/wav', 'audio/aac',
    'audio/flac', 'audio/ogg', 'audio/x-m4a'
}


class DriveClient:
    """
    Google Drive API client for asset management.

    Supports two authentication modes:
    1. Service Account (recommended for automation)
    2. OAuth2 (for user-interactive flows)
    """

    def __init__(self, credentials_path: str = None, token_path: str = None,
                 service_account: bool = False):
        """
        Initialize DriveClient.

        Args:
            credentials_path: Path to credentials.json or service account key
            token_path: Path to store/load OAuth token (not used for service account)
            service_account: Whether to use service account authentication
        """
        self.credentials_path = credentials_path or 'credentials.json'
        self.token_path = token_path or 'token.json'
        self.service_account = service_account
        self.service = None
        self._initialized = False

    def initialize(self) -> bool:
        """
        Initialize the Google Drive API service.

        Returns:
            True if initialization successful
        """
        try:
            from google.oauth2 import service_account as sa
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            creds = None

            if self.service_account:
                # Service account authentication
                if os.path.exists(self.credentials_path):
                    creds = sa.Credentials.from_service_account_file(
                        self.credentials_path,
                        scopes=SCOPES
                    )
                else:
                    logger.error(f"Service account key not found: {self.credentials_path}")
                    return False

            else:
                # OAuth2 authentication
                if os.path.exists(self.token_path):
                    creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)

                if not creds or not creds.valid:
                    if creds and creds.expired and creds.refresh_token:
                        creds.refresh(Request())
                    else:
                        if not os.path.exists(self.credentials_path):
                            logger.error(f"Credentials not found: {self.credentials_path}")
                            return False

                        flow = InstalledAppFlow.from_client_secrets_file(
                            self.credentials_path, SCOPES
                        )
                        creds = flow.run_local_server(port=0)

                    # Save token for future use
                    with open(self.token_path, 'w') as token:
                        token.write(creds.to_json())

            self.service = build('drive', 'v3', credentials=creds)
            self._initialized = True
            logger.info("Google Drive API initialized successfully")
            return True

        except ImportError as e:
            logger.error(f"Google API libraries not installed: {e}")
            logger.error("Install with: pip install google-api-python-client google-auth-oauthlib")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Drive API: {e}")
            return False

    def _ensure_initialized(self):
        """Ensure the service is initialized."""
        if not self._initialized:
            if not self.initialize():
                raise RuntimeError("Google Drive API not initialized")

    def list_folder(self, folder_id: str, file_types: List[str] = None,
                    page_size: int = 100, recursive: bool = False) -> List[Dict]:
        """
        List files in a Google Drive folder.

        Args:
            folder_id: Google Drive folder ID
            file_types: Filter by types ('video', 'audio', 'image')
            page_size: Number of results per page
            recursive: Whether to list subfolders recursively

        Returns:
            List of file metadata dicts
        """
        self._ensure_initialized()

        # Build MIME type filter
        mime_filter = ""
        if file_types:
            mime_types = []
            if 'video' in file_types:
                mime_types.extend(VIDEO_MIMES)
            if 'audio' in file_types:
                mime_types.extend(AUDIO_MIMES)
            if 'image' in file_types:
                mime_types.extend(['image/jpeg', 'image/png', 'image/gif', 'image/webp'])

            if mime_types:
                mime_clauses = [f"mimeType='{m}'" for m in mime_types]
                mime_filter = f" and ({' or '.join(mime_clauses)})"

        query = f"'{folder_id}' in parents and trashed=false{mime_filter}"

        files = []
        page_token = None

        try:
            while True:
                results = self.service.files().list(
                    q=query,
                    pageSize=page_size,
                    pageToken=page_token,
                    fields="nextPageToken, files(id, name, mimeType, size, createdTime, modifiedTime, parents)"
                ).execute()

                items = results.get('files', [])

                for item in items:
                    files.append({
                        'id': item['id'],
                        'name': item['name'],
                        'mime_type': item['mimeType'],
                        'size_bytes': int(item.get('size', 0)),
                        'created_time': item.get('createdTime'),
                        'modified_time': item.get('modifiedTime'),
                        'parent_id': folder_id
                    })

                    # Recursively list subfolders
                    if recursive and item['mimeType'] == 'application/vnd.google-apps.folder':
                        subfolder_files = self.list_folder(
                            item['id'],
                            file_types=file_types,
                            recursive=True
                        )
                        files.extend(subfolder_files)

                page_token = results.get('nextPageToken')
                if not page_token:
                    break

            logger.info(f"Listed {len(files)} files from folder {folder_id}")
            return files

        except Exception as e:
            logger.error(f"Error listing folder {folder_id}: {e}")
            return []

    def get_file_metadata(self, file_id: str) -> Optional[Dict]:
        """
        Get metadata for a specific file.

        Args:
            file_id: Google Drive file ID

        Returns:
            Dict with file metadata or None
        """
        self._ensure_initialized()

        try:
            file = self.service.files().get(
                fileId=file_id,
                fields="id, name, mimeType, size, createdTime, modifiedTime, parents, webViewLink, webContentLink"
            ).execute()

            return {
                'id': file['id'],
                'name': file['name'],
                'mime_type': file['mimeType'],
                'size_bytes': int(file.get('size', 0)),
                'created_time': file.get('createdTime'),
                'modified_time': file.get('modifiedTime'),
                'parents': file.get('parents', []),
                'web_view_link': file.get('webViewLink'),
                'web_content_link': file.get('webContentLink')
            }

        except Exception as e:
            logger.error(f"Error getting file metadata {file_id}: {e}")
            return None

    def download_file(self, file_id: str, local_path: str,
                      show_progress: bool = False) -> bool:
        """
        Download a file from Google Drive.

        Args:
            file_id: Google Drive file ID
            local_path: Local path to save the file
            show_progress: Whether to show download progress

        Returns:
            True if download successful
        """
        self._ensure_initialized()

        try:
            from googleapiclient.http import MediaIoBaseDownload

            # Ensure directory exists
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)

            request = self.service.files().get_media(fileId=file_id)

            with open(local_path, 'wb') as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if show_progress and status:
                        logger.info(f"Download {int(status.progress() * 100)}%")

            logger.info(f"Downloaded {file_id} to {local_path}")
            return True

        except Exception as e:
            logger.error(f"Error downloading file {file_id}: {e}")
            return False

    def upload_file(self, local_path: str, folder_id: str,
                    filename: str = None, mime_type: str = None) -> Optional[Dict]:
        """
        Upload a file to Google Drive.

        Args:
            local_path: Path to local file
            folder_id: Google Drive folder ID to upload to
            filename: Override filename (defaults to local filename)
            mime_type: Override MIME type (defaults to auto-detect)

        Returns:
            Dict with uploaded file metadata or None
        """
        self._ensure_initialized()

        if not os.path.exists(local_path):
            logger.error(f"Local file not found: {local_path}")
            return None

        try:
            from googleapiclient.http import MediaFileUpload

            if not filename:
                filename = os.path.basename(local_path)

            if not mime_type:
                mime_type, _ = mimetypes.guess_type(local_path)
                mime_type = mime_type or 'application/octet-stream'

            file_metadata = {
                'name': filename,
                'parents': [folder_id]
            }

            media = MediaFileUpload(
                local_path,
                mimetype=mime_type,
                resumable=True
            )

            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, mimeType, size, webViewLink'
            ).execute()

            logger.info(f"Uploaded {filename} to folder {folder_id}")

            return {
                'id': file['id'],
                'name': file['name'],
                'mime_type': file['mimeType'],
                'size_bytes': int(file.get('size', 0)),
                'web_view_link': file.get('webViewLink')
            }

        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            return None

    def create_folder(self, name: str, parent_id: str = None) -> Optional[str]:
        """
        Create a folder in Google Drive.

        Args:
            name: Folder name
            parent_id: Parent folder ID (root if not specified)

        Returns:
            Folder ID or None
        """
        self._ensure_initialized()

        try:
            file_metadata = {
                'name': name,
                'mimeType': 'application/vnd.google-apps.folder'
            }

            if parent_id:
                file_metadata['parents'] = [parent_id]

            file = self.service.files().create(
                body=file_metadata,
                fields='id'
            ).execute()

            logger.info(f"Created folder '{name}' with ID: {file['id']}")
            return file['id']

        except Exception as e:
            logger.error(f"Error creating folder: {e}")
            return None

    def get_or_create_folder(self, name: str, parent_id: str) -> Optional[str]:
        """
        Get existing folder or create it.

        Args:
            name: Folder name
            parent_id: Parent folder ID

        Returns:
            Folder ID or None
        """
        self._ensure_initialized()

        try:
            # Search for existing folder
            query = (
                f"name='{name}' and "
                f"'{parent_id}' in parents and "
                f"mimeType='application/vnd.google-apps.folder' and "
                f"trashed=false"
            )

            results = self.service.files().list(
                q=query,
                fields="files(id)"
            ).execute()

            files = results.get('files', [])

            if files:
                return files[0]['id']
            else:
                return self.create_folder(name, parent_id)

        except Exception as e:
            logger.error(f"Error getting/creating folder: {e}")
            return None


class DriveAssetSync:
    """
    Syncs Google Drive assets with local database.

    Implements Workflow 01: Drive Ingest + Metadata Scan
    """

    def __init__(self, drive_client: DriveClient, db, asset_manager,
                 cache_dir: str = None):
        """
        Initialize DriveAssetSync.

        Args:
            drive_client: DriveClient instance
            db: Database instance
            asset_manager: AssetManager instance
            cache_dir: Local directory for file cache
        """
        self.drive = drive_client
        self.db = db
        self.asset_manager = asset_manager
        self.cache_dir = cache_dir or '/tmp/bryzant_drive_cache'

        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)

    def sync_folder(self, folder_id: str, folder_path: str = None,
                    recursive: bool = True, extract_metadata: bool = True) -> Dict:
        """
        Sync a Google Drive folder to the asset database.

        Args:
            folder_id: Google Drive folder ID
            folder_path: Human-readable folder path (for classification)
            recursive: Whether to sync subfolders
            extract_metadata: Whether to download files for FFprobe analysis

        Returns:
            Dict with sync results
        """
        results = {
            'success': True,
            'scanned': 0,
            'new': 0,
            'updated': 0,
            'skipped': 0,
            'errors': []
        }

        # List all video/audio files
        files = self.drive.list_folder(
            folder_id,
            file_types=['video', 'audio'],
            recursive=recursive
        )

        logger.info(f"Found {len(files)} media files in Drive folder")
        results['scanned'] = len(files)

        for file_info in files:
            try:
                # Check if already in database
                existing = self.db.get_drive_asset_by_file_id(file_info['id'])

                if existing:
                    # Check if modified
                    if file_info.get('modified_time') == existing.get('modified_time'):
                        results['skipped'] += 1
                        continue

                # Determine asset type from MIME
                asset_type = self._mime_to_asset_type(file_info['mime_type'])

                # Extract metadata if requested
                metadata = {}
                if extract_metadata and asset_type in ['video', 'broll', 'loop']:
                    metadata = self._extract_drive_file_metadata(file_info['id'])

                if existing:
                    # Update existing
                    self.db.update_drive_asset(
                        existing['id'],
                        drive_path=folder_path,
                        **metadata
                    )
                    results['updated'] += 1
                else:
                    # Create new
                    import uuid
                    self.db.create_drive_asset(
                        asset_id=str(uuid.uuid4()),
                        drive_file_id=file_info['id'],
                        drive_path=folder_path,
                        filename=file_info['name'],
                        asset_type=asset_type,
                        **metadata
                    )
                    results['new'] += 1

            except Exception as e:
                logger.error(f"Error syncing {file_info['name']}: {e}")
                results['errors'].append({
                    'file': file_info['name'],
                    'error': str(e)
                })

        results['success'] = len(results['errors']) == 0

        logger.info(
            f"Sync complete: {results['new']} new, {results['updated']} updated, "
            f"{results['skipped']} skipped, {len(results['errors'])} errors"
        )

        return results

    def _mime_to_asset_type(self, mime_type: str) -> str:
        """Convert MIME type to asset type."""
        if mime_type in VIDEO_MIMES:
            return 'video'
        elif mime_type in AUDIO_MIMES:
            return 'audio'
        elif mime_type.startswith('image/'):
            return 'overlay'
        return 'unknown'

    def _extract_drive_file_metadata(self, file_id: str) -> Dict:
        """Download file temporarily and extract metadata."""
        # Create temp path
        temp_path = os.path.join(self.cache_dir, f"temp_{file_id}")

        try:
            # Download
            if self.drive.download_file(file_id, temp_path):
                # Extract metadata
                metadata = self.asset_manager.extract_metadata_ffprobe(temp_path)

                if metadata.get('success'):
                    return {
                        'duration_sec': metadata.get('duration_sec'),
                        'fps': metadata.get('fps'),
                        'resolution': metadata.get('resolution'),
                        'orientation': metadata.get('orientation')
                    }
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return {}

    def download_assets_for_render(self, asset_ids: List[int],
                                    output_dir: str = None) -> Dict:
        """
        Download assets needed for rendering.

        Args:
            asset_ids: List of database asset IDs
            output_dir: Directory to save files

        Returns:
            Dict mapping asset_id to local path
        """
        output_dir = output_dir or self.cache_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        downloaded = {}
        errors = []

        for asset_id in asset_ids:
            asset = self.db.get_drive_asset(asset_id)
            if not asset:
                errors.append(f"Asset {asset_id} not found")
                continue

            drive_file_id = asset.get('drive_file_id')
            if not drive_file_id:
                errors.append(f"Asset {asset_id} has no drive_file_id")
                continue

            local_path = os.path.join(output_dir, asset['filename'])

            # Skip if already downloaded
            if os.path.exists(local_path):
                downloaded[asset_id] = local_path
                continue

            if self.drive.download_file(drive_file_id, local_path):
                downloaded[asset_id] = local_path

                # Update asset with local path
                self.db.update_drive_asset(asset_id, local_path=local_path)
            else:
                errors.append(f"Failed to download {asset['filename']}")

        return {
            'downloaded': downloaded,
            'errors': errors
        }

    def upload_render(self, local_path: str, folder_id: str,
                      render_id: int = None) -> Optional[str]:
        """
        Upload a rendered short to Google Drive.

        Args:
            local_path: Path to rendered video
            folder_id: Google Drive folder for exports
            render_id: Database render ID to update

        Returns:
            Drive file ID or None
        """
        result = self.drive.upload_file(local_path, folder_id)

        if result and render_id:
            self.db.update_daily_render(
                render_id,
                output_drive_file_id=result['id']
            )

        return result['id'] if result else None
