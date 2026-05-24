@echo off
REM SEO Intelligence System - Startup Script for Windows
REM This script starts Docker Desktop and launches all services

echo.
echo ========================================
echo SEO Intelligence System Startup
echo ========================================
echo.

REM Check if Docker is running
echo [1/4] Checking Docker Desktop status...
docker ps >nul 2>&1

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Docker Desktop is not running!
    echo.
    echo Please start Docker Desktop:
    echo   1. Open Start Menu
    echo   2. Search for "Docker Desktop"
    echo   3. Click to launch
    echo   4. Wait for "Docker is ready" notification
    echo   5. Run this script again
    echo.
    pause
    exit /b 1
)

echo [OK] Docker is running
echo.

REM Navigate to project directory
echo [2/4] Starting Docker Compose services...
cd /d "%~dp0"

REM Start services
docker compose up -d
if %errorlevel% neq 0 (
    echo [ERROR] Failed to start services
    pause
    exit /b 1
)

echo [OK] Services starting...
echo.

REM Wait for services to be ready
echo [3/4] Waiting for services to initialize (30 seconds)...
timeout /t 30 /nobreak

REM Check if services are running
echo.
echo [4/4] Verifying services...
docker compose ps
echo.

REM Display access URLs
echo.
echo ========================================
echo Services are now running!
echo ========================================
echo.
echo Frontend:        http://localhost:3000
echo Backend API:     http://localhost:8000/docs
echo Task Monitor:    http://localhost:5555
echo.
echo Press Enter to open Frontend in browser...
pause

REM Open frontend in default browser
start http://localhost:3000

echo.
echo To stop services, run:
echo   docker compose down
echo.
echo To view logs, run:
echo   docker compose logs -f
echo.
