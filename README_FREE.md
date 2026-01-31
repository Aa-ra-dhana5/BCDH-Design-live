# LinkedIn Automation - FREE VERSION 🎉

**No $100/month Twitter API needed!** This version uses RSS feeds and manual input instead.

## 💰 Cost Breakdown

| Service | Cost | Required? |
|---------|------|-----------|
| RSS Feeds | **FREE** | ✅ Yes |
| Manual Input | **FREE** | ✅ Yes |
| LinkedIn API | **FREE** | ✅ Yes |
| AI Rewriting (Claude/GPT-4) | **$1-3/month** | ✅ Yes |
| **TOTAL** | **$1-3/month** | |

**Savings: $100+/month compared to Twitter API version!**

---

## 🚀 Quick Setup (5 Minutes)

### Step 1: Install Dependencies

```bash
cd LinkedIn_Automation
pip install -r requirements.txt
```

### Step 2: Configure API Keys

Open `.env` file and add **ONLY these** (Twitter not needed!):

```bash
# LinkedIn API (FREE)
LINKEDIN_USERNAME=your_email@example.com
LINKEDIN_CLIENT_ID=your_client_id
LINKEDIN_CLIENT_SECRET=your_client_secret
LINKEDIN_ACCESS_TOKEN=your_access_token

# AI API (choose one - $1-3/month)
ANTHROPIC_API_KEY=sk-ant-your_key_here
# OR
OPENAI_API_KEY=sk-your_key_here
```

### Step 3: Test It

```bash
python main_free.py test-rss
```

You should see content collected from RSS feeds!

---

## 📊 Two Workflows - Choose Your Style

### Workflow A: Fully Automated (RSS Only)

**Best for:** Minimal time investment, trust the algorithm

1. **Configure RSS feeds** in `config_free.yaml`:
   ```yaml
   rss:
     feeds:
       - url: "https://techcrunch.com/feed/"
       - url: "https://news.ycombinator.com/rss"
       # Add your favorites!
   ```

2. **Run it:**
   ```bash
   python main_free.py run-once
   ```

3. **Done!** Posts twice weekly automatically.

**Time investment:** 5 minutes/week for monitoring

---

### Workflow B: Hybrid (RSS + Manual) ⭐ RECOMMENDED

**Best for:** Maximum control, best quality

#### When You Find Good Content:

```bash
python main_free.py add-content
```

This opens an interactive menu:
- Add from Twitter URL (copy/paste tweet text)
- Add from article URL
- Add free-form text

#### When Ready to Post:

```bash
python main_free.py run-once
```

This:
1. Collects from RSS feeds
2. Adds your manual queue
3. Selects top 2
4. Rewrites with AI
5. Posts to LinkedIn (with your approval)

**Time investment:** 15 minutes/week

---

## 📝 Example: Adding Manual Content

### Scenario: You see a great tweet

1. **Run:**
   ```bash
   python main_free.py add-content
   ```

2. **Choose option 1** (Tweet URL)

3. **Paste the tweet URL**, then **paste the tweet text**

4. **Done!** It's queued for processing

### When You're Ready:

```bash
python main_free.py run-once
```

The system will:
- Combine RSS content + your manual entries
- Pick the best 2
- Rewrite professionally
- Post to LinkedIn

---

## 🎯 Recommended RSS Feeds

Already configured in `config_free.yaml`:

### Tech News
- TechCrunch
- The Verge  
- Hacker News
- Ars Technica

### AI & ML
- OpenAI Blog
- Google AI Blog

### Business
- Harvard Business Review

### Programming
- GitHub Blog
- Stack Overflow Blog

### Want More?

Find feeds at: https://feedsearch.dev/

Add them to `config_free.yaml`:
```yaml
rss:
  feeds:
    - url: "your_feed_url_here"
      name: "Feed Name"
```

---

## 🔑 Getting API Keys (FREE!)

### LinkedIn API

1. Go to: https://www.linkedin.com/developers/apps
2. Click "Create app"
3. Fill in details
4. In "Products" tab, request:
   - "Share on LinkedIn"
   - "Sign In with LinkedIn"
5. Go to "Auth" tab → Copy:
   - Client ID
   - Client Secret
6. Generate Access Token (OAuth 2.0)

**Cost:** FREE ✅

### AI API (Choose One)

**Option 1: Anthropic Claude** (~$1-2/month)
1. Go to: https://console.anthropic.com/
2. Sign up
3. Add payment method
4. Create API key

**Option 2: OpenAI** (~$1-3/month)
1. Go to: https://platform.openai.com/
2. Sign up
3. Add payment method
4. Create API key

**Cost:** $1-3/month ✅

---

## 📋 Daily Usage

### Morning Routine (5 minutes)

```bash
# See what RSS feeds found
python main_free.py test-rss

# If you found something manually, add it
python main_free.py add-content

# View your queue
python main_free.py view-queue
```

### Twice Weekly (Tuesday & Thursday)

```bash
# Run the posting cycle
python main_free.py run-once
```

The system will:
1. Show you the top content
2. Ask for approval
3. Post to LinkedIn

**Total time:** 15-20 minutes/week

---

## ⚙️ Configuration

Edit `config_free.yaml`:

```yaml
# Enable/disable sources
content_sources:
  use_rss: true        # Automatic RSS monitoring
  use_manual: true     # Manual queue

# Posting schedule
linkedin:
  post_days: ["Tuesday", "Thursday"]
  post_time: "09:00"

# Safety
safety:
  require_manual_approval: true  # Approve each post
```

---

## 🆘 Troubleshooting

### "No content collected"

**RSS feeds:**
- Check internet connection
- Verify RSS URLs are valid
- Try: `python main_free.py test-rss`

**Manual queue:**
- Check: `python main_free.py view-queue`
- Add content: `python main_free.py add-content`

### "LinkedIn API error"

- Verify credentials in `.env`
- Check access token hasn't expired (60 days)
- Regenerate token at LinkedIn Developer Portal

### "AI rewriting failed"

- Check API key in `.env`
- Verify you have credits/quota
- System will fallback to templates

---

## 📊 Comparison: Twitter API vs FREE Version

| Feature | Twitter API | FREE Version |
|---------|-------------|--------------|
| **Cost** | $100/month | $1-3/month |
| **Content Source** | Your followers | RSS + Manual |
| **Setup Time** | 1 hour | 15 minutes |
| **Quality** | Mixed | High (curated) |
| **Time Saved** | 90% | 80% |
| **Fully Automated** | Yes | Mostly (RSS) |

---

## 💡 Pro Tips

1. **Start with hybrid mode** - Best quality control
2. **Add RSS feeds gradually** - Don't overwhelm yourself
3. **Keep manual approval ON** - At least for first month
4. **Review analytics** - See which sources perform best
5. **Adjust posting time** - Test different times for your audience

---

## 🎉 Next Steps

1. ✅ Install dependencies: `pip install -r requirements.txt`
2. ✅ Add API keys to `.env`
3. ✅ Test RSS: `python main_free.py test-rss`
4. ✅ Add some content: `python main_free.py add-content`
5. ✅ Run first cycle: `python main_free.py run-once`

**You're ready to automate!** 🚀

---

## 📞 Need Help?

- Check `logs/automation.log` for errors
- View queue: `python main_free.py view-queue`
- Test RSS: `python main_free.py test-rss`

---

**Remember:** This FREE version saves you $100+/month and often provides BETTER content quality because:
- RSS feeds = carefully curated sources
- Manual input = your personal selection
- AI rewriting = professional polish

**You get the best of both worlds: automation + control!**
