import json
import logging
import os
from pathlib import Path

import pandas as pd
import numpy as np
import joblib
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import OrdinalEncoder, StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
from sklearn.metrics import ndcg_score
from xgboost import XGBRegressor, XGBClassifier

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)

class StrategicTrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "strategic_scorer"):
        super().__init__(data_path, model_save_path, model_name)
        
        self.target_primary = "strategic_score"
        self.target_secondary = "priority_tier"
        
        # EXACT required columns
        self.feature_cols = [
            "year", "month", "quarter", "competitor_id", "keyword_type",
            "ts_trend", "tg_trend", "combined_trend", "trend_velocity", "seasonal_multiplier",
            "keyword_volume", "current_serp_rank", "is_top3", "is_uncontested",
            "comp_word_count", "comp_table_count", "comp_link_count",
            "comp_has_lastmod", "comp_url_mismatch", "comp_predictability", "comp_actual_snaps",
            "is_july_blind_spot", "is_june_silence", "is_april_silence", "is_march_trigger",
            "displacement_score", "timing_score", "volume_score", "days_advantage",
            "log_combined", "sin_annual", "cos_annual"
        ]
        
        self.cat_col = "keyword_type"
        self.encoder = OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1)
        self.tier_label_encoder = LabelEncoder()  # For encoding priority_tier strings
        self.scaler = StandardScaler()
        self.metadata = {}

    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        return pd.read_csv(self.data_path)

    def preprocess(self, df: pd.DataFrame) -> dict:
        # Encode categorical feature (keyword_type)
        df[self.cat_col] = self.encoder.fit_transform(df[[self.cat_col]])
        
        enc_path = self.model_save_path / "strategic_encoder.pkl"
        joblib.dump(self.encoder, enc_path)
        logger.info(f"Saved OrdinalEncoder to {enc_path}")

        # TEMPORAL SPLIT: train = <= 2024, test = == 2025
        train_df = df[df['year'] <= 2024].copy()
        test_df = df[df['year'] == 2025].copy()
        
        logger.info(f"Temporal Split shapes => Train: {train_df.shape}, Test: {test_df.shape}")

        X_train = train_df[self.feature_cols]
        y_train_prim = train_df[self.target_primary]
        y_train_sec = train_df[self.target_secondary]
        
        X_test = test_df[self.feature_cols]
        y_test_prim = test_df[self.target_primary]
        y_test_sec = test_df[self.target_secondary]

        # Encode priority_tier labels for classifier
        y_train_sec_encoded = self.tier_label_encoder.fit_transform(y_train_sec)
        if not test_df.empty:
            y_test_sec_encoded = self.tier_label_encoder.transform(y_test_sec)
        else:
            y_test_sec_encoded = y_test_sec
        
        tier_enc_path = self.model_save_path / "strategic_tier_encoder.pkl"
        joblib.dump(self.tier_label_encoder, tier_enc_path)
        logger.info(f"Saved LabelEncoder for priority_tier to {tier_enc_path}")

        # Standard Scale features because Ridge requires scale
        X_train_scaled = pd.DataFrame(self.scaler.fit_transform(X_train), columns=X_train.columns)
        
        if not X_test.empty:
            X_test_scaled = pd.DataFrame(self.scaler.transform(X_test), columns=X_test.columns)
        else:
            X_test_scaled = X_test

        scaler_path = self.model_save_path / "strategic_scaler.pkl"
        joblib.dump(self.scaler, scaler_path)
        
        return {
            'train': (X_train_scaled, y_train_prim, y_train_sec_encoded),
            'test': (X_test_scaled, y_test_prim, y_test_sec_encoded)
        }

    def train(self, data_splits: dict, y=None) -> tuple:
        X_train, y_train_prim, y_train_sec_encoded = data_splits['train']
        
        # 1. Train Ridge regression
        logger.info("Training primary Ridge Regressor for strategic_score...")
        ridge_model = Ridge(alpha=2.0)
        ridge_model.fit(X_train, y_train_prim)
        
        # 2. Train XGBRegressor
        logger.info("Training secondary XGBRegressor for strategic_score...")
        xgb_model = XGBRegressor(
            n_estimators=500,
            max_depth=5,
            learning_rate=0.03,
            subsample=0.8,
            colsample_bytree=0.8,
            alpha=0.2,
            reg_lambda=1.5,
            min_child_weight=8,
            objective='reg:squarederror',
            random_state=42
        )
        xgb_model.fit(X_train, y_train_prim, verbose=False)
        
        # 4. Train XGBClassifier for priority tier
        logger.info("Training XGBClassifier for priority_tier...")
        tier_model = XGBClassifier(
            n_estimators=300, 
            max_depth=4, 
            learning_rate=0.05,
            subsample=0.8, 
            colsample_bytree=0.8, 
            use_label_encoder=False,
            eval_metric="mlogloss",
            random_state=42
        )
        tier_model.fit(X_train, y_train_sec_encoded)
        
        return ridge_model, xgb_model, tier_model

    def _precision_at_k(self, y_true, y_pred, k=3):
        """Are the top-k predictions actually the best opportunities?"""
        if len(y_true) < k:
            return 0.0
            
        # Get indices of top k predictions
        top_k_pred_idx = np.argsort(y_pred)[-k:][::-1]
        
        # Get indices of actual top k true values
        top_k_true_idx = np.argsort(y_true)[-k:][::-1]
        
        # How many predicted top-k are actually in the true top-k?
        hits = len(set(top_k_pred_idx).intersection(set(top_k_true_idx)))
        return hits / k

    def evaluate(self, models: tuple, data_splits: dict, y=None) -> dict:
        X_test, y_test_prim, y_test_sec_encoded = data_splits['test']
        ridge_model, xgb_model, tier_model = models
        
        if X_test.empty:
            logger.warning("Empty Test dataset found, skipping evaluate().")
            return self.metadata
            
        # strategic_score scoring
        ridge_preds = ridge_model.predict(X_test)
        xgb_preds = xgb_model.predict(X_test)
        
        ridge_spearman, _ = spearmanr(y_test_prim, ridge_preds)
        xgb_spearman, _ = spearmanr(y_test_prim, xgb_preds)
        
        logger.info(f"Ridge Spearman: {ridge_spearman:.4f} | XGB Spearman: {xgb_spearman:.4f}")
        
        winning_model_name = "ridge" if ridge_spearman >= xgb_spearman else "xgb"
        winning_model = ridge_model if winning_model_name == "ridge" else xgb_model
        winning_preds = ridge_preds if winning_model_name == "ridge" else xgb_preds
        best_spearman = max(ridge_spearman, xgb_spearman)
        
        logger.info(f"Winning model for strategic_score: {winning_model_name} (Spearman={best_spearman:.4f})")
        
        # Metrics: NDCG@5 and Precision@3
        # ndcg_score expects array of shape (n_samples, n_labels), so we expand nested dimension
        try:
            ndcg_5 = ndcg_score([y_test_prim.values], [winning_preds], k=5)
        except Exception as e:
            logger.warning(f"NDCG calculation failed (maybe not enough labels): {e}")
            ndcg_5 = 0.0
            
        prec_3 = self._precision_at_k(y_test_prim.values, winning_preds, k=3)
        
        logger.info(f"NDCG@5: {ndcg_5:.4f}")
        logger.info(f"Precision@3: {prec_3:.4f}")

        # 6. Evaluate Ridge Coefficients
        coefs = pd.DataFrame({
            'Feature': self.feature_cols,
            'Coefficient': ridge_model.coef_
        })
        
        # Business logic checks against coefficients
        july_coef = coefs[coefs['Feature'] == 'is_july_blind_spot']['Coefficient'].values[0]
        june_coef = coefs[coefs['Feature'] == 'is_june_silence']['Coefficient'].values[0]
        pred_coef = coefs[coefs['Feature'] == 'comp_predictability']['Coefficient'].values[0]
        
        logger.info("\n--- Ridge Coefficient Business Logic Check ---")
        logger.info(f"is_july_blind_spot: {july_coef:.4f} (Expected POSITIVE)")
        logger.info(f"is_june_silence: {june_coef:.4f} (Expected POSITIVE)")
        logger.info(f"comp_predictability: {pred_coef:.4f} (Expected NEGATIVE or SMALL)")
        
        # Report failures clearly
        if july_coef < 0.1 or june_coef < 0.1 or pred_coef > 0.5:
            logger.warning("WARNING: Ridge model coefficients do not align with business expectations. "
                           "The model may be overfitted on noise.")
        else:
            logger.info("SUCCESS: Ridge coefficients strongly align with stated business logic.")

        self.metadata = {
            "winning_model": winning_model_name,
            "spearman_correlation": float(best_spearman),
            "ndcg_at_5": float(ndcg_5),
            "precision_at_3": float(prec_3),
            "ridge_coefs": {
                "july_blind_spot": float(july_coef),
                "june_silence": float(june_coef),
                "predictability": float(pred_coef)
            }
        }
        
        # Save output so `save` can grab right model
        self.winning_model = winning_model
        self.tier_model = tier_model
        
        return self.metadata

    def save(self, models: tuple):
        # 7. Save outputs
        main_path = self.model_save_path / f"{self.model_name}.pkl"
        tier_path = self.model_save_path / "strategic_tier_classifier.pkl"
        
        joblib.dump(self.winning_model, main_path)
        logger.info(f"Saved winning ({self.metadata.get('winning_model', 'unknown')}) scorer to {main_path}")
        
        joblib.dump(self.tier_model, tier_path)
        logger.info(f"Saved tier XGBClassifier to {tier_path}")
        
        meta_path = self.model_save_path / "strategic_metadata.json"
        with open(meta_path, "w") as f:
            json.dump(self.metadata, f, indent=4)
        logger.info(f"Saved strategic metadata to {meta_path}")

    def run(self):
        logger.info(f"Starting pipeline for {self.model_name}")
        data = self.load_data()
        
        data_splits = self.preprocess(data)
        models = self.train(data_splits)
        
        metrics = self.evaluate(models, data_splits)
        self._log_metrics(metrics)
        
        self.save(models)
        logger.info(f"Pipeline complete for {self.model_name}.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    settings = get_settings()
    
    training_data_dir = Path(settings.training_data_dir)
    _HERE    = os.path.dirname(os.path.abspath(__file__))
    _BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    OUT = os.path.join(_BACKEND, 'data', 'models')
    os.makedirs(OUT, exist_ok=True)
    
    csv_file = training_data_dir / "06_strategic_score_train.csv"
    
    trainer = StrategicTrainer(
        data_path=str(csv_file),
        model_save_path=OUT,
        model_name="strategic_scorer"
    )
    
    trainer.run()
