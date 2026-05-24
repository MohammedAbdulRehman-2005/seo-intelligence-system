from fastapi import APIRouter

from app.api.v1.endpoints import (
    competitors,
    keywords,
    trends,
    predictions,
    calendar,
    revenue,
    ml
)

api_router = APIRouter()

api_router.include_router(competitors.router, prefix="/competitors", tags=["competitors"])
api_router.include_router(keywords.router, prefix="/keywords", tags=["keywords"])
api_router.include_router(trends.router, prefix="/trends", tags=["trends"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["predictions"])
api_router.include_router(calendar.router, prefix="/calendar", tags=["calendar"])
api_router.include_router(revenue.router, prefix="/revenue", tags=["revenue"])
api_router.include_router(ml.router, prefix="/ml", tags=["ml"])

from app.api.v1.endpoints import logs
api_router.include_router(logs.router, prefix="/logs", tags=["logs"])

from app.api.v1.endpoints import system
api_router.include_router(system.router, prefix="/system", tags=["system"])

from app.api.v1.endpoints import ai_recommendations

api_router.include_router(
    ai_recommendations.router,
    prefix="/ai",
    tags=["AI Recommendations"]
)

# Temporary route to prevent FastAPI validation errors over empty router instances
@api_router.get("/")
async def v1_root():
    return {"message": "Welcome to SEO Intelligence V1 API"}
