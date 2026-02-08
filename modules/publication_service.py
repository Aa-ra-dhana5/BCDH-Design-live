"""
Publication Service
Orchestrates multi-platform social media posting via Metricool
"""

import logging
import uuid
import json
from datetime import datetime
from typing import Dict, List, Optional
from modules.database import Database
from modules.metricool_client import MetricoolClient
from modules.platform_constraints import PlatformConstraints, ValidationResult

logger = logging.getLogger(__name__)

# Status constants
STATUS_DRAFT = 'draft'
STATUS_QUEUED = 'queued'
STATUS_SCHEDULED = 'scheduled'
STATUS_PUBLISHED = 'published'
STATUS_FAILED = 'failed'
STATUS_CANCELLED = 'cancelled'


class PublicationService:
    """Orchestrates social media publications"""

    def __init__(self, database: Database, metricool_client: MetricoolClient):
        self.db = database
        self.metricool = metricool_client

    def create_post_with_publications(
        self,
        title_internal: str,
        default_caption: str,
        platforms: List[str],
        media_url: str = None,
        scheduled_time: datetime = None,
        platform_overrides: Dict[str, Dict] = None,
        created_by: str = None
    ) -> Dict:
        """
        Create a master post with publications for each platform

        Args:
            title_internal: Internal reference name
            default_caption: Default caption for all platforms
            platforms: List of platforms to publish to
            media_url: URL to media (image/video)
            scheduled_time: When to publish (None = draft)
            platform_overrides: Dict of platform -> {caption, title, first_comment, etc.}
            created_by: Who created this post

        Returns:
            Dict with post, publications, and any validation warnings
        """
        logger.info(f"Creating post '{title_internal}' for platforms: {platforms}")

        try:
            # Normalize media if provided
            asset = None
            asset_ids = []

            if media_url:
                asset = self._normalize_media_if_needed(media_url)
                if asset.get('success'):
                    # Create asset record in database
                    asset_record = self.db.create_social_asset(
                        asset_type=asset.get('type', 'image'),
                        source='url',
                        original_url=media_url,
                        public_url=asset.get('url'),
                        metricool_media_id=asset.get('media_id'),
                        mime_type=asset.get('content_type'),
                        duration_sec=asset.get('duration'),
                        width=asset.get('width'),
                        height=asset.get('height')
                    )
                    asset_ids = [asset_record['id']]
                    logger.info(f"Created asset record {asset_record['id']} for media")
                else:
                    logger.warning(f"Failed to normalize media: {asset.get('error')}")

            # Create master post
            post = self.db.create_social_post(
                title_internal=title_internal,
                default_caption=default_caption,
                asset_ids=asset_ids,
                created_by=created_by
            )

            logger.info(f"Created social post {post['id']}")

            # Create publications for each platform
            publications = []
            validation_warnings = {}
            platform_overrides = platform_overrides or {}

            for platform in platforms:
                platform = platform.lower()
                overrides = platform_overrides.get(platform, {})

                # Determine status based on scheduled time
                status = STATUS_DRAFT if scheduled_time is None else STATUS_QUEUED

                # Build publication data
                caption = overrides.get('caption', default_caption)
                scheduled_at = scheduled_time.isoformat() if scheduled_time else None

                # Create publication record
                publication = self.db.create_social_publication(
                    social_post_id=post['id'],
                    platform=platform,
                    caption=caption,
                    title=overrides.get('title'),
                    tags=overrides.get('tags'),
                    category=overrides.get('category'),
                    privacy=overrides.get('privacy', 'PUBLIC'),
                    first_comment=overrides.get('first_comment'),
                    link=overrides.get('link'),
                    utm_params=overrides.get('utm_params'),
                    scheduled_at_utc=scheduled_at,
                    status=status
                )

                publications.append(publication)
                logger.info(f"Created publication {publication['id']} for {platform}")

                # Validate against platform constraints
                asset_info = None
                if asset and asset.get('success'):
                    asset_info = {
                        'type': asset.get('type', 'image'),
                        'duration_sec': asset.get('duration'),
                        'width': asset.get('width'),
                        'height': asset.get('height')
                    }

                validation = PlatformConstraints.validate(publication, asset_info)
                if validation.warnings:
                    validation_warnings[platform] = validation.warnings
                    logger.warning(f"Validation warnings for {platform}: {validation.warnings}")
                if not validation.valid:
                    logger.error(f"Validation errors for {platform}: {validation.errors}")
                    # Update publication with validation errors
                    self.db.update_social_publication(
                        publication['id'],
                        last_error=json.dumps(validation.errors)
                    )

            result = {
                'success': True,
                'post': post,
                'publications': publications,
                'asset': asset,
                'validation_warnings': validation_warnings
            }

            logger.info(f"Successfully created post {post['id']} with {len(publications)} publications")
            return result

        except Exception as e:
            logger.exception(f"Error creating post with publications: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def validate_publications(self, social_post_id: int) -> Dict[str, ValidationResult]:
        """Validate all publications for a post"""
        logger.info(f"Validating publications for post {social_post_id}")

        try:
            # Get post and its publications
            post = self.db.get_social_post(social_post_id)
            if not post:
                logger.error(f"Post {social_post_id} not found")
                return {}

            publications = self.db.get_publications_for_post(social_post_id)

            # Get asset info if available
            asset_info = None
            if post.get('asset_ids'):
                asset_ids = post['asset_ids']
                if asset_ids:
                    asset = self.db.get_social_asset(asset_ids[0])
                    if asset:
                        asset_info = {
                            'type': asset.get('type', 'image'),
                            'size_mb': (asset.get('size_bytes') or 0) / (1024 * 1024),
                            'duration_sec': asset.get('duration_sec'),
                            'width': asset.get('width'),
                            'height': asset.get('height'),
                            'format': asset.get('mime_type', '').split('/')[-1] if asset.get('mime_type') else None
                        }

            results = {}
            for publication in publications:
                platform = publication['platform']
                validation = PlatformConstraints.validate(publication, asset_info)
                results[platform] = validation

                # Update publication with validation status if there are errors
                if not validation.valid:
                    self.db.update_social_publication(
                        publication['id'],
                        last_error=json.dumps(validation.errors)
                    )

            logger.info(f"Validated {len(results)} publications for post {social_post_id}")
            return results

        except Exception as e:
            logger.exception(f"Error validating publications: {e}")
            return {}

    def schedule_publication(self, publication_id: int) -> Dict:
        """
        Schedule a single publication to Metricool

        1. Load publication from DB
        2. Validate against platform constraints
        3. Build Metricool payload
        4. Call Metricool API
        5. Update publication with metricool_post_id and response
        6. Update status to 'scheduled'
        """
        logger.info(f"Scheduling publication {publication_id}")

        try:
            # 1. Load publication from DB
            publication = self.db.get_social_publication(publication_id)
            if not publication:
                logger.error(f"Publication {publication_id} not found")
                return {'success': False, 'error': f'Publication {publication_id} not found'}

            # Check current status
            if publication['status'] not in [STATUS_DRAFT, STATUS_QUEUED, STATUS_FAILED]:
                logger.warning(f"Publication {publication_id} has status {publication['status']}, cannot schedule")
                return {
                    'success': False,
                    'error': f"Cannot schedule publication with status '{publication['status']}'"
                }

            # Get associated post and asset
            post = self.db.get_social_post(publication['social_post_id'])
            if not post:
                logger.error(f"Post {publication['social_post_id']} not found for publication {publication_id}")
                return {'success': False, 'error': 'Associated post not found'}

            asset = None
            if post.get('asset_ids'):
                asset_ids = post['asset_ids']
                if asset_ids:
                    asset = self.db.get_social_asset(asset_ids[0])

            # 2. Validate against platform constraints
            asset_info = None
            if asset:
                asset_info = {
                    'type': asset.get('type', 'image'),
                    'size_mb': (asset.get('size_bytes') or 0) / (1024 * 1024),
                    'duration_sec': asset.get('duration_sec'),
                    'width': asset.get('width'),
                    'height': asset.get('height'),
                    'format': asset.get('mime_type', '').split('/')[-1] if asset.get('mime_type') else None
                }

            validation = PlatformConstraints.validate(publication, asset_info)
            if not validation.valid:
                error_msg = '; '.join(validation.errors)
                logger.error(f"Validation failed for publication {publication_id}: {error_msg}")
                self.db.update_social_publication(
                    publication_id,
                    status=STATUS_FAILED,
                    last_error=error_msg
                )
                return {
                    'success': False,
                    'error': f'Validation failed: {error_msg}',
                    'validation_errors': validation.errors
                }

            # 3. Build Metricool payload
            payload = self._build_metricool_payload(publication, asset)

            # Generate stable idempotency key (retry-safe)
            updated_at = publication.get('updated_at', publication.get('created_at', ''))
            idempotency_key = f"pub-{publication_id}-{updated_at}"

            # Store payload before API call
            self.db.update_social_publication(
                publication_id,
                status=STATUS_QUEUED,
                metricool_payload=payload
            )

            # 4. Call Metricool API
            logger.info(f"Calling Metricool API for publication {publication_id}")

            # Parse scheduled time
            scheduled_time = datetime.now()
            if publication.get('scheduled_at_utc'):
                try:
                    scheduled_time = datetime.fromisoformat(
                        publication['scheduled_at_utc'].replace('Z', '+00:00')
                    )
                except (ValueError, AttributeError):
                    scheduled_time = datetime.now()

            # Build platform-specific parameters
            platform = publication['platform'].lower()
            platform_params = self._get_platform_params(publication)

            # Use media_id if already normalized, otherwise pass URL for normalization
            media_id = asset.get('metricool_media_id') if asset else None
            media_url = None if media_id else (asset.get('public_url') if asset else None)

            result = self.metricool.schedule_post(
                content=publication.get('caption') or '',
                platforms=[platform],
                scheduled_time=scheduled_time,
                media_id=media_id,
                media_url=media_url,
                timezone='UTC',  # scheduled_at_utc is stored in UTC
                idempotency_key=idempotency_key,
                **platform_params
            )

            # 5. Update publication with metricool_post_id and response
            if result.get('success'):
                metricool_post_id = result.get('metricool_post_id') or result.get('data', {}).get('id')

                self.db.update_social_publication(
                    publication_id,
                    status=STATUS_SCHEDULED,
                    metricool_post_id=metricool_post_id,
                    metricool_response=result,
                    last_error=None
                )

                logger.info(f"Successfully scheduled publication {publication_id}, metricool_id: {metricool_post_id}")
                return {
                    'success': True,
                    'publication_id': publication_id,
                    'metricool_post_id': metricool_post_id,
                    'platform': platform,
                    'scheduled_time': scheduled_time.isoformat()
                }
            else:
                # 6. Handle failure
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"Failed to schedule publication {publication_id}: {error_msg}")

                self.db.update_social_publication(
                    publication_id,
                    status=STATUS_FAILED,
                    metricool_response=result,
                    last_error=error_msg
                )

                return {
                    'success': False,
                    'error': error_msg,
                    'publication_id': publication_id
                }

        except Exception as e:
            logger.exception(f"Error scheduling publication {publication_id}: {e}")
            self.db.update_social_publication(
                publication_id,
                status=STATUS_FAILED,
                last_error=str(e)
            )
            return {
                'success': False,
                'error': str(e),
                'publication_id': publication_id
            }

    def schedule_all_publications(self, social_post_id: int) -> Dict:
        """Schedule all publications for a post (bulk operation)"""
        logger.info(f"Scheduling all publications for post {social_post_id}")

        try:
            publications = self.db.get_publications_for_post(social_post_id)
            if not publications:
                return {
                    'success': False,
                    'error': f'No publications found for post {social_post_id}'
                }

            results = {
                'success': True,
                'scheduled': [],
                'failed': [],
                'skipped': []
            }

            for publication in publications:
                # Skip already scheduled or published
                if publication['status'] in [STATUS_SCHEDULED, STATUS_PUBLISHED]:
                    results['skipped'].append({
                        'publication_id': publication['id'],
                        'platform': publication['platform'],
                        'status': publication['status'],
                        'reason': 'Already scheduled or published'
                    })
                    continue

                # Skip cancelled
                if publication['status'] == STATUS_CANCELLED:
                    results['skipped'].append({
                        'publication_id': publication['id'],
                        'platform': publication['platform'],
                        'status': publication['status'],
                        'reason': 'Cancelled'
                    })
                    continue

                # Schedule the publication
                result = self.schedule_publication(publication['id'])

                if result.get('success'):
                    results['scheduled'].append({
                        'publication_id': publication['id'],
                        'platform': publication['platform'],
                        'metricool_post_id': result.get('metricool_post_id')
                    })
                else:
                    results['failed'].append({
                        'publication_id': publication['id'],
                        'platform': publication['platform'],
                        'error': result.get('error')
                    })
                    results['success'] = False

            logger.info(
                f"Scheduled {len(results['scheduled'])}, "
                f"failed {len(results['failed'])}, "
                f"skipped {len(results['skipped'])} publications for post {social_post_id}"
            )

            return results

        except Exception as e:
            logger.exception(f"Error scheduling all publications for post {social_post_id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def cancel_publication(self, publication_id: int) -> Dict:
        """Cancel a scheduled publication"""
        logger.info(f"Cancelling publication {publication_id}")

        try:
            publication = self.db.get_social_publication(publication_id)
            if not publication:
                return {'success': False, 'error': f'Publication {publication_id} not found'}

            # Can only cancel scheduled or queued publications
            if publication['status'] not in [STATUS_SCHEDULED, STATUS_QUEUED, STATUS_DRAFT]:
                return {
                    'success': False,
                    'error': f"Cannot cancel publication with status '{publication['status']}'"
                }

            # If scheduled in Metricool, try to delete it
            if publication.get('metricool_post_id'):
                logger.info(f"Deleting from Metricool: {publication['metricool_post_id']}")
                result = self.metricool.delete_scheduled_post(publication['metricool_post_id'])

                if not result.get('success'):
                    logger.warning(
                        f"Failed to delete from Metricool: {result.get('error')}. "
                        "Continuing with local cancellation."
                    )

            # Update local status
            self.db.update_social_publication(
                publication_id,
                status=STATUS_CANCELLED,
                last_error=None
            )

            logger.info(f"Successfully cancelled publication {publication_id}")
            return {
                'success': True,
                'publication_id': publication_id,
                'platform': publication['platform']
            }

        except Exception as e:
            logger.exception(f"Error cancelling publication {publication_id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def retry_failed_publication(self, publication_id: int) -> Dict:
        """Retry a failed publication"""
        logger.info(f"Retrying failed publication {publication_id}")

        try:
            publication = self.db.get_social_publication(publication_id)
            if not publication:
                return {'success': False, 'error': f'Publication {publication_id} not found'}

            if publication['status'] != STATUS_FAILED:
                return {
                    'success': False,
                    'error': f"Can only retry failed publications. Current status: '{publication['status']}'"
                }

            # Reset status to queued and clear error
            self.db.update_social_publication(
                publication_id,
                status=STATUS_QUEUED,
                last_error=None,
                metricool_post_id=None,
                metricool_response={}
            )

            # Re-schedule
            return self.schedule_publication(publication_id)

        except Exception as e:
            logger.exception(f"Error retrying publication {publication_id}: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def sync_publication_status(self, publication_id: int) -> Dict:
        """Sync status from Metricool for a publication"""
        logger.info(f"Syncing status for publication {publication_id}")

        try:
            publication = self.db.get_social_publication(publication_id)
            if not publication:
                return {'success': False, 'error': f'Publication {publication_id} not found'}

            metricool_post_id = publication.get('metricool_post_id')
            if not metricool_post_id:
                return {
                    'success': False,
                    'error': 'No Metricool post ID associated with this publication'
                }

            # Get status from Metricool
            result = self.metricool.get_post_status(metricool_post_id)

            if not result.get('success'):
                logger.error(f"Failed to get status from Metricool: {result.get('error')}")
                return {
                    'success': False,
                    'error': result.get('error')
                }

            # Map Metricool status to our status
            metricool_status = result.get('status', '').upper()
            new_status = publication['status']
            published_at = None

            if metricool_status == 'PUBLISHED':
                new_status = STATUS_PUBLISHED
                published_at = datetime.now().isoformat()
            elif metricool_status == 'FAILED':
                new_status = STATUS_FAILED
            elif metricool_status == 'SCHEDULED':
                new_status = STATUS_SCHEDULED

            # Update publication
            update_data = {
                'status': new_status,
                'metricool_response': result
            }
            if published_at:
                update_data['published_at'] = published_at

            # Check platform results for errors
            platform_results = result.get('platform_results', {})
            platform = publication['platform'].lower()
            if platform in platform_results:
                platform_result = platform_results[platform]
                if platform_result.get('error'):
                    update_data['last_error'] = platform_result['error']
                    update_data['status'] = STATUS_FAILED

            self.db.update_social_publication(publication_id, **update_data)

            logger.info(f"Synced publication {publication_id}: status={new_status}")
            return {
                'success': True,
                'publication_id': publication_id,
                'status': new_status,
                'metricool_status': metricool_status,
                'platform_results': platform_results
            }

        except Exception as e:
            logger.exception(f"Error syncing publication status: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def sync_all_pending_statuses(self) -> Dict:
        """Sync status for all scheduled publications (cron job)"""
        logger.info("Syncing all pending publication statuses")

        try:
            # Get all scheduled publications
            scheduled = self.db.get_publications_by_status(STATUS_SCHEDULED)

            results = {
                'success': True,
                'synced': 0,
                'published': 0,
                'failed': 0,
                'errors': []
            }

            for publication in scheduled:
                if not publication.get('metricool_post_id'):
                    continue

                result = self.sync_publication_status(publication['id'])

                if result.get('success'):
                    results['synced'] += 1
                    if result.get('status') == STATUS_PUBLISHED:
                        results['published'] += 1
                    elif result.get('status') == STATUS_FAILED:
                        results['failed'] += 1
                else:
                    results['errors'].append({
                        'publication_id': publication['id'],
                        'error': result.get('error')
                    })

            logger.info(
                f"Sync complete: {results['synced']} synced, "
                f"{results['published']} published, "
                f"{results['failed']} failed"
            )

            return results

        except Exception as e:
            logger.exception(f"Error syncing pending statuses: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_post_summary(self, social_post_id: int) -> Dict:
        """Get a summary of a post with all its publications"""
        logger.info(f"Getting summary for post {social_post_id}")

        try:
            post = self.db.get_social_post(social_post_id)
            if not post:
                return {'success': False, 'error': f'Post {social_post_id} not found'}

            publications = self.db.get_publications_for_post(social_post_id)

            # Get assets
            assets = []
            if post.get('asset_ids'):
                for asset_id in post['asset_ids']:
                    asset = self.db.get_social_asset(asset_id)
                    if asset:
                        assets.append(asset)

            # Calculate status summary
            status_counts = {}
            for pub in publications:
                status = pub['status']
                status_counts[status] = status_counts.get(status, 0) + 1

            # Determine overall status
            if status_counts.get(STATUS_FAILED, 0) > 0:
                overall_status = 'has_failures'
            elif status_counts.get(STATUS_PUBLISHED, 0) == len(publications):
                overall_status = 'all_published'
            elif status_counts.get(STATUS_SCHEDULED, 0) == len(publications):
                overall_status = 'all_scheduled'
            elif status_counts.get(STATUS_DRAFT, 0) == len(publications):
                overall_status = 'draft'
            else:
                overall_status = 'mixed'

            return {
                'success': True,
                'post': post,
                'publications': publications,
                'assets': assets,
                'status_summary': {
                    'overall': overall_status,
                    'counts': status_counts,
                    'total': len(publications)
                }
            }

        except Exception as e:
            logger.exception(f"Error getting post summary: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def duplicate_post(self, social_post_id: int) -> Dict:
        """Duplicate a post with all its publications"""
        logger.info(f"Duplicating post {social_post_id}")

        try:
            # Get original post
            original_post = self.db.get_social_post(social_post_id)
            if not original_post:
                return {'success': False, 'error': f'Post {social_post_id} not found'}

            original_publications = self.db.get_publications_for_post(social_post_id)

            # Create new post (copy of original)
            new_post = self.db.create_social_post(
                title_internal=f"{original_post.get('title_internal', '')} (Copy)",
                default_caption=original_post.get('default_caption'),
                default_hashtags=original_post.get('default_hashtags'),
                default_link=original_post.get('default_link'),
                asset_ids=original_post.get('asset_ids'),  # Reuse same assets
                created_by=original_post.get('created_by')
            )

            logger.info(f"Created duplicate post {new_post['id']} from {social_post_id}")

            # Duplicate publications
            new_publications = []
            for pub in original_publications:
                new_pub = self.db.create_social_publication(
                    social_post_id=new_post['id'],
                    platform=pub['platform'],
                    metricool_blog_id=pub.get('metricool_blog_id'),
                    caption=pub.get('caption'),
                    title=pub.get('title'),
                    tags=pub.get('tags'),
                    category=pub.get('category'),
                    privacy=pub.get('privacy', 'PUBLIC'),
                    first_comment=pub.get('first_comment'),
                    link=pub.get('link'),
                    utm_params=pub.get('utm_params'),
                    scheduled_at_utc=None,  # Reset schedule
                    status=STATUS_DRAFT  # Always start as draft
                )
                new_publications.append(new_pub)

            logger.info(f"Duplicated {len(new_publications)} publications for new post {new_post['id']}")

            return {
                'success': True,
                'original_post_id': social_post_id,
                'new_post': new_post,
                'new_publications': new_publications
            }

        except Exception as e:
            logger.exception(f"Error duplicating post: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _build_metricool_payload(self, publication: Dict, asset: Dict = None) -> Dict:
        """Build the Metricool API payload for a publication"""
        platform = publication['platform'].lower()
        provider = 'twitter' if platform in ('x', 'twitter') else platform

        payload = {
            # Metricool v2 scheduler expects `text` and `providers`
            'text': publication.get('caption') or '',
            # Metricool backend expects providers as objects (ProviderStatus), not raw strings.
            'providers': [{'provider': provider}],
        }

        # Add scheduled time
        if publication.get('scheduled_at_utc'):
            try:
                scheduled_dt = datetime.fromisoformat(
                    publication['scheduled_at_utc'].replace('Z', '+00:00')
                )
                payload['publicationDate'] = {
                    'dateTime': scheduled_dt.strftime('%Y-%m-%dT%H:%M:%S'),
                    'timezone': 'UTC'
                }
            except (ValueError, AttributeError):
                pass

        # Add media if available
        if asset and asset.get('metricool_media_id'):
            payload['media'] = {'mediaId': asset['metricool_media_id']}

        # Add platform-specific fields
        if platform == 'instagram':
            payload['instagramData'] = {
                'postType': publication.get('post_type', 'FEED'),
                'firstComment': publication.get('first_comment', '')
            }
        elif platform == 'youtube':
            payload['youtubeData'] = {
                'title': publication.get('title') or publication.get('caption', '')[:100],
                'description': publication.get('caption', ''),
                'visibility': publication.get('privacy', 'PUBLIC'),
                'tags': publication.get('tags', [])
            }
        elif platform == 'tiktok':
            payload['tiktokData'] = {
                'privacy': publication.get('privacy', 'PUBLIC'),
                'allowComments': True,
                'allowDuet': True,
                'allowStitch': True
            }
        elif platform == 'facebook':
            payload['facebookData'] = {
                'postToPage': True
            }
        elif platform == 'linkedin':
            linkedin_payload = {}
            if publication.get('first_comment'):
                linkedin_payload['firstComment'] = publication['first_comment']
            if linkedin_payload:
                payload['linkedinData'] = linkedin_payload
        elif platform in ('x', 'twitter'):
            x_payload = {}
            if publication.get('reply_permission'):
                x_payload['replyPermission'] = publication['reply_permission']
            if x_payload:
                payload['twitterData'] = x_payload
        elif platform == 'pinterest':
            payload['pinterestData'] = {
                'title': publication.get('title', ''),
            }
            if publication.get('link'):
                payload['pinterestData']['externalLink'] = publication['link']

        return payload

    def _normalize_media_if_needed(self, media_url: str) -> Dict:
        """Normalize media URL via Metricool if not already normalized"""
        if not media_url:
            return {'success': False, 'error': 'No media URL provided'}

        try:
            # First validate the URL is accessible
            validation = self.metricool.validate_media_url(media_url)
            if not validation.get('success') or not validation.get('accessible'):
                return {
                    'success': False,
                    'error': f"Media URL not accessible: {validation.get('error', 'Unknown error')}"
                }

            content_type = validation.get('content_type', '')

            # Determine if video or image
            video_extensions = ['.mp4', '.mov', '.avi', '.webm', '.mkv', '.m4v']
            video_types = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/webm']

            is_video = (
                any(ext in media_url.lower() for ext in video_extensions) or
                any(vtype in content_type.lower() for vtype in video_types)
            )

            # Normalize via appropriate endpoint
            if is_video:
                result = self.metricool.normalize_video(media_url)
                media_type = 'video'
            else:
                result = self.metricool.normalize_media(media_url)
                media_type = 'image'

            if result.get('success'):
                return {
                    'success': True,
                    'type': media_type,
                    'media_id': result.get('media_id'),
                    'url': result.get('url'),
                    'original_url': media_url,
                    'content_type': content_type,
                    'duration': result.get('duration'),
                    'width': result.get('width'),
                    'height': result.get('height')
                }
            else:
                return {
                    'success': False,
                    'error': result.get('error', 'Failed to normalize media')
                }

        except Exception as e:
            logger.exception(f"Error normalizing media: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _get_platform_params(self, publication: Dict) -> Dict:
        """Extract platform-specific parameters for Metricool API call"""
        platform = publication['platform'].lower()
        params = {}

        if platform == 'instagram':
            params['instagram'] = {
                'type': publication.get('post_type', 'FEED'),
                'first_comment': publication.get('first_comment', '')
            }
        elif platform == 'youtube':
            params['youtube'] = {
                'title': publication.get('title') or publication.get('caption', '')[:100],
                'description': publication.get('caption', ''),
                'visibility': publication.get('privacy', 'PUBLIC'),
                'tags': publication.get('tags', []),
                'category': publication.get('category')
            }
        elif platform == 'tiktok':
            params['tiktok'] = {
                'privacy': publication.get('privacy', 'PUBLIC'),
                'allow_comments': True,
                'allow_duet': True,
                'allow_stitch': True
            }
        elif platform == 'facebook':
            params['facebook'] = {
                'post_to_page': True,
                'first_comment': publication.get('first_comment')
            }
        elif platform == 'linkedin':
            params['linkedin'] = {
                'first_comment': publication.get('first_comment'),
                'visibility': publication.get('privacy', 'PUBLIC')
            }
        elif platform == 'x':
            params['x'] = {
                'reply_permission': publication.get('reply_permission', 'EVERYONE')
            }
        elif platform == 'pinterest':
            params['pinterest'] = {
                'title': publication.get('title', ''),
                'link': publication.get('link')
            }

        return params


# Convenience functions for quick operations
def create_and_schedule_post(
    db: Database,
    metricool: MetricoolClient,
    title: str,
    caption: str,
    platforms: List[str],
    media_url: str = None,
    scheduled_time: datetime = None,
    **kwargs
) -> Dict:
    """
    Convenience function to create and immediately schedule a post

    Example:
        from datetime import datetime, timedelta
        result = create_and_schedule_post(
            db, metricool,
            title="New Release",
            caption="Check out my new track!",
            platforms=['instagram', 'tiktok', 'youtube'],
            media_url="https://example.com/video.mp4",
            scheduled_time=datetime.now() + timedelta(hours=2)
        )
    """
    service = PublicationService(db, metricool)

    # Create post with publications
    result = service.create_post_with_publications(
        title_internal=title,
        default_caption=caption,
        platforms=platforms,
        media_url=media_url,
        scheduled_time=scheduled_time,
        **kwargs
    )

    if not result.get('success'):
        return result

    # Schedule if a time was provided
    if scheduled_time:
        post_id = result['post']['id']
        schedule_result = service.schedule_all_publications(post_id)
        result['schedule_result'] = schedule_result

    return result
