#!/bin/bash

# AI Storyboarder Installation Script
# Run this script in the ai-storyboarder directory to set up the application

echo "🚀 Setting up AI Storyboarder..."
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18+ first."
    exit 1
fi

if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.11+ first."
    exit 1
fi

echo "✅ Prerequisites check passed"
echo ""

# Install root dependencies
echo "📦 Installing root dependencies..."
npm install
if [ $? -ne 0 ]; then
    echo "❌ Failed to install root dependencies"
    exit 1
fi
echo "✅ Root dependencies installed"
echo ""

# Install frontend dependencies
echo "🎨 Installing frontend dependencies..."
cd frontend
npm install
if [ $? -ne 0 ]; then
    echo "❌ Failed to install frontend dependencies"
    exit 1
fi
echo "✅ Frontend dependencies installed"
cd ..
echo ""

# Install backend dependencies
echo "🐍 Installing backend dependencies..."
cd backend
if command -v python3 &> /dev/null; then
    python3 -m pip install -r requirements.txt
elif command -v python &> /dev/null; then
    python -m pip install -r requirements.txt
else
    echo "❌ No Python found"
    exit 1
fi

if [ $? -ne 0 ]; then
    echo "❌ Failed to install backend dependencies"
    exit 1
fi
echo "✅ Backend dependencies installed"
cd ..
echo ""

# Check for environment file
if [ ! -f "backend/.env" ]; then
    echo "⚠️  No .env file found in backend/"
    echo "   Please copy backend/.env.example to backend/.env and add your API keys:"
    echo "   - GROQ_API_KEY (required)"
    echo "   - REPLICATE_API_TOKEN (optional)"
    echo ""
fi

echo "🎉 Installation complete!"
echo ""
echo "To start the application:"
echo "  npm run dev          # Start both frontend and backend"
echo "  npm run dev:backend  # Start only backend on :8000"
echo "  npm run dev:frontend # Start only frontend on :5173"
echo ""
echo "Then open http://localhost:5173 in your browser"