# LinkedIn Automation - Quick Reference

## 🚀 Quick Start (5 Minutes)

```bash
# 1. Setup
cd LinkedIn_Automation
./setup.sh

# 2. Configure
nano .env  # Add your API keys

# 3. Test
python main.py test-collect

# 4. Run
python main.py run-once
```

## 📋 Essential Commands

### Testing
```bash
python main.py test-collect    # Test Twitter connection
python main.py test-trending   # Test trending selection
```

### Running
```bash
python main.py run-once        # Single run
python main.py                 # Scheduled mode
```

### Database Management
```bash
python db_utils.py stats       # Show statistics
python db_utils.py unposted    # List unposted tweets
python db_utils.py export      # Export to JSON
```

### Docker
```bash
docker-compose up -d           # Start service
docker-compose logs -f         # View logs
docker-compose down            # Stop service
```

## 🔑 Required API Keys

1. **Twitter API** - https://developer.twitter.com/
   - API Key
   - API Secret
   - Bearer Token

2. **LinkedIn API** - https://www.linkedin.com/developers/
   - Client ID
   - Client Secret
   - Access Token

3. **AI API** (choose one)
   - Anthropic: https://console.anthropic.com/
   - OpenAI: https://platform.openai.com/

## ⚙️ Key Configuration

Edit `config.yaml`:

```yaml
# Posting schedule
linkedin:
  post_days: ["Tuesday", "Thursday"]
  post_time: "09:00"

# Content filtering  
twitter:
  min_engagement: 100
  min_followers: 500

# Safety
safety:
  require_manual_approval: true
```

## 📊 File Structure

```
LinkedIn_Automation/
├── main.py              # Main script
├── config.yaml          # Settings
├── .env                 # API keys (create from .env.template)
├── modules/             # Core modules
│   ├── twitter_client.py
│   ├── linkedin_client.py
│   ├── content_processor.py
│   └── database.py
├── data/               # Database (auto-created)
└── logs/               # Logs (auto-created)
```

## 🔍 Troubleshooting

| Issue | Solution |
|-------|----------|
| No tweets collected | Check Twitter API credentials in `.env` |
| No posts created | Check `min_engagement` threshold in `config.yaml` |
| API errors | Verify all API keys are correct and valid |
| Posts pending approval | Run in manual mode and approve via terminal |
| Database errors | Run `python db_utils.py stats` to check |

## 📈 Monitoring

```bash
# View logs
tail -f logs/automation.log

# Check database stats
python db_utils.py stats

# Export data
python db_utils.py export backup.json
```

## 🔒 Security Checklist

- [ ] Never commit `.env` file
- [ ] Use environment variables for secrets
- [ ] Enable manual approval initially
- [ ] Monitor logs for suspicious activity
- [ ] Rotate API keys quarterly
- [ ] Backup database weekly

## 💡 Tips

1. **Start Conservative**: Use manual approval for first 2 weeks
2. **Monitor Performance**: Check which posts perform best
3. **Adjust Thresholds**: Lower/raise `min_engagement` based on results
4. **Stay Consistent**: Don't change posting schedule frequently
5. **Review Weekly**: Check logs and analytics every Friday

## 📞 Getting Help

1. Check `README.md` for detailed documentation
2. Read `STRATEGIC_GUIDE.md` for strategic overview
3. Review logs in `logs/automation.log`
4. Check individual module docstrings
5. Verify API documentation for changes

## ⏱️ Typical Timeline

| Phase | Duration | Activity |
|-------|----------|----------|
| Setup | 30 min | Install, configure APIs |
| Testing | 1 hour | Test collection and posting |
| Monitoring | 1 week | Run with manual approval |
| Automation | Ongoing | Fully automated |

## 📦 What's Included

✅ Complete automation system
✅ AI-powered content rewriting
✅ Trending algorithm
✅ Database storage
✅ Scheduling system
✅ Docker support
✅ Database utilities
✅ Comprehensive documentation
✅ Example configuration
✅ Security best practices

## 🎯 Expected Results

After 90 days:
- 24 LinkedIn posts created
- 12-14 hours saved
- 50-100% engagement increase
- Stronger professional network

---

**Remember**: Start small, monitor closely, scale gradually!
