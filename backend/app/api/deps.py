import logging
from datetime import datetime
from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import AsyncGenerator

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.ml.inference.predictor import SEOPredictor

logger = logging.getLogger(__name__)

# Global singleton cache for predictor
_predictor_instance = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yields a database session handling commits/rollbacks."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_predictor() -> SEOPredictor:
    """Lazy-loads and returns the global SEOPredictor singleton."""
    global _predictor_instance
    if _predictor_instance is None:
        logger.info("Initializing global SEOPredictor instance...")
        _predictor_instance = SEOPredictor()
    return _predictor_instance


def get_current_month_context() -> dict:
    """
    Returns the current operational month context matching business timing logic.
    """
    now = datetime.now()
    month = now.month
    
    if month == 5:
        phase = "exam_peak"
    elif month == 7:
        phase = "counselling_peak"
    elif month in [3, 4]:
        phase = "pre_exam"
    else:
        phase = "off_season"
        
    return {
        "year": now.year,
        "month": month,
        "phase": phase,
        # Mocking TS trend universally until live tracking is hooked to context
        "ts_trend": 50.0 
    }


def verify_api_key(x_api_key: str = Header(None)) -> str:
    """
    Validates the X-API-Key header against the settings environment file.
    Skips authentication entirely if api_key isn't set in development mode.
    """
    settings = get_settings()
    
    if not settings.api_key:
        if settings.environment.lower() == "development":
            return "dev_unsecured"
        else:
            # If production but no API key configured on server, lock entirely
            logger.error("API Key not configured in production settings!")
            raise HTTPException(status_code=500, detail="Server Configuration Error")
            
    if x_api_key != settings.api_key:
        logger.warning(f"Unauthorized access attempt with key: {x_api_key}")
        raise HTTPException(status_code=401, detail="Invalid API Key")
        
    return x_api_key
