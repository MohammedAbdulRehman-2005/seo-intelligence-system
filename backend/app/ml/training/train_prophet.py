import json
import logging
import os
from pathlib import Path
import pandas as pd
from prophet import Prophet
from sklearn.metrics import mean_absolute_error
import joblib

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)

class ProphetTrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "prophet_timeline"):
        super().__init__(data_path, model_save_path, model_name)
        # Store individual competitor models
        self.competitor_models = {}
        # Keep track of combined scores
        self.combined_metadata = {}
        self.competitors_to_train = ["careers360.com", "shiksha.com", "collegedunia.com", "testbook.com"]
        
    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        df = pd.read_csv(self.data_path)
        return df

    def preprocess(self, df: pd.DataFrame) -> dict:
        # Dictionary holding split data for each competitor
        comp_splits = {}
        
        for comp in self.competitors_to_train:
            comp_df = df[df['competitor'] == comp].copy()
            # Rename for Prophet
            # The problem context implies ds and y exist already, but verify format.
            comp_df['ds'] = pd.to_datetime(comp_df['ds'])
            
            # Use BaseTrainer temporal split
            train_df, val_df, test_df = self.get_temporal_split(comp_df, 'ds', 2023)
            comp_splits[comp] = {
                'X_train': train_df, 
                'y_train': train_df['y'], # Not strictly used natively by Prophet fit(df) but passed matching signature via dict wrapper
                'X_val': val_df,
                'y_val': val_df['y'],
                'X_test': test_df,
                'y_test': test_df['y']
            }
            
        return comp_splits

    def train(self, X_train: dict, y_train=None) -> dict:
        """
        Train a separate Prophet model for each competitor. 
        Note: X_train here is the comp_splits dictionary returned from preprocess.
        """
        trained_models = {}
        
        for comp, splits in X_train.items():
            train_df = splits['X_train']
            
            # Instantiate model per specifications
            model = Prophet(
                seasonality_mode="multiplicative",
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10,
                yearly_seasonality=True,
                weekly_seasonality=False,
                daily_seasonality=False,
                changepoints=["2025-07-01"],
                stan_backend="pystan"
            )
            
            model.add_seasonality(name="semi_annual", period=182.5, fourier_order=3)
            
            # Add specified regressors
            regressors = [
                "ts_monthly", "tg_monthly", "trend_velocity", 
                "comp_july_blind_spot", "comp_june_silence", "comp_march_trigger"
            ]
            for reg in regressors:
                model.add_regressor(reg)
                
            logger.info(f"Fitting Prophet model for {comp}...")
            model.fit(train_df)
            trained_models[comp] = model
            
        return trained_models

    def evaluate(self, models: dict, X_test: dict, y_test=None) -> dict:
        """
        Predicts on the validation set for each competitor and calculates MAE.
        X_test refers to the comp_splits struct to access 'X_val'.
        """
        metrics = {}
        for comp, model in models.items():
            val_df = X_test[comp]['X_val']
            
            # Only run prophet predict if we have validation data
            if not val_df.empty:
                forecast = model.predict(val_df)
                
                # Align dates for evaluation
                val_merged = val_df[['ds', 'y']].merge(forecast[['ds', 'yhat']], on='ds')
                mae = mean_absolute_error(val_merged['y'], val_merged['yhat'])
                
                metrics[comp] = {"mae": mae}
                logger.info(f"MAE for {comp}: {mae:.4f}")
            else:
                logger.warning(f"No validation data found for {comp} (2024 year split empty)")
                metrics[comp] = {"mae": None}
                
        # Overall metadata combined format
        self.combined_metadata = metrics
        return metrics

    def save(self, models: dict):
        """
        Saves individual models as joblib files and dumps combined metric scores.
        """
        for comp, model in models.items():
            save_path = self.model_save_path / f"prophet_{comp}.pkl"
            joblib.dump(model, save_path)
            logger.info(f"Saved {comp} model to {save_path}")
            
        metadata_path = self.model_save_path / f"prophet_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(self.combined_metadata, f, indent=4)
        logger.info(f"Saved combined metadata to {metadata_path}")
        
    def run(self):
        """
        Override the baseline run method. Prophet modifies typical ML signature logic 
        because we're creating an ensemble of 4 individual models from one dataset.
        """
        logger.info(f"Starting pipeline for ensemble {self.model_name}")
        
        data = self.load_data()
        comp_splits = self.preprocess(data)
        
        models = self.train(comp_splits)
        
        # We pass comp_splits into evaluate as X_test natively because we need to parse 
        # dictionary properties containing val_dfs uniquely within our override loop mapping
        metrics = self.evaluate(models, comp_splits)
        
        self.save(models)
        logger.info(f"Pipeline complete for {self.model_name}.")


if __name__ == "__main__":
    # Setup basic logging for standalone execution
    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    
    # Path setup configurations
    training_data_dir = Path(settings.training_data_dir)
    _HERE    = os.path.dirname(os.path.abspath(__file__))
    _BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    OUT = os.path.join(_BACKEND, 'data', 'models')
    os.makedirs(OUT, exist_ok=True)
    
    csv_file = training_data_dir / "01_prophet_timeseries_train.csv"
    
    trainer = ProphetTrainer(
        data_path=str(csv_file),
        model_save_path=OUT,
        model_name="prophet_timeline"
    )
    
    trainer.run()
