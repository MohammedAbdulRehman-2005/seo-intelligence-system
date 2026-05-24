from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class TrendObservationBase(BaseModel):
    observed_date: date
    ts_eamcet_score: Optional[int] = None
    tg_eapcet_score: Optional[int] = None
    combined_score: Optional[int] = None
    trend_velocity_1m: Optional[float] = None
    trend_velocity_3m: Optional[float] = None
    phase: Optional[str] = None


class TrendObservationCreate(TrendObservationBase):
    pass


class TrendObservationResponse(TrendObservationBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
