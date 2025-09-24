#!/bin/bash

# Setup script for Natural Language Query App

echo "🚀 Setting up Natural Language Query App..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
else
    echo "✅ .env file already exists"
fi

# Check for required tools
echo "🔍 Checking requirements..."

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed"
    exit 1
fi

# Check if pyenv is available and set correct Python version
if command -v pyenv &> /dev/null; then
    echo "🐍 pyenv detected - ensuring Python 3.11.12 is active"
    pyenv local 3.11.12
fi

if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required but not installed"
    exit 1
fi

if ! command -v npm &> /dev/null; then
    echo "❌ npm is required but not installed"
    exit 1
fi

echo "✅ All required tools found"

# Check if pipenv is installed
if ! command -v pipenv &> /dev/null; then
    echo "📦 Installing pipenv..."
    pip install pipenv
fi

# Install Python dependencies
echo "📦 Installing Python dependencies with pipenv..."
pipenv install

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
cd frontend
npm install
cd ..

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your OPENAI_API_KEY"
echo "2. Start the backend: ./start_backend.sh"
echo "3. Start the frontend: ./start_frontend.sh (in a new terminal)"
echo "4. Open http://localhost:3000 in your browser"