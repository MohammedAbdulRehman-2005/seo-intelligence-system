from app.ml.models.ensemble_engine import EnsembleEngine

# Lazy singleton — avoids crashing at import if model files are missing
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = EnsembleEngine()
    return _engine


def generate_recommendation(features):
    result = _get_engine().predict_page(features)

    page = features.get("page_type", "unknown")
    topic = result.get("recommended_topic", "N/A")
    date = result.get("publish_date", "N/A")

    output = f"""
{page}

Predicted Traffic: {result.get('predicted_traffic', 0):,}
Confidence: {result.get('confidence', 0)}%

Recommendation:
Publish "{topic}"
on {date}
"""

    return output