#!/bin/bash
# Production Start Script for Hostinger VPS
# Run this on the server after deployment

set -e

echo " Starting Moharek GEO Platform (Production Mode)"
echo "=================================================="

# Navigate to project directory
cd "$(dirname "$0")"

# Activate virtual environment
if [ -d "venv_new" ]; then
    source venv_new/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
else
    echo " Virtual environment not found. Run: python3 -m venv venv_new && source venv_new/bin/activate && pip install -r requirements.txt"
    exit 1
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "  Please edit .env with your API keys before running again."
    exit 1
fi

# Initialize databases
echo " Initializing databases..."
python -c "from server.db import init_db; from server.job_queue import init_db as init_jobs; init_db(); init_jobs(); print('✅ Databases initialized')"

# Create output directory
mkdir -p output logs

# Check port availability
PORT=${PORT:-8000}
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "  Port $PORT is already in use. Killing existing process..."
    kill $(lsof -t -i:$PORT) 2>/dev/null || true
    sleep 2
fi

echo ""
echo " Environment: Production"
echo " Port: $PORT"
echo " Workers: 4"
echo " API Docs: http://your-domain.com/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start with Gunicorn for production (4 workers)
exec gunicorn server.api:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:$PORT \
    --timeout 120 \
    --access-logfile logs/access.log \
    --error-logfile logs/error.log \
    --log-level info \
    --preload
