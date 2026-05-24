from typing import Any, List, Optional
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db import crud
from app.schemas import calendar as schemas

router = APIRouter()

@router.get("/", response_model=List[schemas.ContentCalendarResponse])
async def read_calendar_items(
    status: Optional[str] = None,
    tier: Optional[str] = None,
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100
) -> Any:
    """Retrieve all calendar map items matching optional query configurations."""
    # Since crud implementation for dynamic filtering might not exist yet, 
    # we filter out bounds generally in Py until robust filtering applies natively.
    items = await crud.content_calendar.get_multi(db, skip=skip, limit=limit)
    
    if status:
        items = [i for i in items if i.publish_status == status]
    if tier:
        items = [i for i in items if i.priority_tier == tier]
        
    return items

@router.get("/upcoming", response_model=List[schemas.ContentCalendarResponse])
async def get_upcoming_items(
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Gets instances within the next 30 days strictly sorting ASC on exact deadline map."""
    now = datetime.now().date()
    future = now + timedelta(days=30)
    
    items = await crud.content_calendar.get_multi(db, limit=1000)
    # Filter memory using correct field names
    upcoming = [i for i in items if i.publish_deadline and now <= i.publish_deadline <= future and i.publish_status == "pending"]
    # Sort Ascending reliably
    upcoming.sort(key=lambda x: x.publish_deadline)
    return upcoming

@router.get("/overdue", response_model=List[schemas.ContentCalendarResponse])
async def get_overdue_items(
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Items scaling past their deadline still bearing functionally active pending states."""
    now = datetime.now().date()
    
    items = await crud.content_calendar.get_multi(db, limit=1000)
    overdue = [i for i in items if i.publish_deadline and i.publish_deadline < now and i.publish_status == "pending"]
    return overdue

@router.post("/", response_model=schemas.ContentCalendarResponse)
async def create_calendar_item(
    *,
    db: AsyncSession = Depends(deps.get_db),
    item_in: schemas.ContentCalendarCreate
) -> Any:
    """Generates explicit new functional record bindings matching tracking payloads."""
    item_data = item_in.model_dump(exclude_unset=True) if hasattr(item_in, 'model_dump') else item_in
    item = await crud.content_calendar.create(db, obj_in=item_data)
    return item

@router.put("/{item_id}/status", response_model=schemas.ContentCalendarResponse)
async def update_calendar_status(
    item_id: int,
    status: str = Query(..., description="Target string mapped (published | missed)"),
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Patch configuration parsing target statuses securely bypassing full structural models."""
    if status not in ["published", "missed", "pending"]:
        raise HTTPException(status_code=400, detail="Invalid target mapping string config.")
        
    # Relying on dynamic tracking state configuration map crud override hook
    item = await crud.content_calendar.update_status(db, db_obj_id=item_id, new_status=status)
    if not item:
        raise HTTPException(status_code=404, detail="Item not located inside structural bounds.")
    return item

@router.get("/gantt-data", response_model=dict)
async def get_gantt_chart_data(
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """
    Returns mapped data formatted functionally mapped natively for execution Gantt chart plots.
    Pre-populates hardcoded baseline values uniquely mapped exactly when database tracks empty bounds.
    """
    items = await crud.content_calendar.get_multi(db, limit=100)
    
    if not items:
        # Prepopulate natively with exactly structural constraints handling empty state overrides
        # Assuming DB insert functionality triggers functionally off these models natively
        baseline = [
            {"our_page_slug": "/tg-eapcet-2026", "publish_deadline": date(2026, 3, 1), "priority_tier": "CRITICAL", "days_advantage": 10, "publish_status": "pending", "keyword_id": None, "revenue_index": 80.0},
            {"our_page_slug": "/tg-eapcet-notification-2026", "publish_deadline": date(2026, 3, 5), "priority_tier": "CRITICAL", "days_advantage": 10, "publish_status": "pending", "keyword_id": None, "revenue_index": 70.0},
            {"our_page_slug": "/tg-eapcet-syllabus-2026", "publish_deadline": date(2026, 3, 5), "priority_tier": "CRITICAL", "days_advantage": 10, "publish_status": "pending", "keyword_id": None, "revenue_index": 65.0},
            {"our_page_slug": "/tg-eapcet-admit-card-2026", "publish_deadline": date(2026, 3, 15), "priority_tier": "HIGH", "days_advantage": 46, "publish_status": "pending", "keyword_id": None, "revenue_index": 90.0},
            {"our_page_slug": "/tg-eapcet-mock-test-2026", "publish_deadline": date(2026, 3, 15), "priority_tier": "HIGH", "days_advantage": 46, "publish_status": "pending", "keyword_id": None, "revenue_index": 85.0},
            {"our_page_slug": "/tg-eapcet-result-2026", "publish_deadline": date(2026, 4, 25), "priority_tier": "CRITICAL", "days_advantage": 14, "publish_status": "pending", "keyword_id": None, "revenue_index": 95.0},
            {"our_page_slug": "/tg-eapcet-counselling-2026", "publish_deadline": date(2026, 6, 15), "priority_tier": "CRITICAL", "days_advantage": 17, "publish_status": "pending", "keyword_id": None, "revenue_index": 100.0},
            {"our_page_slug": "/tg-eapcet-college-predictor", "publish_deadline": date(2026, 6, 20), "priority_tier": "CRITICAL", "days_advantage": 12, "publish_status": "pending", "keyword_id": None, "revenue_index": 100.0},
            {"our_page_slug": "/tg-eapcet-seat-allotment", "publish_deadline": date(2026, 6, 20), "priority_tier": "HIGH", "days_advantage": 22, "publish_status": "pending", "keyword_id": None, "revenue_index": 80.0}
        ]
        
        seeded_items = []
        for map_item in baseline:
            obj_in = schemas.ContentCalendarCreate(**map_item)
            new_item = await crud.content_calendar.create(
                db, obj_in=obj_in.model_dump(exclude_unset=True)
            )
            seeded_items.append(new_item)
            
        items = seeded_items
        
    # Return formatted cleanly for Gantt output structure mapping functionally
    formatted_pages = []
    for i in items:
        # Standardize return map extracting structurally using correct field names
        formatted_pages.append({
            "slug": i.our_page_slug,
            "deadline": i.publish_deadline.isoformat() if i.publish_deadline else None,
            "days_advantage": i.days_advantage,
            "priority": i.priority_tier,
            "status": i.publish_status,
            "keyword": i.keyword_id,  # Optional structural mapping
            "revenue_index": i.revenue_index
        })
        
    return {"pages": formatted_pages}
