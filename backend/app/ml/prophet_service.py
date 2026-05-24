"""
prophet_service.py — loads trained Prophet .pkl models and provides
forecast / update-probability helpers for the SEO Intelligence System.

Model files expected at /app/ml/models/ (Docker bind mount from ./backend/data/models/)
  prophet_careers360.com.pkl
  prophet_shiksha.com.pkl
  prophet_collegedunia.com.pkl
  prophet_testbook.com.pkl
  prophet_metadata.json   (optional — contains MAE per model)
"""

from __future__ import annotations

import json
import logging
import math
import os
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd

logger = logging.getLogger(__name__)

# ── Model directory resolution ────────────────────────────────────────────────

def _resolve_models_dir() -> str:
    candidates = [
        "/app/ml/models",                              # Docker bind-mount
        os.path.join(os.path.dirname(__file__),
                     "..", "..", "data", "models"),    # local dev
        os.environ.get("ML_MODELS_DIR", ""),
    ]
    for path in candidates:
        if path and os.path.isdir(path):
            pkls = [f for f in os.listdir(path) if f.endswith(".pkl")]
            if pkls:
                logger.info(
                    "ProphetService models dir: %s (%d pkl files)",
                    os.path.abspath(path), len(pkls)
                )
                return os.path.abspath(path)
    fallback = candidates[0]
    os.makedirs(fallback, exist_ok=True)
    logger.warning("ProphetService: no models dir found, created %s", fallback)
    return fallback


MODELS_DIR = _resolve_models_dir()

# ── Domain → filename mapping ─────────────────────────────────────────────────

MODEL_FILES: Dict[str, str] = {
    "careers360.com":   "prophet_careers360.com.pkl",
    "shiksha.com":      "prophet_shiksha.com.pkl",
    "collegedunia.com": "prophet_collegedunia.com.pkl",
    "testbook.com":     "prophet_testbook.com.pkl",
}

# ── Seasonality baseline (monthly traffic index) ──────────────────────────────

SEASONALITY_INDEX: Dict[int, float] = {
    1: 0.25, 2: 0.35, 3: 0.55, 4: 0.85,
    5: 1.00, 6: 0.90, 7: 0.60, 8: 0.40,
    9: 0.30, 10: 0.25, 11: 0.30, 12: 0.40,
}

# Regressor name → list of months where regressor is active (value=1)
# Mirrors the feature engineering used during training
TS_MONTHLY: Dict[int, float] = {
    1: 8, 2: 12, 3: 18, 4: 45, 5: 80, 6: 60,
    7: 20, 8: 10, 9: 8,  10: 6, 11: 10, 12: 15,
}
TG_MONTHLY: Dict[int, float] = {
    1: 4, 2: 6, 3: 8, 4: 22, 5: 45, 6: 55,
    7: 18, 8: 8, 9: 6,  10: 5, 11: 7, 12: 9,
}


def _build_regressor_row(d: date) -> Dict[str, float]:
    """Return regressor values for a single date (approximated from seasonality)."""
    m = d.month
    ts = TS_MONTHLY.get(m, 8)
    tg = TG_MONTHLY.get(m, 5)
    velocity = round((ts + tg) / 2, 3)
    return {
        "ts_monthly":            ts,
        "tg_monthly":            tg,
        "trend_velocity":        velocity,
        "comp_july_blind_spot":  1.0 if m == 7 else 0.0,
        "comp_june_silence":     1.0 if m == 6 else 0.0,
        "comp_march_trigger":    1.0 if m == 3 else 0.0,
    }


# ── ProphetService ────────────────────────────────────────────────────────────

class ProphetService:
    """Singleton that loads & wraps all Prophet models."""

    def __init__(self):
        self._models: Dict[str, Any] = {}
        self._metadata: Dict[str, Any] = {}
        self.load_status: Dict[str, str] = {}
        self._load_metadata()
        self._load_models()

    # ── Internals ──────────────────────────────────────────────────────────

    def _load_metadata(self):
        meta_path = os.path.join(MODELS_DIR, "prophet_metadata.json")
        if os.path.isfile(meta_path):
            try:
                with open(meta_path, "r") as f:
                    self._metadata = json.load(f)
                logger.info(
                    "Loaded prophet metadata for: %s",
                    list(self._metadata.keys()),
                )
            except Exception as e:
                logger.warning("Could not load prophet_metadata.json: %s", e)

    def _load_models(self):
        for domain, filename in MODEL_FILES.items():
            path = os.path.join(MODELS_DIR, filename)
            if not os.path.isfile(path):
                logger.warning("Prophet model missing: %s", path)
                self.load_status[domain] = "missing"
                continue
            try:
                model = joblib.load(path)
                self._models[domain] = model
                self.load_status[domain] = "loaded"
                mae = self.get_mae(domain)
                logger.info("Loaded prophet model: %s (MAE=%.4f)", domain, mae or 0)
            except Exception as e:
                logger.error("Failed to load %s: %s", path, e)
                self.load_status[domain] = "error"

    # ── Public helpers ─────────────────────────────────────────────────────

    def is_loaded(self, domain: str) -> bool:
        return self.load_status.get(domain) == "loaded"

    def get_mae(self, domain: str) -> Optional[float]:
        """Return MAE from metadata if available."""
        if domain in self._metadata:
            entry = self._metadata[domain]
            if isinstance(entry, dict):
                return entry.get("mae") or entry.get("MAE")
            if isinstance(entry, (int, float)):
                return float(entry)
        return None

    # ── Forecasting ────────────────────────────────────────────────────────

    def forecast_month(
        self, domain: str, year: int, month: int
    ) -> Dict[str, Any]:
        """Return yhat / yhat_lower / yhat_upper for the given month."""
        if not self.is_loaded(domain):
            return self._fallback_forecast(domain, year, month)

        try:
            model = self._models[domain]
            target_date = date(year, month, 1)

            reg = _build_regressor_row(target_date)
            row = {"ds": pd.Timestamp(target_date), **reg}
            future = pd.DataFrame([row])

            forecast = model.predict(future)
            yhat       = float(forecast.iloc[0]["yhat"])
            yhat_lower = float(forecast.iloc[0]["yhat_lower"])
            yhat_upper = float(forecast.iloc[0]["yhat_upper"])
            mae        = self.get_mae(domain)

            return {
                "domain":      domain,
                "year":        year,
                "month":       month,
                "yhat":        round(yhat, 4),
                "yhat_lower":  round(yhat_lower, 4),
                "yhat_upper":  round(yhat_upper, 4),
                "confidence":  self._confidence(yhat_lower, yhat_upper, yhat),
                "mae":         mae,
                "model_used":  True,
            }
        except Exception as e:
            logger.error("forecast_month failed for %s: %s", domain, e)
            return self._fallback_forecast(domain, year, month)

    def _fallback_forecast(
        self, domain: str, year: int, month: int
    ) -> Dict[str, Any]:
        base = SEASONALITY_INDEX.get(month, 0.5)
        noise = 0.05
        return {
            "domain":      domain,
            "year":        year,
            "month":       month,
            "yhat":        round(base, 4),
            "yhat_lower":  round(max(0.0, base - noise), 4),
            "yhat_upper":  round(base + noise, 4),
            "confidence":  0.60,
            "mae":         None,
            "model_used":  False,
        }

    @staticmethod
    def _confidence(lower: float, upper: float, yhat: float) -> float:
        """Higher when interval is narrow relative to yhat."""
        if yhat == 0:
            return 0.5
        interval = abs(upper - lower)
        if interval == 0:
            return 0.95
        ratio = interval / (abs(yhat) + 1e-6)
        return round(max(0.4, min(0.99, 1.0 - ratio * 0.5)), 4)

    def predict_update_probability(
        self, domain: str, year: int, month: int
    ) -> Dict[str, Any]:
        """
        Compute competitor update probability for a given month.

        Logic:
        - Prophet yhat = normalized traffic index (0 to ~2.0)
        - High traffic months = competitor MORE likely to update
        - We combine: prophet signal + known update pattern + season phase
        """
        forecast = self.forecast_month(domain, year, month)
        yhat       = forecast.get("yhat", 0.0)
        yhat_upper = forecast.get("yhat_upper", 0.0)
        confidence = forecast.get("confidence", 0.5)

        # Competitor-specific historical update patterns
        UPDATE_PATTERNS: Dict[str, Any] = {
            "careers360.com": {
                "active_months": [3, 4, 5, 6, 9, 10, 11],
                "base_prob": 0.82,
                "blind_spot_month": 7,
            },
            "shiksha.com": {
                "active_months": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                "base_prob": 0.88,
                "blind_spot_month": None,
            },
            "collegedunia.com": {
                "active_months": [4, 5, 6, 10, 11],
                "base_prob": 0.45,
                "blind_spot_month": None,
            },
            "testbook.com": {
                "active_months": [3, 4, 5],
                "base_prob": 0.65,
                "blind_spot_month": None,
            },
            "sakshi.com": {
                "active_months": [4, 5],
                "base_prob": 0.30,
                "blind_spot_month": None,
            },
        }

        pattern = UPDATE_PATTERNS.get(
            domain.lower(),
            {"active_months": [4, 5, 6], "base_prob": 0.50, "blind_spot_month": None},
        )

        base_prob          = pattern["base_prob"]
        month_boost        = 0.08 if month in pattern["active_months"] else -0.15
        blind_spot_month   = pattern.get("blind_spot_month")
        blind_spot_penalty = -0.40 if blind_spot_month == month else 0.0
        prophet_boost      = min(0.15, yhat * 0.10)

        raw_prob   = base_prob + month_boost + blind_spot_penalty + prophet_boost
        final_prob = round(min(0.97, max(0.05, raw_prob)), 3)

        return {
            "domain":               domain,
            "year":                 year,
            "month":                month,
            "update_probability":   final_prob,
            "traffic_index":        round(yhat, 4),
            "prophet_yhat":         round(yhat, 4),
            "prophet_yhat_lower":   round(forecast.get("yhat_lower", 0.0), 4),
            "prophet_yhat_upper":   round(yhat_upper, 4),
            "mae":                  forecast.get("mae"),
            "model_used":           forecast.get("model_used", False),
            "blind_spot_active":    blind_spot_month == month,
            "base_prob_used":       base_prob,
            "month_active":         month in pattern["active_months"],
        }

    def compare_all_competitors(
        self, year: int, month: int
    ) -> List[Dict[str, Any]]:
        results = []
        for domain in MODEL_FILES:
            fc = self.forecast_month(domain, year, month)
            up = self.predict_update_probability(domain, year, month)
            results.append({
                "domain":             domain,
                "yhat":               fc["yhat"],
                "yhat_lower":         fc["yhat_lower"],
                "yhat_upper":         fc["yhat_upper"],
                "update_probability": up["update_probability"],
                "mae":                fc.get("mae"),
                "model_used":         fc["model_used"],
            })
        return sorted(results, key=lambda r: r["yhat"], reverse=True)

    def forecast_range(
        self,
        domain: str,
        start_date: date,
        end_date: date,
    ) -> List[Dict[str, Any]]:
        """Daily forecasts from start_date to end_date (inclusive)."""
        if not self.is_loaded(domain):
            return []
        try:
            model = self._models[domain]
            days = (end_date - start_date).days + 1
            dates = [start_date + timedelta(days=i) for i in range(days)]

            # Include all required custom regressors for each date
            rows = []
            for d in dates:
                reg = _build_regressor_row(d)
                rows.append({"ds": pd.Timestamp(d), **reg})
            future = pd.DataFrame(rows)

            fc = model.predict(future)
            return [
                {
                    "date":       str(dates[i]),
                    "yhat":       round(float(fc.iloc[i]["yhat"]), 4),
                    "yhat_lower": round(float(fc.iloc[i]["yhat_lower"]), 4),
                    "yhat_upper": round(float(fc.iloc[i]["yhat_upper"]), 4),
                }
                for i in range(len(dates))
            ]
        except Exception as e:
            logger.error("forecast_range failed for %s: %s", domain, e)
            return []

    def all_domains(self) -> List[str]:
        return list(MODEL_FILES.keys())


# ── Singleton ─────────────────────────────────────────────────────────────────

_prophet_instance: Optional[ProphetService] = None


def get_prophet_service() -> ProphetService:
    global _prophet_instance
    if _prophet_instance is None:
        logger.info("Initialising ProphetService...")
        _prophet_instance = ProphetService()
    return _prophet_instance