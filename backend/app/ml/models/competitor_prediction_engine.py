import os
import logging
import joblib
import pandas as pd
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Resolve models directory relative to __file__ — works regardless of CWD
_HERE = os.path.dirname(os.path.abspath(__file__))
_MODELS_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "data", "models"))


def _load(filename):
    path = os.path.join(_MODELS_DIR, filename)
    if not os.path.exists(path):
        logger.warning(f"CompetitorPredictionEngine: model file not found: {path}")
        return None
    try:
        return joblib.load(path)
    except Exception as e:
        logger.warning(f"CompetitorPredictionEngine: failed to load {filename}: {e}")
        return None


class CompetitorPredictionEngine:

    def __init__(self):
        self.topic_model = _load("content_topic_model.pkl")
        self.update_model = _load("next_update_date_model.pkl")
        self.domain_encoder = _load("next_update_domain_encoder.pkl")
        self.page_encoder = _load("next_update_page_encoder.pkl")
        self.scaler = _load("next_update_date_scaler.pkl")

        loaded = sum(1 for m in [
            self.topic_model, self.update_model,
            self.domain_encoder, self.page_encoder, self.scaler
        ] if m is not None)
        logger.info(f"CompetitorPredictionEngine: {loaded}/5 models loaded from {_MODELS_DIR}")

    def predict(self, domain, page_type, trend_score):
        # Stub response when models aren't trained yet
        if self.update_model is None or self.topic_model is None:
            publish_date = datetime.today() + timedelta(days=14)
            return {
                "competitor": domain,
                "predicted_topic": f"TS EAMCET {page_type.replace('_', ' ').title()}",
                "publish_date": publish_date.strftime("%Y-%m-%d"),
                "days_until_publish": 14,
            }

        df = pd.DataFrame({
            "domain": [domain],
            "page_type": [page_type],
            "trend_score": [trend_score]
        })

        # encode categorical variables
        if self.domain_encoder is not None:
            df["domain"] = self.domain_encoder.transform(df["domain"])
        if self.page_encoder is not None:
            df["page_type"] = self.page_encoder.transform(df["page_type"])

        X = self.scaler.transform(df) if self.scaler is not None else df.values

        # predict next update
        days = self.update_model.predict(X)[0]
        publish_date = datetime.today() + timedelta(days=int(days))

        # predict topic
        topic = self.topic_model.predict(df)[0]

        return {
            "competitor": domain,
            "predicted_topic": topic,
            "publish_date": publish_date.strftime("%Y-%m-%d"),
            "days_until_publish": int(days)
        }