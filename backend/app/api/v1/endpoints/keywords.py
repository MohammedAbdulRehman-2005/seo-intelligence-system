from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.db import crud
from app.schemas import keyword as schemas
from app.ml.inference.predictor import SEOPredictor

router = APIRouter()

@router.get("/", response_model=List[schemas.KeywordResponse])
async def read_keywords(
    db: AsyncSession = Depends(deps.get_db),
    skip: int = 0,
    limit: int = 100
) -> Any:
    """Retrieve all keywords."""
    keywords = await crud.keyword.get_multi(db, skip=skip, limit=limit)
    return keywords

@router.get("/uncontested", response_model=List[schemas.KeywordResponse])
async def get_uncontested_keywords(
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Get keywords with no top-3 competitor."""
    keywords = await crud.keyword.get_uncontested(db)
    return keywords

@router.get("/surge", response_model=List[schemas.KeywordResponse])
async def get_surge_keywords(
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """Get keywords where 3-month search volume surge is > 100%."""
    keywords = await crud.keyword.get_surge_keywords(db)
    return keywords

@router.get("/{keyword}/rankings")
async def get_keyword_rankings(
    keyword: str,
    db: AsyncSession = Depends(deps.get_db)
) -> Any:
    """
    Get SERP rankings for this keyword across all competitors.
    Returns structurally mapped ranking distributions if implemented via separate tracking engine.
    """
    kw_obj = await crud.keyword.get_by_keyword_text(db, keyword=keyword)
    if not kw_obj:
        raise HTTPException(status_code=404, detail="Keyword not tracked within database")
        
    # Placeholder for actual SERP DB query logic 
    return {
        "keyword": keyword,
        "rankings": [
            {"competitor": "careers360.com", "position": 2, "url": f"https://careers360.com/search?q={keyword}"},
            {"competitor": "shiksha.com", "position": 4, "url": f"https://shiksha.com/search?q={keyword}"}
        ]
    }

@router.get("/{keyword}/opportunity")
async def get_keyword_opportunity(
    keyword: str,
    db: AsyncSession = Depends(deps.get_db),
    predictor: SEOPredictor = Depends(deps.get_predictor),
    context: dict = Depends(deps.get_current_month_context)
) -> Any:
    """
    Calculate the dynamic ML strategic likelihood parsing action recommendations.
    Returns: {strategic_score, priority_tier, best_publish_month, days_advantage, recommended_url}
    """
    kw_obj = await crud.keyword.get_by_keyword_text(db, keyword=keyword)
    if not kw_obj:
        raise HTTPException(status_code=404, detail="Keyword structure unfamiliar.")
        
    opp_dict = predictor.score_opportunity(
        competitor="aggregate_market", 
        keyword=keyword, 
        month=context['month']
    )
    
    if "error" in opp_dict:
        raise HTTPException(status_code=500, detail=f"ML Pipeline Failure: {opp_dict['error']}")
        
    # Assemble final endpoint payload shape
    return {
        "strategic_score": opp_dict.get("strategic_score", 0.0),
        "priority_tier": opp_dict.get("priority_tier", "LOW"),
        "best_publish_month": context['month'] + 1 if context['month'] < 12 else 1,
        "days_advantage": opp_dict.get("days_advantage", 0),
        "recommended_url": f"/exams/{keyword.replace(' ', '-')}"
    }
