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

### 3. Web Scrapers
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
│  LinkedIn │ Instagram │ Twitter │ Newsletter                │
└─────────────────────────────────────────────────────────────┘
```

---

## Module Structure

```
Bryzant_Conent_Management_System/
├── main.py                    # Main orchestrator
├── web_interface.py           # Flask dashboard
├── config.yaml                # Configuration
├── .env                       # Secrets (API keys)
│
├── modules/
│   ├── linkedin_client.py     # LinkedIn posting (PRESERVED)
│   ├── content_processor.py   # AI rewriting (ADAPTED)
│   ├── database.py            # SQLite storage (PRESERVED)
│   ├── rss_client.py          # RSS aggregation (ENHANCED)
│   ├── twitter_client.py      # X scraping (ADAPTED)
│   ├── music_scraper.py       # NEW: Beatport, 1001TL
│   ├── scheduler.py           # Post scheduling
│   └── logger.py              # Logging (PRESERVED)
│
├── data/
│   ├── content.db             # SQLite database
│   └── content_queue.json     # Manual queue
│
├── templates/                 # Web UI templates
│   ├── index.html
│   ├── calendar.html
│   └── settings.html
│
└── static/
    ├── js/app.js
    └── css/style.css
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
# AI Services
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# LinkedIn
LINKEDIN_CLIENT_ID=...
LINKEDIN_CLIENT_SECRET=...
LINKEDIN_ACCESS_TOKEN=...

# Twitter/X
TWITTER_API_KEY=...
TWITTER_API_SECRET=...
TWITTER_BEARER_TOKEN=...
TWITTER_ACCESS_TOKEN=...
TWITTER_ACCESS_SECRET=...

# Optional
SPOTIFY_CLIENT_ID=...
SPOTIFY_CLIENT_SECRET=...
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

# API Endpoints
GET  /api/content               # List collected content
GET  /api/content/trending      # Get trending content
POST /api/content/process       # Process content with AI
GET  /api/posts/scheduled       # Get scheduled posts
POST /api/posts/schedule        # Schedule a post
POST /api/posts/approve/{id}    # Approve post
POST /api/posts/reject/{id}     # Reject post
GET  /api/sources               # List all sources
POST /api/sources/rss           # Add RSS source
POST /api/sources/twitter       # Add Twitter account
GET  /api/stats                 # Dashboard statistics
```

---

## Priority Implementation Order

1. **Phase 1: Core Infrastructure** (DONE - from LinkedIn project)
   - Database setup
   - LinkedIn client (preserved)
   - Web interface framework
   - Logging

2. **Phase 2: Music Content Sources**
   - Enhanced RSS client with music feeds
   - Twitter/X client for music accounts
   - Beatport/1001TL scrapers

3. **Phase 3: Content Processing**
   - Music-aware AI rewriting
   - Bryzant brand voice
   - Genre-specific hashtags

4. **Phase 4: Distribution**
   - LinkedIn posting (preserved)
   - Scheduling system
   - Approval workflow

5. **Phase 5: Polish**
   - Dashboard enhancements
   - Analytics
   - Auto-sync with GitHub

---

## Safety Preserved

The original LinkedIn module is **NOT modified** - only new modules are added:
- `linkedin_client.py` → Unchanged
- `database.py` → Extended with new tables
- `content_processor.py` → Enhanced prompts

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

# Or with web interface
python web_interface.py
# Open http://localhost:5000
```

---

## Git Repository

```bash
# Initialize
git init
git remote add origin https://github.com/USERNAME/bryzant-cms.git

# Ignore sensitive files
# See .gitignore

# Push
git add .
git commit -m "Initial commit: Bryzant CMS"
git push -u origin main
```
