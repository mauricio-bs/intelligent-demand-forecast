from fastapi import APIRouter
from app.api.schemas import HealthResponse
from app.config import settings


router = APIRouter()


@router.get("", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.environment,
        database="connected",
        mlflow="connected",
    )


@router.get("/ready")
async def readiness_check():
    return {"status": "ready"}