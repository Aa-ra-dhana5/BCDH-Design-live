@echo off
echo ========================================
echo  LinkedIn Automation - Auto Update
echo ========================================
echo.
echo Downloading latest updates...
echo.

cd /d "%~dp0"

REM Create temp directory
mkdir temp_updates 2>nul

REM Download files from Claude
echo Copying updated files...

REM You need to manually download these 4 files and place them in temp_updates folder:
REM 1. style.css
REM 2. app.js
REM 3. rss_client.py
REM 4. web_interface.py

echo.
echo Please download the 4 files from Claude and place them in the 'temp_updates' folder
echo Then press any key to continue...
pause >nul

REM Copy files to correct locations
if exist "temp_updates\style.css" (
    copy /Y "temp_updates\style.css" "static\css\style.css"
    echo [OK] Updated style.css
)

if exist "temp_updates\app.js" (
    copy /Y "temp_updates\app.js" "static\js\app.js"
    echo [OK] Updated app.js
)

if exist "temp_updates\rss_client.py" (
    copy /Y "temp_updates\rss_client.py" "modules\rss_client.py"
    echo [OK] Updated rss_client.py
)

if exist "temp_updates\web_interface.py" (
    copy /Y "temp_updates\web_interface.py" "web_interface.py"
    echo [OK] Updated web_interface.py
)

echo.
echo ========================================
echo Updates installed!
echo ========================================
echo.
echo Starting web interface...
python web_interface.py

pause
