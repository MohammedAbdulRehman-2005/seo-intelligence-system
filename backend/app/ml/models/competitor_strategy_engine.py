from datetime import datetime, timedelta
from app.ml.models.competitor_prediction_engine import CompetitorPredictionEngine

# Lazy singleton — avoids crashing at import if model files are missing
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = CompetitorPredictionEngine()
    return _engine


def generate_strategy(domain, page_type, keyword, trend_score, competition, content_gap):

    result = _get_engine().predict(domain, page_type, trend_score)

    publish_date = datetime.strptime(result["publish_date"], "%Y-%m-%d")
    recommended_date = publish_date - timedelta(days=3)

    predicted_traffic_index = round(trend_score * (1 - competition) * (1 + content_gap), 3)

    confidence_score = int(60 + (trend_score * 40))

    revenue = int(predicted_traffic_index * 50000)

    strategic_score = int((trend_score + content_gap - competition) * 100)

    return {
        "competitor": result["competitor"],
        "competitor_predicted_topic": {
            "description": keyword
        },
        "competitor_next_update_date": result["publish_date"],
        "publish_date": recommended_date.strftime("%Y-%m-%d"),
        "predicted_traffic_index": predicted_traffic_index,
        "confidence_score": confidence_score,
        "revenue": revenue,
        "strategic_score": strategic_score,
        "action_plan": f"Publish '{keyword}' before {recommended_date.strftime('%Y-%m-%d')} to beat {result['competitor']}."
    }