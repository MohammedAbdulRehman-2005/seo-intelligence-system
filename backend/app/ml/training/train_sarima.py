import json
import logging
import os
import threading
import time
from pathlib import Path

import pandas as pd
import numpy as np
import joblib

from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import acorr_ljungbox
from sklearn.metrics import mean_squared_error, mean_absolute_error
from pmdarima.arima import auto_arima

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)


class SARIMATrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "sarima_validator"):
        super().__init__(data_path, model_save_path, model_name)
        self.exog_cols = [
            'log_combined', 'sin_annual', 'cos_annual', 
            'sin_semi', 'is_peak_window', 'is_silence_window'
        ]
        self.target_col = 'total_competitor_snaps'
        self.metadata = {}

    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        
        df = pd.read_csv(self.data_path)
        # 1. Parse date, set as index, sort ascending
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        df.set_index('date', inplace=True)
        return df

    def preprocess(self, df: pd.DataFrame) -> dict:
        # Reset index temporarily to use the base class temporal split which relies on a column
        df_reset = df.reset_index()
        
        # 2. TEMPORAL SPLIT: Train <= 2023, Val == 2024, Test > 2024 (2025)
        train_df, val_df, test_df = self.get_temporal_split(df_reset, 'date', 2023)
        
        # Set index back
        train_df.set_index('date', inplace=True)
        val_df.set_index('date', inplace=True)
        test_df.set_index('date', inplace=True)
        
        # 3. Check stationarity with ADF test
        # We need to drop NA just in case there are missing target values
        clean_target = train_df[self.target_col].dropna()
        adf_result = adfuller(clean_target)
        p_value = adf_result[1]
        
        logger.info(f"ADF Test p-value: {p_value:.4f}")
        
        d_val = None
        if p_value > 0.05:
            logger.info("Series is non-stationary (p > 0.05). Applying first differencing (d=1).")
            d_val = 1
        else:
            logger.info("Series is stationary. Will let auto_arima decide d or use d=0.")
            
        self.metadata['adf_p_value'] = p_value
        self.metadata['forced_d'] = d_val
        
        return {
            'train': train_df,
            'val': val_df,
            'test': test_df,
            'd_val': d_val
        }

    def train(self, data_dict: dict, y=None) -> object:
        train_df = data_dict['train']
        d_val = data_dict['d_val']
        
        y_train = train_df[self.target_col]
        X_train = train_df[self.exog_cols]
        
        # Set up a background thread to log progress every 10 seconds since SARIMA takes minutes
        training_active = True
        
        def progress_logger():
            elapsed = 0
            while training_active:
                time.sleep(10)
                if training_active:
                    elapsed += 10
                    logger.info(f"SARIMA training in progress... {elapsed} seconds elapsed.")
                    
        t = threading.Thread(target=progress_logger)
        t.start()
        
        try:
            logger.info("Starting auto_arima validation model training...")
            
            # 4. Use pmdarima auto_arima to find best order
            # Setting common parameters per requirements
            model_args = dict(
                X=X_train,
                seasonal=True, m=12,
                max_p=3, max_q=3, max_P=2, max_Q=2, max_D=1,
                information_criterion='aic',
                stepwise=True, suppress_warnings=True
            )
            
            if d_val is not None:
                model_args['d'] = d_val
            else:
                model_args['max_d'] = 2
                
            model = auto_arima(y_train, **model_args)
            
            # Note: auto_arima automatically fits the best model on the provided full training set
            # so standard step "5. Refit final model with found order on full train set" is already complete.
            
            # Safe tuple extraction for pmdarima older/newer versions formatting tuples vs dicts
            order = getattr(model, 'order', None)
            seasonal_order = getattr(model, 'seasonal_order', None)
            
            logger.info(f"auto_arima completed. Best order: {order}, seasonal_order: {seasonal_order}")
            
            # Safely serialize tuples into JSON format (lists)
            self.metadata['best_order'] = list(order) if order else None
            self.metadata['best_seasonal_order'] = list(seasonal_order) if seasonal_order else None
            
        finally:
            training_active = False
            t.join()
        
        return model

    def evaluate(self, model, data_dict: dict, y=None) -> dict:
        val_df = data_dict['val']
        
        if val_df.empty:
            logger.warning("Validation set is empty, skipping evaluation.")
            return self.metadata
            
        y_val = val_df[self.target_col]
        X_val = val_df[self.exog_cols]
        
        # 6. Generate predictions on val set
        n_periods = len(y_val)
        forecast = model.predict(n_periods=n_periods, X=X_val)
        
        # 7. Calculate RMSE and MAE on val set
        rmse = np.sqrt(mean_squared_error(y_val, forecast))
        mae = mean_absolute_error(y_val, forecast)
        
        logger.info(f"Validation RMSE: {rmse:.4f}, MAE: {mae:.4f}")
        
        # 9. Run Ljung-Box test on residuals
        residuals = model.resid()
        
        # acorr_ljungbox returns a DataFrame in newer statsmodels, or tuple in older.
        lb_test = acorr_ljungbox(residuals, lags=[10], return_df=True)
        lb_pvalue = lb_test['lb_pvalue'].iloc[0] if 'lb_pvalue' in lb_test.columns else lb_test.iloc[0, 1]
        
        logger.info(f"Ljung-Box test p-value: {lb_pvalue:.4f}")
        
        self.metadata['rmse'] = float(rmse)
        self.metadata['mae'] = float(mae)
        self.metadata['ljung_box_p_value'] = float(lb_pvalue)
        
        return self.metadata

    def save(self, model):
        # 10. Save fitted model
        save_path = self.model_save_path / f"{self.model_name}.pkl"
        joblib.dump(model, save_path)
        logger.info(f"Saved SARIMAX model to {save_path}")
        
        # 11. Save metadata
        meta_path = self.model_save_path / "sarima_metadata.json"
        with open(meta_path, 'w') as f:
            json.dump(self.metadata, f, indent=4)
        logger.info(f"Saved sarima metadata to {meta_path}")

    def run(self):
        """
        Manually override run to handle the dictionary return pattern from preprocess
        instead of unpacking raw tuple data splits directly.
        """
        logger.info(f"Starting pipeline for {self.model_name}")
        
        logger.info("1. Loading Data...")
        data = self.load_data()
        
        logger.info("2. Preprocessing & Temporal Splitting...")
        data_dict = self.preprocess(data)
        
        logger.info("3. Training Model...")
        model = self.train(data_dict)
        
        logger.info("4. Evaluating Model...")
        metrics = self.evaluate(model, data_dict)
        self._log_metrics(metrics)
        
        logger.info("5. Saving Model...")
        self.save(model)
        
        logger.info(f"Pipeline complete for {self.model_name}.")


if __name__ == "__main__":
    # Setup standard framework logging formats handling progress outputs properly
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    settings = get_settings()
    
    training_data_dir = Path(settings.training_data_dir)
    _HERE    = os.path.dirname(os.path.abspath(__file__))
    _BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    OUT = os.path.join(_BACKEND, 'data', 'models')
    os.makedirs(OUT, exist_ok=True)
    
    csv_file = training_data_dir / "02_sarima_validation_series.csv"
    
    trainer = SARIMATrainer(
        data_path=str(csv_file),
        model_save_path=OUT
    )
    
    trainer.run()
