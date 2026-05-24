#!/bin/bash

# Exit on first error
set -e

echo "======================================"
echo "    SEO Intelligence Deployment       "
echo "======================================"

# 1. Pull latest code
echo "[1/8] Pulling latest code..."
git pull origin main || echo "Warning: git pull failed, deploying current version."

# 2. Check .env exists
echo "[2/8] Checking environment variables..."
if [ ! -f .env ]; then
    echo "❌ Error: .env file is missing! Deployment stopped."
    echo "Please copy backend/.env.example to .env and configure secrets natively."
    exit 1
fi

# 3. Build images
echo "[3/8] Building production Docker images..."
docker compose -f docker-compose.prod.yml build

# 4. Run migrations
echo "[4/8] Running database migrations..."
docker compose -f docker-compose.prod.yml run --rm backend alembic upgrade head

# 5. Run validation
echo "[5/8] Running system validation..."
docker compose -f docker-compose.prod.yml run --rm backend python scripts/validate_setup.py || {
    echo "❌ System validation failed! Deployment aborted safely."
    exit 1
}

# 6. Check ML models volume
echo "[6/8] Verifying ML models..."
if docker compose -f docker-compose.prod.yml run --rm backend sh -c "ls /app/data/models/*.pkl >/dev/null 2>&1 || ls /app/ml/models/*.pkl >/dev/null 2>&1"; then
    echo "✅ ML Models found natively."
else
    echo "⚠️ WARNING: No trained ML models found in production volume!"
    echo "Training will take 10-15 minutes on production server..."
    docker compose -f docker-compose.prod.yml run --rm backend bash scripts/train_all_models.sh
fi

# 7. Rolling restart (Zero Downtime)
echo "[7/8] Performing Rolling Restart..."
docker compose -f docker-compose.prod.yml up -d --no-deps --build backend
echo "Waiting 10s for backend boot..."
sleep 10
docker compose -f docker-compose.prod.yml up -d --no-deps --build frontend
docker compose -f docker-compose.prod.yml up -d --no-deps --build celery
docker compose -f docker-compose.prod.yml up -d --no-deps --build celery-beat
docker compose -f docker-compose.prod.yml up -d --no-deps --build flower
docker compose -f docker-compose.prod.yml up -d nginx

# 8. Health check
echo "[8/8] Verifying health check..."
HEALTH_URL="http://localhost/health"
MAX_RETRIES=3
RETRY_INTERVAL=5

for i in $(seq 1 $MAX_RETRIES); do
    if curl -s -f "$HEALTH_URL" > /dev/null; then
        echo "✅ Health check passed."
        break
    fi
    if [ "$i" -eq "$MAX_RETRIES" ]; then
        echo "❌ Health check failed after $MAX_RETRIES attempts!"
        exit 1
    fi
    echo "Health check failed, retrying in $RETRY_INTERVAL seconds... ($i/$MAX_RETRIES)"
    sleep $RETRY_INTERVAL
done

# 9. Summary
echo ""
echo "✅ Deployed successfully — $(date)"
echo "   Active Services:"
docker compose -f docker-compose.prod.yml ps --format 'table'
echo "======================================"

