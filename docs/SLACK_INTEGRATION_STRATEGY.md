# Bryzant CMS - Slack Integration Strategy

## Quick Start

### Option 1: Socket Mode (Recommended)
```bash
# Start the Slack bot
python slack_bot.py

# Or on Windows, double-click:
start_slack_bot.bat
```

### Option 2: Webhook Mode
Configure these URLs in your Slack App settings:
- **Event Subscriptions**: `https://your-domain.com/slack/events`
- **Slash Commands**: `https://your-domain.com/slack/commands`
- **Interactivity**: `https://your-domain.com/slack/interactions`

---

## Vision
Transform Slack into a **command center** for Bryzant CMS, allowing full control of content operations without opening the web interface. Natural language powered by LLM makes it accessible for human conversation.

---

## Integration Levels

### Level 1: Notifications (Passive) - DONE
Slack receives updates from the system.

| Feature | Channel | Status |
|---------|---------|--------|
| Task reminders | #bryzant-control | Done |
| Task created confirmations | #bryzant-control | Done |
| Morning digest | #bryzant-control | Done |

**To Add:**
- Post published successfully
- Post failed with error
- Scheduled post reminder (30min before)
- RSS: New high-score article found
- System errors/warnings

---

### Level 2: Quick Actions (Interactive Buttons)
One-click actions via Slack buttons.

| Action | Trigger | Response |
|--------|---------|----------|
| Approve post | Button on preview | Publishes immediately |
| Reject post | Button on preview | Archives with reason |
| Rate RSS (thumbs up/down) | Buttons on RSS item | Updates preference model |
| Complete task | Button on task | Marks done |
| Snooze reminder | Button on reminder | Delays 1 hour |
| Reschedule post | Button on scheduled | Opens time picker |

---

### Level 3: Natural Language Commands (LLM-Powered)
Free-form text parsed by AI into structured actions.

#### Tasks (DONE)
```
"Add a task to review security tomorrow, high priority"
"Remind me about the blog post on Friday"
"What tasks are due this week?"
```

#### RSS Feeds
```
"Add this RSS feed: https://techcrunch.com/feed/"
"Show me the top 5 trending articles"
"What are my RSS preferences?"
"Remove the TechCrunch feed"
```

#### Content & Publishing
```
"Rewrite this for LinkedIn: [paste content]"
"Schedule a post for tomorrow at 9am: [content]"
"What's in my publishing queue?"
"Cancel the post scheduled for Friday"
"Show me my recent posts"
```

#### Analytics
```
"How did my posts perform this week?"
"What's my best performing content?"
"Show engagement stats for LinkedIn"
```

#### Shorts/Video
```
"What's today's mood?"
"Generate today's short"
"Show me the last 5 renders"
```

---

### Level 4: Workflows & Automation
Multi-step processes triggered from Slack.

#### Content Approval Workflow
```
1. RSS finds high-score article
2. Bot posts to #content-review with summary
3. User clicks "Create Post"
4. Bot generates LinkedIn/Twitter versions
5. User reviews, clicks "Approve" or "Edit"
6. Bot schedules or publishes
```

#### Daily Digest Workflow
```
1. 9:00 AM - Bot posts morning digest
   - Tasks due today
   - Scheduled posts today
   - Top RSS articles
2. User interacts with buttons
3. 6:00 PM - Bot posts end-of-day summary
   - Tasks completed
   - Posts published
   - Engagement stats
```

---

## Channel Structure

| Channel | Purpose |
|---------|---------|
| #bryzant-control | Main command channel (natural language) |
| #bryzant-alerts | System notifications, errors |
| #bryzant-content | Content review & approval |
| #bryzant-rss | RSS feed updates with rating buttons |
| #bryzant-analytics | Weekly/monthly reports |

---

## Command Reference (Slash Commands)

For power users who prefer explicit commands:

| Command | Description |
|---------|-------------|
| `/todo <text>` | Create task from text |
| `/status` | Show pending tasks |
| `/rss add <url>` | Add RSS feed |
| `/rss list` | Show all feeds |
| `/rss top [n]` | Show top n articles |
| `/schedule <time> <content>` | Schedule a post |
| `/queue` | Show publishing queue |
| `/analytics [days]` | Show stats |
| `/mood` | Show today's mood |

---

## Implementation Priority

### Phase 1: Foundation (Current)
- [x] Natural language task creation
- [x] Task reminders
- [x] Morning digest
- [ ] Basic error notifications
- [ ] RSS feed management via chat

### Phase 2: Content Control
- [ ] Post preview in Slack
- [ ] Approve/reject buttons
- [ ] Schedule management
- [ ] Content rewriting via chat

### Phase 3: Full Automation
- [ ] RSS to post workflow
- [ ] Daily digest automation
- [ ] Analytics reports
- [ ] Multi-channel routing

### Phase 4: Team Features
- [ ] Approval chains
- [ ] Assignment notifications
- [ ] Collaborative editing
- [ ] Audit log

---

## Technical Architecture

```
Slack Message
     │
     ▼
┌─────────────────┐
│  Slack Client   │ (slack_bolt)
│  - Events       │
│  - Commands     │
│  - Interactions │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Parser     │ (OpenAI/Claude)
│  - Intent       │
│  - Entities     │
│  - Actions      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Action Router  │
│  - Tasks        │
│  - RSS          │
│  - Content      │
│  - Publishing   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  CMS Modules    │
│  - Database     │
│  - API Clients  │
│  - Processors   │
└─────────────────┘
```

---

## Security Considerations

1. **Channel Restrictions**: Only process commands from designated channels
2. **User Allowlist**: Only authorized Slack users can execute actions
3. **Confirmation for Destructive Actions**: Delete/publish require confirmation
4. **Audit Logging**: All Slack commands logged with user ID
5. **Rate Limiting**: Prevent abuse

---

## Configuration

```python
# .env additions
SLACK_COMMAND_CHANNEL=bryzant-control
SLACK_ALERTS_CHANNEL=bryzant-alerts
SLACK_RSS_CHANNEL=bryzant-rss
SLACK_ALLOWED_USERS=U123456,U789012  # Optional: restrict to specific users
SLACK_ENABLE_PUBLISHING=true  # Safety toggle for production
```

---

## Success Metrics

- **Response Time**: Bot responds within 3 seconds
- **Parse Accuracy**: >90% of natural language correctly interpreted
- **Adoption**: >50% of daily operations done via Slack
- **Error Rate**: <1% failed commands
