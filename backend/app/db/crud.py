from typing import Any, Dict, Generic, List, Optional, Type, TypeVar
from datetime import date
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import Base
from app.db.models import (
    Competitor,
    Keyword,
    TrendObservation,
    CompetitorSnapshot,
    MlPrediction,
    ContentCalendar,
)

ModelType = TypeVar("ModelType", bound=Base)


def _to_payload(obj_in: Any) -> Dict[str, Any]:
    """Normalize CRUD input to a plain dict."""
    if isinstance(obj_in, dict):
        return obj_in
    if hasattr(obj_in, "model_dump"):
        return obj_in.model_dump(exclude_unset=True)
    if hasattr(obj_in, "dict"):
        return obj_in.dict(exclude_unset=True)
    raise TypeError("obj_in must be a mapping or Pydantic model instance")

class CRUDBase(Generic[ModelType]):
    def __init__(self, model: Type[ModelType]):
        """
        CRUD object with default methods for Create, Read, Update, Delete.
        """
        self.model = model

    async def get(self, db: AsyncSession, id: Any) -> Optional[ModelType]:
        result = await db.execute(select(self.model).where(self.model.id == id))
        return result.scalars().first()

    async def get_multi(self, db: AsyncSession, skip: int = 0, limit: int = 100) -> List[ModelType]:
        result = await db.execute(select(self.model).offset(skip).limit(limit))
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, obj_in: Any) -> ModelType:
        payload = _to_payload(obj_in)
        db_obj = self.model(**payload)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def update(self, db: AsyncSession, db_obj: ModelType, obj_in: Any) -> ModelType:
        payload = _to_payload(obj_in)
        for field, value in payload.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, id: Any) -> bool:
        result = await db.execute(select(self.model).where(self.model.id == id))
        obj = result.scalars().first()
        if not obj:
            return False
        await db.delete(obj)
        await db.commit()
        return True


class CRUDCompetitor(CRUDBase[Competitor]):
    async def get_by_name(self, db: AsyncSession, name: str) -> Optional[Competitor]:
        result = await db.execute(select(Competitor).where(Competitor.name == name))
        return result.scalars().first()

    async def get_with_latest_snapshot(self, db: AsyncSession, competitor_id: int) -> dict:
        comp_res = await db.execute(select(Competitor).where(Competitor.id == competitor_id))
        comp = comp_res.scalars().first()
        
        if not comp:
            return {}
            
        snap_res = await db.execute(
            select(CompetitorSnapshot)
            .where(CompetitorSnapshot.competitor_id == competitor_id)
            .order_by(desc(CompetitorSnapshot.snapshot_date))
            .limit(1)
        )
        snapshot = snap_res.scalars().first()
        
        return {
            "competitor": comp,
            "latest_snapshot": snapshot
        }


class CRUDKeyword(CRUDBase[Keyword]):
    async def get_by_keyword_text(self, db: AsyncSession, keyword: str) -> Optional[Keyword]:
        result = await db.execute(select(Keyword).where(Keyword.keyword == keyword))
        return result.scalars().first()

    async def get_uncontested(self, db: AsyncSession) -> List[Keyword]:
        result = await db.execute(select(Keyword).where(Keyword.is_uncontested == True))
        return list(result.scalars().all())

    async def get_surge_keywords(self, db: AsyncSession) -> List[Keyword]:
        result = await db.execute(select(Keyword).where(Keyword.is_surge_keyword == True))
        return list(result.scalars().all())


class CRUDTrendObservation(CRUDBase[TrendObservation]):
    async def get_by_date_range(self, db: AsyncSession, start: date, end: date) -> List[TrendObservation]:
        result = await db.execute(
            select(TrendObservation)
            .where(TrendObservation.observed_date >= start)
            .where(TrendObservation.observed_date <= end)
            .order_by(TrendObservation.observed_date)
        )
        return list(result.scalars().all())

    async def get_latest(self, db: AsyncSession, n: int = 12) -> List[TrendObservation]:
        result = await db.execute(
            select(TrendObservation)
            .order_by(desc(TrendObservation.observed_date))
            .limit(n)
        )
        return list(result.scalars().all())


class CRUDMLPrediction(CRUDBase[MlPrediction]):
    async def get_by_type(self, db: AsyncSession, prediction_type: str) -> List[MlPrediction]:
        result = await db.execute(
            select(MlPrediction)
            .where(MlPrediction.prediction_type == prediction_type)
        )
        return list(result.scalars().all())

    async def get_critical_calendar(self, db: AsyncSession) -> List[ContentCalendar]:
        result = await db.execute(
            select(ContentCalendar).where(ContentCalendar.priority_tier == "CRITICAL")
        )
        return list(result.scalars().all())


class CRUDContentCalendar(CRUDBase[ContentCalendar]):
    async def get_upcoming(self, db: AsyncSession, days: int = 30) -> List[ContentCalendar]:
        from datetime import timedelta, date as date_type
        today = date_type.today()
        future = today + timedelta(days=days)
        
        result = await db.execute(
            select(ContentCalendar)
            .where(ContentCalendar.publish_deadline >= today)
            .where(ContentCalendar.publish_deadline <= future)
            .where(ContentCalendar.publish_status == "pending")
            .order_by(ContentCalendar.publish_deadline)
        )
        return list(result.scalars().all())

    async def update_status(self, db: AsyncSession, id: int = None, status: str = None, db_obj_id: int = None, new_status: str = None) -> Optional[ContentCalendar]:
        """Update publish_status for a calendar item. Accepts both old and new kwarg names."""
        item_id = id if id is not None else db_obj_id
        item_status = status if status is not None else new_status
        obj = await self.get(db=db, id=item_id)
        if obj:
            obj.publish_status = item_status
            db.add(obj)
            await db.commit()
            await db.refresh(obj)
        return obj


competitor = CRUDCompetitor(Competitor)
keyword = CRUDKeyword(Keyword)
trend_observation = CRUDTrendObservation(TrendObservation)
trend = trend_observation
ml_prediction = CRUDMLPrediction(MlPrediction)
content_calendar = CRUDContentCalendar(ContentCalendar)
