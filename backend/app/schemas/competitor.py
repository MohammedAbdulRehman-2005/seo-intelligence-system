from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class CompetitorBase(BaseModel):
    name: str
    display_name: Optional[str] = None
    url_pattern: Optional[str] = None
    strategy_type: Optional[str] = None
    predictability_score: Optional[float] = None
    word_count: Optional[int] = None
    h2_count: Optional[int] = None
    h3_count: Optional[int] = None
    table_count: Optional[int] = None
    link_count: Optional[int] = None
    faq_schema: bool = False
    has_lastmod: bool = False
    url_mismatch: bool = True


class CompetitorCreate(CompetitorBase):
    pass


class CompetitorResponse(CompetitorBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
