@echo off
REM Quick setup script for YouTube Automation System (Windows)
REM Usage: Double-click or run: setup_windows.bat

echo ==========================================
echo YouTube Content Automation - Setup
echo ==========================================

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python 3 is required
    echo Download from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/5] Python found

REM Create virtual environment
echo [2/5] Creating virtual environment...
python -m venv venv
call venv\Scripts\activate

REM Install dependencies
echo [3/5] Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Check FFmpeg
echo [4/5] Checking FFmpeg...
ffmpeg -version >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: FFmpeg not found in PATH
    echo Download from: https://ffmpeg.org/download.html
    echo Or install with: winget install ffmpeg
) else (
    echo FFmpeg found
)

REM Setup environment
echo [5/5] Setting up environment...
if not exist .env (
    copy .env.example .env
    echo Created .env file - please edit with your API keys
) else (
    echo .env already exists
)

REM Create directories
if not exist data\videos mkdir data\videos
if not exist data\audio mkdir data\audio
if not exist data\images mkdir data\images
if not exist data\thumbnails mkdir data\thumbnails
if not exist data\logs mkdir data\logs
if not exist data\db mkdir data\db
if not exist data\credentials mkdir data\credentials
if not exist data\temp mkdir data\temp

echo.
echo ==========================================
echo Setup complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Edit .env with your API keys
echo 2. Run: python main.py auth (for YouTube OAuth)
echo 3. Run: python main.py start (to begin automation)
echo.
echo Or test with: python main.py trends
echo.
pause
