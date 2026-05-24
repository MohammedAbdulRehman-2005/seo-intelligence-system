from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict


class DashboardSummary(BaseModel):
    total_competitors: int
    uncontested_keywords: int
    critical_actions: int
    next_competitor_update: Dict[str, Any]  # Expected keys: competitor_name, predicted_date, probability
    current_trend: Dict[str, Any]           # Expected keys: ts_score, tg_score, phase
    top_opportunities: List[Dict[str, Any]] # Expected items with keys: page_slug, strategic_score, days_advantage


class PredictionRequest(BaseModel):
    competitor: str
    month: int
    year: int


class PredictionResponse(BaseModel):
    update_probability: float
    behaviour_class: str
    strategic_score: float
    priority_tier: str
    recommended_action: str
    confidence: float


class TrainingStatus(BaseModel):
    model_name: str
    status: str
    accuracy: Optional[float] = None
    trained_at: Optional[datetime] = None
    dataset_rows: int

    model_config = ConfigDict(protected_namespaces=())
