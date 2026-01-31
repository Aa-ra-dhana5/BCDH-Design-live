#!/usr/bin/env python3
"""
LinkedIn Automation - Auto Sync Tool
Automatically syncs files from Claude's output folder to your working directory
Run this in the background while working with Claude!
"""

import os
import time
import shutil
from pathlib import Path
from datetime import datetime
import hashlib

# CONFIGURATION
# =============================================================================
# Change this to your actual working directory
TARGET_DIR = r"C:\Users\bryza\Dropbox\Christian fischer\Musik\Website\LinkedIn_Automation"

# Source directory (where Claude creates files)
SOURCE_DIR = r"/mnt/user-data/outputs/LinkedIn_Automation"

# How often to check for changes (seconds)
CHECK_INTERVAL = 5

# Files to monitor and sync
FILES_TO_SYNC = [
    "web_interface.py",
    "main_free.py",
    "setup_wizard.py",
    "config_free.yaml",
    "ANLEITUNG.md",
    "README_WEB.md",
    "static/css/style.css",
    "static/js/app.js",
    "templates/index.html",
    "modules/rss_client.py",
    "modules/manual_input.py",
    "modules/content_processor.py",
    "modules/linkedin_client.py",
    "modules/twitter_client.py",
    "modules/database.py",
]

# =============================================================================

class FileSync:
    """Automatic file synchronization"""
    
    def __init__(self, source_dir, target_dir):
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        self.file_hashes = {}
        self.sync_count = 0
        
        # Check if directories exist
        if not self.source_dir.exists():
            print(f"⚠️  Source directory not found: {self.source_dir}")
            print("    This is normal - Claude's files are in a different location")
            print("    You'll need to manually copy files once")
            self.source_available = False
        else:
            self.source_available = True
            print(f"✅ Source directory found: {self.source_dir}")
        
        if not self.target_dir.exists():
            print(f"❌ Target directory not found: {self.target_dir}")
            print("    Please check the path in the configuration!")
            self.target_available = False
        else:
            self.target_available = True
            print(f"✅ Target directory found: {self.target_dir}")
    
    def get_file_hash(self, filepath):
        """Get MD5 hash of a file"""
        if not filepath.exists():
            return None
        
        try:
            with open(filepath, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception as e:
            return None
    
    def sync_file(self, relative_path):
        """Sync a single file from source to target"""
        source_file = self.source_dir / relative_path
        target_file = self.target_dir / relative_path
        
        if not source_file.exists():
            return False
        
        # Create target directory if needed
        target_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Copy file with metadata
            shutil.copy2(source_file, target_file)
            return True
        except Exception as e:
            print(f"    ❌ Error copying {relative_path}: {e}")
            return False
    
    def check_and_sync(self, files_to_sync):
        """Check files and sync if changed"""
        if not self.source_available or not self.target_available:
            return 0
        
        synced = 0
        
        for relative_path in files_to_sync:
            source_file = self.source_dir / relative_path
            
            if not source_file.exists():
                continue
            
            # Get current hash
            current_hash = self.get_file_hash(source_file)
            
            if current_hash is None:
                continue
            
            # Check if file changed
            if relative_path not in self.file_hashes or self.file_hashes[relative_path] != current_hash:
                # File is new or changed
                if self.sync_file(relative_path):
                    self.file_hashes[relative_path] = current_hash
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{timestamp}] 📥 Synced: {relative_path}")
                    synced += 1
        
        return synced
    
    def initial_sync(self, files_to_sync):
        """Perform initial sync of all files"""
        print("\n🔄 Performing initial sync...\n")
        
        synced = 0
        for relative_path in files_to_sync:
            source_file = self.source_dir / relative_path
            
            if source_file.exists():
                if self.sync_file(relative_path):
                    self.file_hashes[relative_path] = self.get_file_hash(source_file)
                    print(f"  ✅ {relative_path}")
                    synced += 1
        
        return synced


def main():
    """Main sync loop"""
    print("\n" + "="*80)
    print("  LinkedIn Automation - Auto Sync Tool")
    print("="*80 + "\n")
    
    print("📂 Configuration:")
    print(f"   Source: {SOURCE_DIR}")
    print(f"   Target: {TARGET_DIR}")
    print(f"   Check interval: {CHECK_INTERVAL} seconds")
    print()
    
    # Create sync instance
    syncer = FileSync(SOURCE_DIR, TARGET_DIR)
    
    if not syncer.target_available:
        print("\n❌ Cannot start - target directory not found!")
        print("\nPlease update TARGET_DIR in this script to point to your actual folder.")
        input("\nPress Enter to exit...")
        return
    
    if not syncer.source_available:
        print("\n⚠️  Source directory not accessible.")
        print("\n💡 SOLUTION:")
        print("   1. Download files from Claude once")
        print("   2. Copy them to your working directory")
        print("   3. Then this sync tool will keep them updated")
        print("\nFor now, this tool will monitor your local directory for manual changes.")
        input("\nPress Enter to continue anyway...")
    
    # Initial sync
    if syncer.source_available:
        synced = syncer.initial_sync(FILES_TO_SYNC)
        print(f"\n✅ Initial sync complete: {synced} files synced\n")
    
    print("="*80)
    print("🔄 Monitoring for changes...")
    print("   Press Ctrl+C to stop")
    print("="*80 + "\n")
    
    # Main monitoring loop
    try:
        while True:
            synced = syncer.check_and_sync(FILES_TO_SYNC)
            
            if synced > 0:
                syncer.sync_count += synced
                print(f"   Total synced so far: {syncer.sync_count} files\n")
            
            time.sleep(CHECK_INTERVAL)
    
    except KeyboardInterrupt:
        print("\n\n" + "="*80)
        print(f"✅ Sync tool stopped. Total files synced: {syncer.sync_count}")
        print("="*80 + "\n")


if __name__ == "__main__":
    main()
