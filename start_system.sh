#!/bin/bash
# SEO Intelligence System - Startup Script for Linux/Mac

echo ""
echo "========================================"
echo "SEO Intelligence System Startup"
echo "========================================"
echo ""

# Check if Docker is running
echo "[1/4] Checking Docker status..."
if ! docker ps &> /dev/null; then
    echo ""
    echo "[ERROR] Docker is not running!"
    echo ""
    echo "Please start Docker:"
    echo "  - Mac: Open Docker Desktop from Applications"
    echo "  - Linux: Run 'sudo systemctl start docker'"
    echo "  - Then run this script again"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

echo "[OK] Docker is running"
echo ""

# Navigate to project directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Start services
echo "[2/4] Starting Docker Compose services..."
docker compose up -d

if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to start services"
    read -p "Press Enter to exit..."
    exit 1
fi

echo "[OK] Services starting..."
echo ""

# Wait for services to be ready
echo "[3/4] Waiting for services to initialize (30 seconds)..."
sleep 30

# Check if services are running
echo ""
echo "[4/4] Verifying services..."
docker compose ps
echo ""

# Display access URLs
echo ""
echo "========================================"
echo "Services are now running!"
echo "========================================"
echo ""
echo "Frontend:        http://localhost:3000"
echo "Backend API:     http://localhost:8000/docs"
echo "Task Monitor:    http://localhost:5555"
echo ""
echo "Opening Frontend in browser..."
echo ""

# Open frontend in default browser
if [[ "$OSTYPE" == "darwin"* ]]; then
    open http://localhost:3000
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    xdg-open http://localhost:3000 &
fi

echo ""
echo "To stop services, run:"
echo "  docker compose down"
echo ""
echo "To view logs, run:"
echo "  docker compose logs -f"
echo ""
