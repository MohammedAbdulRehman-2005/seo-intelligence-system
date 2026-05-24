from fastapi import APIRouter, HTTPException
from app.ml.models.competitor_strategy_engine import generate_strategy

router = APIRouter()


@router.post("/competitor-prediction")
async def competitor_prediction(data: dict):
    """
    Predict competitor strategy based on domain, page type,
    and trend score.
    """

    try:
        domain = data["domain"]
        page_type = data["page_type"]
        trend_score = data["trend_score"]

        result = generate_strategy(domain, page_type, trend_score)

        return {
            "status": "success",
            "domain": domain,
            "prediction": result
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))