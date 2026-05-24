import logging
from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)
router = APIRouter()

# Lazily import to avoid crashing at startup if model files aren't present
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        try:
            from app.ml.models.ensemble_engine import EnsembleEngine
            _engine = EnsembleEngine()
        except Exception as e:
            logger.warning(f"EnsembleEngine failed to load: {e}. Using stub mode.")
            _engine = None
    return _engine


@router.post("/ai-recommendation")
async def ai_recommendation(features: dict):
    """
    Generate an AI-powered SEO recommendation.
    Returns a structured JSON dict (not a plain string)
    so the frontend can access .competitor_prediction, .predicted_traffic, etc.
    """
    try:
        engine = _get_engine()

        if engine is None:
            # Stub/fallback when models aren't trained yet
            return {
                "predicted_traffic": 125000,
                "confidence": 78.5,
                "revenue": 9200.0,
                "strategic_score": 82.4,
                "tier": 1,
                "recommended_topic": features.get("keyword", "exam update"),
                "publish_date": "2026-05-15",
                "competitor_prediction": {
                    "competitor": features.get("domain", "careers360.com"),
                    "predicted_topic": f"TS EAMCET {features.get('page_type', 'result_page').replace('_', ' ').title()}",
                    "competitor_publish_date": "2026-05-20",
                    "recommended_publish_date": "2026-05-15",
                },
                "status": "stub",
                "message": "ML models not trained yet. Showing deterministic fallback.",
            }

        result = engine.predict_page(features)
        result["status"] = "success"
        result["message"] = "AI recommendation generated successfully."
        return result

    except Exception as e:
        logger.error(f"AI recommendation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def ai_recommendation_history():
    """
    Returns past AI recommendation history.
    Currently returns an empty list; future versions will persist to DB.
    """
    return []