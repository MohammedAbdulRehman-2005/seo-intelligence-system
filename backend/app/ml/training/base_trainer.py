import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple
import pandas as pd

logger = logging.getLogger(__name__)

class BaseTrainer(ABC):
    def __init__(self, data_path: str, model_save_path: str, model_name: str):
        self.data_path = Path(data_path)
        self.model_save_path = Path(model_save_path)
        self.model_name = model_name
        
        # Ensure save directory exists
        self.model_save_path.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def load_data(self):
        pass

    @abstractmethod
    def preprocess(self, data):
        pass

    @abstractmethod
    def train(self, X_train, y_train):
        pass

    @abstractmethod
    def evaluate(self, model, X_test, y_test) -> dict:
        pass

    @abstractmethod
    def save(self, model):
        pass

    def _log_metrics(self, metrics: dict):
        # Print metrics
        logger.info(f"Metrics for {self.model_name}: {metrics}")
        
        # Write to JSON file
        metrics_file = self.model_save_path / f"{self.model_name}_metrics.json"
        with open(metrics_file, "w") as f:
            json.dump(metrics, f, indent=4)
        
        logger.info(f"Saved metrics to {metrics_file}")

    def get_temporal_split(self, df: pd.DataFrame, date_col: str, train_cutoff_year: int) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Splits data strictly by year to prevent data leakage in time-series models.
        NEVER use random_state split for time-series data!
        
        Rules:
        train: year <= train_cutoff_year
        val: year == train_cutoff_year + 1
        test: year > train_cutoff_year + 1
        """
        # Ensure date_col is datetime type
        df[date_col] = pd.to_datetime(df[date_col])
        
        train_df = df[df[date_col].dt.year <= train_cutoff_year].copy()
        val_df = df[df[date_col].dt.year == (train_cutoff_year + 1)].copy()
        test_df = df[df[date_col].dt.year > (train_cutoff_year + 1)].copy()
        
        return train_df, val_df, test_df

    def run(self):
        logger.info(f"Starting pipeline for {self.model_name}")
        
        logger.info("1. Loading Data...")
        data = self.load_data()
        
        logger.info("2. Preprocessing...")
        train_data, val_data, test_data = self.preprocess(data)
        
        logger.info("3. Training Model...")
        # Unpacking depends on implementation, passing raw data chunks here as convention 
        # Typically the child class overrides train appropriately
        model = self.train(train_data['X'], train_data['y'])
        
        logger.info("4. Evaluating Model...")
        metrics = self.evaluate(model, val_data['X'], val_data['y'])
        self._log_metrics(metrics)
        
        logger.info("5. Saving Model...")
        self.save(model)
        
        logger.info(f"Pipeline complete for {self.model_name}.")
        return model
