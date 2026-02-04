@echo off
echo ============================================================
echo DAILY MOOD SHORTS - SETUP
echo ============================================================
echo.

REM Check Python venv
if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Python venv not found. Run: python -m venv venv
    pause
    exit /b 1
)

REM Check FFmpeg
where ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARN] FFmpeg not in PATH. Installing via winget...
    winget install ffmpeg --accept-source-agreements --accept-package-agreements
    echo.
    echo [INFO] Please restart your terminal for FFmpeg to be available.
    echo [INFO] Then run this script again.
    pause
    exit /b 0
)

echo [OK] FFmpeg found
ffmpeg -version | findstr "ffmpeg version"

echo.
echo ============================================================
echo INITIALIZING DATABASE
echo ============================================================
venv\Scripts\python.exe -c "import sys; sys.path.insert(0,'.'); from modules.database import Database; db=Database('./data/bryzant_shorts.db'); db.initialize(); db.initialize_default_mood_calendar(); print('[OK] Database initialized')"

echo.
echo ============================================================
echo SYSTEM STATUS
echo ============================================================
venv\Scripts\python.exe daily_shorts.py --status

echo.
echo ============================================================
echo NEXT STEPS
echo ============================================================
echo.
echo 1. Scan your video folders:
echo    venv\Scripts\python.exe daily_shorts.py --scan "C:\path\to\videos"
echo.
echo 2. Tag your assets (interactive):
echo    venv\Scripts\python.exe daily_shorts.py --tag
echo.
echo 3. Render today's short:
echo    venv\Scripts\python.exe daily_shorts.py --render --asset-path "C:\path\to\videos"
echo.
echo 4. Run daily scheduler:
echo    venv\Scripts\python.exe daily_shorts.py --scheduler
echo.
pause
