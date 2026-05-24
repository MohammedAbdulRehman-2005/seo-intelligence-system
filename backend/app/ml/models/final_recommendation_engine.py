from app.ml.models.ensemble_engine import EnsembleEngine

engine = EnsembleEngine()


def generate_final_recommendation(features):

    result = engine.predict_page(features)

    comp = result["competitor_prediction"]

    output = f"""
PAGE: {features['page_type']}

Predicted Traffic: {result['predicted_traffic']:,}
Confidence: {result['confidence']}%

Competitor Prediction:
{comp['competitor']} will publish
"{comp['predicted_topic']}"

Expected Date: {comp['competitor_publish_date']}

Recommendation:
Publish on {comp['recommended_publish_date']} to capture search traffic before competitor.
"""

    return output