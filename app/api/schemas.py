from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict
from app.domain.models import ProductCategory, Region


class FeatureImportance(BaseModel):
    feature_name: str = Field(..., description="Feature name")
    importance: float = Field(..., description="Importance score")
    rank: int = Field(..., ge=1, description="Rank by importance")


class ProductCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str = Field(..., description="Unique product identifier (SKU)")
    name: str = Field(..., description="Product name")
    category: ProductCategory = Field(..., description="Product category")
    region: Region = Field(..., description="Sales region")
    unit_price: Decimal = Field(..., gt=0, description="Current unit price")
    cost_price: Decimal = Field(..., gt=0, description="Unit cost price")
    current_stock: int = Field(..., ge=0, description="Current inventory level")
    reorder_point: int = Field(default=0, ge=0, description="Reorder point threshold")
    lead_time_days: int = Field(default=7, ge=1, description="Supplier lead time in days")
    safety_stock_days: int = Field(default=7, ge=0, description="Safety stock in days")


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[ProductCategory] = None
    region: Optional[Region] = None
    unit_price: Optional[Decimal] = Field(default=None, gt=0)
    cost_price: Optional[Decimal] = Field(default=None, gt=0)
    current_stock: Optional[int] = Field(default=None, ge=0)
    reorder_point: Optional[int] = Field(default=None, ge=0)
    lead_time_days: Optional[int] = Field(default=None, ge=1)
    safety_stock_days: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: ProductCategory
    region: Region
    unit_price: Decimal
    cost_price: Decimal
    current_stock: int
    reorder_point: int
    lead_time_days: int
    safety_stock_days: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class SalesRecordCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str
    date: date
    quantity: int = Field(..., ge=0)
    unit_price: Decimal = Field(..., gt=0)
    discount: Decimal = Field(default=Decimal("0"), ge=0, le=1)
    promotion: bool = False


class SalesRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: str
    date: date
    quantity: int
    unit_price: Decimal
    discount: Decimal
    promotion: bool
    revenue: Decimal
    created_at: datetime


class ForecastRequest(BaseModel):
    product_id: str = Field(..., description="Product SKU")
    horizon: int = Field(default=30, gt=0, le=365, description="Forecast horizon in days")
    model_version: Optional[str] = Field(default=None, description="Specific model version to use")


class ForecastPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: date
    predicted_demand: float
    lower_bound: Optional[float] = None
    upper_bound: Optional[float] = None


class ForecastResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: str
    forecast_horizon: int
    model_version: str
    generated_at: datetime
    points: list[ForecastPointResponse]


class StockoutRiskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str
    current_stock: int
    forecast_horizon: int
    expected_total_demand: float
    stockout_probability: float
    estimated_stockout_date: Optional[date] = None
    projected_stock_levels: list[dict]
    risk_level: str
    calculated_at: datetime


class ReorderRecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str
    recommended_quantity: int
    expected_demand_lead_time: float
    safety_stock: float
    current_inventory: int
    coverage_days: float
    urgency: str
    reasoning: str
    calculated_at: datetime


class ForecastExplanationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: str
    forecast_id: int
    forecast_change_pct: Optional[float] = None
    historical_trend: str
    promotion_active: bool
    price_change_pct: Optional[float] = None
    top_features: list[dict]
    stockout_risk: Optional[float] = None
    explanation_text: str
    generated_at: datetime
    llm_model: str


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    database: str
    mlflow: str


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None