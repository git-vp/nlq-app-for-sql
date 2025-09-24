#!/bin/bash

# Start FastAPI backend for Natural Language Query App

echo "Starting FastAPI backend..."

# Check if pyenv is available and set correct Python version
if command -v pyenv &> /dev/null; then
    echo "🐍 Setting Python version to 3.11.12 with pyenv"
    pyenv local 3.11.12
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  Warning: .env file not found. Please create one with your OPENAI_API_KEY"
    echo "Example: echo 'OPENAI_API_KEY=your_key_here' > .env"
fi

# Create virtual environment and install dependencies
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

echo "📦 Installing Python dependencies from requirements.txt..."
source venv/bin/activate
pip install -r requirements.txt

# Navigate to backend directory and start server
cd backend
echo "🚀 Starting FastAPI server on http://localhost:8000"
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000