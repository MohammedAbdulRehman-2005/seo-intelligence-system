import json
import logging
import os
from pathlib import Path
import pandas as pd
import numpy as np
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline

from app.core.config import get_settings
from app.ml.training.base_trainer import BaseTrainer

logger = logging.getLogger(__name__)

class BehaviourTrainer(BaseTrainer):
    def __init__(self, data_path: str, model_save_path: str, model_name: str = "behaviour_classifier"):
        super().__init__(data_path, model_save_path, model_name)
        self.target_col = "update_type"
        self.feature_cols = [
            "competitor_id", "year", "month", "quarter", "wc_before", "h2_before", "h3_before",
            "link_before", "table_before", "faq_schema", "has_lastmod",
            "wc_delta", "h2_delta", "h3_delta", "link_delta", "table_delta",
            "delta_wc_pct", "delta_link_pct", "delta_table_pct",
            "link_per_word", "table_per_h2", "link_vs_content_ratio", "is_network_expansion",
            "ts_trend", "tg_trend", "combined_trend", "trend_above_march_trigger",
            "trend_above_peak", "months_to_may", "months_to_july"
        ]
        self.label_encoder = LabelEncoder()
        self.pipeline = None

    def load_data(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Training data not found at {self.data_path}")
        df = pd.read_csv(self.data_path)
        return df

    def preprocess(self, df: pd.DataFrame) -> dict:
        # Encode target with LabelEncoder
        df[self.target_col] = self.label_encoder.fit_transform(df[self.target_col])
        encoder_path = self.model_save_path / "behaviour_label_encoder.pkl"
        joblib.dump(self.label_encoder, encoder_path)
        logger.info(f"Saved LabelEncoder to {encoder_path}")

        # TEMPORAL SPLIT: train = year <= 2023, test = year >= 2024
        # Since we just have year column (not full date), we filter directly instead of using temporal split logic on dates
        train_df = df[df['year'] <= 2023].copy()
        test_df = df[df['year'] >= 2024].copy()

        logger.info(f"Split data: Train shape = {train_df.shape}, Test shape = {test_df.shape}")

        X_train, y_train = train_df[self.feature_cols], train_df[self.target_col]
        X_test, y_test = test_df[self.feature_cols], test_df[self.target_col]

        return {
            'X_train': X_train,
            'y_train': y_train,
            'X_test': X_test,
            'y_test': y_test
        }

    def train(self, X_train: pd.DataFrame, y_train: pd.Series) -> object:
        logger.info("Setting up SMOTE and Pipeline...")

        # Construct the Imblearn pipeline combining scaler, oversampler and classifier
        # This prevents data leakage during cross-validation (if we did it), but also structurally groups logic
        self.pipeline = ImbPipeline(steps=[
            ('scaler', StandardScaler()),
            ('smote', SMOTE(random_state=42, k_neighbors=3)),
            ('classifier', RandomForestClassifier(
                n_estimators=300,
                max_depth=10,
                min_samples_leaf=8,
                max_features='sqrt',
                class_weight='balanced',
                random_state=42,
                n_jobs=-1
            ))
        ])

        logger.info(f"Fitting pipeline on {len(X_train)} samples...")
        self.pipeline.fit(X_train, y_train)
        
        # We return the pipeline since the pipeline is the final deployable artifact 
        # combining prep and model seamlessly
        return self.pipeline

    def evaluate(self, model, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
        if len(X_test) == 0:
            logger.warning("No test data available for evaluation.")
            return {}

        logger.info("Evaluating on test set...")
        y_pred = model.predict(X_test)
        
        # CRITICAL: phase_swap analysis
        classes = self.label_encoder.classes_
        class_mapping = {idx: cls_name for idx, cls_name in enumerate(classes)}
        phase_swap_idx = None
        for k, v in class_mapping.items():
            if v == "phase_swap":
                phase_swap_idx = k
                break

        # Classification report dict
        report_dict = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
        
        if phase_swap_idx is not None and str(phase_swap_idx) in report_dict:
            phase_f1 = report_dict[str(phase_swap_idx)]["f1-score"]
            logger.info(f"CRITICAL: phase_swap F1 Score = {phase_f1:.4f}")
        else:
            logger.warning("phase_swap class not found in evaluation distribution.")

        macro_f1 = f1_score(y_test, y_pred, average='macro', zero_division=0)
        overall_accuracy = accuracy_score(y_test, y_pred)
        
        logger.info(f"Macro F1 Score: {macro_f1:.4f}")
        logger.info(f"Overall Accuracy: {overall_accuracy:.4f}")

        # Map integer confusion matrix indices back to string labels
        cm = confusion_matrix(y_test, y_pred)
        cm_dict = {
            "labels": list(classes),
            "matrix": cm.tolist()
        }

        # Dump confusion matrix to json
        cm_path = self.model_save_path / "behaviour_confusion_matrix.json"
        with open(cm_path, "w") as f:
            json.dump(cm_dict, f, indent=4)
        logger.info(f"Saved confusion matrix to {cm_path}")

        # Feature Importance calculation
        classifier = model.named_steps['classifier']
        importances = classifier.feature_importances_
        indices = np.argsort(importances)[::-1]
        
        top_features = []
        for f in range(min(15, len(self.feature_cols))):
            idx = indices[f]
            top_features.append({
                "feature": self.feature_cols[idx],
                "importance": float(importances[idx])
            })
            
        fi_path = self.model_save_path / "behaviour_feature_importance.json"
        with open(fi_path, "w") as f:
            json.dump({"top_15_features": top_features}, f, indent=4)
        logger.info(f"Saved feature importance strictly top 15 to {fi_path}")

        metrics = {
            "macro_f1": float(macro_f1),
            "overall_accuracy": float(overall_accuracy),
            "phase_swap_f1": float(phase_f1) if phase_swap_idx is not None else None
        }

        # Parse per-class names explicitly translating the raw sklearn dictionary 
        for k, v in report_dict.items():
            if k.isdigit():
                cls_name = class_mapping[int(k)]
                metrics[f"class_{cls_name}_f1"] = v["f1-score"]
                
        return metrics

    def save(self, model):
        # 7. Save model (just the RF portion technically)
        rf_model = model.named_steps['classifier']
        rf_path = self.model_save_path / f"{self.model_name}.pkl"
        joblib.dump(rf_model, rf_path)
        logger.info(f"Saved isolated RandomForest model to {rf_path}")
        
        # 8. Save full setup
        pipe_path = self.model_save_path / "behaviour_pipeline.pkl"
        joblib.dump(model, pipe_path)
        logger.info(f"Saved full pipeline object to {pipe_path}")

    def run(self):
        logger.info(f"Starting pipeline for {self.model_name}")
        
        logger.info("1. Loading Data...")
        data = self.load_data()
        
        logger.info("2. Preprocessing...")
        data_splits = self.preprocess(data)
        
        logger.info("3. Training Model via Pipeline...")
        model = self.train(data_splits['X_train'], data_splits['y_train'])
        
        logger.info("4. Evaluating Model...")
        metrics = self.evaluate(model, data_splits['X_test'], data_splits['y_test'])
        self._log_metrics(metrics)
        
        logger.info("5. Saving Artifacts...")
        self.save(model)
        
        logger.info(f"Pipeline complete for {self.model_name}.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    settings = get_settings()
    
    training_data_dir = Path(settings.training_data_dir)
    _HERE    = os.path.dirname(os.path.abspath(__file__))
    _BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(_HERE)))
    OUT = os.path.join(_BACKEND, 'data', 'models')
    os.makedirs(OUT, exist_ok=True)
    
    csv_file = training_data_dir / "03_behaviour_classification_train.csv"
    
    trainer = BehaviourTrainer(
        data_path=str(csv_file),
        model_save_path=OUT
    )
    
    trainer.run()
