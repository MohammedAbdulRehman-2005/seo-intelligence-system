from typing import Any, List
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db import crud
from app.schemas import trend as schemas

router = APIRouter()


@router.get("/current", response_model=dict)
async def get_current_trend(
    db: AsyncSession = Depends(deps.get_db),
    context: dict = Depends(deps.get_current_month_context)
) -> Any:
    """Get the latest aggregated trend observations mapped directly to the active SEO phase."""
    
    # We retrieve the latest 1 valid record sorting descending by default crud impl
    observations = await crud.trend.get_latest(db, n=1)
    
    if not observations:
        # Fallback to realistic context mocked mapping if no baseline tracking rows exist
        ts_score = context.get('ts_trend', 50.0)
        tg_score = 45.0
        combined = ts_score + tg_score
        velocity = 0.5
        record_date = datetime.now().date()
    else:
        obs = observations[0]
        ts_score = obs.ts_eamcet_score or 50.0
        tg_score = obs.tg_eapcet_score or 45.0
        combined = obs.combined_score or (ts_score + tg_score)
        velocity = obs.trend_velocity_1m or 0.5
        record_date = obs.observed_date
        
    march_trigger = True if (ts_score >= 18 and context["month"] == 3) else False
    
    return {
        "date": record_date.isoformat(),
        "ts_score": ts_score,
        "tg_score": tg_score,
        "combined": combined,
        "phase": context["phase"],
        "velocity": velocity,
        "march_trigger_active": march_trigger
    }


@router.get("/history", response_model=List[schemas.TrendObservationResponse])
async def get_trend_history(
    months: int = Query(12, description="Number of months tracking backward"),
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Retrieve historical time-series bounds fetching trailing month volumes."""
    # Approximate days
    start_date = datetime.now().date() - timedelta(days=30 * months)
    end_date = datetime.now().date()
    
    history = await crud.trend.get_by_date_range(db, start=start_date, end=end_date)
    return history


@router.get("/seasonality", response_model=List[dict])
async def get_seasonality_curve() -> Any:
    """
    Returns the full 12-month structural curve mapped against static 
    analysis definitions preventing repeated computation queries.
    """
    # HARDCODED requirement configuration 
    return [
        {"month": 1, "month_name": "Jan", "ts_avg": 2.7, "tg_avg": 0.5, "combined_avg": 3.2, "opportunity_index": 8, "phase": "off_season", "c360_activity_index": 10, "shiksha_activity_index": 5, "our_publish_month": 3},
        {"month": 2, "month_name": "Feb", "ts_avg": 6.3, "tg_avg": 1.3, "combined_avg": 7.6, "opportunity_index": 18, "phase": "pre_season", "c360_activity_index": 20, "shiksha_activity_index": 12, "our_publish_month": 4},
        {"month": 3, "month_name": "Mar", "ts_avg": 18.0, "tg_avg": 8.0, "combined_avg": 26.0, "opportunity_index": 45, "phase": "pre_season_peak", "c360_activity_index": 85, "shiksha_activity_index": 40, "our_publish_month": 5},
        {"month": 4, "month_name": "Apr", "ts_avg": 33.0, "tg_avg": 18.0, "combined_avg": 51.0, "opportunity_index": 55, "phase": "pre_exam", "c360_activity_index": 60, "shiksha_activity_index": 5, "our_publish_month": 5},
        {"month": 5, "month_name": "May", "ts_avg": 79.3, "tg_avg": 25.7, "combined_avg": 105.0, "opportunity_index": 72, "phase": "exam_peak", "c360_activity_index": 90, "shiksha_activity_index": 80, "our_publish_month": 6},
        {"month": 6, "month_name": "Jun", "ts_avg": 29.3, "tg_avg": 18.7, "combined_avg": 48.0, "opportunity_index": 70, "phase": "post_peak", "c360_activity_index": 40, "shiksha_activity_index": 0, "our_publish_month": 7},
        {"month": 7, "month_name": "Jul", "ts_avg": 55.3, "tg_avg": 77.3, "combined_avg": 132.6, "opportunity_index": 95, "phase": "counselling_peak", "c360_activity_index": 5, "shiksha_activity_index": 95, "our_publish_month": 8},
        {"month": 8, "month_name": "Aug", "ts_avg": 21.7, "tg_avg": 24.7, "combined_avg": 46.4, "opportunity_index": 35, "phase": "wind_down", "c360_activity_index": 30, "shiksha_activity_index": 45, "our_publish_month": 9},
        {"month": 9, "month_name": "Sep", "ts_avg": 8.0, "tg_avg": 4.3, "combined_avg": 12.3, "opportunity_index": 12, "phase": "off_season", "c360_activity_index": 15, "shiksha_activity_index": 20, "our_publish_month": 10},
        {"month": 10, "month_name": "Oct", "ts_avg": 5.3, "tg_avg": 7.7, "combined_avg": 13.0, "opportunity_index": 18, "phase": "off_season", "c360_activity_index": 25, "shiksha_activity_index": 10, "our_publish_month": 11},
        {"month": 11, "month_name": "Nov", "ts_avg": 2.7, "tg_avg": 0.7, "combined_avg": 3.4, "opportunity_index": 10, "phase": "off_season_prep", "c360_activity_index": 10, "shiksha_activity_index": 5, "our_publish_month": 12},
        {"month": 12, "month_name": "Dec", "ts_avg": 1.7, "tg_avg": 0.7, "combined_avg": 2.4, "opportunity_index": 8, "phase": "off_season_prep", "c360_activity_index": 15, "shiksha_activity_index": 8, "our_publish_month": 1}
    ]
