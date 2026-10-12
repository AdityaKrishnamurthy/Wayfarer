from fastapi import APIRouter
from .trips import router as trips_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(trips_router)

__all__ = ["v1_router"]
