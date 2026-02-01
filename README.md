# Bryzant Content Management System

A music-focused content management and social media automation platform. Aggregates electronic music news from RSS feeds, Twitter/X, and manual input, then distributes professionally rewritten content to LinkedIn, Twitter/X, and other platforms.

## Features

- **Multi-Source Content Aggregation**: RSS feeds, Twitter/X accounts, manual input
- **AI-Powered Rewriting**: Transforms content into professional LinkedIn posts using Claude or GPT-4
- **Image Generation**: DALL-E integration for AI-generated visuals
- **Video Generation**: Google Veo integration for AI-generated videos
- **Multi-Platform Publishing**: Post to LinkedIn and Twitter/X
- **Web Dashboard**: Beautiful GUI for content management
- **Content Calendar**: Visual scheduling and planning
- **Bryzant Brand Voice**: Music industry-focused professional tone
- **Smart Scheduling**: Configurable posting times and frequency
- **Manual Approval**: Review content before publishing

## Project Structure

```
Bryzant_Content_Management_System/
├── main.py                     # Main orchestrator script
├── main_free.py                # Free tier version
├── web_interface.py            # Flask web dashboard
├── config.yaml                 # Full configuration
├── config_free.yaml            # Free tier configuration
├── .env                        # API credentials (not in git)
├── .env.template               # Environment template
├── requirements.txt            # Python dependencies
│
├── modules/
│   ├── __init__.py
│   ├── rss_client.py           # RSS feed aggregation
│   ├── twitter_client.py       # Twitter/X API client
│   ├── x_client.py             # Alternative X client
│   ├── linkedin_client.py      # LinkedIn API client
│   ├── content_processor.py    # AI content rewriting
│   ├── veo_client.py           # Google Veo video generation
│   ├── manual_input.py         # Manual content handling
│   ├── database.py             # SQLite database
│   └── logger.py               # Centralized logging
│
├── data/
│   ├── content.db              # SQLite database
│   └── content_queue.json      # Manual content queue
│
├── templates/
│   ├── index.html              # Main dashboard
│   ├── calendar.html           # Content calendar
│   └── settings.html           # Settings page
│
├── static/
│   ├── js/                     # JavaScript files
│   └── css/                    # Stylesheets
│
└── logs/
    └── automation.log          # Application logs
```

## Quick Start

### 1. Prerequisites

- Python 3.9 or higher
- API keys (see below)

### 2. Installation

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure API Keys

```bash
# Copy template
cp .env.template .env

# Edit with your credentials
```

Required API keys:
- **OpenAI** (content rewriting + DALL-E images)
- **LinkedIn** (posting)

Optional API keys:
- **Anthropic Claude** (alternative AI)
- **Twitter/X** (posting + collection)
- **Google/Gemini** (Veo video generation)

### 4. Run the Application

```bash
# Start with web interface (recommended)
python web_interface.py

# Open http://localhost:5000
```

Or on Windows, double-click `START.bat`.

## Configuration

Edit `config_free.yaml` or `config.yaml`:

```yaml
# Content Sources
content_sources:
  use_rss: true
  use_manual: true

# LinkedIn Posting
linkedin:
  post_days: ["Tuesday", "Thursday"]
  post_time: "09:00"

# AI Rewriting
content:
  rewrite_style: "professional_insights"
  target_length: 300
  add_hashtags: true
  max_hashtags: 5

# Safety
safety:
  require_manual_approval: true
```

## Web Interface

The web dashboard provides:

- **Dashboard**: Overview of content and statistics
- **Content Feed**: View and manage collected content
- **AI Rewriting**: Generate professional posts with one click
- **Image Generation**: Create DALL-E images for posts
- **Video Generation**: Create Veo videos for posts
- **Calendar**: Visual content scheduling
- **Settings**: Configure sources and preferences

## Content Flow

```
┌─────────────────────────────────────────────────────────────┐
│                     DATA COLLECTION                          │
├─────────────────────────────────────────────────────────────┤
│  RSS Feeds      │    Twitter/X     │    Manual Input         │
│  (Music News)   │  (Music Accounts)│  (Custom Content)       │
└───────┬─────────┴────────┬─────────┴───────────┬────────────┘
        │                  │                     │
        └──────────────────┼─────────────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   AI CONTENT PROCESSOR                       │
│  - Rewrite for LinkedIn (professional tone)                  │
│  - Add Bryzant voice/perspective                            │
│  - Generate relevant hashtags                                │
│  - Generate images (DALL-E) / videos (Veo)                  │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   APPROVAL & SCHEDULING                      │
│  - Manual review                                             │
│  - Schedule for optimal time                                 │
│  - Preview before posting                                    │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   DISTRIBUTION                               │
│           LinkedIn    │    Twitter/X                         │
└─────────────────────────────────────────────────────────────┘
```

## RSS Feeds (Electronic Music)

Pre-configured feeds include:
- Resident Advisor
- DJ Mag
- Mixmag
- EDM.com
- Dancing Astronaut
- Beatport News
- Data Transmission
- Deep House Amsterdam
- When We Dip

## Bryzant Brand Voice

The AI is configured to write in Bryzant's voice:
- Professional but passionate about electronic music
- Industry insider perspective
- Focus on House, Techno, Melodic, Progressive
- Curated taste with business insights

## Security Notes

- **Never commit `.env`** to version control
- Store API credentials securely
- Use manual approval initially
- Regularly rotate API keys

## Troubleshooting

### No AI Rewriting
- Check `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` in `.env`
- Verify API credits/quota

### LinkedIn Posting Fails
- Refresh OAuth access token (expires after 60 days)
- Verify app permissions

### RSS Not Updating
- Check feed URLs are valid
- Some feeds may have rate limits

## Files Not in Git

- `.env` - API credentials
- `data/content.db` - Local database
- `logs/` - Log files
- `venv/` - Virtual environment

## License

Personal use. Ensure compliance with API provider terms of service.

## Changelog

### Version 2.0 (Current)
- Evolved from LinkedIn Automation to Bryzant CMS
- Added multi-source content aggregation
- Added DALL-E image generation
- Added Google Veo video generation
- Added Twitter/X posting
- Added content calendar
- Enhanced web interface
- Bryzant brand voice integration

### Version 1.0
- Initial LinkedIn automation
- Twitter follower monitoring
- AI-powered content rewriting
- Basic scheduling
