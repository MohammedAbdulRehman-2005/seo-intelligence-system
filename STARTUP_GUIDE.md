# SEO Intelligence System - Startup Guide

## ✅ Completed Setup Steps

All foundational work has been completed:

### 1. **Code Review** ✓
- Backend FastAPI application with SQLAlchemy ORM
- Frontend React/Vite SPA with TailwindCSS
- Database: PostgreSQL 15
- Cache: Redis
- Task Queue: Celery + Flower
- ML Models: Trained and ready

### 2. **Environment Configuration** ✓
- `.env` file properly configured with all required variables
- Database connection string (PostgreSQL)
- Redis connection
- ML models directory paths
- Celery broker configuration

### 3. **Python Dependencies** ✓
- Backend packages installed (Python 3.11.9)
- All ML packages: Prophet, scikit-learn, XGBoost, SARIMA
- FastAPI, SQLAlchemy, Celery, etc.

### 4. **Machine Learning Models Trained** ✓
- ✓ Behaviour Classifier (RandomForest + SMOTE)
- ✓ Probability Scorer (XGBoost + Isotonic Calibration)
- ✓ Revenue Forecaster (XGBoost)
- ✓ Strategic Scorer (Ridge + XGBoost + Tier Classification) - **FIXED**
- ✓ SARIMA Validator (Auto-ARIMA)

**Total: 12 model files saved** (~180 MB)

### 5. **Frontend Dependencies** ✓
- React 18.2
- Vite 5
- TailwindCSS, Recharts, React Router
- State management (Zustand)
- HTTP client (Axios)

## 🚀 How to Run the System

### Prerequisites
**IMPORTANT: Docker Desktop must be running before proceeding!**

1. **Start Docker Desktop**
   - Windows: Open Docker Desktop application
   - Wait for "Docker is ready" notification
   - Verify: Run `docker ps` in PowerShell (should show no errors)

### Step 1: Start the Docker Compose Stack

```powershell
cd c:\Users\lenov\Desktop\seo-intelligence-system

# Start all services (database, backend, frontend, ML tasks)
docker compose up -d

# Check service status
docker compose ps
```

**Services started:**
- PostgreSQL (port 5432)
- Redis (port 6379)
- Backend API (port 8000)
- Frontend UI (port 3000)
- Celery Worker (background tasks)
- Celery Beat (scheduled tasks)
- Flower (task monitoring) (port 5555)

### Step 2: Wait for Services to Initialize

```powershell
# Check logs
docker compose logs -f backend

# Wait for message: "Application starting"
# Then press Ctrl+C to exit logs
```

### Step 3: Access the System

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | http://localhost:3000 | Main UI - SEO Intelligence Dashboard |
| **Backend API** | http://localhost:8000/docs | FastAPI Swagger Documentation |
| **Flower** | http://localhost:5555 | Celery Task Monitoring |
| **Database** | localhost:5432 | PostgreSQL (connection string in .env) |
| **Redis** | localhost:6379 | Cache & Message Broker |

### Step 4: Run Database Migrations (if needed)

```powershell
# Access backend container
docker compose exec backend bash

# Inside container:
alembic upgrade head
exit
```

## 📊 System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Browser                              │
└────────────────────────┬────────────────────────────────────┘
                         │
          ┌──────────────┴──────────────┐
          │                             │
    ┌─────▼─────┐              ┌──────▼───────┐
    │  Frontend  │              │  Backend API │
    │  React    │◄─────────────►│  FastAPI    │
    │ :3000     │              │  :8000      │
    └───────────┘              └──────┬───────┘
                                     │
                    ┌────────────────┼────────────────┐
                    │                │                │
              ┌─────▼──────┐  ┌──────▼──────┐  ┌────▼─────────┐
              │ PostgreSQL │  │   Redis     │  │   ML Models  │
              │    DB      │  │   Cache     │  │   (5 models) │
              │  :5432     │  │   :6379     │  │   in memory  │
              └────────────┘  └─────────────┘  └──────────────┘
                    │
        ┌───────────┴────────────┐
        │                        │
   ┌────▼─────────┐     ┌───────▼──────┐
   │   Celery    │     │  Celery Beat │
   │   Worker    │     │   Scheduler  │
   │(task queue) │     │ (automated)  │
   └─────────────┘     └──────────────┘
        │                      │
        └──────────┬───────────┘
                   │
            ┌──────▼────────┐
            │    Flower     │
            │  Monitoring   │
            │    :5555      │
            └───────────────┘
```

## ⚡ Common Commands

```powershell
# View all running containers
docker compose ps

# View logs
docker compose logs -f              # All services
docker compose logs -f backend      # Just backend
docker compose logs -f frontend     # Just frontend

# Restart a service
docker compose restart backend
docker compose restart frontend

# Stop all services
docker compose down

# Stop and remove volumes (⚠️ deletes database!)
docker compose down -v

# Rebuild containers
docker compose build --no-cache

# Execute command in container
docker compose exec backend python scripts/train_all_models.py
docker compose exec backend alembic upgrade head
```

## 🧪 Testing the Connection

### Test Backend API
```powershell
# Health check
curl http://localhost:8000/health

# API documentation
# Open in browser: http://localhost:8000/docs
```

### Test Database Connection
```powershell
docker compose exec db psql -U seo_user -d seo_intelligence -c "SELECT 1;"
```

### Test Redis
```powershell
docker compose exec redis redis-cli ping
```

## 📝 Environment Variables Reference

Located in `.env` file:

```
DATABASE_URL=postgresql://seo_user:seo_password@db:5432/seo_intelligence
REDIS_URL=redis://redis:6379/0
SECRET_KEY=your-secret-key-change-this-in-production-32-chars
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:3000
ML_MODELS_DIR=/app/ml/models
TRAINING_DATA_DIR=/app/data/training
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
```

## 🔧 Troubleshooting

### Docker Desktop Not Running
- **Error:** `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`
- **Solution:** Start Docker Desktop application from Windows Start Menu

### Port Already in Use
```powershell
# Find what's using port 3000
netstat -ano | findstr :3000

# Kill the process (replace PID)
taskkill /PID <PID> /F
```

### Database Connection Failed
```powershell
# Check if database is ready
docker compose logs db

# Wait 10-15 seconds and try again
docker compose restart backend
```

### Models Not Found
```powershell
# Retrain models
docker compose exec backend python scripts/train_all_models.py
```

### Frontend Not Loading
```powershell
# Clear Docker build cache
docker compose build --no-cache frontend

# Restart frontend
docker compose restart frontend
```

## 📋 Verification Checklist

- [ ] Docker Desktop is running
- [ ] All services started: `docker compose ps` shows all containers "Up"
- [ ] Frontend loads: http://localhost:3000 (no errors in console)
- [ ] Backend API: http://localhost:8000/docs (Swagger UI visible)
- [ ] Database connected: Check logs for "Database connection test successful"
- [ ] Redis connected: Check logs for successful Redis connection
- [ ] ML Models loaded: Check logs for model loading messages
- [ ] Celery worker ready: Check Flower at http://localhost:5555

## 🎯 Next Steps

1. **Explore the Dashboard** - Frontend at http://localhost:3000
2. **Try the API** - Swagger UI at http://localhost:8000/docs
3. **Monitor Tasks** - Flower at http://localhost:5555
4. **Check Logs** - `docker compose logs -f`
5. **Run Integration Tests** - `docker compose exec backend pytest tests/`

## 📞 Support

For issues:
1. Check logs: `docker compose logs -f`
2. Verify .env variables
3. Ensure Docker Desktop is running
4. Check network connectivity
5. Review error messages in browser console (F12)

---

**System Ready!** 🚀

Your SEO Intelligence System is fully configured with:
- ✅ 5 trained ML models
- ✅ PostgreSQL database
- ✅ Redis cache
- ✅ Celery task queue
- ✅ FastAPI backend
- ✅ React frontend
- ✅ Full Docker containerization

Start Docker Desktop and run `docker compose up -d` to launch!
