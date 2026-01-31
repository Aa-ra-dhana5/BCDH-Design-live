# LinkedIn Automation System

Automated content curation system that aggregates trending posts from your X (Twitter) followers and publishes professionally rewritten versions to your LinkedIn profile.

## Features

- **Automated Content Collection**: Monitors your X/Twitter followers' posts
- **Trending Algorithm**: Identifies the most engaging content based on engagement, recency, and follower influence
- **AI-Powered Rewriting**: Transforms casual tweets into professional LinkedIn posts using Claude or GPT-4
- **Smart Scheduling**: Posts twice weekly (configurable) at optimal times
- **Safety Controls**: Manual approval option, content filtering, and compliance checks
- **Analytics Tracking**: Monitors performance and engagement metrics
- **Database Storage**: SQLite database for content tracking and history

## Project Structure

```
LinkedIn_Automation/
├── main.py                 # Main orchestrator script
├── config.yaml            # Configuration file
├── .env.template          # Environment variables template
├── requirements.txt       # Python dependencies
├── modules/
│   ├── __init__.py
│   ├── twitter_client.py      # Twitter API integration
│   ├── linkedin_client.py     # LinkedIn API integration
│   ├── content_processor.py   # AI rewriting engine
│   └── database.py            # Database management
├── data/
│   └── content.db            # SQLite database (auto-created)
├── logs/
│   └── automation.log        # Application logs (auto-created)
└── README.md
```

## Setup Instructions

### 1. Prerequisites

- Python 3.9 or higher
- X (Twitter) Developer Account
- LinkedIn Developer Account
- OpenAI API key OR Anthropic API key (for content rewriting)

### 2. Installation

```bash
# Clone or navigate to the project directory
cd LinkedIn_Automation

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Get API Credentials

#### Twitter/X API Setup
1. Go to [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)
2. Create a new App
3. Generate API keys and Bearer Token
4. Save these credentials

#### LinkedIn API Setup
1. Go to [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps)
2. Create a new App
3. Request access to the following APIs:
   - Share on LinkedIn
   - Sign In with LinkedIn
4. Generate OAuth 2.0 credentials
5. Save Client ID and Client Secret

#### AI API Setup (choose one or both)
- **OpenAI**: Get API key from [OpenAI Platform](https://platform.openai.com/api-keys)
- **Anthropic**: Get API key from [Anthropic Console](https://console.anthropic.com/)

### 4. Configure Environment Variables

```bash
# Copy template to create your .env file
cp .env.template .env

# Edit .env with your actual credentials
nano .env  # or use your preferred editor
```

Fill in your credentials in the `.env` file:
```env
TWITTER_USERNAME=your_twitter_handle
TWITTER_API_KEY=your_key_here
TWITTER_API_SECRET=your_secret_here
TWITTER_BEARER_TOKEN=your_bearer_token_here

LINKEDIN_USERNAME=your_email@example.com
LINKEDIN_CLIENT_ID=your_client_id
LINKEDIN_CLIENT_SECRET=your_client_secret
LINKEDIN_ACCESS_TOKEN=your_access_token

OPENAI_API_KEY=sk-...
# OR
ANTHROPIC_API_KEY=sk-ant-...
```

### 5. Configure Settings

Edit `config.yaml` to customize the automation behavior:

```yaml
# Key settings to review:
twitter:
  min_engagement: 100        # Minimum likes + retweets
  min_followers: 500         # Minimum follower count to track

linkedin:
  post_days: ["Tuesday", "Thursday"]  # Days to post
  post_time: "09:00"        # Time to post (24-hour format)

safety:
  require_manual_approval: true  # Require approval before posting
```

## Usage

### First Time Setup

```bash
# Test Twitter connection
python main.py test-collect

# Test trending selection
python main.py test-trending
```

### Running the Automation

#### Option 1: Run Once (Manual)
```bash
python main.py run-once
```

#### Option 2: Run on Schedule (Automated)
```bash
# This will run continuously and post on scheduled days/times
python main.py
```

#### Option 3: Run as Background Service

**On Linux/macOS** (using systemd):
```bash
# Create service file
sudo nano /etc/systemd/system/linkedin-automation.service
```

Add this content:
```ini
[Unit]
Description=LinkedIn Content Automation
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/LinkedIn_Automation
Environment="PATH=/path/to/LinkedIn_Automation/venv/bin"
ExecStart=/path/to/LinkedIn_Automation/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable linkedin-automation
sudo systemctl start linkedin-automation
sudo systemctl status linkedin-automation
```

**On Windows** (using Task Scheduler):
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., "At system startup")
4. Set action: Start program `python.exe` with argument `main.py` in directory `C:\path\to\LinkedIn_Automation`

### Monitoring

```bash
# View logs
tail -f logs/automation.log

# Check database
sqlite3 data/content.db "SELECT COUNT(*) FROM tweets;"
sqlite3 data/content.db "SELECT * FROM posted_content ORDER BY posted_at DESC LIMIT 5;"
```

## How It Works

1. **Collection Phase**
   - Connects to Twitter API
   - Retrieves your followers list
   - Fetches recent tweets from each follower (last 7 days)
   - Stores all tweets in local database

2. **Trending Analysis**
   - Calculates trending score for each tweet based on:
     - Engagement (likes, retweets, replies) - 40% weight
     - Recency (newer is better) - 30% weight
     - Follower influence (author's follower count) - 20% weight
     - Relevance - 10% weight
   - Selects top 2 tweets (configurable)

3. **Content Rewriting**
   - Sends selected tweets to AI (Claude or GPT-4)
   - Transforms casual tweet style into professional LinkedIn tone
   - Expands insights to ~300 words
   - Adds relevant hashtags
   - Includes source attribution

4. **Manual Review** (if enabled)
   - Presents original tweet and rewritten version
   - Waits for your approval
   - Only posts after confirmation

5. **Publishing**
   - Posts approved content to LinkedIn
   - Records in database for tracking
   - Logs analytics

## Configuration Options

### Posting Frequency
```yaml
linkedin:
  post_frequency: "twice_weekly"  # Options: daily, twice_weekly, weekly
  post_days: ["Tuesday", "Thursday"]
  post_time: "09:00"
```

### Content Style
```yaml
content:
  rewrite_style: "professional_insights"  # How to rewrite content
  target_length: 300                      # Target word count
  add_hashtags: true                      # Include hashtags
  max_hashtags: 5                         # Maximum number of hashtags
```

### Safety Settings
```yaml
safety:
  require_manual_approval: true    # Approve each post manually
  detect_sensitive_content: true   # Filter sensitive topics
  avoid_politics: true             # Skip political content
  avoid_controversial: true        # Skip controversial topics
```

## Troubleshooting

### API Rate Limits
- Twitter API has rate limits (15 requests per 15 minutes for user timeline)
- The system uses `wait_on_rate_limit=True` to automatically handle this
- For many followers, collection may take time

### LinkedIn OAuth Token Expiration
- LinkedIn access tokens expire after 60 days
- You'll need to refresh your token periodically
- Consider implementing OAuth refresh flow for production use

### No Content Being Posted
1. Check if tweets meet minimum engagement threshold
2. Verify scheduled days/times in config
3. Check logs: `tail -f logs/automation.log`
4. Ensure manual approval isn't blocking (if enabled)

### AI Rewriting Errors
- Verify API keys are correct in `.env`
- Check API quota/credits
- System will fall back to template-based rewriting if AI fails

## Best Practices

1. **Start with Manual Approval**: Keep `require_manual_approval: true` initially to review content quality
2. **Monitor Engagement**: Check which posts perform well and adjust trending weights
3. **Respect Rate Limits**: Don't set check intervals too frequently
4. **Regular Backups**: Backup your `content.db` database periodically
5. **Review Logs**: Regularly check logs for errors or issues
6. **Update Tokens**: Keep API tokens current and secure

## Security Notes

- **Never commit `.env` file** to version control
- Store credentials securely
- Use environment variables or secret management systems in production
- Regularly rotate API keys
- Monitor for unauthorized access

## Advanced Customization

### Custom Trending Algorithm
Edit the `calculate_trending_score()` method in `main.py` to adjust weights:
```python
total_score = (
    engagement_score * 0.4 +
    recency_score * 0.3 +
    influence_score * 0.2 +
    relevance_score * 0.1
)
```

### Custom Rewriting Prompts
Edit prompts in `modules/content_processor.py` to change the rewriting style.

### Adding More Data Sources
Create new client modules (e.g., `reddit_client.py`) and integrate into the main workflow.

## Support

For issues or questions:
1. Check logs: `logs/automation.log`
2. Review configuration in `config.yaml`
3. Verify API credentials in `.env`
4. Test individual components with test commands

## License

This project is provided as-is for personal use. Ensure compliance with Twitter, LinkedIn, and AI provider terms of service.

## Changelog

### Version 1.0
- Initial release
- Twitter follower monitoring
- AI-powered content rewriting
- LinkedIn posting automation
- SQLite database storage
- Manual approval workflow
- Scheduled posting
