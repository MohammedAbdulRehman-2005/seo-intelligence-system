from datetime import datetime, date
from typing import Any, Dict

from sqlalchemy import (
    String, 
    Integer, 
    Float, 
    Boolean, 
    Date, 
    DateTime, 
    Text, 
    ForeignKey, 
    UniqueConstraint
)
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.db.base import Base


class Competitor(Base):
    __tablename__ = "competitors"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(200))
    url_pattern: Mapped[str | None] = mapped_column(String(500))
    strategy_type: Mapped[str | None] = mapped_column(String(100))
    predictability_score: Mapped[float | None] = mapped_column(Float)
    word_count: Mapped[int | None] = mapped_column(Integer)
    h2_count: Mapped[int | None] = mapped_column(Integer)
    h3_count: Mapped[int | None] = mapped_column(Integer)
    table_count: Mapped[int | None] = mapped_column(Integer)
    link_count: Mapped[int | None] = mapped_column(Integer)
    faq_schema: Mapped[bool] = mapped_column(Boolean, default=False)
    has_lastmod: Mapped[bool] = mapped_column(Boolean, default=False)
    url_mismatch: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    def __repr__(self):
        return f"<Competitor(id={self.id}, name='{self.name}')>"


class Keyword(Base):
    __tablename__ = "keywords"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    keyword: Mapped[str] = mapped_column(String(300), unique=True, nullable=False)
    keyword_type: Mapped[str | None] = mapped_column(String(50))
    avg_monthly_volume: Mapped[int | None] = mapped_column(Integer)
    three_month_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    yoy_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    competition: Mapped[str | None] = mapped_column(String(20))
    top_bid_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    top_bid_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_uncontested: Mapped[bool] = mapped_column(Boolean, default=False)
    is_surge_keyword: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def __repr__(self):
        return f"<Keyword(id={self.id}, keyword='{self.keyword}')>"


class TrendObservation(Base):
    __tablename__ = "trend_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    observed_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ts_eamcet_score: Mapped[int | None] = mapped_column(Integer)
    tg_eapcet_score: Mapped[int | None] = mapped_column(Integer)
    combined_score: Mapped[int | None] = mapped_column(Integer)
    trend_velocity_1m: Mapped[float | None] = mapped_column(Float)
    trend_velocity_3m: Mapped[float | None] = mapped_column(Float)
    phase: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    __table_args__ = (
        UniqueConstraint("observed_date", name="uq_trend_observed_date"),
    )

    def __repr__(self):
        return f"<TrendObservation(id={self.id}, date='{self.observed_date}')>"


class CompetitorSnapshot(Base):
    __tablename__ = "competitor_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    competitor_id: Mapped[int | None] = mapped_column(ForeignKey("competitors.id"), index=True)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    snapshot_count: Mapped[int | None] = mapped_column(Integer, default=0)
    word_count: Mapped[int | None] = mapped_column(Integer)
    h2_count: Mapped[int | None] = mapped_column(Integer)
    h3_count: Mapped[int | None] = mapped_column(Integer)
    table_count: Mapped[int | None] = mapped_column(Integer)
    link_count: Mapped[int | None] = mapped_column(Integer)
    phase: Mapped[str | None] = mapped_column(String(50))
    event_type: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def __repr__(self):
        return f"<CompetitorSnapshot(id={self.id}, competitor_id={self.competitor_id}, date='{self.snapshot_date}')>"


class PageDiff(Base):
    __tablename__ = "page_diffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    competitor_id: Mapped[int | None] = mapped_column(ForeignKey("competitors.id"), index=True)
    diff_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    before_snapshot_date: Mapped[date | None] = mapped_column(Date, index=True)
    after_snapshot_date: Mapped[date | None] = mapped_column(Date, index=True)
    wc_delta: Mapped[int | None] = mapped_column(Integer)
    h2_delta: Mapped[int | None] = mapped_column(Integer)
    h3_delta: Mapped[int | None] = mapped_column(Integer)
    link_delta: Mapped[int | None] = mapped_column(Integer)
    table_delta: Mapped[int | None] = mapped_column(Integer)
    delta_wc_pct: Mapped[float | None] = mapped_column(Float)
    delta_link_pct: Mapped[float | None] = mapped_column(Float)
    delta_table_pct: Mapped[float | None] = mapped_column(Float)
    link_vs_content_ratio: Mapped[float | None] = mapped_column(Float)
    is_network_expansion: Mapped[bool | None] = mapped_column(Boolean)
    update_type: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def __repr__(self):
        return f"<PageDiff(id={self.id}, competitor_id={self.competitor_id}, date='{self.diff_date}')>"


class SerpRanking(Base):
    __tablename__ = "serp_rankings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    keyword_id: Mapped[int | None] = mapped_column(ForeignKey("keywords.id"), index=True)
    competitor_id: Mapped[int | None] = mapped_column(ForeignKey("competitors.id"), index=True)
    rank_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    position: Mapped[int | None] = mapped_column(Integer)
    url: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    __table_args__ = (
        UniqueConstraint("keyword_id", "competitor_id", "rank_date", name="uq_serp_ranking"),
    )

    def __repr__(self):
        return f"<SerpRanking(id={self.id}, keyword_id={self.keyword_id}, comp_id={self.competitor_id}, rank={self.position})>"


class MlPrediction(Base):
    __tablename__ = "ml_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    prediction_type: Mapped[str | None] = mapped_column(String(50))
    competitor_id: Mapped[int | None] = mapped_column(ForeignKey("competitors.id"), nullable=True, index=True)
    keyword_id: Mapped[int | None] = mapped_column(ForeignKey("keywords.id"), nullable=True, index=True)
    prediction_month: Mapped[date | None] = mapped_column(Date, index=True)
    predicted_value: Mapped[float | None] = mapped_column(Float)
    confidence_score: Mapped[float | None] = mapped_column(Float)
    probability_score: Mapped[float | None] = mapped_column(Float)
    strategic_score: Mapped[float | None] = mapped_column(Float)
    priority_tier: Mapped[str | None] = mapped_column(String(20))
    model_version: Mapped[str | None] = mapped_column(String(50))
    raw_output: Mapped[Dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def __repr__(self):
        return f"<MlPrediction(id={self.id}, type='{self.prediction_type}', value={self.predicted_value})>"


class ContentCalendar(Base):
    __tablename__ = "content_calendar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    our_page_slug: Mapped[str | None] = mapped_column(String(200))
    keyword_id: Mapped[int | None] = mapped_column(ForeignKey("keywords.id"), nullable=True, index=True)
    publish_deadline: Mapped[date | None] = mapped_column(Date, index=True)
    publish_status: Mapped[str | None] = mapped_column(String(30))
    priority_tier: Mapped[str | None] = mapped_column(String(20))
    days_advantage: Mapped[int | None] = mapped_column(Integer)
    probability_score: Mapped[float | None] = mapped_column(Float)
    revenue_index: Mapped[float | None] = mapped_column(Float)
    strategic_score: Mapped[float | None] = mapped_column(Float)
    evidence_chain: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())

    def __repr__(self):
        return f"<ContentCalendar(id={self.id}, slug='{self.our_page_slug}')>"


class RevenueForecast(Base):
    __tablename__ = "revenue_forecasts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    forecast_month: Mapped[date | None] = mapped_column(Date, index=True)
    page_type: Mapped[str | None] = mapped_column(String(100))
    content_intent: Mapped[str | None] = mapped_column(String(50))
    estimated_clicks: Mapped[float | None] = mapped_column(Float)
    revenue_index: Mapped[float | None] = mapped_column(Float)
    opportunity_revenue_index: Mapped[float | None] = mapped_column(Float)
    revenue_tier: Mapped[str | None] = mapped_column(String(20))
    seasonal_multiplier: Mapped[float | None] = mapped_column(Float)
    cpm_seasonal_index: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    def __repr__(self):
        return f"<RevenueForecast(id={self.id}, month='{self.forecast_month}')>"


# Alias: imports using MLPrediction (uppercase) will work alongside MlPrediction
MLPrediction = MlPrediction
