from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ContentCalendarBase(BaseModel):
    our_page_slug: Optional[str] = None
    keyword_id: Optional[int] = None
    publish_deadline: Optional[date] = None
    publish_status: Optional[str] = None
    priority_tier: Optional[str] = None
    days_advantage: Optional[int] = None
    probability_score: Optional[float] = None
    revenue_index: Optional[float] = None
    strategic_score: Optional[float] = None
    evidence_chain: Optional[str] = None


class ContentCalendarCreate(ContentCalendarBase):
    pass


class ContentCalendarResponse(ContentCalendarBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
