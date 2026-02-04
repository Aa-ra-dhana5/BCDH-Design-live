@echo off
echo ============================================
echo   Bryzant CMS - Slack Bot Starter
echo ============================================
echo.

cd /d "%~dp0"

echo Starting Slack bot in Socket Mode...
echo Press Ctrl+C to stop
echo.

python slack_bot.py

pause
