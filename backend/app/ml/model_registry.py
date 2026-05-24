"""
model_registry.py — lightweight registry for non-Prophet ML model stubs.

All trained .pkl models (except Prophet) live under MODELS_DIR.
This registry loads them via joblib and exposes a status dict used
by predictions.py and the Dashboard's model_engine_online flag.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

import joblib

logger = logging.getLogger(__name__)


def _resolve_models_dir() -> str:
    candidates = [
        "/app/ml/models",
        os.path.join(os.path.dirname(__file__),
                     "..", "..", "data", "models"),
        os.environ.get("ML_MODELS_DIR", ""),
    ]
    for path in candidates:
        if path and os.path.isdir(path):
            pkls = [f for f in os.listdir(path) if f.endswith(".pkl")]
            if pkls:
                return os.path.abspath(path)
    fallback = candidates[0]
    os.makedirs(fallback, exist_ok=True)
    return fallback


MODELS_DIR = _resolve_models_dir()

# Non-Prophet model filenames (optional — stubs are registered if missing)
NON_PROPHET_MODELS: Dict[str, str] = {
    "sarima_validator": "sarima_validator.pkl",
    "behaviour_classifier": "behaviour_classifier.pkl",
    "content_topic_model": "content_topic_model.pkl",
    "next_update_date_model": "next_update_date_model.pkl",
    "opportunity_forecaster": "opportunity_forecaster.pkl",
    "probability_calibrated_classifier": "probability_calibrated_classifier.pkl",
    "probability_scorer": "probability_scorer.pkl",
    "revenue_forecaster": "revenue_forecaster.pkl",
    "strategic_scorer": "strategic_scorer.pkl",
    "strategic_tier_classifier": "strategic_tier_classifier.pkl",
    "prophet_timeline": "prophet_timeline.pkl",
}


class ModelRegistry:
    """
    Loads all registered non-Prophet ML models.
    Provides status dict compatible with SEOPredictor.status.
    """

    def __init__(self):
        self._models: Dict[str, Any] = {}
        self.status: Dict[str, str] = {}
        self._load_all()

    def _load_all(self):
        for name, filename in NON_PROPHET_MODELS.items():
            path = os.path.join(MODELS_DIR, filename)
            if not os.path.isfile(path):
                logger.info(
                    "Registered stub for model '%s' (no .pkl on disk yet)", name
                )
                self.status[name] = "stub"
                continue
            try:
                self._models[name] = joblib.load(path)
                self.status[name] = "loaded"
                logger.info("Loaded model '%s' from %s", name, path)
            except Exception as e:
                logger.error("Failed to load model '%s': %s", name, e)
                self.status[name] = "error"

    def get(self, name: str) -> Optional[Any]:
        return self._models.get(name)

    def is_loaded(self, name: str) -> bool:
        return self.status.get(name) == "loaded"

    def list_models(self) -> Dict[str, Any]:
        result = {}
        for name, status in self.status.items():
            result[name] = {"is_stub": status == "stub", "status": status}
        return result

    def has_stub(self, name: str) -> bool:
        return self.status.get(name) == "stub"


# ── Singleton ─────────────────────────────────────────────────────────────────

_registry_instance: Optional[ModelRegistry] = None


def get_model_registry() -> ModelRegistry:
    global _registry_instance
    if _registry_instance is None:
        _registry_instance = ModelRegistry()
    return _registry_instance


# Module-level alias used by ml.py: `from app.ml.model_registry import registry`
registry = get_model_registry()


# ── Extend ModelRegistry with methods used by ml.py ──────────────────────────

def _reload_all(self):
    """Reload all models from disk."""
    self._models.clear()
    self.status.clear()
    self._load_all()


def _get_model(self, name: str) -> Any:
    model = self._models.get(name)
    if model is None:
        raise ValueError(f"Model '{name}' is not loaded.")
    return model


ModelRegistry.reload_all = _reload_all
ModelRegistry.get_model = _get_model

