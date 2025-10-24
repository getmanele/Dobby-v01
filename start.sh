#!/bin/bash

# Startup script for Task Bot

echo "🤖 Starting Task & Habit Tracker Bot..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found! Copying from .env.example..."
    cp .env.example .env
    echo "Please edit .env file with your bot token"
    exit 1
fi

# Start the bot
echo "🚀 Starting bot..."
echo "Press Ctrl+C to stop"
echo ""
python bot.py
