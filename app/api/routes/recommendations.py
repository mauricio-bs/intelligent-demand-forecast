from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from app.api.schemas import ReorderRecommendationResponse, ErrorResponse
from app.domain.models import Product
from app.infrastructure.database import async_session_maker


router = APIRouter()


async def get_product_db(product_id: str) -> Optional[Product]:
    """Get product from database."""
    async with async_session_maker() as session:
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()


@router.get(
    "/{product_id}",
    response_model=ReorderRecommendationResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_reorder_recommendation(product_id: str):
    product = await get_product_db(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    # In a full implementation, this would use the ReorderRecommendationEngine
    # with forecast data. For now, return a placeholder recommendation.
    return ReorderRecommendationResponse(
        product_id=product.id,
        recommended_quantity=0,
        expected_demand_lead_time=0.0,
        safety_stock=0.0,
        current_inventory=product.current_stock,
        coverage_days=0.0,
        urgency="low",
        reasoning="No reorder recommendation available. Generate forecast first to get recommendation.",
        calculated_at=datetime.utcnow(),
    )