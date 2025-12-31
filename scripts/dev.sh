#!/bin/bash

# Development server start script with auto-reload

set -e

echo "🚀 Starting WCUA Development Server"
echo "===================================="
echo ""

# Check if in backend directory
if [ ! -f "app/main.py" ]; then
    echo "Changing to backend directory..."
    cd backend
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "⚠️  Virtual environment not found!"
    echo "Run: python3 -m venv venv"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found!"
    echo "Copying from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file - Please edit with your configuration"
fi

# Start database services if not running
echo ""
echo "Checking Docker services..."
if ! docker ps | grep -q wcua-postgres; then
    echo "Starting PostgreSQL..."
    cd ..
    docker-compose up -d postgres
    cd backend
    echo "Waiting for PostgreSQL to be ready..."
    sleep 5
fi

if ! docker ps | grep -q wcua-redis; then
    echo "Starting Redis..."
    cd ..
    docker-compose up -d redis
    cd backend
    sleep 2
fi

# Run database migrations
echo ""
echo "Running database migrations..."
alembic upgrade head || echo "Note: Migrations may not be initialized yet"

# Start server
echo ""
echo "===================================="
echo "Starting API server..."
echo "===================================="
echo ""
echo "API URL: http://localhost:8000"
echo "Docs: http://localhost:8000/docs"
echo "ReDoc: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
