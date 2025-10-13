#!/bin/bash

# Dobby AI Assistant - Setup and Start Script

echo "🤖 Setting up Dobby AI Assistant..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 16 or higher."
    exit 1
fi

echo "✅ Node.js found: $(node --version)"
echo ""

# Create data directories
echo "📁 Creating data directories..."
mkdir -p data/memory data/conversations

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
npm install

# Install Python dependencies
echo "🐍 Installing Python dependencies..."
pip3 install -r python/requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "🚀 Starting Dobby AI Assistant..."
echo "   Open http://localhost:3000 in your browser"
echo ""

# Start the server
npm start
