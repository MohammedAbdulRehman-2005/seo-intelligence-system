from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class RevenueForecastBase(BaseModel):
    forecast_month: Optional[date] = None
    page_type: Optional[str] = None
    content_intent: Optional[str] = None
    estimated_clicks: Optional[float] = None
    revenue_index: Optional[float] = None
    opportunity_revenue_index: Optional[float] = None
    revenue_tier: Optional[str] = None
    seasonal_multiplier: Optional[float] = None
    cpm_seasonal_index: Optional[float] = None


class RevenueForecastCreate(RevenueForecastBase):
    pass


class RevenueForecastResponse(RevenueForecastBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
