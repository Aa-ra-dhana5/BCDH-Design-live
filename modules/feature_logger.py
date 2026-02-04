"""
Feature Logger Module
Tracks daily feature implementations for review

Location: logs/features/features_YYYY-MM-DD.json
Review: Features from 2 days ago via get_review_items()
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class FeatureLogger:
    """Log daily feature implementations for later review"""

    def __init__(self, log_dir: str = None):
        """Initialize feature logger

        Args:
            log_dir: Directory to store feature logs (default: ./logs/features)
        """
        if log_dir is None:
            # Default to project logs/features directory
            base_dir = Path(__file__).parent.parent
            log_dir = base_dir / "logs" / "features"

        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Feature logger initialized: {self.log_dir}")

    def _get_log_path(self, date: datetime = None) -> Path:
        """Get log file path for a specific date"""
        date = date or datetime.now()
        filename = f"features_{date.strftime('%Y-%m-%d')}.json"
        return self.log_dir / filename

    def log_feature(
        self,
        feature_name: str,
        description: str,
        category: str = "general",
        files_modified: List[str] = None,
        notes: str = None
    ) -> Dict:
        """Log a feature implementation

        Args:
            feature_name: Short name of the feature
            description: Detailed description of what was implemented
            category: Feature category (slack, focalboard, task, rss, ui, api)
            files_modified: List of files that were modified
            notes: Additional notes or comments

        Returns:
            Dict with success status and feature entry
        """
        try:
            log_path = self._get_log_path()

            # Load existing log or create new
            if log_path.exists():
                with open(log_path, 'r', encoding='utf-8') as f:
                    log_data = json.load(f)
            else:
                log_data = {
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'features': [],
                    'summary': ''
                }

            # Create feature entry
            feature_entry = {
                'id': len(log_data['features']) + 1,
                'name': feature_name,
                'description': description,
                'category': category,
                'files_modified': files_modified or [],
                'notes': notes,
                'logged_at': datetime.now().isoformat()
            }

            log_data['features'].append(feature_entry)

            # Update summary
            categories = {}
            for f in log_data['features']:
                cat = f.get('category', 'general')
                categories[cat] = categories.get(cat, 0) + 1
            log_data['summary'] = f"Total: {len(log_data['features'])} features - " + \
                                  ", ".join(f"{k}: {v}" for k, v in categories.items())

            # Save log
            with open(log_path, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Logged feature: [{category}] {feature_name}")
            return {'success': True, 'feature': feature_entry}

        except Exception as e:
            logger.error(f"Error logging feature: {e}")
            return {'success': False, 'error': str(e)}

    def get_daily_log(self, date: datetime = None) -> Dict:
        """Get feature log for a specific date

        Args:
            date: Date to get log for (default: today)

        Returns:
            Dict with date and features list
        """
        log_path = self._get_log_path(date)

        if not log_path.exists():
            return {
                'date': (date or datetime.now()).strftime('%Y-%m-%d'),
                'features': [],
                'summary': 'No features logged'
            }

        try:
            with open(log_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading log: {e}")
            return {
                'date': (date or datetime.now()).strftime('%Y-%m-%d'),
                'features': [],
                'error': str(e)
            }

    def get_review_items(self, days_ago: int = 2) -> Dict:
        """Get features ready for review (default: 2 days ago)

        Args:
            days_ago: Number of days back to retrieve

        Returns:
            Dict with date and features for review
        """
        review_date = datetime.now() - timedelta(days=days_ago)
        log = self.get_daily_log(review_date)
        log['review_for'] = f"{days_ago} days ago"
        return log

    def get_recent_logs(self, days: int = 7) -> List[Dict]:
        """Get feature logs for the past N days

        Args:
            days: Number of days to retrieve

        Returns:
            List of log dicts, most recent first
        """
        logs = []
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            log = self.get_daily_log(date)
            if log.get('features'):
                logs.append(log)
        return logs

    def generate_summary(self, date: datetime = None) -> str:
        """Generate a human-readable summary of features for a date

        Args:
            date: Date to summarize (default: today)

        Returns:
            Formatted string summary
        """
        log = self.get_daily_log(date)

        if not log.get('features'):
            return f"No features logged for {log['date']}."

        lines = [
            f"# Feature Log: {log['date']}",
            f"Total features: {len(log['features'])}",
            "",
            "## Features Implemented:"
        ]

        # Group by category
        by_category = {}
        for feature in log['features']:
            cat = feature.get('category', 'general')
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append(feature)

        for category, features in by_category.items():
            lines.append(f"\n### {category.title()}")
            for f in features:
                lines.append(f"- **{f['name']}**: {f['description']}")
                if f.get('files_modified'):
                    lines.append(f"  - Files: {', '.join(f['files_modified'])}")
                if f.get('notes'):
                    lines.append(f"  - Notes: {f['notes']}")

        return '\n'.join(lines)

    def get_weekly_summary(self) -> str:
        """Generate a weekly summary of all features"""
        logs = self.get_recent_logs(7)

        if not logs:
            return "No features logged in the past week."

        total_features = sum(len(log.get('features', [])) for log in logs)
        all_categories = {}

        for log in logs:
            for feature in log.get('features', []):
                cat = feature.get('category', 'general')
                all_categories[cat] = all_categories.get(cat, 0) + 1

        lines = [
            "# Weekly Feature Summary",
            f"Period: {logs[-1]['date']} to {logs[0]['date']}",
            f"Total features: {total_features}",
            "",
            "## By Category:",
        ]

        for cat, count in sorted(all_categories.items(), key=lambda x: -x[1]):
            lines.append(f"- {cat.title()}: {count}")

        lines.append("\n## Daily Breakdown:")
        for log in logs:
            feature_count = len(log.get('features', []))
            lines.append(f"- {log['date']}: {feature_count} features")

        return '\n'.join(lines)


# Module-level instance for convenience
_default_logger: Optional[FeatureLogger] = None


def get_feature_logger() -> FeatureLogger:
    """Get or create the default feature logger instance"""
    global _default_logger
    if _default_logger is None:
        _default_logger = FeatureLogger()
    return _default_logger


def log_feature(name: str, description: str, category: str = "general", **kwargs) -> Dict:
    """Convenience function to log a feature using the default logger"""
    return get_feature_logger().log_feature(name, description, category, **kwargs)
