#!/usr/bin/env python3
"""
Database Management Utility
Tools for managing the LinkedIn Automation database
"""

import sys
import json
import os
from datetime import datetime, timedelta


class DBManager:
    """Database management utilities"""
    
    def __init__(self, db_path="env:DATABASE_URL"):
        self.db_path = self._resolve_db_path(db_path)
        if not self.db_path.startswith(("postgres://", "postgresql://")):
            print(
                "Error: Postgres-only mode requires DATABASE_URL to start with "
                "'postgresql://' (or 'postgres://')."
            )
            sys.exit(1)

        import psycopg2
        from psycopg2.extras import RealDictCursor

        self.conn = psycopg2.connect(self.db_path, cursor_factory=RealDictCursor)

    def _resolve_db_path(self, db_path: str) -> str:
        if not db_path:
            resolved = os.getenv("DATABASE_URL")
            if not resolved:
                print("Error: DATABASE_URL is required (Postgres-only mode).")
                sys.exit(1)
            return resolved
        if isinstance(db_path, str) and db_path.startswith("env:"):
            env_key = db_path.split("env:", 1)[1].strip()
            resolved = os.getenv(env_key)
            if not resolved:
                print(f"Error: env var not set: {env_key}")
                sys.exit(1)
            return resolved
        return db_path

    def _is_postgres(self) -> bool:
        return True
    
    def show_stats(self):
        """Display database statistics"""
        cursor = self.conn.cursor()
        
        print("\n" + "="*60)
        print("DATABASE STATISTICS")
        print("="*60)
        
        # Total tweets
        cursor.execute("SELECT COUNT(*) as count FROM tweets")
        tweet_count = cursor.fetchone()['count']
        print(f"\nTotal Tweets Collected: {tweet_count}")
        
        # Posted content
        cursor.execute("SELECT COUNT(*) as count FROM posted_content")
        posted_count = cursor.fetchone()['count']
        print(f"Total Posts Created: {posted_count}")
        
        # Followers tracked
        cursor.execute("SELECT COUNT(*) as count FROM followers")
        follower_count = cursor.fetchone()['count']
        print(f"Followers Tracked: {follower_count}")
        
        # Top engaging tweets
        print("\n" + "-"*60)
        print("TOP 5 ENGAGING TWEETS")
        print("-"*60)
        cursor.execute("""
            SELECT text, likes, retweets, created_at
            FROM tweets
            ORDER BY (likes + retweets) DESC
            LIMIT 5
        """)
        for i, row in enumerate(cursor.fetchall(), 1):
            print(f"\n{i}. {row['text'][:80]}...")
            print(f"   Engagement: {row['likes']} likes, {row['retweets']} retweets")
            print(f"   Posted: {row['created_at']}")
        
        # Recent posts
        print("\n" + "-"*60)
        print("RECENT LINKEDIN POSTS")
        print("-"*60)
        cursor.execute("""
            SELECT content, posted_at, likes, comments, shares
            FROM posted_content
            ORDER BY posted_at DESC
            LIMIT 5
        """)
        for i, row in enumerate(cursor.fetchall(), 1):
            print(f"\n{i}. Posted: {row['posted_at']}")
            print(f"   {row['content'][:100]}...")
            print(f"   Engagement: {row['likes']} likes, {row['comments']} comments, {row['shares']} shares")
        
        print("\n" + "="*60 + "\n")
    
    def list_unposted(self, limit=10):
        """List unposted tweets"""
        cursor = self.conn.cursor()
        
        print("\n" + "="*60)
        print(f"TOP {limit} UNPOSTED TWEETS")
        print("="*60)
        
        cursor.execute("""
            SELECT t.id, t.text, t.likes, t.retweets, t.trending_score, t.created_at
            FROM tweets t
            LEFT JOIN posted_content p ON t.id = p.tweet_id
            WHERE p.id IS NULL
            ORDER BY t.trending_score DESC
            LIMIT %s
        """ if self._is_postgres() else """
            SELECT t.id, t.text, t.likes, t.retweets, t.trending_score, t.created_at
            FROM tweets t
            LEFT JOIN posted_content p ON t.id = p.tweet_id
            WHERE p.id IS NULL
            ORDER BY t.trending_score DESC
            LIMIT ?
        """, (limit,))
        
        for i, row in enumerate(cursor.fetchall(), 1):
            print(f"\n{i}. Tweet ID: {row['id']}")
            print(f"   {row['text'][:100]}...")
            print(f"   Score: {row['trending_score']:.3f} | Engagement: {row['likes']}L + {row['retweets']}RT")
            print(f"   Created: {row['created_at']}")
        
        print("\n" + "="*60 + "\n")
    
    def export_data(self, output_file="export.json"):
        """Export database to JSON"""
        cursor = self.conn.cursor()
        
        data = {
            'exported_at': datetime.now().isoformat(),
            'tweets': [],
            'posted_content': [],
            'followers': []
        }
        
        # Export tweets
        cursor.execute("SELECT * FROM tweets")
        data['tweets'] = [dict(row) for row in cursor.fetchall()]
        
        # Export posted content
        cursor.execute("SELECT * FROM posted_content")
        data['posted_content'] = [dict(row) for row in cursor.fetchall()]
        
        # Export followers
        cursor.execute("SELECT * FROM followers")
        data['followers'] = [dict(row) for row in cursor.fetchall()]
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"\n✓ Data exported to {output_file}")
        print(f"  - {len(data['tweets'])} tweets")
        print(f"  - {len(data['posted_content'])} posted items")
        print(f"  - {len(data['followers'])} followers\n")
    
    def cleanup(self, days=90):
        """Clean up old data"""
        cursor = self.conn.cursor()
        
        print(f"\nCleaning up data older than {days} days...")

        cutoff = datetime.utcnow() - timedelta(days=days)
        if self._is_postgres():
            cursor.execute("""
                DELETE FROM tweets
                WHERE collected_at < %s
            """, (cutoff,))
        else:
            cursor.execute("""
                DELETE FROM tweets
                WHERE collected_at < datetime('now', '-' || ? || ' days')
            """, (days,))
        
        deleted = cursor.rowcount
        self.conn.commit()
        
        print(f"✓ Deleted {deleted} old tweets\n")
    
    def vacuum(self):
        """Optimize database"""
        print("\nOptimizing database...")
        if self._is_postgres():
            # Postgres VACUUM may take time; keep it simple.
            prev_autocommit = getattr(self.conn, "autocommit", False)
            try:
                self.conn.autocommit = True
                self.conn.cursor().execute("VACUUM")
            finally:
                self.conn.autocommit = prev_autocommit
        else:
            self.conn.execute("VACUUM")
        print("✓ Database optimized\n")


def main():
    """Main CLI interface"""
    if len(sys.argv) < 2:
        print("""
LinkedIn Automation - Database Management Tool

Usage:
    python db_utils.py stats           - Show database statistics
    python db_utils.py unposted [N]    - List top N unposted tweets (default: 10)
    python db_utils.py export [file]   - Export data to JSON (default: export.json)
    python db_utils.py cleanup [days]  - Delete data older than N days (default: 90)
    python db_utils.py vacuum          - Optimize database
        """)
        sys.exit(1)
    
    command = sys.argv[1].lower()
    db = DBManager()
    
    if command == 'stats':
        db.show_stats()
    
    elif command == 'unposted':
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        db.list_unposted(limit)
    
    elif command == 'export':
        output = sys.argv[2] if len(sys.argv) > 2 else "export.json"
        db.export_data(output)
    
    elif command == 'cleanup':
        days = int(sys.argv[2]) if len(sys.argv) > 2 else 90
        confirm = input(f"Delete data older than {days} days? (yes/no): ")
        if confirm.lower() == 'yes':
            db.cleanup(days)
    
    elif command == 'vacuum':
        db.vacuum()
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
