# Bryzant Content Management System

## Project Overview
A music-focused content management and social media automation platform for Bryzant. Aggregates electronic music news from RSS feeds, X/Twitter, and web scrapers, then distributes professionally rewritten content to LinkedIn and other platforms.

## Architecture

### Adapted from LinkedIn Automation
Original system collected trending tweets and posted to LinkedIn. Now adapted for:
- Electronic Music News aggregation
- Multi-source content (RSS, X, Scrapers)
- Music industry context in AI rewriting
- Bryzant brand voice

---

## Data Sources

### 1. RSS Feeds (Electronic Music News)
```yaml
sources:
  - name: Resident Advisor
    url: https://ra.co/feed
    category: events, reviews

  - name: DJ Mag
    url: https://djmag.com/feed
    category: news, charts

  - name: Mixmag
    url: https://mixmag.net/feed
    category: news, features

  - name: EDM.com
    url: https://edm.com/feed
    category: news, releases

  - name: Dancing Astronaut
    url: https://dancingastronaut.com/feed
    category: news, releases

  - name: Your EDM
    url: https://youredm.com/feed
    category: news, releases

  - name: Beatport News
    url: https://news.beatport.com/feed
    category: releases, charts

  - name: Data Transmission
    url: https://datatransmission.co/feed
    category: house, techno

  - name: Deep House Amsterdam
    url: https://deephouse.amsterdam/feed
    category: deep house, melodic

  - name: When We Dip
    url: https://whenwedip.com/feed
    category: melodic, progressive
```

### 2. X/Twitter Accounts to Follow
```yaml
music_accounts:
  # Labels
  - @AnjunaMusic
  - @Afteraboratory
  - @drumaborunning
  - @InsomniacEvents
  - @Defected
  - @CircloMusic
  - @AllDayIDream

  # Artists/DJs (examples)
  - @TaleOfUs
  - @Aboratorium_
  - @Saboramau5
  - @ABORICORDOLA
  - @NinaKraviz
  - @macaborasso

  # Media
  - @residentadvisor
  - @DJmag
  - @mixmag
  - @beataborrt

  # Festivals
  - @Tomorrowland
  - @ultra
  - @awakenings
  - @timewaborofficial
```

### 3. Web Scrapers (via Apify)
- Any website without RSS feed
- Intelligent article extraction
- Configurable scraping schedules
- Types: news, blog, events, releases
- Uses Apify Website Content Crawler actor

**Legacy scrapers (if configured):**
- 1001Tracklists trending
- Beatport Top 100
- Spotify Viral Charts (electronic)

---

## Content Flow

```
┌─────────────────────────────────────────────────────────────┐
│                     DATA COLLECTION                          │
├─────────────────────────────────────────────────────────────┤
│  RSS Feeds    │    X/Twitter     │    Web Scrapers          │
│  (Music News) │  (Music Accounts)│  (Charts, Tracklists)    │
└───────┬───────┴────────┬─────────┴───────────┬──────────────┘
        │                │                     │
        └────────────────┼─────────────────────┘
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                   CONTENT DATABASE                           │
│  - Deduplicate                                               │
│  - Calculate trending score                                  │
│  - Store with metadata (source, category, engagement)        │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   AI CONTENT PROCESSOR                       │
│  - Rewrite for LinkedIn (professional tone)                  │
│  - Add Bryzant voice/perspective                            │
│  - Generate relevant hashtags                                │
│  - Optional: Add personal commentary                         │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   APPROVAL QUEUE                             │
│  - Manual review (optional)                                  │
│  - Schedule for optimal time                                 │
│  - Preview before posting                                    │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   DISTRIBUTION                               │
│  LinkedIn │ Twitter/X │ Instagram* │ YouTube* │ TikTok*     │
│                        (* via Metricool API)                 │
└─────────────────────────────────────────────────────────────┘
```

---

## Module Structure

```
Bryzant_Conent_Management_System/
├── main.py                    # Main orchestrator
├── main_free.py               # Free tier version
├── web_interface.py           # Flask dashboard + API
├── slack_bot.py               # Slack Socket Mode bot
├── start_slack_bot.bat        # Windows bot starter
├── config.yaml                # Full configuration
├── config_free.yaml           # Free tier configuration
├── .env                       # Secrets (API keys)
│
├── modules/
│   ├── __init__.py            # Module init
│   ├── linkedin_client.py     # LinkedIn posting
│   ├── twitter_client.py      # Twitter/X API client (tweepy)
│   ├── x_client.py            # Alternative X client (XDK)
│   ├── content_processor.py   # AI rewriting (GPT-4/Claude)
│   ├── database.py            # SQLite storage
│   ├── rss_client.py          # RSS feed aggregation
│   ├── veo_client.py          # Google Veo video generation
│   ├── manual_input.py        # Manual content handling
│   ├── metricool_client.py    # Instagram/YouTube/TikTok via Metricool API
│   ├── apify_client.py        # Web scraping via Apify
│   ├── logger.py              # Centralized logging
│   ├── slack_client.py        # Slack Bot (slack_bolt)
│   ├── slack_command_parser.py # LLM command parsing
│   ├── slack_action_router.py # Command execution
│   ├── task_parser.py         # Natural language task extraction
│   ├── task_reminders.py      # Slack task notifications
│   ├── knowledge_assistant.py # Q&A about the system
│   ├── focalboard_client.py   # Mattermost Boards integration
│   ├── mood_scheduler.py      # Daily mood calendar
│   ├── shorts_renderer.py     # Remotion video rendering
│   └── asset_manager.py       # Media asset management
│
├── data/
│   ├── content.db             # SQLite database
│   └── content_queue.json     # Manual content queue
│
├── templates/                 # Web UI templates
│   ├── index.html             # Main dashboard
│   ├── calendar.html          # Content calendar
│   ├── settings.html          # Settings page
│   ├── tasks.html             # Task management
│   ├── shorts.html            # Daily mood shorts
│   ├── shorts_assets.html     # Shorts asset manager
│   ├── analytics.html         # Analytics dashboard
│   ├── preview.html           # Content preview
│   └── social_composer.html   # Social media composer
│
├── docs/                      # Documentation
│   ├── SYSTEM_KNOWLEDGE.md    # Knowledge base for AI
│   └── SLACK_INTEGRATION_STRATEGY.md  # Slack setup guide
│
├── static/
│   ├── js/                    # JavaScript files
│   │   └── settings.js        # Settings functionality
│   └── css/                   # Stylesheets
│
└── logs/
    └── automation.log         # Application logs
```

---

## Database Schema

### Tables

```sql
-- Collected content from all sources
CREATE TABLE content (
    id INTEGER PRIMARY KEY,
    source TEXT,              -- 'rss', 'twitter', 'scraper'
    source_name TEXT,         -- 'Resident Advisor', '@DJmag', etc.
    source_url TEXT,
    title TEXT,
    content TEXT,
    author TEXT,
    published_at DATETIME,
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    category TEXT,            -- 'news', 'release', 'event', 'chart'
    engagement_score REAL,
    trending_score REAL,
    processed BOOLEAN DEFAULT FALSE,
    posted BOOLEAN DEFAULT FALSE
);

-- Scheduled/Posted content
CREATE TABLE posts (
    id INTEGER PRIMARY KEY,
    content_id INTEGER,
    platform TEXT,            -- 'linkedin', 'instagram', 'twitter'
    original_content TEXT,
    rewritten_content TEXT,
    hashtags TEXT,
    scheduled_time DATETIME,
    posted_at DATETIME,
    post_url TEXT,
    engagement_likes INTEGER,
    engagement_comments INTEGER,
    engagement_shares INTEGER,
    status TEXT DEFAULT 'pending',  -- pending, approved, posted, failed
    FOREIGN KEY (content_id) REFERENCES content(id)
);

-- RSS feed sources
CREATE TABLE rss_sources (
    id INTEGER PRIMARY KEY,
    name TEXT,
    url TEXT UNIQUE,
    category TEXT,
    last_fetched DATETIME,
    active BOOLEAN DEFAULT TRUE
);

-- Twitter accounts to follow
CREATE TABLE twitter_sources (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE,
    category TEXT,            -- 'label', 'artist', 'media', 'festival'
    followers INTEGER,
    last_fetched DATETIME,
    active BOOLEAN DEFAULT TRUE
);
```

---

## Configuration (config.yaml)

```yaml
# Bryzant Music CMS Configuration

app:
  name: "Bryzant Content Management System"
  version: "1.0.0"
  timezone: "Europe/Berlin"

# Content Sources
sources:
  rss:
    enabled: true
    fetch_interval_minutes: 30
    max_age_hours: 48

  twitter:
    enabled: true
    fetch_interval_minutes: 15
    min_engagement: 50
    languages: ["en", "de"]

  scrapers:
    beatport_charts: true
    tracklists_1001: true
    spotify_viral: false

# Content Processing
processing:
  ai_provider: "openai"           # openai, anthropic
  model: "gpt-4o"

  rewrite_style: "professional"   # professional, casual, educational
  target_length: 250              # words
  add_hashtags: true
  max_hashtags: 5

  # Bryzant voice
  brand_voice: |
    You are writing for Bryzant, a DJ and electronic music curator.
    Tone: Professional but passionate about electronic music.
    Focus: House, Techno, Melodic, Progressive.
    Perspective: Industry insider with curated taste.

# Hashtag pools
hashtags:
  genres:
    - "#TechHouse"
    - "#MelodicTechno"
    - "#DeepHouse"
    - "#ProgressiveHouse"
    - "#AfroHouse"
    - "#OrganicHouse"
    - "#Techno"
    - "#ElectronicMusic"

  industry:
    - "#DJLife"
    - "#MusicProducer"
    - "#Clubbing"
    - "#Underground"
    - "#MusicIndustry"

  branding:
    - "#Bryzant"

# Posting Schedule
linkedin:
  enabled: true
  post_days: ["Monday", "Wednesday", "Friday"]
  post_times: ["09:00", "12:00", "18:00"]
  max_posts_per_day: 2
  require_approval: true

# Safety
safety:
  avoid_controversial: true
  require_manual_approval: true
  duplicate_check_hours: 72
```

---

## API Keys Required

```env
# AI Services (at least one required)
OPENAI_API_KEY=sk-...              # GPT-4 + DALL-E images
ANTHROPIC_API_KEY=sk-ant-...       # Claude (alternative)

# LinkedIn (required for posting)
LINKEDIN_CLIENT_ID=...
LINKEDIN_CLIENT_SECRET=...
LINKEDIN_ACCESS_TOKEN=...

# Twitter/X (optional - for posting)
TWITTER_API_KEY=...
TWITTER_API_SECRET=...
TWITTER_ACCESS_TOKEN=...
TWITTER_ACCESS_TOKEN_SECRET=...
TWITTER_BEARER_TOKEN=...

# Google (optional - for Veo video generation)
GOOGLE_API_KEY=...
# or GEMINI_API_KEY=...

# Metricool (optional - for Instagram/YouTube/TikTok posting)
# Requires Metricool Advanced or Custom plan
METRICOOL_API_TOKEN=...            # From app.metricool.com → Account Settings → API
METRICOOL_USER_ID=...              # Found in URL: ?userId=XXXXX
METRICOOL_BLOG_ID=...              # Found in URL: ?blogId=XXXXX

# Apify (optional - for web scraping without RSS)
APIFY_API_TOKEN=apify_api_...      # From console.apify.com → Settings → Integrations
```

---

## Trending Score Algorithm

```python
def calculate_trending_score(content):
    """
    Calculate trending score for music content (0-1)
    """
    # Engagement component (40%)
    engagement = content.likes + content.shares * 2 + content.comments
    engagement_score = min(engagement / 500, 1.0)

    # Recency component (30%)
    age_hours = (now - content.published_at).total_seconds() / 3600
    recency_score = max(0, 1 - age_hours / 72)  # 3-day window

    # Source authority (20%)
    authority_scores = {
        'Resident Advisor': 1.0,
        'DJ Mag': 0.9,
        'Mixmag': 0.9,
        'Beatport': 0.85,
        'twitter_verified': 0.8,
        'default': 0.5
    }
    authority_score = authority_scores.get(content.source, 0.5)

    # Category relevance (10%)
    relevance_scores = {
        'release': 1.0,      # New music releases
        'chart': 0.9,        # Chart movements
        'event': 0.8,        # Festival/event news
        'news': 0.7,         # General news
        'opinion': 0.5       # Opinion pieces
    }
    relevance_score = relevance_scores.get(content.category, 0.5)

    # Combined score
    return (
        engagement_score * 0.4 +
        recency_score * 0.3 +
        authority_score * 0.2 +
        relevance_score * 0.1
    )
```

---

## Web Interface Routes

```python
# Dashboard
GET  /                          # Main dashboard
GET  /calendar                  # Content calendar
GET  /settings                  # Configuration

# Content API
GET  /api/content               # List collected content
GET  /api/content/trending      # Get trending content
POST /api/content/process       # Process content with AI
GET  /api/posts/scheduled       # Get scheduled posts
POST /api/posts/schedule        # Schedule a post
POST /api/posts/approve/{id}    # Approve post
POST /api/posts/reject/{id}     # Reject post

# Sources API
GET  /api/sources               # List all sources
POST /api/sources/rss           # Add RSS source
POST /api/sources/twitter       # Add Twitter account
GET  /api/feeds                 # Get RSS feeds
POST /api/feeds                 # Add RSS feed
DELETE /api/feeds               # Delete RSS feed

# API Keys Management
GET  /api/keys/status           # Check all API keys status (with masked values)
POST /api/keys/save             # Save API keys to .env

# Metricool Integration (Instagram/YouTube/TikTok)
GET  /api/metricool/status      # Check Metricool connection
GET  /api/metricool/best-times/{platform}  # Get best posting times
POST /api/metricool/post        # Post via Metricool
GET  /api/config/metricool      # Get Metricool config (masked)
POST /api/config/metricool      # Save Metricool config
POST /api/config/metricool/test # Test Metricool connection

# Apify Integration (Web Scraping)
GET  /api/apify/status          # Check Apify connection
GET  /api/config/apify          # Get Apify config (masked)
POST /api/config/apify          # Save Apify config
POST /api/config/apify/test     # Test Apify connection
GET  /api/website-sources       # List website sources
POST /api/website-sources       # Add website source
DELETE /api/website-sources/{id}  # Delete website source
POST /api/website-sources/{id}/scrape  # Scrape website now

# Statistics
GET  /api/stats                 # Dashboard statistics
GET  /api/status                # API connection status
```

---

## Implementation Status

1. **Phase 1: Core Infrastructure** ✅ COMPLETE
   - Database setup
   - LinkedIn client
   - Web interface framework
   - Centralized logging

2. **Phase 2: Content Sources** ✅ COMPLETE
   - RSS client with music feeds
   - Twitter/X client for posting
   - Manual content input handler

3. **Phase 3: Content Processing** ✅ COMPLETE
   - AI rewriting (GPT-4 / Claude)
   - Bryzant brand voice prompts
   - Genre-specific hashtags
   - DALL-E image generation
   - Google Veo video generation

4. **Phase 4: Distribution** ✅ COMPLETE
   - LinkedIn posting
   - Twitter/X posting
   - Scheduling system
   - Manual approval workflow

5. **Phase 5: Polish** ✅ COMPLETE
   - Enhanced web dashboard
   - Content calendar view
   - Settings management
   - Image/video preview

---

## Current Features

- **Multi-source content**: RSS feeds, Twitter/X, manual input, web scraping (Apify)
- **AI rewriting**: GPT-4 or Claude with Bryzant voice
- **Image generation**: DALL-E integration
- **Video generation**: Google Veo integration
- **Multi-platform posting**: LinkedIn, Twitter/X, Instagram, YouTube, TikTok (via Metricool)
- **Web dashboard**: Full content management
- **Content calendar**: Visual scheduling
- **Manual approval**: Review before posting
- **API key management**: In-app configuration with masked display

---

## Recent Updates (2026-02-02)

### Slack Integration (Full Release)

**Socket Mode Bot** (`slack_bot.py`)
- Real-time message handling via Socket Mode
- No public URL required
- Natural language command parsing with LLM
- Start with: `python slack_bot.py` or `start_slack_bot.bat`

**Universal Command Parser** (`modules/slack_command_parser.py`)
- LLM-powered natural language understanding
- Supports: tasks, RSS, scheduling, analytics, questions
- Works in English and German
- Confidence scoring for command recognition

**Action Router** (`modules/slack_action_router.py`)
- Routes parsed commands to CMS modules
- Returns Slack-formatted Block Kit responses
- Full CRUD for all features

**Knowledge Assistant** (`modules/knowledge_assistant.py`)
- Answers questions about Bryzant CMS itself
- Uses system documentation as context
- Examples: "What features does this have?", "How do I schedule a post?"

**Task Reminders** (`modules/task_reminders.py`)
- Morning task digests
- Overdue task alerts
- Individual task reminders
- API: `/api/reminders/digest`, `/api/reminders/check`

**Slack Commands Available:**
| Command | Description |
|---------|-------------|
| Natural language | "Add task to review docs by Friday" |
| `/todo <task>` | Create a task |
| `/status` | System status |
| `/rss add <url>` | Add RSS feed |
| `/rss` | List feeds |
| `/schedule <content>` | Schedule a post |
| `/analytics [days]` | Show stats |
| `/help` | Show help |
| Questions | "What is Bryzant CMS?", "How does RSS work?" |

**Webhook Routes** (for public URL deployment):
- `/slack/events` - Event subscriptions
- `/slack/commands` - Slash commands
- `/slack/interactions` - Button interactions

### Task Management System

**Task Parser** (`modules/task_parser.py`)
- LLM extracts: title, description, priority, due date, assignee, tags
- Supports relative dates ("tomorrow", "next Friday")
- Fallback regex parsing when LLM unavailable

**Database Tables:**
- `tasks` - Full task management
- `scheduled_posts` - Post queue
- `rss_ratings` - Article ratings
- `rss_preferences` - Learned preferences

### New Integrations

**Metricool API** (`modules/metricool_client.py`)
- Post to Instagram, YouTube, TikTok, Facebook via Metricool
- Requires Metricool Advanced or Custom plan
- Features:
  - `schedule_post()` - Schedule posts with platform-specific options
  - `post_now()` - Immediate posting
  - `get_best_times()` - Optimal posting times per platform
  - `get_analytics()` - Platform analytics
  - Instagram types: FEED, REEL, STORY
  - TikTok privacy settings
  - YouTube Shorts support

**Apify API** (`modules/apify_client.py`)
- Web scraping for sites without RSS feeds
- Features:
  - `scrape_website()` - Extract articles from any website
  - `extract_articles()` - Parse content with selectors
  - `generate_rss_from_website()` - Create virtual RSS from pages
  - Uses Website Content Crawler actor

### Bug Fixes

1. **Anthropic SDK 'proxies' error**
   - Newer anthropic package rejects proxy environment variables
   - Fixed: Uses explicit `httpx.Client()` as fallback
   - Location: `modules/content_processor.py:164-180`

2. **XDK 'api_key' error**
   - X Development Kit changed parameter names
   - Fixed: Tries `bearer_token`, `consumer_key/secret` patterns
   - Location: `modules/x_client.py:38-60`

3. **Apify endpoint error**
   - Wrong endpoint `/user/me` → Fixed to `/users/me`
   - Location: `modules/apify_client.py`

4. **Environment file path issue**
   - `update_env_file()` used relative path
   - Fixed: Now uses `Path(__file__).parent / '.env'`
   - Location: `web_interface.py:2867`

### UI Improvements

1. **Post Review Modal** - Original content now fully scrollable
   - `max-height: calc(70vh - 100px)` with `overflow-y: auto`

2. **Settings Page** - Clickable API configuration
   - Metricool/Apify modals with test connection
   - Unified API keys management with "Save All"

---

## Running the System

```bash
# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.template .env
# Edit .env with your API keys

# Run
python main.py

# Or with web interface (Windows)
START.bat

# Or manually
python web_interface.py
# Open http://localhost:5050
```

**Note:** Bryzant CMS runs on port 5050 to avoid conflicts with LinkedIn Automation (port 5000).

---

## Git Repository

**Status:** Local git initialized, remote not yet configured.

### Setup GitHub Remote (from Windows PowerShell)
```powershell
cd "C:\Users\bryza\Dropbox\Christian fischer\Musik\Website\Bryzant_Conent_Management_System"

# Create repo on GitHub first, then:
git remote add origin https://github.com/Bryzant-Labs/bryzant-cms.git

# Push
git add .
git commit -m "Initial commit: Bryzant CMS with UNVRS design"
git push -u origin dev
```

### Current Branch
- Working on `dev` branch

### Protected Files (in .gitignore)
- `.env` - API keys
- `data/` - SQLite database
- `venv/` - Virtual environment
- `logs/` - Application logs

---

## DJPACK Reference (Brand Assets)

Located at: `C:\Users\bryza\Dropbox\Christian fischer\Musik\DJPACK`

### Brand Logos

| Brand | Path | Formats |
|-------|------|---------|
| Bryzant | `DJPACK/bryzant/` | .ai, .eps, .jpg, .pdf, .png, .psd |
| Christian Fischer | `DJPACK/CF Logos/` | .eps (Illustrator), .psd (Photoshop) |
| INSCT | `DJPACK/INSCT/Logo/` | Various |
| Deckmonsters | `DJPACK/Deckmonsters/` | Various |
| Definition Records | `DJPACK/Definition Records/` | Various |
| Blackrox | `DJPACK/Blackrox/` | Various |

### Key Logo Files

- **Bryzant Signet**: `DJPACK/bryzant/signet.bryzant.jpg` (face with finger to lips)
- **Bryzant Logo**: `DJPACK/bryzant/logo.bryzant.jpg`
- **Social Logo (black, transparent)**: `DJPACK/bryzant/social schwarz transparent.png`

### Artist Projects

- **Bryzant** - Main DJ/Producer brand
- **INSCT** - Chill/Deep House project
- **Deckmonsters** - Techno project
- **Blackrox** - Electro/Tech House project
- **Definition Records** - Record label

### Social Media Links

**Instagram:**
- Christian Fischer: https://instagram.com/christian_r_fischer
- INSCT: https://instagram.com/insct_music
- Blackrox: https://instagram.com/blackrox_neversleeps
- Deckmonsters: https://instagram.com/therealdeckmonsters
- Definition Records: https://instagram.com/definitionrecords_

**YouTube:**
- Best Chill & Deep House: https://youtube.com/@BestChillandDeepHouseVibes
- INSCT Music: https://youtube.com/@INSCT-Music
- BryzantTV: https://youtube.com/@BryzantTV

**SoundCloud:**
- Bryzant: https://soundcloud.com/bryzant

**Spotify Artists:**
- Christian Fischer: https://open.spotify.com/artist/2dh4y2ynmgpHCShQGLZgcM
- INSCT: https://open.spotify.com/artist/3E8rZvnMp8RdRqQ4IV76eh
- Deckmonsters: https://open.spotify.com/artist/6VFiLgWcrmrY76UkmYhs4R
- Blackrox: https://open.spotify.com/artist/1OLM8Q67sJInchN5RiIkUu

**Beatport:**
- Christian Fischer: https://beatport.com/artist/christian-fischer/12443
- INSCT: https://beatport.com/artist/insct/911526
- Deckmonsters: https://beatport.com/artist/deckmonsters/59516
- Blackrox: https://beatport.com/artist/blackrox/1284613
- Definition Records: https://beatport.com/label/definition-records/1961

### Bio & Press

- Bio files: `DJPACK/Bio and Disco/` (German, English, Spanish, Portuguese)
- Magazine clippings: `DJPACK/Magazine/` (2001-2010)
- Press photos: `DJPACK/PICS/` (by year)
- Record covers: `DJPACK/platten cover/`

### Full Links Reference

See: `DJPACK/Links Summary.txt` for complete list of all platform links

---

## Tools & MCPs

### Chrome MCP
- Use `/chrome` to validate changes in the browser
- For frontend changes: Always test in browser before finishing
- Check visual changes on local dev URL (e.g., localhost:5000)

### Workflow
1. After CSS/UI changes → Use Chrome MCP to take screenshot
2. After API changes → Test in browser to verify data arrives correctly
3. After template changes → Refresh and visually verify

### Dev URLs
- **Web Interface**: http://localhost:5050
- **Calendar**: http://localhost:5050/calendar
- **Settings**: http://localhost:5050/settings

---

## Design System: UNVRS-Inspired Minimal Light Theme

### Core Principles
- **Monochrome only** - No colors except grey scale (#212121 to #888888)
- **Sharp corners** - `border-radius: 0` on all elements
- **Minimal decoration** - No gradients, no shadows unless subtle
- **Typography focus** - Clean, uppercase labels with letter-spacing

### Color Palette
```css
:root {
    /* Primary - UNVRS Monochrome */
    --primary: #212121;
    --primary-light: #333333;
    --primary-dark: #111111;

    /* Neutrals - Light Theme */
    --bg-dark: #f5f5f5;
    --bg-primary: #ffffff;
    --bg-secondary: #fafafa;
    --bg-card: #ffffff;
    --bg-elevated: #f8f8f8;

    /* Text Colors */
    --text-primary: #212121;
    --text-secondary: rgba(33, 33, 33, 0.7);
    --text-muted: rgba(33, 33, 33, 0.5);

    /* Borders */
    --border: #e5e5e5;
    --border-light: #ebebeb;

    /* Status Colors - Monochrome */
    --success: #444444;
    --warning: #666666;
    --danger: #777777;
}
```

### Button Styling
```css
.btn {
    padding: 10px 20px;
    border: none;
    border-radius: 0;
    font-size: 12px;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    cursor: pointer;
}

.btn-primary {
    background: var(--text-primary);
    color: var(--bg-primary);
}

.btn-primary:hover {
    background: #000000;
}
```

### Rules
1. Never use `border-radius` with values other than 0
2. Never use `linear-gradient()` backgrounds
3. Never use colored status indicators - use grey tones
4. Buttons must have `text-transform: uppercase` and `letter-spacing: 0.5px`
5. No emojis in UI elements
6. Hover states should change border color or background, not add colors

### Don'ts
- No colored badges (grey text only)
- No emoji icons
- No colored stars or scores
- No pulse/shimmer animations

---

## SYNC TO MASTER

After significant changes to this project, update the master file:
`C:\Users\bryza\Dropbox\Christian fischer\Musik\Website\CLAUDE.md`

**What to sync:**
- New features/modules added
- Configuration changes
- API integrations
- Session log entries

**Master file sections to update:**
- `## BRYZANT CMS` section
- `## SESSION LOG` with date and changes

**API Keys:** All keys go to `.env.master` in Website root.
