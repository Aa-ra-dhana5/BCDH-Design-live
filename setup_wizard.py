#!/usr/bin/env python3
"""
LinkedIn Automation - Interactive Setup Wizard
No manual file editing needed!
"""

import os
import sys
import json
from pathlib import Path


def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(text):
    """Print a nice header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70 + "\n")


def print_step(number, total, text):
    """Print step indicator"""
    print(f"\n[Step {number}/{total}] {text}")
    print("-"*70)


def get_input(prompt, default="", required=True):
    """Get user input with validation"""
    while True:
        if default:
            user_input = input(f"{prompt} [{default}]: ").strip()
            if not user_input:
                return default
        else:
            user_input = input(f"{prompt}: ").strip()
        
        if user_input or not required:
            return user_input
        
        if required:
            print("⚠️  This field is required. Please enter a value.")


def yes_no(prompt):
    """Ask yes/no question"""
    while True:
        answer = input(f"{prompt} (yes/no): ").strip().lower()
        if answer in ['yes', 'y', 'ja', 'j']:
            return True
        if answer in ['no', 'n', 'nein']:
            return False
        print("Please answer 'yes' or 'no'")


def main():
    """Main setup wizard"""
    clear_screen()
    
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║           LinkedIn Automation - Setup Wizard 🚀               ║
    ║                                                               ║
    ║              FREE Version (RSS + Manual Mode)                 ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)
    
    print("Welcome! This wizard will set up everything for you.")
    print("No manual file editing needed!")
    input("\nPress Enter to start...")
    
    # ========================================================================
    # STEP 1: Check Dependencies
    # ========================================================================
    clear_screen()
    print_step(1, 6, "Checking Dependencies")
    
    print("Checking if Python packages are installed...")
    
    missing = []
    required = ['yaml', 'dotenv', 'feedparser', 'requests']
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package} - MISSING")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        if yes_no("\nInstall missing packages now?"):
            print("\nInstalling...")
            os.system(f"pip install {' '.join(missing)} --break-system-packages")
            print("\n✅ Packages installed!")
        else:
            print("\n❌ Cannot continue without required packages.")
            sys.exit(1)
    else:
        print("\n✅ All packages installed!")
    
    input("\nPress Enter to continue...")
    
    # ========================================================================
    # STEP 2: Content Sources
    # ========================================================================
    clear_screen()
    print_step(2, 6, "Choose Content Sources")
    
    print("Where should we get content from?")
    print("\n1. RSS Feeds (Automatic)")
    print("   - Monitors tech news, blogs, etc.")
    print("   - Fully automated")
    print("   - FREE")
    
    print("\n2. Manual Input (Hybrid)")
    print("   - You add content when you find it")
    print("   - More control")
    print("   - FREE")
    
    print("\n3. Both (RECOMMENDED)")
    print("   - Best of both worlds")
    print("   - FREE")
    
    use_rss = yes_no("\n✓ Use RSS feeds?")
    use_manual = yes_no("✓ Use manual input?")
    
    if not use_rss and not use_manual:
        print("\n⚠️  You must enable at least one content source!")
        use_rss = True
        print("Enabling RSS feeds by default.")
    
    # ========================================================================
    # STEP 3: RSS Feed Selection (if enabled)
    # ========================================================================
    rss_feeds = []
    
    if use_rss:
        clear_screen()
        print_step(3, 6, "Select RSS Feeds")
        
        print("Which topics interest you? (select multiple)")
        print("")
        
        categories = {
            '1': {
                'name': 'Tech News',
                'feeds': [
                    'https://techcrunch.com/feed/',
                    'https://www.theverge.com/rss/index.xml',
                    'https://news.ycombinator.com/rss',
                    'https://arstechnica.com/feed/',
                ]
            },
            '2': {
                'name': 'AI & Machine Learning',
                'feeds': [
                    'https://blog.openai.com/rss/',
                    'https://ai.googleblog.com/feeds/posts/default',
                ]
            },
            '3': {
                'name': 'Business & Strategy',
                'feeds': [
                    'https://hbr.org/feed',
                ]
            },
            '4': {
                'name': 'Programming',
                'feeds': [
                    'https://github.blog/feed/',
                    'https://stackoverflow.blog/feed/',
                ]
            }
        }
        
        for key, cat in categories.items():
            selected = yes_no(f"{key}. {cat['name']}?")
            if selected:
                rss_feeds.extend(cat['feeds'])
        
        if not rss_feeds:
            print("\n⚠️  No feeds selected. Adding Tech News by default.")
            rss_feeds = categories['1']['feeds']
        
        print(f"\n✅ Selected {len(rss_feeds)} RSS feeds")
    
    # ========================================================================
    # STEP 4: LinkedIn API Keys
    # ========================================================================
    clear_screen()
    print_step(4, 6, "LinkedIn API Setup")
    
    print("You need a LinkedIn Developer account.")
    print("\nGet your keys at: https://www.linkedin.com/developers/apps")
    print("\nSteps:")
    print("1. Create an app")
    print("2. Request 'Share on LinkedIn' product")
    print("3. Get Client ID, Client Secret, and Access Token")
    
    print("\n" + "-"*70)
    
    linkedin_username = get_input("\nLinkedIn Email")
    linkedin_client_id = get_input("LinkedIn Client ID")
    linkedin_client_secret = get_input("LinkedIn Client Secret")
    linkedin_access_token = get_input("LinkedIn Access Token")
    
    print("\n✅ LinkedIn credentials saved!")
    
    # ========================================================================
    # STEP 5: AI API Setup
    # ========================================================================
    clear_screen()
    print_step(5, 6, "AI API Setup (for content rewriting)")
    
    print("Choose your AI provider:")
    print("\n1. Anthropic Claude (~$1-2/month)")
    print("   https://console.anthropic.com/")
    
    print("\n2. OpenAI GPT-4 (~$1-3/month)")
    print("   https://platform.openai.com/")
    
    ai_choice = get_input("\nChoice (1 or 2)", "1")
    
    anthropic_key = ""
    openai_key = ""
    
    if ai_choice == "1":
        print("\nGet your key at: https://console.anthropic.com/")
        anthropic_key = get_input("Anthropic API Key (starts with sk-ant-)")
    else:
        print("\nGet your key at: https://platform.openai.com/")
        openai_key = get_input("OpenAI API Key (starts with sk-)")
    
    print("\n✅ AI credentials saved!")
    
    # ========================================================================
    # STEP 6: Posting Schedule
    # ========================================================================
    clear_screen()
    print_step(6, 6, "Posting Schedule")
    
    print("When should posts be published?")
    
    days_map = {
        '1': 'Monday',
        '2': 'Tuesday', 
        '3': 'Wednesday',
        '4': 'Thursday',
        '5': 'Friday',
        '6': 'Saturday',
        '7': 'Sunday'
    }
    
    post_days = []
    
    print("\nSelect days (recommended: 2 per week):")
    for key, day in days_map.items():
        if yes_no(f"  {day}?"):
            post_days.append(day)
    
    if not post_days:
        print("\n⚠️  No days selected. Using Tuesday and Thursday by default.")
        post_days = ['Tuesday', 'Thursday']
    
    post_time = get_input("\nPosting time (24h format, e.g., 09:00)", "09:00")
    
    require_approval = yes_no("\nRequire manual approval before posting?")
    
    print(f"\n✅ Will post on {', '.join(post_days)} at {post_time}")
    
    # ========================================================================
    # SAVE CONFIGURATION
    # ========================================================================
    clear_screen()
    print_header("Saving Configuration...")
    
    # Create .env file
    env_content = f"""# LinkedIn Automation - Generated by Setup Wizard

# LinkedIn API
LINKEDIN_USERNAME={linkedin_username}
LINKEDIN_CLIENT_ID={linkedin_client_id}
LINKEDIN_CLIENT_SECRET={linkedin_client_secret}
LINKEDIN_ACCESS_TOKEN={linkedin_access_token}

# AI API
ANTHROPIC_API_KEY={anthropic_key}
OPENAI_API_KEY={openai_key}
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✅ Created .env file")
    
    # Create config file
    import yaml
    
    config = {
        'content_sources': {
            'use_rss': use_rss,
            'use_manual': use_manual,
            'use_twitter': False
        },
        'rss': {
            'enabled': use_rss,
            'feeds': [{'url': feed, 'name': feed.split('/')[2]} for feed in rss_feeds],
            'days_back': 7,
            'check_interval_hours': 6,
            'min_trending_score': 0.5
        },
        'manual': {
            'enabled': use_manual,
            'queue_file': './data/content_queue.json',
            'auto_clear_processed': True
        },
        'linkedin': {
            'username': '${LINKEDIN_USERNAME}',
            'use_api': True,
            'client_id': '${LINKEDIN_CLIENT_ID}',
            'client_secret': '${LINKEDIN_CLIENT_SECRET}',
            'access_token': '${LINKEDIN_ACCESS_TOKEN}',
            'post_frequency': 'custom',
            'post_days': post_days,
            'post_time': post_time,
            'add_hashtags': True,
            'max_hashtags': 5,
            'add_source_credit': True,
            'content_style': 'professional'
        },
        'content': {
            'rewrite_style': 'professional_insights',
            'target_length': 300,
            'preserve_links': True,
            'add_personal_commentary': True,
            'engagement_weight': 0.4,
            'recency_weight': 0.3,
            'source_quality_weight': 0.2,
            'relevance_weight': 0.1
        },
        'storage': {
            'database_path': './data/content.db',
            'cache_duration_hours': 168,
            'keep_history_days': 90
        },
        'scheduling': {
            'check_interval_hours': 6,
            'run_immediately_on_start': False,
            'timezone': 'Europe/Berlin'
        },
        'safety': {
            'require_manual_approval': require_approval,
            'detect_sensitive_content': True,
            'avoid_politics': True,
            'avoid_controversial': True,
            'max_posts_per_day': 2
        }
    }
    
    with open('config_free.yaml', 'w') as f:
        yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
    
    print("✅ Created config_free.yaml")
    
    # Create directories
    Path('data').mkdir(exist_ok=True)
    Path('logs').mkdir(exist_ok=True)
    
    print("✅ Created data and logs directories")
    
    # ========================================================================
    # DONE!
    # ========================================================================
    clear_screen()
    print("""
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║                   ✅ Setup Complete! 🎉                       ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
    """)
    
    print("Your LinkedIn automation is ready to use!\n")
    
    print("📋 What was configured:")
    print(f"  • Content sources: {'RSS' if use_rss else ''} {'+ Manual' if use_manual else ''}")
    if use_rss:
        print(f"  • RSS feeds: {len(rss_feeds)} feeds")
    print(f"  • Posting schedule: {', '.join(post_days)} at {post_time}")
    print(f"  • Manual approval: {'Yes' if require_approval else 'No'}")
    
    print("\n" + "="*70)
    print("🚀 NEXT STEPS:")
    print("="*70)
    
    if use_rss:
        print("\n1. Test RSS collection:")
        print("   python main_free.py test-rss")
    
    if use_manual:
        print("\n2. Add content manually:")
        print("   python main_free.py add-content")
        print("\n3. View your queue:")
        print("   python main_free.py view-queue")
    
    print("\n4. Run your first posting cycle:")
    print("   python main_free.py run-once")
    
    print("\n" + "="*70)
    print("\n💡 TIP: Start with 'test-rss' to see what content is available!\n")
    
    if yes_no("Run test now?"):
        print("\n" + "="*70)
        print("Testing RSS collection...")
        print("="*70 + "\n")
        os.system("python main_free.py test-rss")
    
    print("\n✨ Happy automating!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Setup cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
