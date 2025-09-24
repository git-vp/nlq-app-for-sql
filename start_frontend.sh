#!/bin/bash

# Start React frontend for Natural Language Query App

echo "Starting React frontend..."

# Navigate to frontend directory
cd frontend

# Install dependencies if node_modules doesn't exist
if [ ! -d "node_modules" ]; then
    echo "📦 Installing Node.js dependencies..."
    npm install
fi

echo "🚀 Starting React development server on http://localhost:4000"
echo "🔗 Backend should be running on http://localhost:8000"
npm start