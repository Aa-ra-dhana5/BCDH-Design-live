# Bryzant Content Management System

A music-focused content management and social media automation platform. Aggregates electronic music news from RSS feeds, Twitter/X, and manual input, then distributes professionally rewritten content to LinkedIn, Twitter/X, and other platforms.

## Features

### Content Management
- **Multi-Source Content Aggregation**: RSS feeds, Twitter/X accounts, manual input, web scraping
- **AI-Powered Rewriting**: Transforms content into professional posts using Claude or GPT-4
- **Image Generation**: DALL-E integration for AI-generated visuals
- **Video Generation**: Google Veo integration for AI-generated videos
- **Multi-Platform Publishing**: LinkedIn, Twitter/X, Instagram, YouTube, TikTok (via Metricool)
- **Content Calendar**: Visual scheduling and planning

### Slack Integration (NEW)
- **Natural Language Commands**: "Add task to review docs by Friday"
- **Real-time Bot**: Socket Mode for instant responses
- **Task Management**: Create, list, complete tasks via chat
- **RSS Management**: Add feeds, view top articles
- **Post Scheduling**: Schedule content from Slack
- **Knowledge Assistant**: Ask questions about the system
- **Morning Digests**: Daily task reminders

### Task Management
- **LLM-Powered Parsing**: Natural language to structured tasks
- **Priority & Due Dates**: Automatic extraction from text
- **Slack Reminders**: Morning digests, overdue alerts
- **Web Dashboard**: Full task management UI

### Other Features
- **Web Dashboard**: Beautiful GUI for content management
- **Bryzant Brand Voice**: Music industry-focused professional tone
- **Daily Mood Shorts**: Automated video generation
- **Manual Approval**: Review content before publishing

## Project Structure

```
Bryzant_Content_Management_System/
├── main.py                     # Main orchestrator script
├── web_interface.py            # Flask web dashboard + API
├── slack_bot.py                # Slack Socket Mode bot
├── start_slack_bot.bat         # Windows bot starter
├── config.yaml                 # Full configuration
├── .env                        # API credentials (not in git)
├── requirements.txt            # Python dependencies
│
├── modules/
│   ├── rss_client.py           # RSS feed aggregation
│   ├── twitter_client.py       # Twitter/X API client
│   ├── linkedin_client.py      # LinkedIn API client
│   ├── content_processor.py    # AI content rewriting
│   ├── database.py             # SQLite database
│   ├── slack_client.py         # Slack integration
│   ├── slack_command_parser.py # LLM command parsing
│   ├── slack_action_router.py  # Command execution
│   ├── task_parser.py          # Natural language tasks
│   ├── task_reminders.py       # Slack reminders
│   ├── knowledge_assistant.py  # Q&A about system
│   ├── metricool_client.py     # Instagram/TikTok/YouTube
│   ├── veo_client.py           # Google Veo videos
│   └── apify_client.py         # Web scraping
│
├── templates/
│   ├── index.html              # Dashboard
│   ├── tasks.html              # Task management
│   ├── calendar.html           # Content calendar
│   ├── shorts.html             # Daily mood shorts
│   ├── analytics.html          # Analytics
│   └── settings.html           # Settings
│
├── docs/
│   ├── SYSTEM_KNOWLEDGE.md     # AI knowledge base
│   └── SLACK_INTEGRATION_STRATEGY.md
│
├── data/
│   └── bryzant.db              # SQLite database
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
- **OpenAI** or **Anthropic** (AI content rewriting)
- **LinkedIn** (posting)

Recommended:
- **Slack** (bot token, app token, signing secret) - for Slack integration

Optional API keys:
- **Twitter/X** (posting + collection)
- **Metricool** (Instagram, TikTok, YouTube posting)
- **Google/Gemini** (Veo video generation)
- **Apify** (web scraping)

### 4. Run the Application

```bash
# Start web interface
python web_interface.py
# Open http://localhost:5050

# Start Slack bot (in a separate terminal)
python slack_bot.py
```

Or on Windows:
- Double-click `START.bat` for web interface
- Double-click `start_slack_bot.bat` for Slack bot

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

## Slack Integration

### Quick Start
```bash
# Start the Slack bot
python slack_bot.py
```

### Available Commands
| Command | Example |
|---------|---------|
| Tasks | "Add task to review security by Friday" |
| | "Show my tasks" |
| RSS | "Add RSS feed https://example.com/feed" |
| | "Show top articles" |
| Scheduling | "Schedule for LinkedIn tomorrow: Hello!" |
| Analytics | "Show analytics" |
| Questions | "What features does this system have?" |
| Help | "help" or "/help" |

### Slash Commands
- `/todo <task>` - Create task
- `/status` - System status
- `/rss [add <url>]` - RSS management
- `/schedule <content>` - Schedule post
- `/analytics [days]` - View stats

See `docs/SLACK_INTEGRATION_STRATEGY.md` for full setup guide.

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

### Version 3.0 (Current - 2026-02-02)
- **Full Slack Integration**
  - Socket Mode bot for real-time responses
  - Natural language command parsing with LLM
  - Slash commands: /todo, /status, /rss, /schedule, /analytics
  - Knowledge assistant (ask questions about the system)
- **Task Management System**
  - Create tasks via natural language
  - LLM extracts priority, due dates, assignees
  - Slack reminders and morning digests
  - Web UI at /tasks
- **RSS via Slack**
  - Add/remove feeds from chat
  - View top articles
  - Preference learning from ratings
- **Metricool Integration**
  - Post to Instagram, TikTok, YouTube
- **Apify Integration**
  - Web scraping for sites without RSS
- **Design System Update**
  - Unified monochrome theme
  - Sharp corners, no colors
  - Consistent navigation

### Version 2.0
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
