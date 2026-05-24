import json
import logging
import os
from pathlib import Path

import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OrdinalEncoder
from sklearn.metrics import mean_squared_error, mean_absolute_percentage_error
from xgboost import XGBRegressor

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)

class RevenueTrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "revenue_forecaster"):
        super().__init__(data_path, model_save_path, model_name)
        
        self.target_primary = "revenue_index"
        self.target_secondary = "opportunity_revenue_index"
        
        self.feature_cols = [
            "year", "month", "quarter", "page_type", "content_intent",
            "ts_trend", "tg_trend", "combined_trend", "trend_velocity",
            "seasonal_multiplier", "cpm_seasonal_index", "intent_cpm_index",
            "keyword_base_volume", "estimated_impressions", "estimated_clicks",
            "base_ctr", "intent_score", "content_gap_score",
            "is_uncontested", "is_peak_month", "months_to_may", "months_to_july",
            "is_july_blind_spot", "is_june_silence",
            "log_combined", "sin_annual", "cos_annual"
        ]
        
        self.cat_cols = ["page_type", "content_intent"]
        
        # We don't necessarily know the exact unique classes ahead of time for these
        # If unknown categories appear, encode them as -1 or standard fallback
        self.encoder = OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1)
        
        self.metadata = {"per_page_type_rmse_revenue": {}, "per_page_type_rmse_opportunity": {}}
        self.models = {}

    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        df = pd.read_csv(self.data_path)
        return df

    def preprocess(self, df: pd.DataFrame) -> dict:
        # 1. LOG-TRANSFORM targets (using float conversion for safety against dtype issues)
        df['y_primary_log'] = np.log1p(df[self.target_primary].astype(float))
        df['y_secondary_log'] = np.log1p(df[self.target_secondary].astype(float))
        
        # Categorical Encoding
        df[self.cat_cols] = self.encoder.fit_transform(df[self.cat_cols])
        
        enc_path = self.model_save_path / "revenue_encoders.pkl"
        joblib.dump(self.encoder, enc_path)
        logger.info(f"Saved OrdinalEncoder to {enc_path}")

        # TEMPORAL SPLIT for final eval: train: year <= 2023, test: year >= 2024
        train_df = df[df['year'] <= 2023].copy()
        test_df = df[df['year'] >= 2024].copy()
        
        logger.info(f"Split shapes: Train: {train_df.shape}, Test: {test_df.shape}")

        return {
            'train_df': train_df,
            'test_df': test_df
        }

    def _train_single_model(self, X_train, y_train_log, groups, target_name):
        logger.info(f"Training XGBRegressor for {target_name} using GroupKFold(5)...")
        
        # Determine index of "seasonal_multiplier" to apply monotone constraint
        feat_idx = self.feature_cols.index("seasonal_multiplier")
        # Initialize constraint tuple with 0s (no constraint)
        monotone_constraints = [0] * len(self.feature_cols)
        # Apply strict monotonic increasing (1) for seasonal_multiplier
        monotone_constraints[feat_idx] = 1 
        
        # Base setup parameters
        model_params = {
            'n_estimators': 500,
            'max_depth': 5,
            'learning_rate': 0.03,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'alpha': 0.2,
            'reg_lambda': 1.5,
            'min_child_weight': 8,
            'objective': 'reg:squarederror',
            'random_state': 42,
            # XGBoost accepts constraints as tuple of ints mapping correctly across 
            'monotone_constraints': tuple(monotone_constraints)
        }
        
        # GroupKFold configuration
        gkf = GroupKFold(n_splits=5)
        
        # We will train the final model on entire training set, 
        # but log out constraints on CV score dynamically as validation tracking
        cv_scores_rmse = []
        for train_idx, val_idx in gkf.split(X_train, y_train_log, groups):
            X_fold_train, X_fold_val = X_train.iloc[train_idx], X_train.iloc[val_idx]
            y_fold_train, y_fold_val = y_train_log.iloc[train_idx], y_train_log.iloc[val_idx]
            
            fold_model = XGBRegressor(**model_params)
            
            # Use early_stopping to optimize
            fold_model.fit(
                X_fold_train, y_fold_train,
                eval_set=[(X_fold_val, y_fold_val)],
                verbose=False
            )
            
            val_preds_log = fold_model.predict(X_fold_val)
            # Transform back immediately for genuine evaluation mapping
            val_preds = np.expm1(val_preds_log)
            # Compare to true raw validation target
            y_fold_val_true = np.expm1(y_fold_val)
            
            rmse = np.sqrt(mean_squared_error(y_fold_val_true, val_preds))
            cv_scores_rmse.append(rmse)
        
        logger.info(f"{target_name} Average CV RMSE (Raw Scale): {np.mean(cv_scores_rmse):.4f}")
        
        # Train final persistent model heavily on entire train block
        final_model = XGBRegressor(**model_params)
        final_model.fit(X_train, y_train_log, verbose=False)
        return final_model

    def train(self, data_dict: dict, y=None) -> dict:
        train_df = data_dict['train_df']
        
        X_train = train_df[self.feature_cols]
        y_train_primary_log = train_df['y_primary_log']
        y_train_secondary_log = train_df['y_secondary_log']
        
        # Group by mapped integer index corresponding to 'page_type'
        groups = train_df['page_type']
        
        primary_model = self._train_single_model(X_train, y_train_primary_log, groups, "Primary Revenue")
        opportunity_model = self._train_single_model(X_train, y_train_secondary_log, groups, "Opportunity Revenue")
        
        self.models = {
            self.target_primary: primary_model,
            self.target_secondary: opportunity_model
        }
        
        return self.models

    def evaluate(self, models: dict, data_dict: dict, y=None) -> dict:
        test_df = data_dict['test_df']
        if test_df.empty:
            logger.warning("Empty Test dataset found, skipping evaluate().")
            return self.metadata
            
        X_test = test_df[self.feature_cols]
        
        primary_model = models[self.target_primary]
        secondary_model = models[self.target_secondary]
        
        # 1. Predictions Log Space -> Real Space
        test_df['y_pred_primary'] = np.expm1(primary_model.predict(X_test))
        test_df['y_pred_secondary'] = np.expm1(secondary_model.predict(X_test))
        
        # Since 'page_type' is encoded, let's reverse lookup locally using encoder's state
        # (Inverse transform needs exact shape matching inputs, so we subset)
        dummy_cat_df = pd.DataFrame({'page_type': test_df['page_type'], 'content_intent': test_df['content_intent']})
        decoded_cats = self.encoder.inverse_transform(dummy_cat_df)
        test_df['decoded_page_type'] = decoded_cats[:, 0]
        
        # 6. Evaluate per page_type
        for pt in test_df['decoded_page_type'].unique():
            pt_subset = test_df[test_df['decoded_page_type'] == pt]
            
            # Primary mapping
            pt_rmse_prim = np.sqrt(mean_squared_error(pt_subset[self.target_primary], pt_subset['y_pred_primary']))
            pt_mape_prim = mean_absolute_percentage_error(pt_subset[self.target_primary], pt_subset['y_pred_primary'])
            
            self.metadata["per_page_type_rmse_revenue"][str(pt)] = {
                "rmse": float(pt_rmse_prim), 
                "mape": float(pt_mape_prim)
            }
            
            # Secondary mapping
            pt_rmse_sec = np.sqrt(mean_squared_error(pt_subset[self.target_secondary], pt_subset['y_pred_secondary']))
            pt_mape_sec = mean_absolute_percentage_error(pt_subset[self.target_secondary], pt_subset['y_pred_secondary'])
            
            self.metadata["per_page_type_rmse_opportunity"][str(pt)] = {
                "rmse": float(pt_rmse_sec),
                "mape": float(pt_mape_sec)
            }
            
            logger.info(f"PageType '{pt}' Primary RMSE: {pt_rmse_prim:.4f}")
            logger.info(f"PageType '{pt}' Opportunity RMSE: {pt_rmse_sec:.4f}")
            
        overall_prim_rmse = np.sqrt(mean_squared_error(test_df[self.target_primary], test_df['y_pred_primary']))
        self.metadata['overall_rmse_revenue'] = float(overall_prim_rmse)
        
        return self.metadata

    def save(self, models: dict):
        prim_path = self.model_save_path / f"{self.model_name}.pkl"
        sec_path = self.model_save_path / "opportunity_forecaster.pkl"
        
        joblib.dump(models[self.target_primary], prim_path)
        logger.info(f"Saved primary forecaster to {prim_path}")
        
        joblib.dump(models[self.target_secondary], sec_path)
        logger.info(f"Saved opportunity forecaster to {sec_path}")
        
        meta_path = self.model_save_path / "revenue_metadata.json"
        with open(meta_path, "w") as f:
            json.dump(self.metadata, f, indent=4)
        logger.info(f"Saved revenue training metadata to {meta_path}")

    def run(self):
        logger.info(f"Starting pipeline for {self.model_name}")
        data = self.load_data()
        
        data_dict = self.preprocess(data)
        models = self.train(data_dict)
        
        metrics = self.evaluate(models, data_dict)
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
    
    csv_file = training_data_dir / "05_revenue_forecast_train.csv"
    
    trainer = RevenueTrainer(
        data_path=str(csv_file),
        model_save_path=OUT,
        model_name="revenue_forecaster"
    )
    
    trainer.run()
