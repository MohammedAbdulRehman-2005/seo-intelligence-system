"""
train_all_models.py — Standalone script to train all ML models.

Run from backend/ directory with venv activated:
    python scripts/train_all_models.py

Adds backend/ to sys.path so all app.* imports resolve correctly.
"""

import sys
import os
import logging
import traceback
from pathlib import Path

# ─── Path setup ─────────────────────────────────────────────────────────────
# This script lives at backend/scripts/train_all_models.py
# We need backend/ on the path so "from app.core.config import get_settings" works.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Change working directory to backend so the .env file is found
os.chdir(BACKEND_DIR)

# ─── Imports ─────────────────────────────────────────────────────────────────
from app.core.config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("train_all_models")

# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    settings = get_settings()

    training_data_dir = Path(settings.training_data_dir)
    ml_models_dir = Path(settings.ml_models_dir)

    logger.info(f"Training data dir : {training_data_dir.resolve()}")
    logger.info(f"Models output dir : {ml_models_dir.resolve()}")

    if not training_data_dir.exists():
        logger.error(f"Training data directory not found: {training_data_dir.resolve()}")
        sys.exit(1)

    # Ensure models dir exists
    ml_models_dir.mkdir(parents=True, exist_ok=True)

    results = {}

    # ── 1. Behaviour Classifier ──────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("STEP 1/5 — Behaviour Classifier (RandomForest + SMOTE)")
    logger.info("="*60)
    try:
        from app.ml.training.train_behaviour import BehaviourTrainer
        csv = training_data_dir / "03_behaviour_classification_train.csv"
        trainer = BehaviourTrainer(
            data_path=str(csv),
            model_save_path=str(ml_models_dir)
        )
        trainer.run()
        results["behaviour_classifier"] = "SUCCESS"
    except Exception as e:
        logger.error(f"Behaviour training FAILED: {e}")
        traceback.print_exc()
        results["behaviour_classifier"] = f"FAILED: {e}"

    # ── 2. Probability Scorer ────────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("STEP 2/5 — Probability Scorer (XGBoost + Isotonic Calibration)")
    logger.info("="*60)
    try:
        from app.ml.training.train_probability import ProbabilityTrainer
        csv = training_data_dir / "04_probability_scoring_train.csv"
        trainer = ProbabilityTrainer(
            data_path=str(csv),
            model_save_path=str(ml_models_dir),
            model_name="probability_scorer"
        )
        trainer.run()
        results["probability_scorer"] = "SUCCESS"
    except Exception as e:
        logger.error(f"Probability training FAILED: {e}")
        traceback.print_exc()
        results["probability_scorer"] = f"FAILED: {e}"

    # ── 3. Revenue Forecaster ────────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("STEP 3/5 — Revenue Forecaster (XGBoost + GroupKFold)")
    logger.info("="*60)
    try:
        from app.ml.training.train_revenue import RevenueTrainer
        csv = training_data_dir / "05_revenue_forecast_train.csv"
        trainer = RevenueTrainer(
            data_path=str(csv),
            model_save_path=str(ml_models_dir),
            model_name="revenue_forecaster"
        )
        trainer.run()
        results["revenue_forecaster"] = "SUCCESS"
    except Exception as e:
        logger.error(f"Revenue training FAILED: {e}")
        traceback.print_exc()
        results["revenue_forecaster"] = f"FAILED: {e}"

    # ── 4. Strategic Scorer ──────────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("STEP 4/5 — Strategic Scorer (Ridge + XGBoost + Tier Classifier)")
    logger.info("="*60)
    try:
        from app.ml.training.train_strategic import StrategicTrainer
        csv = training_data_dir / "06_strategic_score_train.csv"
        trainer = StrategicTrainer(
            data_path=str(csv),
            model_save_path=str(ml_models_dir),
            model_name="strategic_scorer"
        )
        trainer.run()
        results["strategic_scorer"] = "SUCCESS"
    except Exception as e:
        logger.error(f"Strategic training FAILED: {e}")
        traceback.print_exc()
        results["strategic_scorer"] = f"FAILED: {e}"

    # ── 5. SARIMA Validator ──────────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("STEP 5/5 — SARIMA Validator (pmdarima auto_arima — may take 3-10 min)")
    logger.info("="*60)
    try:
        from app.ml.training.train_sarima import SARIMATrainer
        csv = training_data_dir / "02_sarima_validation_series.csv"
        trainer = SARIMATrainer(
            data_path=str(csv),
            model_save_path=str(ml_models_dir)
        )
        trainer.run()
        results["sarima_validator"] = "SUCCESS"
    except Exception as e:
        logger.error(f"SARIMA training FAILED: {e}")
        traceback.print_exc()
        results["sarima_validator"] = f"FAILED: {e}"

    # ── Summary ──────────────────────────────────────────────────────────────
    logger.info("\n" + "="*60)
    logger.info("TRAINING SUMMARY")
    logger.info("="*60)
    all_success = True
    for model_name, status in results.items():
        icon = "✓" if status == "SUCCESS" else "✗"
        logger.info(f"  {icon}  {model_name}: {status}")
        if status != "SUCCESS":
            all_success = False

    logger.info("="*60)

    # Show what .pkl files were created
    pkl_files = list(ml_models_dir.glob("*.pkl"))
    if pkl_files:
        logger.info(f"\nModel files saved to {ml_models_dir.resolve()}:")
        for f in sorted(pkl_files):
            logger.info(f"  → {f.name}  ({f.stat().st_size // 1024} KB)")
    else:
        logger.warning("No .pkl files found in models directory!")

    if all_success:
        logger.info("\n✓ ALL MODELS TRAINED SUCCESSFULLY")
    else:
        logger.warning("\n⚠ Some models failed. Check errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
