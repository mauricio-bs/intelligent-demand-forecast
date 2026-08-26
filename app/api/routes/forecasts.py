from fastapi import APIRouter, HTTPException, status, Query
from typing import Optional
from app.api.schemas import (
    ForecastRequest,
    ForecastResponse,
    ErrorResponse,
)


router = APIRouter()


@router.post(
    "",
    response_model=ForecastResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def generate_forecast(request: ForecastRequest):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get(
    "/{product_id}",
    response_model=ForecastResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_latest_forecast(
    product_id: str,
    horizon: Optional[int] = Query(None, gt=0, le=365),
):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get(
    "/{product_id}/history",
    response_model=list[ForecastResponse],
    responses={404: {"model": ErrorResponse}},
)
async def get_forecast_history(
    product_id: str,
    limit: int = Query(10, ge=1, le=100),
):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )


@router.get(
    "/{product_id}/metrics",
    responses={404: {"model": ErrorResponse}},
)
async def get_forecast_metrics(product_id: str):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )