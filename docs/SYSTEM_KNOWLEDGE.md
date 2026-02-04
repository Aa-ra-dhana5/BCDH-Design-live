# Bryzant CMS - System Knowledge Base

This document is used by the AI assistant to answer questions about the Bryzant CMS.

## Overview

Bryzant CMS is a content management and automation system for Christian Fischer / Bryzant. It handles:
- Social media content creation and publishing
- RSS feed monitoring and curation
- Task management
- Video shorts generation (Daily Mood Shorts)
- Multi-platform scheduling

## Architecture

### Core Components

| Component | File | Purpose |
|-----------|------|---------|
| Web Interface | `web_interface.py` | Flask-based web UI and API |
| Database | `modules/database.py` | SQLite storage for all data |
| Slack Bot | `slack_bot.py` | Real-time Slack integration |

### Modules

| Module | Purpose |
|--------|---------|
| `content_processor.py` | AI-powered content rewriting (OpenAI/Claude) |
| `task_parser.py` | Natural language task extraction |
| `slack_command_parser.py` | Universal Slack command parsing |
| `slack_action_router.py` | Routes commands to CMS functions |
| `task_reminders.py` | Slack task notifications |
| `rss_client.py` | RSS feed fetching and parsing |
| `linkedin_client.py` | LinkedIn API posting |
| `twitter_client.py` | Twitter/X API posting |
| `metricool_client.py` | Instagram/TikTok/YouTube via Metricool |
| `veo_client.py` | Google Veo video generation |
| `shorts_renderer.py` | Remotion-based video rendering |
| `mood_scheduler.py` | Daily mood calendar management |
| `focalboard_client.py` | Mattermost Boards integration |
| `apify_client.py` | Web scraping via Apify |

## Features

### 1. Task Management
- Create tasks via natural language (Slack or web)
- AI parses: title, description, priority, due date, assignee, tags
- Slack commands: `/todo`, "Add task...", "Show my tasks"
- Web UI at `/tasks`
- Reminders via Slack (morning digest, due date alerts)

### 2. RSS Feed Management
- Add/remove RSS feeds via Slack or config
- AI-powered article scoring
- Preference learning from user ratings (thumbs up/down)
- Top articles recommendations
- Slack commands: `/rss`, "Add RSS feed...", "Top articles"

### 3. Content Processing
- Rewrite content for different platforms (LinkedIn, Twitter, Instagram)
- AI-powered using OpenAI GPT-4 or Anthropic Claude
- Tone adjustment (professional, casual, engaging)
- Platform-specific formatting and length

### 4. Social Media Publishing
- **LinkedIn**: Direct API integration
- **Twitter/X**: Direct API integration
- **Instagram/TikTok/YouTube**: Via Metricool API
- Scheduling with queue management
- Multi-platform posting

### 5. Daily Mood Shorts
- Automated daily video generation
- Mood calendar (different themes per day)
- Remotion-based rendering
- Google Veo for AI video clips
- Audio asset management

### 6. Slack Integration
- **Socket Mode**: Real-time message handling
- **Webhooks**: Event subscriptions for web deployments
- Natural language commands (LLM-powered)
- Slash commands: `/todo`, `/status`, `/rss`, `/schedule`, `/analytics`, `/help`
- Interactive buttons for quick actions
- Morning task digests

### 7. Analytics
- Post performance tracking
- Engagement metrics
- Task completion rates
- RSS article ratings

## API Endpoints

### Tasks
- `GET /api/tasks` - List tasks
- `POST /api/tasks` - Create task (supports LLM parsing)
- `GET /api/tasks/<id>` - Get task
- `PATCH /api/tasks/<id>` - Update task
- `DELETE /api/tasks/<id>` - Delete task

### Reminders
- `POST /api/reminders/digest` - Send morning digest
- `POST /api/reminders/task/<id>` - Send task reminder
- `POST /api/reminders/check` - Check all due tasks
- `GET /api/reminders/upcoming` - Get upcoming tasks

### Content
- `GET /api/content` - Get all content
- `POST /api/rewrite` - Rewrite content with AI

### Scheduling
- `GET /api/scheduled` - List scheduled posts
- `POST /api/schedule` - Schedule a post
- `DELETE /api/scheduled/<id>` - Cancel scheduled post

### RSS
- `GET /api/rss/feeds` - List feeds
- `POST /api/rss/feeds` - Add feed
- `GET /api/rss/articles` - Get articles
- `POST /api/rss/rate` - Rate an article

### Slack
- `POST /slack/events` - Event subscriptions
- `POST /slack/commands` - Slash commands
- `POST /slack/interactions` - Button interactions

## Web UI Pages

| URL | Page |
|-----|------|
| `/` | Dashboard |
| `/social` | Social media composer |
| `/shorts` | Daily mood shorts manager |
| `/tasks` | Task management |
| `/calendar` | Content calendar |
| `/analytics` | Analytics dashboard |
| `/settings` | Configuration |
| `/preview` | Content preview |

## Configuration

### Environment Variables (.env)
```
# AI APIs
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...

# Social Media
LINKEDIN_ACCESS_TOKEN=AQV...
TWITTER_API_KEY=...
TWITTER_ACCESS_TOKEN=...
METRICOOL_API_TOKEN=...

# Slack
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
SLACK_SIGNING_SECRET=...

# Optional
FOCALBOARD_SERVER_URL=...
APIFY_API_TOKEN=...
```

### Config File (config/config.json)
- RSS feed URLs
- Content processing settings
- Platform-specific configurations
- Mood calendar settings

## Database Schema

### Tables
- `tasks` - Task management
- `scheduled_posts` - Post queue
- `rss_ratings` - Article ratings
- `rss_preferences` - Learned preferences
- `social_posts` - Social media posts
- `social_publications` - Publication tracking
- `daily_renders` - Video renders

## Design System

Bryzant uses a monochrome design:
- **Colors**: Black (#212121), White (#ffffff), Gray (#f5f5f5)
- **Style**: Sharp corners (no border-radius), clean typography
- **No emojis** in UI (only in Slack messages)

## Common Tasks

### How to add a new RSS feed
1. Via Slack: "Add RSS feed https://example.com/feed"
2. Via config: Edit config/config.json → rss → feeds array

### How to create a task
1. Via Slack: "Add task to review docs by Friday"
2. Via web: Go to /tasks → New Task button
3. Via API: POST /api/tasks with JSON body

### How to schedule a post
1. Via Slack: "Schedule for LinkedIn tomorrow 9am: Hello world"
2. Via web: Go to /social → Compose → Schedule

### How to start the Slack bot
```bash
python slack_bot.py
# Or double-click start_slack_bot.bat
```

### How to start the web server
```bash
python web_interface.py
# Opens at http://localhost:5050
```

## Recent Changes

### Slack Integration (Latest)
- Added universal command parser with LLM
- Socket Mode for real-time responses
- Natural language understanding for all commands
- Morning task digests and reminders
- RSS feed management via chat

### Design Updates
- Unified monochrome theme across all pages
- Consistent header navigation
- Removed colorful gradients and rounded corners
