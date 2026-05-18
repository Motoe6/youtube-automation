#!/bin/bash
# Quick setup script for YouTube Automation System
# Usage: chmod +x setup.sh && ./setup.sh

set -e

echo "=========================================="
echo "YouTube Content Automation - Setup"
echo "=========================================="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is required"
    exit 1
fi

echo "[1/6] Python version: $(python3 --version)"

# Create virtual environment
echo "[2/6] Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "[3/6] Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Check FFmpeg
echo "[4/6] Checking FFmpeg..."
if ! command -v ffmpeg &> /dev/null; then
    echo "WARNING: FFmpeg not found. Installing..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get install -y ffmpeg
    elif command -v brew &> /dev/null; then
        brew install ffmpeg
    else
        echo "Please install FFmpeg manually: https://ffmpeg.org/download.html"
    fi
fi
echo "FFmpeg version: $(ffmpeg -version | head -1)"

# Setup environment
echo "[5/6] Setting up environment..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file - please edit with your API keys"
else
    echo ".env already exists"
fi

# Create directories
echo "[6/6] Creating data directories..."
mkdir -p data/{videos,audio,images,thumbnails,logs,db,credentials,temp}

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Edit .env with your API keys"
echo "2. Run: python main.py auth (for YouTube OAuth)"
echo "3. Run: python main.py start (to begin automation)"
echo ""
echo "Or test with: python main.py trends"
