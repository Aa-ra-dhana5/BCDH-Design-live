@echo off
echo ========================================
echo  LinkedIn Automation - Auto Sync Tool
echo ========================================
echo.
echo This tool will automatically sync files
echo from Claude's updates to your folder.
echo.
echo Keep this window open while working!
echo Press Ctrl+C to stop syncing.
echo ========================================
echo.

cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

REM Run the sync tool
python auto_sync.py

pause
