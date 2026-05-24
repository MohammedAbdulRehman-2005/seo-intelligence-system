import os
import logging
import joblib
import pandas as pd
import numpy as np
from datetime import date, datetime, timedelta
from app.ml.models.competitor_strategy_engine import generate_strategy

logger = logging.getLogger(__name__)

# Resolve models directory relative to this file so it works regardless of CWD.
# Canonical location: <repo>/backend/data/models/
_HERE = os.path.dirname(os.path.abspath(__file__))
_MODELS_DIR = os.path.normpath(os.path.join(_HERE, "..", "..", "..", "data", "models"))

# ── Seasonality regressors (mirrors prophet_service.py training features) ─────

TS_MONTHLY: dict = {
    1: 8, 2: 12, 3: 18, 4: 45, 5: 80, 6: 60,
    7: 20, 8: 10, 9: 8,  10: 6, 11: 10, 12: 15,
}
TG_MONTHLY: dict = {
    1: 4, 2: 6, 3: 8, 4: 22, 5: 45, 6: 55,
    7: 18, 8: 8, 9: 6,  10: 5, 11: 7, 12: 9,
}


def _build_regressor_row(d: date) -> dict:
    """Return all custom regressor values for a single date."""
    m = d.month
    ts = TS_MONTHLY.get(m, 8)
    tg = TG_MONTHLY.get(m, 5)
    velocity = round((ts + tg) / 2, 3)
    return {
        "ts_monthly":           ts,
        "tg_monthly":           tg,
        "trend_velocity":       velocity,
        "comp_july_blind_spot": 1.0 if m == 7 else 0.0,
        "comp_june_silence":    1.0 if m == 6 else 0.0,
        "comp_march_trigger":   1.0 if m == 3 else 0.0,
    }


def _build_prophet_future(periods: int = 30) -> pd.DataFrame:
    """Build a future dataframe with all required regressors for Prophet."""
    today = date.today()
    rows = []
    for i in range(periods):
        d = today + timedelta(days=i)
        reg = _build_regressor_row(d)
        rows.append({"ds": pd.Timestamp(d), **reg})
    return pd.DataFrame(rows)


def _load(filename):
    """Load a single pkl file; returns None (with a warning) if missing or corrupt."""
    path = os.path.join(_MODELS_DIR, filename)
    if not os.path.exists(path):
        logger.warning(f"EnsembleEngine: model file not found: {path}")
        return None
    try:
        return joblib.load(path)
    except Exception as e:
        logger.warning(f"EnsembleEngine: failed to load {filename}: {e}")
        return None


class EnsembleEngine:

    def __init__(self):
        self.prophet = _load("prophet_collegedunia.com.pkl")
        self.sarima = _load("sarima_validator.pkl")
        self.revenue = _load("revenue_forecaster.pkl")
        self.opportunity = _load("opportunity_forecaster.pkl")
        self.probability = _load("probability_scorer.pkl")
        self.probability_classifier = _load("probability_calibrated_classifier.pkl")
        self.strategy = _load("strategic_scorer.pkl")
        self.tier = _load("strategic_tier_classifier.pkl")
        self.topic_model = _load("content_topic_model.pkl")
        self.update_model = _load("next_update_date_model.pkl")

        loaded = sum(1 for m in [
            self.prophet, self.sarima, self.revenue, self.opportunity,
            self.probability, self.probability_classifier,
            self.strategy, self.tier, self.topic_model, self.update_model,
        ] if m is not None)
        logger.info(f"EnsembleEngine: {loaded}/10 models loaded from {_MODELS_DIR}")

    def predict_page(self, features: dict) -> dict:
        # Build a numeric-safe dataframe — label-encode known categorical columns
        # so sklearn pipelines that weren't trained on raw strings don't crash
        PAGE_TYPE_MAP = {
            "result_page": 0, "exam_date_page": 1, "syllabus_page": 2,
            "admit_card_page": 3, "counselling_page": 4,
        }
        DOMAIN_MAP = {
            "careers360.com": 0, "shiksha.com": 1,
            "collegedunia.com": 2, "testbook.com": 3,
        }
        numeric_features = {
            **features,
            "page_type": PAGE_TYPE_MAP.get(features.get("page_type", ""), 0),
            "domain":    DOMAIN_MAP.get(features.get("domain", ""), 0),
        }
        df = pd.DataFrame([numeric_features])

        # ── 1. Traffic prediction ──────────────────────────────────────────────
        # Prophet requires all custom regressors in the future dataframe
        future = _build_prophet_future(periods=30)
        prophet_pred = self.prophet.predict(future)["yhat"].mean() if self.prophet else 0.5

        # SARIMA was trained with exogenous X (seasonality); must supply it at predict time
        sarima_pred = prophet_pred
        if self.sarima:
            try:
                today_month = date.today().month
                exog_col = [TS_MONTHLY.get((today_month + i) % 12 or 12, 8) for i in range(30)]
                X_future = np.array(exog_col).reshape(-1, 1)
                sarima_pred = float(self.sarima.predict(n_periods=30, X=X_future).mean())
            except Exception:
                sarima_pred = prophet_pred

        traffic_index = round((0.6 * prophet_pred) + (0.4 * sarima_pred), 4)

        # ── 2. Confidence / probability ───────────────────────────────────────
        try:
            prob = float(self.probability_classifier.predict_proba(df)[0][1]) if self.probability_classifier else 0.75
        except Exception:
            prob = 0.75
        confidence_score = round(prob * 100, 2)

        # ── 3. Revenue ────────────────────────────────────────────────────────
        try:
            revenue = float(self.revenue.predict(df)[0]) if self.revenue else 0.0
        except Exception:
            revenue = 0.0

        # ── 4. Strategic score ────────────────────────────────────────────────
        try:
            strategic_score = round(float(self.strategy.predict(df)[0]), 2) if self.strategy else 0.0
        except Exception:
            strategic_score = 0.0

        # ── 5. Tier ───────────────────────────────────────────────────────────
        try:
            tier = int(self.tier.predict(df)[0]) if self.tier else 1
        except Exception:
            tier = 1

        # ── 6. Topic prediction ───────────────────────────────────────────────
        try:
            topic = self.topic_model.predict(df)[0] if self.topic_model else features.get("keyword", "exam update")
        except Exception:
            topic = features.get("keyword", "exam update")

        # ── 7. Competitor strategy ────────────────────────────────────────────
        try:
            competitor = generate_strategy(
                domain=features["domain"],
                page_type=features["page_type"],
                trend_score=features.get("trend_score", 0.5),
            )
        except Exception:
            competitor = {}

        # ── 8. Next update / publish date ─────────────────────────────────────
        try:
            days = int(self.update_model.predict(df)[0]) if self.update_model else 14
        except Exception:
            days = 14
        publish_date = (datetime.today() + timedelta(days=days)).strftime("%Y-%m-%d")

        # competitor_next_update_date: prefer explicit field from strategy engine,
        # fall back to our own publish date + a few days
        competitor_publish = (
            competitor.get("competitor_publish_date")
            or competitor.get("next_update_date")
            or (datetime.today() + timedelta(days=days + 5)).strftime("%Y-%m-%d")
        )

        # action_plan: build a human-readable string the frontend can display directly
        action_plan = (
            f"Publish '{topic}' by {publish_date} to beat "
            f"{features.get('domain', 'competitor')} update on {competitor_publish}."
        )

        # ── Return keys matched to AiRecommendations.jsx expectations ─────────
        return {
            # Metric cards
            "predicted_traffic_index": traffic_index,
            "confidence_score":        confidence_score,
            "revenue":                 revenue,
            "strategic_score":         strategic_score,
            "tier":                    tier,

            # Strategy recommendation panel
            "competitor":                   features.get("domain"),
            "competitor_predicted_topic":   {"description": topic},
            "competitor_next_update_date":  competitor_publish,
            "action_plan":                  action_plan,
            "publish_date":                 publish_date,

            # Raw competitor strategy object (for any other consumers)
            "competitor_prediction": competitor,
        }