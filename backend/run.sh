#!/bin/bash

# Startup script for Project Management Tool

echo "Starting Project Management Tool..."
echo ""

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "Warning: Redis is not running. Please start Redis first:"
    echo "  sudo systemctl start redis  (Linux)"
    echo "  brew services start redis   (macOS)"
    echo ""
fi

# Activate virtual environment if it exists
if [ -d "../venv" ]; then
    echo "Activating virtual environment..."
    source ../venv/bin/activate
fi

# Start Celery worker in background
echo "Starting Celery worker..."
celery -A tasks.celery worker --loglevel=info --detach

# Start Celery beat in background (optional)
echo "Starting Celery beat (scheduled tasks)..."
celery -A tasks.celery beat --loglevel=info --detach

# Start Flask application
echo "Starting Flask application..."
echo "Application will be available at: http://localhost:5000"
echo ""
python app.py

