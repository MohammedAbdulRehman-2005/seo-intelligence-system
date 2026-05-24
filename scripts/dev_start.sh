#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "Starting SEO Intelligence System Local Development Environment..."

# 1. Check Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker."
    exit 1
fi

# 2. Copy .env.example to .env if .env doesn't exist
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo "Creating .env file from .env.example..."
        cp .env.example .env
    else
        echo "⚠️ Warning: .env.example not found. Assuming .env environment variables are handled natively."
    fi
fi

# 3. Start DB and Redis
echo "Starting Database and Redis containers..."
docker compose up -d db redis

# 4. Wait for DB to be ready
echo "Waiting 5 seconds for Database to initialize..."
sleep 5

# 5. Run database migrations
echo "Running database migrations..."
docker compose run --rm backend alembic upgrade head

# 6. Seed data
echo "Seeding competitors and keywords..."
docker compose run --rm backend python scripts/seed_competitors.py

# 7. Check if ML models exist
echo "Checking for existing ML models..."
if ls backend/data/models/*.pkl 1> /dev/null 2>&1 || ls backend/app/ml/models/*.pkl 1> /dev/null 2>&1; then
    echo "ML models found. Skipping initial training."
else
    echo "No ML models found. Starting initial model training..."
    echo "Training ML models — this takes 5-10 minutes for first run"
    docker compose run --rm backend bash scripts/train_all_models.sh
fi

# 8. Start all services
echo "Starting frontend, backend, celery, and flower services..."
docker compose up -d

# 9. Print success indicators and URLs
echo ""
echo "✅ SEO Intelligence System running"
echo "   Frontend: http://localhost:3000"
echo "   API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo "   Flower (Celery): http://localhost:5555"
echo ""
echo "To view logs, run: make logs"
echo "To stop, run: make stop"
