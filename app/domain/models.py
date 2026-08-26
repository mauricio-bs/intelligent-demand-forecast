from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ProductCategory(str, Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    HOME = "home"
    SPORTS = "sports"
    BOOKS = "books"
    OTHER = "other"


class Region(str, Enum):
    NORTH = "north"
    NORTHEAST = "northeast"
    CENTER_WEST = "center_west"
    SOUTHEAST = "southeast"
    SOUTH = "south"


class Product(BaseModel):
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
    is_active: bool = Field(default=True, description="Whether product is active")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class SalesRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(default=None, description="Record ID")
    product_id: str = Field(..., description="Product SKU")
    sale_date: date = Field(..., description="Sale date")
    quantity: int = Field(..., ge=0, description="Quantity sold")
    unit_price: Decimal = Field(..., gt=0, description="Unit price at sale")
    discount: Decimal = Field(default=Decimal("0"), ge=0, le=1, description="Discount percentage")
    promotion: bool = Field(default=False, description="Whether promotion was active")
    revenue: Optional[Decimal] = Field(default=None, description="Total revenue (quantity * unit_price * (1 - discount))")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class InventorySnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(default=None, description="Snapshot ID")
    product_id: str = Field(..., description="Product SKU")
    snapshot_date: date = Field(..., description="Snapshot date")
    stock_level: int = Field(..., ge=0, description="Stock level at end of day")
    reserved_stock: int = Field(default=0, ge=0, description="Reserved/allocated stock")
    available_stock: int = Field(..., description="Available stock (stock_level - reserved_stock)")
    incoming_stock: int = Field(default=0, ge=0, description="Expected incoming stock")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ForecastPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    forecast_date: date = Field(..., description="Forecast date")
    predicted_demand: float = Field(..., ge=0, description="Predicted demand quantity")
    lower_bound: Optional[float] = Field(default=None, ge=0, description="Lower confidence bound")
    upper_bound: Optional[float] = Field(default=None, ge=0, description="Upper confidence bound")


class Forecast(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(default=None, description="Forecast ID")
    product_id: str = Field(..., description="Product SKU")
    forecast_horizon: int = Field(..., gt=0, description="Forecast horizon in days")
    model_version: str = Field(..., description="Model version used for forecast")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="Generation timestamp")
    points: list[ForecastPoint] = Field(..., description="Forecast points")


class ForecastMetric(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(default=None, description="Metric ID")
    forecast_id: int = Field(..., description="Associated forecast ID")
    metric_name: str = Field(..., description="Metric name (MAE, RMSE, MAPE, WAPE)")
    metric_value: float = Field(..., description="Metric value")
    dataset_version: str = Field(..., description="Dataset version used for evaluation")
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


class StockoutRisk(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str = Field(..., description="Product SKU")
    current_stock: int = Field(..., ge=0, description="Current stock level")
    forecast_horizon: int = Field(..., gt=0, description="Forecast horizon in days")
    expected_total_demand: float = Field(..., ge=0, description="Total expected demand over horizon")
    stockout_probability: float = Field(..., ge=0, le=1, description="Probability of stockout (0-1)")
    estimated_stockout_date: Optional[date] = Field(default=None, description="Estimated stockout date")
    projected_stock_levels: list[dict] = Field(default_factory=list, description="Daily projected stock")
    risk_level: str = Field(..., description="Risk level: low, medium, high, critical")
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


class ReorderRecommendation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str = Field(..., description="Product SKU")
    recommended_quantity: int = Field(..., ge=0, description="Recommended order quantity")
    expected_demand_lead_time: float = Field(..., ge=0, description="Expected demand during lead time")
    safety_stock: float = Field(..., ge=0, description="Safety stock quantity")
    current_inventory: int = Field(..., ge=0, description="Current inventory level")
    coverage_days: float = Field(..., ge=0, description="Days of coverage after reorder")
    urgency: str = Field(..., description="Urgency: low, medium, high, critical")
    reasoning: str = Field(..., description="Human-readable reasoning")
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


class FeatureImportance(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    feature_name: str = Field(..., description="Feature name")
    importance: float = Field(..., description="Importance score")
    rank: int = Field(..., ge=1, description="Rank by importance")


class ForecastExplanation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = Field(default=None, description="Explanation ID")
    product_id: str = Field(..., description="Product SKU")
    forecast_id: int = Field(..., description="Associated forecast ID")
    forecast_change_pct: Optional[float] = Field(default=None, description="Forecast change percentage vs previous")
    historical_trend: str = Field(..., description="Historical trend: increasing, decreasing, stable")
    promotion_active: bool = Field(default=False, description="Whether promotion is active")
    price_change_pct: Optional[float] = Field(default=None, description="Price change percentage")
    top_features: list[FeatureImportance] = Field(default_factory=list, description="Top contributing features")
    stockout_risk: Optional[float] = Field(default=None, ge=0, le=1, description="Stockout risk probability")
    explanation_text: str = Field(..., description="Natural language explanation")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    llm_model: str = Field(..., description="LLM model used for explanation")