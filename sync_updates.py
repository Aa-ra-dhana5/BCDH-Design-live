#!/usr/bin/env python3
"""
Auto-Sync Script
Copies updated files from Claude's outputs to your working directory
Run this after Claude makes updates!
"""

import os
import shutil
from pathlib import Path

print("\n" + "="*70)
print("  LinkedIn Automation - Auto-Sync")
print("="*70 + "\n")

# Source directory (where Claude saves files)
source_base = Path("/mnt/user-data/outputs/LinkedIn_Automation")

# Target directory (your working directory)
target_base = Path(__file__).parent

print(f"Source: {source_base}")
print(f"Target: {target_base}\n")

# Files to sync
files_to_sync = [
    "web_interface.py",
    "static/css/style.css",
    "static/js/app.js",
    "modules/rss_client.py",
    "modules/manual_input.py",
    "modules/content_processor.py",
    "modules/linkedin_client.py",
    "modules/twitter_client.py",
    "modules/database.py",
    "templates/index.html",
    "config_free.yaml",
    "ANLEITUNG.md"
]

print("📥 Syncing files...\n")

synced = 0
errors = 0

for file_path in files_to_sync:
    source_file = source_base / file_path
    target_file = target_base / file_path
    
    try:
        if source_file.exists():
            # Create target directory if needed
            target_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            shutil.copy2(source_file, target_file)
            print(f"  ✅ {file_path}")
            synced += 1
        else:
            print(f"  ⚠️  {file_path} (source not found)")
    except Exception as e:
        print(f"  ❌ {file_path} - Error: {e}")
        errors += 1

print("\n" + "="*70)
print(f"✅ Synced: {synced} files")
if errors > 0:
    print(f"❌ Errors: {errors} files")
print("="*70 + "\n")

if synced > 0:
    print("🎉 Update complete!")
    print("\nNext steps:")
    print("1. Restart the web interface (Ctrl+C then python web_interface.py)")
    print("2. Refresh browser (F5)")
else:
    print("⚠️  No files were synced. Make sure the source directory exists.")

input("\nPress Enter to close...")
