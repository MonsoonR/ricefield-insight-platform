from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.mvp import router as mvp_router
from app.api.twin import router as twin_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(mvp_router)
api_router.include_router(twin_router)
