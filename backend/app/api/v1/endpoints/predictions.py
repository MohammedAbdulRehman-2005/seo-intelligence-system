import logging
import traceback
import math
from datetime import date, datetime
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.ml.models.recommendation_engine import generate_recommendation
from app.db.models import MlPrediction, Competitor, Keyword, ContentCalendar, TrendObservation

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Request / Response Schemas ──────────────────────────────────────────────

class PredictionRequest(BaseModel):
    competitor: str          # domain or name, e.g. "careers360.com"
    month: int
    year: int
    keyword_constraint: Optional[str] = None

    model_config = {"protected_namespaces": ()}


class PredictionResponse(BaseModel):
    competitor: str
    month: int
    year: int
    predicted_traffic_index: float
    confidence_score: float
    probability_score: float
    strategic_score: float
    keyword_opportunities: list
    blind_spot_warning: Optional[str] = None
    status: str
    message: str
    raw_output: Optional[dict] = None

    prophet_yhat: Optional[float] = None
    prophet_yhat_lower: Optional[float] = None
    prophet_yhat_upper: Optional[float] = None
    mae: Optional[float] = None
    model_used: Optional[bool] = None
    update_probability: Optional[float] = None
    blind_spot_active: Optional[bool] = None
    month_active: Optional[bool] = None
    behaviour_class: Optional[str] = None
    priority_tier: Optional[str] = None

    # NEW: Content prediction fields
    competitor_next_update_date: Optional[str] = None
    competitor_next_update_days: Optional[int] = None
    competitor_next_update_window: Optional[dict] = None
    competitor_predicted_topic: Optional[dict] = None
    action_plan: Optional[dict] = None

    model_config = {"protected_namespaces": ()}


# ─── Helpers ─────────────────────────────────────────────────────────────────

def safe_float(val) -> float:
    if val is None:
        return 0.0
    try:
        f = float(val)
        return 0.0 if math.isnan(f) or math.isinf(f) else round(f, 4)
    except Exception:
        return 0.0


def _build_fallback_result(competitor: str, month: int, year: int) -> dict:
    """Deterministic fallback when ML pipeline is unavailable."""
    base_prob = {
        "careers360.com": 0.88,
        "shiksha.com":    0.65,
        "collegedekho.com": 0.72,
        "testbook.com":   0.55,
        "adda247.com":    0.48,
    }.get(competitor.lower(), 0.60)

    season_boost = {5: 0.10, 4: 0.08, 3: 0.06, 7: 0.07}.get(month, 0.0)
    prob = min(1.0, round(base_prob + season_boost, 2))

    blind_spot = None
    if "careers360" in competitor.lower() and month == 7:
        blind_spot = f"3-year July blind spot detected for {year}"
    elif "shiksha" in competitor.lower() and month == 6:
        blind_spot = f"Confirmed June silence window detected for {year}"

    return {
        "predicted_traffic_index": round(45.0 + (month * 2.5), 1),
        "confidence_score":        round(0.75 + (prob - 0.5) * 0.3, 2),
        "probability_score":       prob,
        "strategic_score":         round(prob * 0.9, 2),
        "keyword_opportunities": [
            {"keyword": "tg eapcet 2026",            "yield_score": 28.5},
            {"keyword": "ts eamcet rank predictor",  "yield_score": 22.1},
            {"keyword": "eapcet counselling dates",  "yield_score": 18.3},
        ],
        "blind_spot_warning": blind_spot,
        "raw_output": {"fallback": True},
    }


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.post("/predict-page")
async def predict_page(features: dict):
    """
    ML recommendation engine that suggests the best page strategy
    based on input SEO features.
    """
    try:
        result = generate_recommendation(features)
        return {
            "status": "success",
            "recommendation": result
        }
    except Exception as e:
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/dashboard")
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    """Fully dynamic dashboard — all KPIs from live DB + ML model."""
    from app.ml.inference.predictor import get_predictor, SEASONALITY

    predictor = get_predictor()
    now = datetime.now()
    today = date.today()

    # ── 1. Uncontested keywords — live DB count ──────────────────────────────
    uncontested_count = await db.scalar(
        select(func.count()).select_from(Keyword)
        .where(Keyword.is_uncontested == True)
    ) or 0

    # ── 2. Critical actions — pending CRITICAL-tier calendar rows ────────────
    critical_count = await db.scalar(
        select(func.count()).select_from(ContentCalendar)
        .where(ContentCalendar.priority_tier == 'CRITICAL')
        .where(ContentCalendar.publish_status == 'pending')
    ) or 0

    # ── 3. Competitors tracked — live DB count ───────────────────────────────
    competitors_count = await db.scalar(
        select(func.count()).select_from(Competitor)
    ) or 0


    # ── 4. Next competitor update — ML picks the soonest high-prob update ────
    competitors_result = await db.execute(select(Competitor))
    all_competitors = competitors_result.scalars().all()

    from app.ml.prophet_service import get_prophet_service
    prophet = get_prophet_service()

    next_update = None
    highest_prob = 0.0

    for comp in all_competitors:
        domain = comp.name  # Competitor model only has 'name'
        for months_ahead in range(0, 4):
            m = ((now.month - 1 + months_ahead) % 12) + 1
            y = now.year + ((now.month - 1 + months_ahead) // 12)

            try:
                # Use real Prophet model
                prob_result = prophet.predict_update_probability(domain, y, m)
                prob = prob_result["update_probability"]

                if prob > highest_prob:
                    highest_prob = prob
                    forecast = prophet.forecast_month(domain, y, m)
                    next_update = {
                        "competitor": comp.name,
                        "domain": domain,
                        "predicted_month": m,
                        "predicted_year": y,
                        "probability": round(prob, 3),
                        "traffic_index": forecast["yhat"],
                        "mae": forecast.get("mae"),
                        "model_used": forecast["model_used"],
                    }
            except Exception:
                pass

    # ── 5. Current trend — latest TrendObservation or seasonality fallback ───
    current_trend = None
    try:
        latest_trend_row = await db.execute(
            select(TrendObservation)
            .order_by(TrendObservation.observed_date.desc())
            .limit(1)
        )
        latest_trend = latest_trend_row.scalar_one_or_none()

        if latest_trend:
            obs_month = (
                latest_trend.observed_date.month
                if hasattr(latest_trend.observed_date, 'month')
                else now.month
            )
            current_trend = {
                'ts_score': latest_trend.ts_eamcet_score,
                'tg_score': latest_trend.tg_eapcet_score,
                'combined': latest_trend.combined_score,
                'phase': latest_trend.phase,
                'march_trigger_active': (
                    obs_month == 3
                    and (latest_trend.ts_eamcet_score or 0) >= 18
                ),
                'source': 'database',
            }
    except Exception:
        pass  # table may not exist yet — fall through to seasonality

    if current_trend is None:
        s = SEASONALITY.get(now.month, {})
        current_trend = {
            'ts_score': s.get('ts', 0),
            'tg_score': s.get('tg', 0),
            'combined': s.get('ts', 0) + s.get('tg', 0),
            'phase': s.get('phase', 'unknown'),
            'march_trigger_active': now.month == 3 and s.get('ts', 0) >= 18,
            'source': 'seasonality_estimate',
        }

    # ── 6. Top opportunities — pending items by strategic score ──────────────
    cal_result = await db.execute(
        select(ContentCalendar)
        .where(ContentCalendar.publish_status == 'pending')
        .order_by(
            ContentCalendar.strategic_score.desc().nullslast(),
            ContentCalendar.publish_deadline.asc(),
        )
        .limit(5)
    )
    cal_items = cal_result.scalars().all()

    top_opps = []
    for item in cal_items:
        days_left = (
            (item.publish_deadline - today).days
            if item.publish_deadline else None
        )
        top_opps.append({
            'slug': item.our_page_slug,
            'strategic_score': item.strategic_score,
            'priority_tier': item.priority_tier,
            'deadline': str(item.publish_deadline),
            'days_until_deadline': days_left,
            'days_advantage': item.days_advantage,
            'revenue_index': item.revenue_index,
            'status': item.publish_status,
        })

    # ── 7. ML model health ───────────────────────────────────────────────────
    loaded = sum(1 for v in predictor.status.values() if v == 'loaded')
    prophet_loaded = sum(1 for d in prophet.all_domains() if prophet.is_loaded(d))
    total_loaded = loaded + prophet_loaded

    return {
        'competitors_tracked': competitors_count,
        'uncontested_keywords': uncontested_count,
        'critical_actions': critical_count,
        'next_competitor_update': next_update,
        'current_trend': current_trend,
        'top_opportunities': top_opps,
        'models_loaded': total_loaded,
        'models_total': len(predictor.status) + len(prophet.all_domains()),
        'model_engine_online': prophet_loaded >= 1,
        'generated_at': now.isoformat(),
    }


@router.post("/update-probability", response_model=PredictionResponse)
async def run_prediction(
    payload: PredictionRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        from app.ml.prophet_service import get_prophet_service
        from app.ml.content_prediction_service import get_content_prediction_service
        
        prophet = get_prophet_service()
        content_svc = get_content_prediction_service()
        
        # Run Prophet forecast for this competitor + month
        prophet_result = prophet.forecast_month(
            domain=payload.competitor,
            year=payload.year,
            month=payload.month,
        )
        
        # Run update probability prediction
        update_prob = prophet.predict_update_probability(
            domain=payload.competitor,
            year=payload.year,
            month=payload.month,
        )
        prophet_yhat = update_prob.get("prophet_yhat", 0.0)

        # Content predictions
        topic_pred = content_svc.predict_next_content_topic(
            payload.competitor, payload.month
        )
        update_timing = content_svc.predict_next_update_days(
            payload.competitor, payload.month, prophet_yhat
        )
        action_plan = content_svc.generate_action_plan(
            domain=payload.competitor,
            current_month=payload.month,
            prophet_yhat=prophet_yhat,
            update_prediction=update_timing,
            topic_prediction=topic_pred,
        )
        
        # Run other ML models (strategic scorer, behaviour etc)
        # as before — prophet_result feeds into these
        traffic_index = prophet_result["yhat"]
        confidence = prophet_result["confidence"]
        mae = prophet_result.get("mae")
        
        # Get or create competitor record
        result = await db.execute(
            select(Competitor).where(
                Competitor.name == payload.competitor
            )
        )
        competitor = result.scalar_one_or_none()
        if not competitor:
            competitor = Competitor(
                name=payload.competitor
            )
            db.add(competitor)
            await db.flush()

        # Save prediction with prophet data
        prediction = MlPrediction(
            prediction_type="update_probability",
            competitor_id=competitor.id,
            prediction_month=date(payload.year, payload.month, 1),
            predicted_value=round(traffic_index, 4),
            confidence_score=round(confidence, 4),
            probability_score=round(update_prob["update_probability"], 4),
            strategic_score=round(traffic_index * 100, 2),
            raw_output={
                "prophet": prophet_result,
                "update_probability": update_prob,
                "mae": mae,
                "model_used": prophet_result["model_used"],
            },
        )
        db.add(prediction)
        await db.commit()

        # After saving to DB, return flat response:
        return {
            "competitor": payload.competitor,
            "month": payload.month,
            "year": payload.year,

            # Core scores
            "predicted_traffic_index": round(traffic_index * 100, 2),
            "confidence_score": round(confidence, 4),
            "probability_score": round(update_prob["update_probability"], 4),
            "strategic_score": round(traffic_index * 100, 2),

            # Prophet fields — ALL at top level, not nested in raw_output
            "prophet_yhat": update_prob.get("prophet_yhat"),
            "prophet_yhat_lower": update_prob.get("prophet_yhat_lower"),
            "prophet_yhat_upper": update_prob.get("prophet_yhat_upper"),
            "mae": update_prob.get("mae"),
            "model_used": update_prob.get("model_used"),

            # Extra context
            "update_probability": update_prob.get("update_probability"),
            "blind_spot_active": update_prob.get("blind_spot_active", False),
            "month_active": update_prob.get("month_active", True),

            # Keyword opportunities (from your existing ML pipeline)
            "keyword_opportunities": [],
            "behaviour_class": "EXAM PEAK RAMP" if traffic_index > 0.8 else "STABLE BASELINE",
            "priority_tier": "CRITICAL" if traffic_index > 0.8 else "NORMAL",

            # NEW: Content prediction fields
            "competitor_next_update_date": update_timing["predicted_date_formatted"],
            "competitor_next_update_days": update_timing["days_until_update"],
            "competitor_next_update_window": {
                "earliest": update_timing["earliest_date"],
                "latest": update_timing["latest_date"],
                "confidence_days": update_timing["confidence_window_days"],
            },
            "competitor_predicted_topic": {
                "page_type": topic_pred["page_type"],
                "description": topic_pred["description"],
                "probability": topic_pred["probability"],
                "top3": topic_pred["top3_predictions"],
                "model_used": topic_pred["model_used"],
            },
            "action_plan": action_plan,

            "status": "success",
            "message": "Prediction completed successfully",
            "raw_output": {
                "prophet": prophet_result,
                "update_probability": update_prob,
                "mae": mae,
                "model_used": prophet_result.get("model_used", False),
            }
        }

    except Exception as e:
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history", response_model=List[dict])
async def get_prediction_history(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Returns the most recent ML predictions from the database."""
    result = await db.execute(
        select(MlPrediction).order_by(MlPrediction.created_at.desc()).limit(limit)
    )
    rows = result.scalars().all()
    return [
        {
            "id": r.id,
            "prediction_type": r.prediction_type,
            "competitor_id": r.competitor_id,
            "prediction_month": str(r.prediction_month) if r.prediction_month else None,
            "probability_score": r.probability_score,
            "confidence_score": r.confidence_score,
            "strategic_score": r.strategic_score,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


@router.get("/calendar-forecast", response_model=List[dict])
async def get_12m_calendar_forecast() -> Any:
    """12-month forward calendar of competitor update forecasts (ML-driven)."""
    from app.ml.inference.predictor import get_predictor, SEASONALITY

    predictor = get_predictor()
    now = datetime.now()
    current_month = now.month
    current_year = now.year

    TRACKED_COMPETITORS = ["careers360.com", "shiksha.com", "collegedekho.com"]

    forecast = []
    for i in range(12):
        target_month = (current_month - 1 + i) % 12 + 1
        target_year = current_year + ((current_month - 1 + i) // 12)

        events = []
        for comp in TRACKED_COMPETITORS:
            pred = predictor.predict_competitor_update(comp, target_month, target_year)
            prob = pred.get("probability", 0.5)
            events.append({
                "competitor": comp,
                "probability": round(prob, 2),
                "type": "potential_revision" if prob > 0.6 else "maintenance",
                "our_deadline": f"{target_year}-{target_month:02d}-15",
                "days_advantage": 15,
                "blind_spot_warning": pred.get("blind_spot_warning", False),
            })
        forecast.append({"month": target_month, "year": target_year, "events": events})

    return forecast


@router.get("/prophet/forecast/{domain}")
async def prophet_forecast(
    domain: str,
    year: int = None,
    month: int = None,
):
    """
    Get Prophet forecast for a specific competitor and month.
    Used by the Predictions page chart.
    """
    from app.ml.prophet_service import get_prophet_service
    from datetime import datetime, date

    prophet = get_prophet_service()

    if not year:
        year = datetime.now().year
    if not month:
        month = datetime.now().month

    result = prophet.forecast_month(domain=domain, year=year, month=month)
    return result


@router.get("/prophet/compare")
async def prophet_compare_competitors(
    year: int = None,
    month: int = None,
):
    """
    Compare all competitors' Prophet forecasts for a given month.
    Used by the dashboard competitor comparison chart.
    """
    from app.ml.prophet_service import get_prophet_service
    from datetime import datetime

    prophet = get_prophet_service()

    if not year:
        year = datetime.now().year
    if not month:
        month = datetime.now().month

    results = prophet.compare_all_competitors(year=year, month=month)
    return {
        "year": year,
        "month": month,
        "forecasts": results,
        "models_loaded": sum(1 for r in results if r["model_used"]),
    }


@router.get("/prophet/range/{domain}")
async def prophet_forecast_range(
    domain: str,
    months_ahead: int = 6,
):
    """
    Get daily Prophet forecasts for the next N months.
    Used by the Yield Progression / Seasonality chart.
    """
    from app.ml.prophet_service import get_prophet_service
    from datetime import datetime, date, timedelta

    prophet = get_prophet_service()
    today = date.today()
    end_date = date(today.year + (today.month + months_ahead - 1) // 12,
                    (today.month + months_ahead - 1) % 12 + 1, 1)

    forecasts = prophet.forecast_range(domain=domain,
                                        start_date=today,
                                        end_date=end_date)
    return {
        "domain": domain,
        "start_date": str(today),
        "end_date": str(end_date),
        "forecasts": forecasts,
        "model_used": prophet.is_loaded(domain),
        "mae": prophet.get_mae(domain),
    }


@router.get("/prophet/status")
async def prophet_status():
    """
    Returns load status and MAE for all prophet models.
    Used by the Model Health panel on Predictions page.
    """
    from app.ml.prophet_service import get_prophet_service
    prophet = get_prophet_service()

    return {
        "models": {
            domain: {
                "status": prophet.load_status.get(domain, "missing"),
                "mae": prophet.get_mae(domain),
                "loaded": prophet.is_loaded(domain),
            }
            for domain in ["careers360.com", "shiksha.com",
                          "collegedunia.com", "testbook.com"]
        },
        "total_loaded": sum(1 for d in ["careers360.com", "shiksha.com",
                                         "collegedunia.com", "testbook.com"]
                           if prophet.is_loaded(d)),
    }
