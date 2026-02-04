"""
Focalboard Integration Module
Syncs tasks with Mattermost Focalboard (Boards)

Features:
- Create/update cards from CMS tasks
- Poll for changes (Focalboard lacks webhooks)
- Bidirectional status sync
"""

import logging
import os
from datetime import datetime
from typing import Dict, List, Optional
import requests

logger = logging.getLogger(__name__)


class FocalboardClient:
    """Client for Focalboard/Mattermost Boards API"""

    def __init__(
        self,
        server_url: str = None,
        token: str = None,
        board_id: str = None,
        team_id: str = None,
        config: dict = None
    ):
        """Initialize Focalboard client

        Args:
            server_url: Focalboard/Mattermost server URL
            token: API token or personal access token
            board_id: Default board ID to use
            team_id: Team ID (required for some operations)
            config: Additional configuration
        """
        self.server_url = (server_url or os.getenv('FOCALBOARD_SERVER_URL', '')).rstrip('/')
        self.token = token or os.getenv('FOCALBOARD_TOKEN')
        self.board_id = board_id or os.getenv('FOCALBOARD_BOARD_ID')
        self.team_id = team_id or os.getenv('FOCALBOARD_TEAM_ID')
        self.config = config or {}

        # Determine API base URL
        # Standalone Focalboard: /api/v2
        # Mattermost Plugin: /plugins/focalboard/api/v2
        if '/plugins/focalboard' in self.server_url:
            self.api_base = f"{self.server_url}/api/v2"
        elif self.server_url.endswith('/api/v2'):
            self.api_base = self.server_url
        else:
            # Assume Mattermost with Boards plugin
            self.api_base = f"{self.server_url}/plugins/focalboard/api/v2"

        self.headers = {
            'Authorization': f'Bearer {self.token}' if self.token else '',
            'Content-Type': 'application/json',
            'X-Requested-With': 'XMLHttpRequest'  # Required for Mattermost CSRF
        }

        # Cache for board properties
        self._board_cache: Dict = {}
        self._last_poll_time: Optional[datetime] = None

        # Status mapping (CMS -> Focalboard)
        self.status_map = self.config.get('status_mapping', {
            'pending': 'To Do',
            'in_progress': 'Doing',
            'completed': 'Done',
            'blocked': 'Blocked'
        })

        # Reverse mapping (Focalboard -> CMS)
        self.reverse_status_map = {v: k for k, v in self.status_map.items()}

        if self.is_configured():
            logger.info(f"Focalboard client initialized: {self.server_url}")
        else:
            logger.warning("Focalboard not fully configured")

    def _request(
        self,
        method: str,
        endpoint: str,
        data: dict = None,
        params: dict = None
    ) -> Dict:
        """Make API request to Focalboard

        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint (e.g., /boards/123)
            data: JSON body data
            params: Query parameters

        Returns:
            Dict with success status and data or error
        """
        if not self.is_configured():
            return {'success': False, 'error': 'Focalboard not configured'}

        url = f"{self.api_base}{endpoint}"

        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                json=data,
                params=params,
                timeout=30
            )

            if response.status_code in [200, 201]:
                try:
                    return {'success': True, 'data': response.json()}
                except ValueError:
                    return {'success': True, 'data': response.text}

            elif response.status_code == 404:
                return {'success': False, 'error': 'Not found', 'status_code': 404}

            else:
                logger.error(f"Focalboard API error: {response.status_code} - {response.text[:200]}")
                return {
                    'success': False,
                    'error': response.text[:200],
                    'status_code': response.status_code
                }

        except requests.exceptions.Timeout:
            logger.error("Focalboard request timeout")
            return {'success': False, 'error': 'Request timeout'}

        except requests.exceptions.ConnectionError as e:
            logger.error(f"Focalboard connection error: {e}")
            return {'success': False, 'error': 'Connection failed'}

        except Exception as e:
            logger.error(f"Focalboard request failed: {e}")
            return {'success': False, 'error': str(e)}

    def is_configured(self) -> bool:
        """Check if Focalboard is properly configured"""
        return bool(self.server_url and self.token)

    def test_connection(self) -> Dict:
        """Test API connection"""
        if not self.is_configured():
            return {'success': False, 'error': 'Not configured'}

        # Try to get current user
        result = self._request('GET', '/users/me')
        if result['success']:
            return {
                'success': True,
                'message': 'Connected to Focalboard',
                'user': result.get('data', {})
            }
        return result

    # ==================== BOARD OPERATIONS ====================

    def get_boards(self, team_id: str = None) -> List[Dict]:
        """Get all boards for a team

        Args:
            team_id: Team ID (uses default if not provided)

        Returns:
            List of board dicts
        """
        team_id = team_id or self.team_id
        if not team_id:
            # Try to get boards without team context
            result = self._request('GET', '/boards')
        else:
            result = self._request('GET', f'/teams/{team_id}/boards')

        return result.get('data', []) if result['success'] else []

    def get_board(self, board_id: str = None) -> Optional[Dict]:
        """Get a specific board with its properties

        Args:
            board_id: Board ID (uses default if not provided)

        Returns:
            Board dict or None
        """
        board_id = board_id or self.board_id
        if not board_id:
            return None

        # Check cache first
        if board_id in self._board_cache:
            return self._board_cache[board_id]

        result = self._request('GET', f'/boards/{board_id}')
        if result['success']:
            self._board_cache[board_id] = result['data']
            return result['data']

        return None

    # ==================== CARD OPERATIONS ====================

    def get_cards(self, board_id: str = None, page: int = 0, per_page: int = 100) -> List[Dict]:
        """Get all cards from a board

        Args:
            board_id: Board ID (uses default if not provided)
            page: Page number (0-indexed)
            per_page: Cards per page

        Returns:
            List of card dicts
        """
        board_id = board_id or self.board_id
        if not board_id:
            return []

        result = self._request(
            'GET',
            f'/boards/{board_id}/cards',
            params={'page': page, 'per_page': per_page}
        )

        return result.get('data', []) if result['success'] else []

    def get_card(self, card_id: str) -> Optional[Dict]:
        """Get a specific card

        Args:
            card_id: Card ID

        Returns:
            Card dict or None
        """
        result = self._request('GET', f'/cards/{card_id}')
        return result.get('data') if result['success'] else None

    def create_card(
        self,
        title: str,
        board_id: str = None,
        properties: Dict = None,
        content_order: List[str] = None
    ) -> Dict:
        """Create a new card on a board

        Args:
            title: Card title
            board_id: Board ID (uses default if not provided)
            properties: Card properties (status, priority, etc.)
            content_order: Order of content blocks

        Returns:
            Dict with success status and card data
        """
        board_id = board_id or self.board_id
        if not board_id:
            return {'success': False, 'error': 'No board ID specified'}

        card_data = {
            'title': title,
            'boardId': board_id,
            'properties': properties or {},
            'contentOrder': content_order or []
        }

        result = self._request('POST', f'/boards/{board_id}/cards', card_data)

        if result['success']:
            logger.info(f"Created Focalboard card: {title}")

        return result

    def update_card(self, card_id: str, updates: Dict) -> Dict:
        """Update an existing card

        Args:
            card_id: Card ID to update
            updates: Dict with fields to update (title, properties, etc.)

        Returns:
            Dict with success status
        """
        result = self._request('PATCH', f'/cards/{card_id}', updates)

        if result['success']:
            logger.info(f"Updated Focalboard card: {card_id}")

        return result

    def delete_card(self, card_id: str) -> Dict:
        """Delete a card

        Args:
            card_id: Card ID to delete

        Returns:
            Dict with success status
        """
        return self._request('DELETE', f'/cards/{card_id}')

    # ==================== SYNC OPERATIONS ====================

    def sync_task_to_focalboard(self, task: Dict, board_id: str = None) -> Dict:
        """Sync a CMS task to Focalboard card

        Args:
            task: Task dict with title, description, status, priority, due_date
            board_id: Target board (uses default if not provided)

        Returns:
            Dict with success status and card ID
        """
        board_id = board_id or self.board_id
        if not board_id:
            return {'success': False, 'error': 'No board ID configured'}

        # Get board to understand property schema
        board = self.get_board(board_id)
        if not board:
            return {'success': False, 'error': 'Board not found'}

        # Build properties based on board schema
        properties = {}

        # Map CMS status to Focalboard status property
        cms_status = task.get('status', 'pending')
        fb_status = self.status_map.get(cms_status, 'To Do')

        # Find status property ID from board
        card_properties = board.get('cardProperties', [])
        for prop in card_properties:
            prop_name = prop.get('name', '').lower()

            if prop_name in ['status', 'state']:
                # Find the option ID for our status
                for option in prop.get('options', []):
                    if option.get('value', '').lower() == fb_status.lower():
                        properties[prop['id']] = option['id']
                        break

            elif prop_name == 'priority':
                cms_priority = task.get('priority', 'medium')
                for option in prop.get('options', []):
                    if option.get('value', '').lower() == cms_priority.lower():
                        properties[prop['id']] = option['id']
                        break

            elif prop_name in ['due', 'due date', 'deadline']:
                if task.get('due_date'):
                    # Focalboard expects timestamp in milliseconds
                    try:
                        dt = datetime.fromisoformat(task['due_date'].replace('Z', '+00:00'))
                        properties[prop['id']] = int(dt.timestamp() * 1000)
                    except (ValueError, AttributeError):
                        pass

        # Check if we're updating an existing card or creating new
        existing_card_id = task.get('focalboard_card_id')

        if existing_card_id:
            # Update existing card
            updates = {
                'title': task.get('title', 'Untitled'),
                'properties': properties
            }

            if task.get('description'):
                updates['description'] = task['description']

            result = self.update_card(existing_card_id, updates)
            if result['success']:
                result['card_id'] = existing_card_id

            return result

        else:
            # Create new card
            result = self.create_card(
                title=task.get('title', 'Untitled Task'),
                board_id=board_id,
                properties=properties
            )

            if result['success'] and result.get('data'):
                result['card_id'] = result['data'].get('id')

            return result

    def sync_card_to_cms(self, card: Dict) -> Dict:
        """Convert Focalboard card to CMS task format

        Args:
            card: Focalboard card dict

        Returns:
            Dict in CMS task format
        """
        task = {
            'focalboard_card_id': card.get('id'),
            'title': card.get('title', 'Untitled'),
            'description': card.get('description', ''),
            'source': 'focalboard'
        }

        # Extract status from properties
        properties = card.get('properties', {})
        board = self.get_board(card.get('boardId'))

        if board:
            for prop in board.get('cardProperties', []):
                prop_id = prop.get('id')
                prop_name = prop.get('name', '').lower()
                value = properties.get(prop_id)

                if not value:
                    continue

                if prop_name in ['status', 'state']:
                    # Find the option value
                    for option in prop.get('options', []):
                        if option.get('id') == value:
                            fb_status = option.get('value', '')
                            task['status'] = self.reverse_status_map.get(fb_status, 'pending')
                            break

                elif prop_name == 'priority':
                    for option in prop.get('options', []):
                        if option.get('id') == value:
                            task['priority'] = option.get('value', 'medium').lower()
                            break

                elif prop_name in ['due', 'due date', 'deadline']:
                    try:
                        # Convert milliseconds timestamp to ISO date
                        if isinstance(value, (int, float)):
                            dt = datetime.fromtimestamp(value / 1000)
                            task['due_date'] = dt.strftime('%Y-%m-%d')
                    except (ValueError, TypeError):
                        pass

        return task

    def poll_for_changes(self, board_id: str = None, since: datetime = None) -> List[Dict]:
        """Poll for card changes since last check

        Args:
            board_id: Board to poll (uses default if not provided)
            since: Only return cards modified after this time

        Returns:
            List of changed cards in CMS task format
        """
        board_id = board_id or self.board_id
        if not board_id:
            return []

        since = since or self._last_poll_time
        self._last_poll_time = datetime.now()

        # Get all cards
        cards = self.get_cards(board_id)

        if not since:
            # First poll, return all
            return [self.sync_card_to_cms(card) for card in cards]

        # Filter by modification time
        changed = []
        for card in cards:
            # Focalboard uses updateAt in milliseconds
            update_time = card.get('updateAt', card.get('createAt', 0))
            if isinstance(update_time, (int, float)):
                card_modified = datetime.fromtimestamp(update_time / 1000)
                if card_modified > since:
                    changed.append(self.sync_card_to_cms(card))

        return changed

    # ==================== UTILITY METHODS ====================

    def get_board_status_options(self, board_id: str = None) -> List[str]:
        """Get available status options for a board

        Args:
            board_id: Board ID (uses default if not provided)

        Returns:
            List of status option values
        """
        board = self.get_board(board_id)
        if not board:
            return []

        for prop in board.get('cardProperties', []):
            if prop.get('name', '').lower() in ['status', 'state']:
                return [opt.get('value', '') for opt in prop.get('options', [])]

        return []

    def clear_cache(self):
        """Clear the board cache"""
        self._board_cache = {}
        self._last_poll_time = None
