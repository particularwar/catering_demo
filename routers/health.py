from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/")
async def root():
    return {"message": f"{settings.app_name} is running!"}


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.environment,
    }
