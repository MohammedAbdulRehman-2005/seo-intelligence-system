from datetime import date, datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict


class MlPredictionBase(BaseModel):
    prediction_type: Optional[str] = None
    competitor_id: Optional[int] = None
    keyword_id: Optional[int] = None
    prediction_month: Optional[date] = None
    predicted_value: Optional[float] = None
    confidence_score: Optional[float] = None
    probability_score: Optional[float] = None
    strategic_score: Optional[float] = None
    priority_tier: Optional[str] = None
    model_version: Optional[str] = None
    raw_output: Optional[Dict[str, Any]] = None


class MlPredictionCreate(MlPredictionBase):
    pass


class MlPredictionResponse(MlPredictionBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
