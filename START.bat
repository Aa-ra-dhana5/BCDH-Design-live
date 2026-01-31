@echo off
echo ========================================
echo  LinkedIn Automation - Web Interface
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

REM Install other requirements if missing
if exist "requirements.txt" (
    echo Checking requirements...
    pip install -r requirements.txt --quiet
)

echo.
echo ========================================
echo Starting web interface...
echo Opening browser at: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start the web interface
python web_interface.py

pause