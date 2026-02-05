#!/usr/bin/env python3
"""
Daily Mood Shorts - CLI Runner

Orchestrates the daily mood-based video short generation and publishing workflow.

Usage:
    python daily_shorts.py                    # Run full daily workflow
    python daily_shorts.py --scan /path/to   # Scan folder for assets
    python daily_shorts.py --tag              # Interactive tagging session
    python daily_shorts.py --render           # Render today's short
    python daily_shorts.py --publish          # Publish ready renders
    python daily_shorts.py --status           # Show system status
    python daily_shorts.py --scheduler        # Run as scheduled service
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime, date
import time

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/daily_shorts.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


class DailyShortsRunner:
    """CLI runner for daily mood shorts workflow."""

    def __init__(self, config_path: str = 'config.yaml'):
        """Initialize the runner."""
        self.config_path = config_path
        self.config = self._load_config()
        self.db = None
        self.asset_manager = None
        self.mood_scheduler = None
        self.renderer = None

    def _load_config(self):
        """Load configuration."""
        import yaml
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config not found at {self.config_path}, using defaults")
            return {}

    def setup(self):
        """Initialize all components."""
        from modules.database import Database
        from modules.asset_manager import AssetManager
        from modules.mood_scheduler import MoodScheduler
        from modules.shorts_renderer import ShortsRenderer

        # Database
        db_path = self.config.get('storage', {}).get('database_path', 'env:DATABASE_URL')
        self.db = Database(db_path)
        self.db.initialize()

        # Initialize mood calendar if empty
        if not self.db.get_all_mood_calendar():
            logger.info("Initializing default mood calendar...")
            self.db.initialize_default_mood_calendar()

        # Asset Manager
        cache_dir = self.config.get('shorts', {}).get('cache_dir', '/tmp/bryzant_cache')
        self.asset_manager = AssetManager(self.db, cache_dir=cache_dir)

        # Mood Scheduler
        self.mood_scheduler = MoodScheduler(self.db)

        # Renderer
        output_dir = self.config.get('shorts', {}).get('output_dir', 'exports/shorts')
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        self.renderer = ShortsRenderer(output_dir=output_dir)

        logger.info("Daily Shorts system initialized")

    def cmd_status(self):
        """Show system status."""
        print("\n" + "=" * 60)
        print("DAILY MOOD SHORTS - STATUS")
        print("=" * 60)

        # Asset stats
        stats = self.asset_manager.get_asset_summary()
        print(f"\n📦 ASSETS:")
        print(f"   Total: {stats['total_assets']}")
        print(f"   Tagged: {stats['tagged']} ({stats['tagging_progress_pct']}%)")
        print(f"   Needs review: {stats['untagged']}")
        print(f"   Total duration: {stats['total_duration_min']} min")

        if stats.get('by_type'):
            print(f"\n   By type:")
            for t, c in stats['by_type'].items():
                print(f"      {t}: {c}")

        # Mood coverage
        mood_stats = self.mood_scheduler.get_asset_stats()
        if mood_stats.get('by_mood'):
            print(f"\n   By mood:")
            for m, c in mood_stats['by_mood'].items():
                print(f"      {m}: {c}")

        # Coverage estimate
        coverage = self.mood_scheduler.estimate_coverage()
        if coverage:
            print(f"\n📅 CONTENT COVERAGE:")
            for mood, data in coverage.items():
                print(f"   {mood}: ~{data['days_of_coverage']} days ({data['available_clips']} clips)")

        # Today's mood
        today_mood = self.mood_scheduler.get_todays_mood()
        print(f"\n🎭 TODAY'S MOOD: {today_mood['mood']}")
        print(f"   Scene pool: {today_mood.get('scene_pool', [])}")
        print(f"   Energy range: {today_mood.get('energy_min', 1)}-{today_mood.get('energy_max', 5)}")

        # Recent renders
        recent = self.db.get_recent_renders(days=7)
        print(f"\n🎬 RECENT RENDERS (7 days): {len(recent)}")
        for r in recent[:5]:
            status_emoji = {'ready': '✅', 'posted': '📤', 'failed': '❌', 'pending': '⏳'}.get(r['status'], '?')
            print(f"   {status_emoji} {r['render_date']} - {r['mood']} ({r['status']})")

        # FFmpeg check
        ffmpeg_ok = self.renderer.check_ffmpeg()
        print(f"\n🔧 FFMPEG: {'✅ Available' if ffmpeg_ok else '❌ Not installed'}")

        print("\n" + "=" * 60 + "\n")

    def cmd_scan(self, folder_path: str, drive_path: str = None):
        """Scan a folder for video assets."""
        print(f"\n🔍 Scanning: {folder_path}")

        if not os.path.exists(folder_path):
            print(f"❌ Folder not found: {folder_path}")
            return

        results = self.asset_manager.scan_local_folder(
            folder_path,
            drive_path=drive_path or folder_path,
            recursive=True
        )

        print(f"\n📊 Scan Results:")
        print(f"   Scanned: {results['scanned']}")
        print(f"   Ingested: {results['ingested']}")
        print(f"   Skipped: {results['skipped']}")
        if results['errors']:
            print(f"   Errors: {len(results['errors'])}")
            for err in results['errors'][:5]:
                print(f"      - {err['file']}: {err['error']}")

    def cmd_tag(self, batch_size: int = 10):
        """Interactive tagging session."""
        queue = self.asset_manager.get_tagging_queue(batch_size)

        if not queue:
            print("✅ No assets need tagging!")
            return

        print(f"\n🏷️  TAGGING SESSION ({len(queue)} assets)")
        print("-" * 50)

        moods = ['sunset', 'afterhour', 'chill', 'energy', 'deep']
        scenes = ['beach', 'club', 'city', 'nature', 'abstract']

        for asset in queue:
            print(f"\n📁 {asset['filename']}")
            print(f"   Duration: {asset.get('duration_sec', '?')}s")
            print(f"   Resolution: {asset.get('resolution', '?')}")
            print(f"   Orientation: {asset.get('orientation', '?')}")

            if asset.get('mood_suggested'):
                print(f"   AI Suggestion: {asset['mood_suggested']} / {asset.get('scene_suggested')}")

            # Get user input
            print(f"\n   Moods: {', '.join(f'{i+1}={m}' for i, m in enumerate(moods))}")
            mood_input = input("   Mood (1-5 or name, s=skip, q=quit): ").strip().lower()

            if mood_input == 'q':
                break
            if mood_input == 's':
                continue

            # Parse mood
            try:
                if mood_input.isdigit():
                    mood = moods[int(mood_input) - 1]
                else:
                    mood = mood_input if mood_input in moods else None
            except (IndexError, ValueError):
                mood = None

            if not mood:
                print("   ⚠️ Invalid mood, skipping")
                continue

            print(f"\n   Scenes: {', '.join(f'{i+1}={s}' for i, s in enumerate(scenes))}")
            scene_input = input("   Scene (1-5 or name): ").strip().lower()

            try:
                if scene_input.isdigit():
                    scene = scenes[int(scene_input) - 1]
                else:
                    scene = scene_input if scene_input in scenes else 'abstract'
            except (IndexError, ValueError):
                scene = 'abstract'

            energy_input = input("   Energy (1-5): ").strip()
            try:
                energy = int(energy_input)
                energy = max(1, min(5, energy))
            except ValueError:
                energy = 3

            quality_input = input("   Quality (1-5, default 4): ").strip()
            try:
                quality = int(quality_input) if quality_input else 4
                quality = max(1, min(5, quality))
            except ValueError:
                quality = 4

            # Save tags
            self.asset_manager.approve_tags(
                asset['id'],
                mood=mood,
                scene=scene,
                energy=energy,
                quality_score=quality
            )
            print(f"   ✅ Tagged: {mood}/{scene}/E{energy}/Q{quality}")

        print("\n🏷️  Tagging session complete!")

    def cmd_render(self, render_date: str = None, asset_base_path: str = None):
        """Create and render today's short."""
        render_date = render_date or date.today().isoformat()

        print(f"\n🎬 Creating render for {render_date}")

        # Check FFmpeg
        if not self.renderer.check_ffmpeg():
            print("❌ FFmpeg not available. Install with: sudo apt install ffmpeg")
            return

        # Create render record
        result = self.mood_scheduler.create_daily_render(render_date)

        if not result['success']:
            print(f"❌ Failed to create render: {result.get('error')}")
            return

        if result.get('already_exists'):
            print(f"ℹ️  Render already exists for {render_date}")
            render = result['render']
        else:
            render = result['render']
            print(f"✅ Created render #{render['id']}")
            print(f"   Mood: {render['mood']}")
            print(f"   Clips: {len(result.get('clips', []))}")
            print(f"   Hook: {render.get('hook_text')}")

        # Render if pending
        if render['status'] == 'pending':
            print(f"\n🔄 Rendering video...")

            # Determine asset base path
            if not asset_base_path:
                # Try to find from first asset
                if result.get('clips'):
                    first_clip = result['clips'][0]
                    if first_clip.get('drive_path'):
                        asset_base_path = first_clip['drive_path']

            render_result = self.renderer.render_from_db_record(
                self.db,
                render['id'],
                asset_base_path=asset_base_path
            )

            if render_result['success']:
                print(f"✅ Render complete!")
                print(f"   Output: {render_result['output_path']}")
                print(f"   Duration: {render_result.get('duration_sec')}s")
            else:
                print(f"❌ Render failed: {render_result.get('error')}")
        else:
            print(f"ℹ️  Render status: {render['status']}")

    def cmd_publish(self, render_id: int = None):
        """Publish ready renders."""
        if render_id:
            renders = [self.db.get_daily_render(render_id)]
        else:
            renders = self.db.get_renders_by_status('ready')

        if not renders or not renders[0]:
            print("ℹ️  No ready renders to publish")
            return

        print(f"\n📤 Publishing {len(renders)} render(s)")

        for render in renders:
            if not render:
                continue

            print(f"\n   Render #{render['id']} ({render['render_date']})")

            result = self.mood_scheduler.schedule_render_to_platforms(render['id'])

            if result['success']:
                print(f"   ✅ Scheduled to platforms")
                for platform, status in result.get('platforms', {}).items():
                    emoji = '✅' if status.get('success') else '❌'
                    print(f"      {emoji} {platform}")
            else:
                print(f"   ❌ Failed: {result.get('error')}")

    def cmd_workflow(self, asset_base_path: str = None):
        """Run the full daily workflow."""
        print("\n" + "=" * 60)
        print(f"🎬 DAILY MOOD SHORTS WORKFLOW - {date.today()}")
        print("=" * 60)

        # Step 1: Check assets
        stats = self.mood_scheduler.get_asset_stats()
        tagged = stats.get('total_tagged', 0)

        if tagged < 10:
            print(f"\n⚠️  Only {tagged} tagged assets. Need at least 10 for daily posting.")
            print("   Run: python daily_shorts.py --scan /path/to/videos")
            print("   Then: python daily_shorts.py --tag")
            return

        # Step 2: Create render
        print("\n📝 Step 1: Creating render record...")
        self.cmd_render(asset_base_path=asset_base_path)

        # Step 3: Check for ready renders
        ready = self.db.get_renders_by_status('ready')
        if ready:
            print(f"\n📤 Step 2: Publishing {len(ready)} ready render(s)...")
            self.cmd_publish()

        print("\n✅ Daily workflow complete!")

    def cmd_scheduler(self, render_time: str = '09:00'):
        """Run as a scheduled service."""
        import schedule

        print(f"\n⏰ Starting scheduler (daily at {render_time})")

        # Schedule daily render
        schedule.every().day.at(render_time).do(self.cmd_workflow)

        # Schedule status check
        schedule.every(6).hours.do(self.cmd_status)

        logger.info(f"Scheduler started - daily renders at {render_time}")

        while True:
            schedule.run_pending()
            time.sleep(60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Daily Mood Shorts - Video generation and publishing'
    )

    parser.add_argument('--config', default='config.yaml', help='Config file path')
    parser.add_argument('--scan', metavar='PATH', help='Scan folder for assets')
    parser.add_argument('--drive-path', help='Drive path prefix for --scan')
    parser.add_argument('--tag', action='store_true', help='Interactive tagging session')
    parser.add_argument('--tag-batch', type=int, default=10, help='Batch size for tagging')
    parser.add_argument('--render', action='store_true', help='Render today\'s short')
    parser.add_argument('--render-date', help='Specific date to render (YYYY-MM-DD)')
    parser.add_argument('--asset-path', help='Base path for local assets')
    parser.add_argument('--publish', action='store_true', help='Publish ready renders')
    parser.add_argument('--publish-id', type=int, help='Specific render ID to publish')
    parser.add_argument('--status', action='store_true', help='Show system status')
    parser.add_argument('--scheduler', action='store_true', help='Run as scheduled service')
    parser.add_argument('--render-time', default='09:00', help='Daily render time (HH:MM)')

    args = parser.parse_args()

    # Ensure logs directory
    Path('logs').mkdir(exist_ok=True)

    # Initialize runner
    runner = DailyShortsRunner(config_path=args.config)
    runner.setup()

    # Execute command
    if args.scan:
        runner.cmd_scan(args.scan, args.drive_path)
    elif args.tag:
        runner.cmd_tag(args.tag_batch)
    elif args.render:
        runner.cmd_render(args.render_date, args.asset_path)
    elif args.publish:
        runner.cmd_publish(args.publish_id)
    elif args.status:
        runner.cmd_status()
    elif args.scheduler:
        runner.cmd_scheduler(args.render_time)
    else:
        # Default: run full workflow
        runner.cmd_workflow(args.asset_path)


if __name__ == '__main__':
    main()
