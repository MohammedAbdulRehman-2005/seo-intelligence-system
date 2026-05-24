import logging
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

from app.core.config import get_settings
from app.core.logging import setup_logging, RequestLoggingMiddleware



# Setup Python logging cleanly formatting over environment Native configurations
logger = setup_logging()

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting")
    
    # Create ML models directory if missing
    ml_models_path = Path(settings.ml_models_dir)
    try:
        if not ml_models_path.exists():
            ml_models_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created ML models directory at {settings.ml_models_dir}")
    except Exception as e:
        logger.error(f"Failed to create ML models directory: {e}")

    # Test DB connection (async-safe with asyncpg driver)
    db_status = "connected"
    try:
        _test_engine = create_async_engine(settings.DATABASE_URL)
        async with _test_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await _test_engine.dispose()
        logger.info("Database connection test successful")
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        db_status = "error"
        
    app.state.db_status = db_status

    # Import all models so Base.metadata knows about them before create_all
    from app.db import models as _models  # noqa: F401

    # Create DB tables if they don't exist yet (idempotent)
    try:
        from app.db.session import init_db
        await init_db()
        logger.info("Database tables verified / created successfully")
    except Exception as e:
        logger.error(f"Database table creation failed: {e}")

    yield

    logger.info("Application shutting down")


app = FastAPI(
    title="SEO Intelligence API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "status": 500}
    )


try:
    from app.api.v1.router import api_router
    app.include_router(api_router, prefix="/api/v1")
except ImportError as e:
    logger.warning(f"Could not import /api/v1 router. Proceeding without it: {e}")


@app.get("/health")
async def health_check():
    ml_models_path = Path(settings.ml_models_dir)
    ml_models_loaded = []
    
    if ml_models_path.exists():
        ml_models_loaded = [f.name for f in ml_models_path.glob("*.pkl")]
        
    db_status = getattr(app.state, "db_status", "error")

    return {
        "status": "ok",
        "environment": settings.environment,
        "db": db_status,
        "ml_models_loaded": ml_models_loaded
    }
