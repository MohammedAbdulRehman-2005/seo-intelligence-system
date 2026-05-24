from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class KeywordBase(BaseModel):
    keyword: str
    keyword_type: Optional[str] = None
    avg_monthly_volume: Optional[int] = None
    three_month_change_pct: Optional[float] = None
    yoy_change_pct: Optional[float] = None
    competition: Optional[str] = None
    top_bid_low: Optional[float] = None
    top_bid_high: Optional[float] = None
    is_uncontested: bool = False
    is_surge_keyword: bool = False


class KeywordCreate(KeywordBase):
    pass


class KeywordResponse(KeywordBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
