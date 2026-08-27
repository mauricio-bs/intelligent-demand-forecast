from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from app.api.schemas import (
    ForecastExplanationResponse, ErrorResponse, FeatureImportance
)
from app.domain.models import Product, FeatureImportance as FI
from app.explainability.explainer import (
    ForecastExplainer, LLMSafetyChecker
)
from app.infrastructure.database import async_session_maker
from sqlalchemy.ext.asyncio import AsyncSession


router = APIRouter()


async def get_product_db(product_id: str) -> Optional[Product]:
    """Get product from database."""
    async with async_session_maker() as session:
        from app.domain.models import Product
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()


@router.get(
    "/{product_id}",
    response_model=ForecastExplanationResponse,
    responses={404: {"model": ErrorResponse}},
)
async def get_forecast_explanation(product_id: str):
    product = await get_product_db(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    # In a full implementation, this would use actual forecast data and
    # feature importance from the model. For now, return a structured
    # placeholder explanation.
    from app.domain.models import FeatureImportance as FI
    
    top_features = [
        FI(feature_name="sales_lag_7", importance=12.4, rank=1),
        FI(feature_name="promotion", importance=8.7, rank=2),
        FI(feature_name="rolling_mean_28", importance=6.2, rank=3),
        FI(feature_name="price", importance=-3.1, rank=4),
    ]
    
    # Check LLM safety
    data_available = True  # Would check if actual data is available
    safety_ok = LLMSafetyChecker.check_explanation("", data_available)
    
    # Generate explanation
    from datetime import datetime
    explanation = ForecastExplainer.explain_forecast(
        product=product,
        forecast_change_pct=18.2,
        historical_trend="increasing",
        promotion_active=True,
        price_change_pct=-5.0,
        top_features=top_features,
        stockout_risk=0.82,
    )
    
    return ForecastExplanationResponse(
        id=None,
        product_id=explanation.product_id,
        forecast_id=None,
        forecast_change_pct=explanation.forecast_change_pct,
        historical_trend=explanation.historical_trend,
        promotion_active=explanation.promotion_active,
        price_change_pct=explanation.price_change_pct,
        top_features=[{
            "feature": f.feature_name,
            "importance": f.importance,
            "rank": f.rank
        } for f in explanation.top_features],
        stockout_risk=explanation.stockout_risk,
        explanation_text=explanation.explanation_text,
        generated_at=explanation.generated_at,
        llm_model=explanation.llm_model,
    )


@router.post(
    "",
    response_model=ForecastExplanationResponse,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def generate_explanation(product_id: str, forecast_id: int):
    product = await get_product_db(product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    
    # Placeholder - would generate actual AI explanation
    from app.api.schemas import ForecastExplanationResponse, ErrorResponse
    from fastapi import HTTPException
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Explanation generation not yet implemented - would use LLM with structured context"
    )