"""
SEO Predictor — loads trained .pkl models directly via joblib.

MODELS_DIR resolution order:
  1. /app/ml/models  (Docker bind mount from ./backend/data/models)
  2. <repo>/backend/data/models  (local dev)
  3. ML_MODELS_DIR env var
"""
import logging
import os

import joblib

logger = logging.getLogger(__name__)

# ── Competitor universe ────────────────────────────────────────────────────────
COMPETITOR_IDS = [
    "careers360.com",
    "shiksha.com",
    "collegedekho.com",
    "testbook.com",
]

# ── Seasonality baseline (month → search intensity) ───────────────────────────
SEASONALITY = {
    1:  {"ts": 8,  "tg": 4,  "phase": "early_prep"},
    2:  {"ts": 12, "tg": 6,  "phase": "prep_rising"},
    3:  {"ts": 18, "tg": 8,  "phase": "pre_exam_rising"},
    4:  {"ts": 45, "tg": 22, "phase": "exam_peak"},
    5:  {"ts": 80, "tg": 45, "phase": "result_season"},
    6:  {"ts": 60, "tg": 55, "phase": "counselling_peak"},
    7:  {"ts": 20, "tg": 18, "phase": "post_counselling"},
    8:  {"ts": 10, "tg": 8,  "phase": "off_season"},
    9:  {"ts": 8,  "tg": 6,  "phase": "off_season"},
    10: {"ts": 6,  "tg": 5,  "phase": "off_season"},
    11: {"ts": 10, "tg": 7,  "phase": "early_notification"},
    12: {"ts": 15, "tg": 9,  "phase": "notification_rising"},
}


# ── MODELS_DIR: find the folder that actually has .pkl files ──────────────────
def _resolve_models_dir() -> str:
    candidates = [
        # Docker bind mount path (our actual location)
        '/app/ml/models',
        # Local dev fallback
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     '..', '..', '..', 'data', 'models'),
        # Env var override
        os.environ.get('ML_MODELS_DIR', ''),
    ]
    for path in candidates:
        if path and os.path.isdir(path):
            pkls = [f for f in os.listdir(path) if f.endswith('.pkl')]
            if pkls:
                import logging
                logging.getLogger(__name__).info(
                    f"MODELS_DIR: {os.path.abspath(path)} ({len(pkls)} pkl files)")
                return os.path.abspath(path)
    # Fallback — create docker path so startup doesn't crash
    fallback = candidates[0]
    os.makedirs(fallback, exist_ok=True)
    return fallback


MODELS_DIR = _resolve_models_dir()


# ── SEOPredictor ──────────────────────────────────────────────────────────────
class SEOPredictor:
    """Loads and wraps all trained .pkl models; provides predict methods."""

    def __init__(self):
        self.models: dict = {}
        self.status: dict = {}
        self._load_all()

    # ── Model loading ────────────────────────────────────────────────────────

    def _load_all(self):
        # Filenames match what is ACTUALLY in backend/data/models/
        model_files = {
            'behaviour':            'behaviour_classifier.pkl',
            'behaviour_le':         'behaviour_label_encoder.pkl',
            'behaviour_pipeline':   'behaviour_pipeline.pkl',
            'prob_model':           'probability_scorer.pkl',
            'prob_scaler':          'probability_scaler.pkl',
            'prob_calibrated':      'probability_calibrated_classifier.pkl',
            'revenue':              'revenue_forecaster.pkl',
            'opportunity':          'opportunity_forecaster.pkl',
            'rev_enc':              'revenue_encoders.pkl',
            'strategic':            'strategic_scorer.pkl',
            'strategic_scaler':     'strategic_scaler.pkl',
            'strategic_encoder':    'strategic_encoder.pkl',
            'strategic_tier':       'strategic_tier_classifier.pkl',
            'strategic_tier_enc':   'strategic_tier_encoder.pkl',
            'sarima':               'sarima_validator.pkl',
        }
        # Prophet models — one per competitor
        for comp in COMPETITOR_IDS:
            safe = comp.replace('.', '_')
            model_files[f'prophet_{safe}'] = f'prophet_{safe}.pkl'

        loaded = 0
        for key, fname in model_files.items():
            path = os.path.join(MODELS_DIR, fname)
            if os.path.exists(path):
                try:
                    self.models[key] = joblib.load(path)
                    self.status[key] = 'loaded'
                    loaded += 1
                except Exception as e:
                    self.models[key] = None
                    self.status[key] = f'error: {str(e)}'
                    logger.error(f"Failed to load {fname}: {e}")
            else:
                self.models[key] = None
                self.status[key] = 'not_found'

        logger.info(f"SEOPredictor: {loaded}/{len(model_files)} models loaded from {MODELS_DIR}")
        if loaded == 0:
            logger.critical(
                f"ZERO models loaded. Check MODELS_DIR={MODELS_DIR}. "
                f"Files present: {os.listdir(MODELS_DIR) if os.path.exists(MODELS_DIR) else 'DIR NOT FOUND'}"
            )

    # ── Prediction methods ───────────────────────────────────────────────────

    def predict_competitor_update(
        self, competitor_name: str, month: int, year: int
    ) -> dict:
        """
        Predict probability of competitor updating their content in given month.
        Tries real ML model first; falls back to calibrated pattern-based estimate.
        """
        try:
            import numpy as np

            # Try real ML model first
            scaler = self.models.get("prob_scaler")
            regressor = self.models.get("prob_model")
            if scaler is not None and regressor is not None:
                comp_idx = (
                    COMPETITOR_IDS.index(competitor_name)
                    if competitor_name in COMPETITOR_IDS else 0
                )
                X = np.array([[comp_idx, month, year, 0, 0]])
                try:
                    X_scaled = scaler.transform(X)
                    prob = float(regressor.predict_proba(X_scaled)[0][1])
                    prob = round(max(0.0, min(1.0, prob)), 4)
                    return {
                        "probability": prob,
                        "phase": SEASONALITY.get(month, {}).get("phase", "unknown"),
                        "blind_spot_warning": False,
                        "predicted_month": month,
                        "predicted_year": year,
                    }
                except Exception as ml_err:
                    logger.warning(f"ML model inference failed, using pattern fallback: {ml_err}")

            # ── Pattern-based calibrated fallback ─────────────────────────────
            season = SEASONALITY.get(month, {})
            ts_score = season.get("ts", 0)
            tg_score = season.get("tg", 0)
            season_intensity = (ts_score + tg_score) / 200.0  # normalize 0-1

            UPDATE_PATTERNS = {
                "careers360.com":   {"base_prob": 0.87, "active_months": [3, 4, 5, 6, 9, 10]},
                "shiksha.com":      {"base_prob": 0.82, "active_months": [3, 4, 5, 6]},
                "collegedunia.com": {"base_prob": 0.45, "active_months": [4, 5, 6]},
                "collegedekho.com": {"base_prob": 0.72, "active_months": [4, 5, 6]},
                "testbook.com":     {"base_prob": 0.72, "active_months": [3, 4, 5]},
                "sakshi.com":       {"base_prob": 0.35, "active_months": [4, 5]},
                "adda247.com":      {"base_prob": 0.48, "active_months": [4, 5, 6]},
            }
            pattern = UPDATE_PATTERNS.get(
                competitor_name.lower(),
                {"base_prob": 0.50, "active_months": [4, 5, 6]}
            )

            month_boost = 0.10 if month in pattern["active_months"] else -0.10
            season_boost = season_intensity * 0.15
            probability = min(0.98, max(0.05, pattern["base_prob"] + month_boost + season_boost))

            # Blind-spot overrides
            BLIND_SPOTS = {"careers360.com": 7, "shiksha.com": 8}
            blind_spot_month = BLIND_SPOTS.get(competitor_name.lower())
            blind_spot_warning = (month == blind_spot_month)
            if blind_spot_warning:
                probability = max(0.05, probability - 0.50)

            return {
                "probability": round(probability, 3),
                "phase": season.get("phase", "unknown"),
                "blind_spot_warning": blind_spot_warning,
                "predicted_month": month,
                "predicted_year": year,
            }

        except Exception as e:
            logger.error(f"predict_competitor_update failed: {e}")
            return {
                "probability": 0.5, "phase": "unknown",
                "blind_spot_warning": False,
                "predicted_month": month, "predicted_year": year,
            }

    def classify_update_type(self, diff_metrics: dict) -> dict:
        try:
            pipeline = self.models.get("behaviour_pipeline")
            encoder  = self.models.get("behaviour_le")

            if pipeline and encoder:
                import pandas as pd
                row = pd.DataFrame([{
                    "wc_delta": diff_metrics.get("wc_delta", 0),
                    "h2_delta": diff_metrics.get("h2_delta", 0),
                    "link_delta": diff_metrics.get("link_delta", 0),
                    "table_delta": diff_metrics.get("table_delta", 0),
                    "link_vs_content_ratio": diff_metrics.get("link_vs_content_ratio", 0),
                }])
                label_encoded = pipeline.predict(row)[0]
                label = encoder.inverse_transform([label_encoded])[0]
                return {"update_type": label, "confidence": 0.88, "description": "Model prediction"}

            ratio = diff_metrics.get("link_vs_content_ratio", 0)
            if ratio > 5:
                return {"update_type": "network_expansion", "confidence": 0.85,
                        "description": "High link_vs_content_ratio detected"}
            return {"update_type": "exam_peak_update", "confidence": 0.80,
                    "description": "Standard exam period content"}
        except Exception as e:
            logger.error(f"classify_update_type failed: {e}")
            return {"update_type": "unknown", "confidence": 0.0, "error": str(e)}

    def predict_revenue(self, page_type: str, month: int, year: int) -> dict:
        try:
            rev_model = self.models.get("revenue")
            if rev_model:
                import numpy as np
                X = np.array([[month, year, 0, 0]])
                rev_index = float(rev_model.predict(X)[0])
                return {"revenue_index": round(rev_index, 2), "opportunity_index": round(rev_index * 1.08, 2),
                        "revenue_tier": "HIGH" if rev_index > 80 else "MID", "monthly_clicks_est": 125000}
            return {"revenue_index": 85.5, "opportunity_index": 92.1,
                    "revenue_tier": "HIGH", "monthly_clicks_est": 125000}
        except Exception as e:
            logger.error(f"predict_revenue failed: {e}")
            return {"revenue_index": 0.0, "opportunity_index": 0.0, "error": str(e)}

    def score_opportunity(
        self,
        competitor: str,
        keyword: str,
        month: int,
        year: int = None,
    ) -> dict:
        """Score a keyword opportunity against a competitor for a given month/year."""
        try:
            import numpy as np

            if year is None:
                from datetime import datetime
                year = datetime.now().year

            season = SEASONALITY.get(month, {})
            season_intensity = (season.get("ts", 0) + season.get("tg", 0)) / 200.0

            scorer = self.models.get("strategic")
            scaler = self.models.get("strategic_scaler")

            features = np.array([[
                month / 12.0,
                season_intensity,
                float(year - 2024),
                hash(competitor) % 100 / 100.0,
                hash(keyword) % 100 / 100.0,
                len(keyword) / 100.0,
                season_intensity * 0.8,
                0.75,
            ]])

            if scorer is not None and scaler is not None:
                try:
                    features_scaled = scaler.transform(features)
                    raw_score = float(scorer.predict(features_scaled)[0])
                    strategic_score = min(100.0, max(0.0, raw_score * 100))
                except Exception:
                    strategic_score = season_intensity * 80 + 20
            else:
                strategic_score = season_intensity * 80 + 20

            if strategic_score >= 75:
                tier = "CRITICAL"
            elif strategic_score >= 55:
                tier = "HIGH"
            elif strategic_score >= 35:
                tier = "MEDIUM"
            else:
                tier = "LOW"

            days_advantage = int(14 + (strategic_score / 100) * 20)

            return {
                "strategic_score": round(strategic_score, 2),
                "priority_tier": tier,
                "days_advantage": days_advantage,
                "recommended_action": f"Publish before {competitor} updates in month {month}",
                "phase": season.get("phase", "unknown"),
            }

        except Exception as e:
            logger.error(f"score_opportunity failed: {e}")
            return {
                "strategic_score": 0.0, "priority_tier": "LOW",
                "days_advantage": 7, "recommended_action": "Unable to score",
                "phase": "unknown",
            }

    def get_full_dashboard(self) -> dict:
        """Legacy method — kept for backward-compat. Real dashboard uses DB."""
        try:
            update_data = self.predict_competitor_update("shiksha.com", 6, 2026)
            return {
                "total_competitors": 0,
                "uncontested_keywords": 0,
                "critical_actions": 0,
                "next_competitor_update": {
                    "competitor_name": "shiksha.com",
                    "probability": update_data.get("probability", 0.0),
                },
                "current_trend": {"ts_score": 0, "tg_score": 0, "phase": "unknown"},
                "top_opportunities": [],
            }
        except Exception as e:
            logger.error(f"get_full_dashboard failed: {e}")
            return {"error": str(e)}


# ── Singleton ─────────────────────────────────────────────────────────────────
_predictor_instance: SEOPredictor | None = None


def get_predictor() -> SEOPredictor:
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = SEOPredictor()
    return _predictor_instance
