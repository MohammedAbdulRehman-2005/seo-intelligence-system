import json
import logging
import os
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

from xgboost import XGBRegressor, XGBClassifier
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.metrics import mean_squared_error, roc_auc_score
from sklearn.calibration import CalibratedClassifierCV, calibration_curve

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)

class ProbabilityTrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "probability_scorer"):
        super().__init__(data_path, model_save_path, model_name)
        
        self.target_col_cont = "update_probability"
        self.target_col_bin = "will_update_binary"
        
        self.feature_cols = [
            "competitor_id", "year", "month", "quarter",
            "keyword_type", "keyword_avg_volume", "keyword_seasonal_volume", "is_uncontested", "is_surge_keyword",
            "ts_trend", "tg_trend", "combined_trend", "trend_velocity", "trend_above_march_trigger",
            "trend_above_peak", "trend_yoy_pct",
            "months_to_may", "months_to_july", "is_march_trigger", "is_exam_peak", "is_counselling_peak",
            "is_june_silence", "is_july_blind_spot", "is_april_silence",
            "word_count", "table_count", "link_count", "faq_schema", "has_lastmod",
            "days_since_last_update", "actual_snaps_this_month", "pattern_repetitions", "url_mismatch",
            "log_combined", "sin_annual", "cos_annual", "comp_predictability"
        ]
        
        self.cat_col = "keyword_type"
        self.cat_categories = [['exam', 'admit_card', 'mock_test', 'result', 'counselling']]
        
        self.ordinal_enc = OrdinalEncoder(categories=self.cat_categories, handle_unknown='use_encoded_value', unknown_value=-1)
        self.scaler = StandardScaler()
        
        self.regressor = None
        self.calibrated_classifier = None
        self.metadata = {}

    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        df = pd.read_csv(self.data_path)
        return df

    def preprocess(self, df: pd.DataFrame) -> dict:
        # Encode categorical features
        df[self.cat_col] = self.ordinal_enc.fit_transform(df[[self.cat_col]])
        
        # TEMPORAL SPLIT
        train_df = df[df['year'] <= 2024].copy()
        val_df = df[df['year'] == 2025].copy()
        test_df = df[df['year'] == 2026].copy()
        
        logger.info(f"Temporal Split shapes => Train: {train_df.shape}, Val: {val_df.shape}, Test: {test_df.shape}")

        X_train, y_train_cont, y_train_bin = train_df[self.feature_cols], train_df[self.target_col_cont], train_df[self.target_col_bin]
        X_val, y_val_cont, y_val_bin = val_df[self.feature_cols], val_df[self.target_col_cont], val_df[self.target_col_bin]
        X_test, y_test_cont, y_test_bin = test_df[self.feature_cols], test_df[self.target_col_cont], test_df[self.target_col_bin]

        # Drop the categorical col from scaling logic, just keep numerical to scale
        numeric_cols = [c for c in self.feature_cols if c != self.cat_col]
        
        # Scale numeric features
        X_train.loc[:, numeric_cols] = self.scaler.fit_transform(X_train[numeric_cols])
        X_val.loc[:, numeric_cols] = self.scaler.transform(X_val[numeric_cols])
        
        if not X_test.empty:
            X_test.loc[:, numeric_cols] = self.scaler.transform(X_test[numeric_cols])
            
        # Save Scaler and Encoder
        scaler_path = self.model_save_path / "probability_scaler.pkl"
        joblib.dump(self.scaler, scaler_path)
        logger.info(f"Saved numeric scaler to {scaler_path}")
        
        return {
            'train': (X_train, y_train_cont, y_train_bin),
            'val': (X_val, y_val_cont, y_val_bin),
            'test': (X_test, y_test_cont, y_test_bin)
        }

    def train(self, data_splits: dict, y=None) -> tuple:
        X_train, y_train_cont, y_train_bin = data_splits['train']
        X_val, y_val_cont, y_val_bin = data_splits['val']
        
        logger.info("Training Continuous XGBRegressor...")
        self.regressor = XGBRegressor(
            n_estimators=800,
            max_depth=5,
            learning_rate=0.03,
            subsample=0.8,
            colsample_bytree=0.8,
            alpha=0.1,
            reg_lambda=1.0,
            min_child_weight=10,
            early_stopping_rounds=50,
            eval_metric='rmse',
            random_state=42
        )
        
        self.regressor.fit(
            X_train, y_train_cont,
            eval_set=[(X_val, y_val_cont)],
            verbose=False
        )
        
        logger.info("Training Binary XGBClassifier for Isotonic Calibration...")
        # Train binary classifier version
        base_clf = XGBClassifier(
            n_estimators=800,
            max_depth=5,
            learning_rate=0.03,
            subsample=0.8,
            colsample_bytree=0.8,
            alpha=0.1,
            reg_lambda=1.0,
            min_child_weight=10,
            early_stopping_rounds=50,
            eval_metric='auc',
            use_label_encoder=False,
            random_state=42
        )
        
        # Pre-fit on train so Calibration CV can isotonic it globally
        # (Using 'isotonic' with prefit requires independent holdout, so we pass cv='prefit' but validate on X_val)
        base_clf.fit(X_train, y_train_bin, eval_set=[(X_val, y_val_bin)], verbose=False)
        
        self.calibrated_classifier = CalibratedClassifierCV(
            estimator=base_clf, 
            method='isotonic', 
            cv='prefit'
        )
        
        # Fit calibration exclusively on the validation set to learn real output probability shapes
        self.calibrated_classifier.fit(X_val, y_val_bin)
        
        return self.regressor, self.calibrated_classifier

    def evaluate(self, models: tuple, data_splits: dict, y=None) -> dict:
        (X_val, y_val_cont, y_val_bin) = data_splits['val']
        (X_test, y_test_cont, y_test_bin) = data_splits['test']
        
        reg_model, cal_model = models
        
        # RMSE evaluation
        val_preds_cont = reg_model.predict(X_val)
        val_rmse = np.sqrt(mean_squared_error(y_val_cont, val_preds_cont))
        logger.info(f"Validation RMSE (Continuous): {val_rmse:.4f}")
        
        test_rmse = None
        if not X_test.empty:
            test_preds_cont = reg_model.predict(X_test)
            test_rmse = np.sqrt(mean_squared_error(y_test_cont, test_preds_cont))
            logger.info(f"Test RMSE (Continuous): {test_rmse:.4f}")
            
        # AUC-ROC evaluation from calibrated binary classifier
        val_preds_proba = cal_model.predict_proba(X_val)[:, 1]
        val_auc = roc_auc_score(y_val_bin, val_preds_proba)
        logger.info(f"Validation AUC-ROC (Binary): {val_auc:.4f}")

        # Bin predictions into 10 buckets for calibration plot data
        fraction_of_positives, mean_predicted_value = calibration_curve(
            y_val_bin, val_preds_proba, n_bins=10, strategy='uniform'
        )
        
        calibration_data = {
            "mean_predicted_probabilities": mean_predicted_value.tolist(),
            "fraction_of_positives": fraction_of_positives.tolist()
        }
        
        cal_path = self.model_save_path / "probability_calibration.json"
        with open(cal_path, "w") as f:
            json.dump(calibration_data, f, indent=4)
        logger.info(f"Saved calibration JSON mapping to {cal_path}")
        
        # Business logic checks
        july_idx = X_val[X_val['is_july_blind_spot'] == 1].index
        june_idx = X_val[X_val['is_june_silence'] == 1].index
        
        if len(july_idx) > 0:
            avg_july_prob = val_preds_proba[july_idx].mean()
            logger.info(f"BUSINESS LOGIC CHECK: July (Careers360) Blind Spot Avg Prob = {avg_july_prob:.4f}")
            
        if len(june_idx) > 0:
            avg_june_prob = val_preds_proba[june_idx].mean()
            logger.info(f"BUSINESS LOGIC CHECK: June (Shiksha) Silence Avg Prob = {avg_june_prob:.4f}")

        self.metadata = {
            "validation_rmse": float(val_rmse),
            "test_rmse": float(test_rmse) if test_rmse is not None else None,
            "validation_auc_roc": float(val_auc)
        }
        
        return self.metadata

    def save(self, models: tuple):
        reg_model, cal_model = models
        
        # 4. Save classifier
        clf_save_path = self.model_save_path / "probability_calibrated_classifier.pkl"
        joblib.dump(cal_model, clf_save_path)
        logger.info(f"Saved Probability Classifier to {clf_save_path}")
        
        # 5. Save regressor
        reg_save_path = self.model_save_path / f"{self.model_name}.pkl"
        joblib.dump(reg_model, reg_save_path)
        logger.info(f"Saved Probability Regressor to {reg_save_path}")
        
        # 6. Save metadata
        meta_path = self.model_save_path / "probability_metadata.json"
        with open(meta_path, 'w') as f:
            json.dump(self.metadata, f, indent=4)
        logger.info(f"Saved probability metadata to {meta_path}")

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
    
    csv_file = training_data_dir / "04_probability_scoring_train.csv"
    
    trainer = ProbabilityTrainer(
        data_path=str(csv_file),
        model_save_path=OUT,
        model_name="probability_scorer"
    )
    
    trainer.run()
