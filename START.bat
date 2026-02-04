@echo off
echo ========================================
echo  Bryzant CMS - Content Management
echo ========================================
echo.

REM Change to script directory
cd /d "%~dp0"

REM Check if venv exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate venv
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install flask if missing
python -c "import flask" 2>nul
if errorlevel 1 (
    echo Installing Flask...
    pip install flask
)

REM Install slack_bolt if missing
python -c "import slack_bolt" 2>nul
if errorlevel 1 (
    echo Installing Slack SDK...
    pip install slack_bolt slack_sdk
)

REM Install other requirements if missing
if exist "requirements.txt" (
    echo Checking requirements...
    pip install -r requirements.txt --quiet
)

echo.
echo ========================================
echo Starting Bryzant CMS...
echo.
echo  - Web Interface: http://localhost:5050
echo  - Slack Bot: Running in separate window
echo.
echo Press Ctrl+C to stop
echo ========================================
echo.

REM Start Slack bot in a new window
echo Starting Slack bot...
start "Bryzant Slack Bot" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && python slack_bot.py"

REM Wait a moment for Slack bot to initialize
timeout /t 2 /nobreak >nul

REM Start the web interface
echo Starting web interface...
python web_interface.py

pause