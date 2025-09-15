#!/bin/bash

# Start script for the Code Review Agent

set -e

echo "🚀 Starting Code Review Agent..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp env.example .env
    echo "📝 Please edit .env file with your configuration before running again."
    exit 1
fi

# Load environment variables
source .env

echo "🔧 Checking dependencies..."

# Check if Redis is available
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis is not available. Please start Redis server."
    echo "   You can start Redis with: redis-server"
    echo "   Or use Docker Compose: docker-compose up redis"
    exit 1
fi

echo "✅ Redis is running"

# Check if required environment variables are set
if [ -z "$OPENAI_API_KEY" ] && [ -z "$OLLAMA_BASE_URL" ]; then
    echo "⚠️  Neither OPENAI_API_KEY nor OLLAMA_BASE_URL is configured."
    echo "   Please configure at least one LLM provider in .env file."
fi

echo "🔄 Installing dependencies..."
pip install -r requirements.txt

echo "🧪 Running tests..."
pytest tests/ -v

echo "🎯 Starting services..."

# Start Celery worker in background
echo "📋 Starting Celery worker..."
celery -A app.celery_app worker --loglevel=info --detach

# Start FastAPI application
echo "🌐 Starting FastAPI application..."
echo "📖 API Documentation will be available at: http://localhost:8000/docs"
echo "🔍 Health check available at: http://localhost:8000/health"

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
