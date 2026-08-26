from typing import Optional, List
from datetime import date, timedelta
import numpy as np

from app.domain.models import (
    Product, SalesRecord, InventorySnapshot, ForecastPoint,
    StockoutRisk, ReorderRecommendation
)
from app.infrastructure.pipeline import engineer_temporal_features, compute_revenue


class StockoutRiskCalculator:
    """Calculates stockout risk based on forecast and current inventory."""
    
    def __init__(self, 
                 product: Product,
                 forecast_horizon: int = 30,
                 current_stock: Optional[int] = None):
        self.product = product
        self.forecast_horizon = forecast_horizon
        self.current_stock = current_stock or product.current_stock
    
    def calculate(self, forecast_points: List[ForecastPoint]) -> StockoutRisk:
        """Calculate stockout risk based on forecast and inventory."""
        # Calculate total expected demand over the horizon
        total_expected_demand = sum(
            float(fp.predicted_demand) for fp in forecast_points[:self.forecast_horizon]
        )
        
        # Calculate projected stock levels day by day
        projected_stock_levels = []
        remaining_stock = self.current_stock
        
        for i, fp in enumerate(forecast_points[:self.forecast_horizon]):
            remaining_stock -= int(fp.predicted_demand)
            projected_stock_levels.append({
                "date": fp.date.isoformat(),
                "projected_stock": max(0, remaining_stock),
                "demand_today": int(fp.predicted_demand)
            })
        
        # Determine stockout date
        stockout_date = None
        risk_probability = 0.0
        
        for ps in projected_stock_levels:
            if ps["projected_stock"] <= 0 and stockout_date is None:
                stockout_date = date.fromisoformat(ps["date"])
                # Calculate rough probability based how far into the forecast we are
                risk_probability = min(1.0, (i + 1) / self.forecast_horizon * 0.8)
                break
        
        # If no stockout in the horizon, set probability to low
        if stockout_date is None:
            risk_probability = 0.01  # Very low residual risk
        
        # Determine risk level
        if risk_probability >= 0.75:
            risk_level = "critical"
        elif risk_probability >= 0.5:
            risk_level = "high"
        elif risk_probability >= 0.25:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        # Calculate safety stock assessment
        safety_stock_days = self.product.safety_stock_days
        expected_daily_demand = total_expected_demand / self.forecast_horizon if self.forecast_horizon > 0 else 0
        safety_stock_quantity = expected_daily_demand * safety_stock_days
        
        # Calculate coverage days
        if expected_daily_demand > 0:
            coverage_days = self.current_stock / expected_daily_demand
        else:
            coverage_days = float('inf')
        
        # Create stockout risk object
        risk = StockoutRisk(
            product_id=self.product.id,
            current_stock=self.current_stock,
            forecast_horizon=self.forecast_horizon,
            expected_total_demand=total_expected_demand,
            stockout_probability=risk_probability,
            estimated_stockout_date=stockout_date,
            projected_stock_levels=projected_stock_levels,
            risk_level=risk_level,
            calculated_at=datetime.utcnow()
        )
        
        return risk


class ReorderRecommendationEngine:
    """Generates reorder recommendations based on demand, lead time, and inventory."""
    
    def __init__(self, 
                 product: Product,
                 forecast_points: List[ForecastPoint],
                 lead_time_days: Optional[int] = None):
        self.product = product
        self.forecast_points = forecast_points
        self.lead_time_days = lead_time_days or product.lead_time_days
    
    def calculate(self) -> ReorderRecommendation:
        """Calculate reorder recommendation."""
        # Calculate expected demand during lead time
        lead_time_forecast = self.forecast_points[:self.lead_time_days]
        if lead_time_forecast:
            expected_demand_lead_time = sum(
                float(fp.predicted_demand) for fp in lead_time_forecast
            )
        else:
            # Fall back to average daily demand * lead time
            all_demand = sum(float(fp.predicted_demand) for fp in self.forecast_points)
            avg_daily = all_demand / len(self.forecast_points) if self.forecast_points else 0
            expected_demand_lead_time = avg_daily * self.lead_time_days
        
        # Calculate safety stock
        # Simple formula: safety stock = z * sigma * sqrt(lead_time)
        # For simplicity, use a basic approach
        safety_stock = expected_demand_lead_time * 0.2  # 20% buffer
        
        current_inventory = self.product.current_stock
        recommended_quantity = max(0, 
            int(expected_demand_lead_time + safety_stock - current_inventory)
        )
        
        # Calculate coverage days after recommended order
        coverage_days = (current_inventory + recommended_quantity) / \
            (sum(fp.predicted_demand for fp in self.forecast_points) / len(self.forecast_points)) \
            if self.forecast_points else float('inf')
        
        # Determine urgency
        if recommended_quantity > current_inventory * 2:
            urgency = "critical"
        elif recommended_quantity > current_inventory:
            urgency = "high"
        elif recommended_quantity > 0:
            urgency = "medium"
        else:
            urgency = "low"
        
        # Calculate reasoning
        reasoning_parts = []
        if recommended_quantity > 0:
            reasoning_parts.append(
                f"Recommended order of {recommended_quantity} units "
                f"to cover {coverage_days:.1f} days of demand"
            )
        if expected_demand_lead_time > current_inventory:
            reasoning_parts.append(
                f"Current inventory ({current_inventory}) is insufficient "
                f"for {self.lead_time_days}-day lead time demand ({expected_demand_lead_time:.1f})"
            )
        
        reasoning = ". ".join(reasoning_parts) + "." if reasoning_parts else "No reorder needed."
        
        # Create reorder recommendation
        recommendation = ReorderRecommendation(
            product_id=self.product.id,
            recommended_quantity=recommended_quantity,
            expected_demand_lead_time=expected_demand_lead_time,
            safety_stock=safety_stock,
            current_inventory=current_inventory,
            coverage_days=coverage_days,
            urgency=urgency,
            reasoning=reasoning,
            calculated_at=datetime.utcnow()
        )
        
        return recommendation


class BusinessMetricsCalculator:
    """Calculates business metrics from forecast and sales data."""
    
    @staticmethod
    def calculate_forecast_metrics(
        actual: List[float],
        predicted: List[float]
    ) -> Optional[dict]:
        """Calculate forecast accuracy metrics."""
        if not actual or not predicted or len(actual) != len(predicted):
            return None
        
        actual = np.array(actual, dtype=float)
        predicted = np.array(predicted, dtype=float)
        
        # Filter out zeros or negatives
        mask = actual > 0
        if not np.any(mask):
            return None
        
        actual_filtered = actual[mask]
        predicted_filtered = predicted[mask]
        
        mae = float(np.mean(np.abs(actual_filtered - predicted_filtered)))
        rmse = float(np.sqrt(np.mean((actual_filtered - predicted_filtered) ** 2)))
        mape = float(np.mean(np.abs((actual_filtered - predicted_filtered) / actual_filtered))) * 100
        wape = float(np.sum(np.abs(actual_filtered - predicted_filtered)) / np.sum(np.abs(actual_filtered))) * 100
        
        return {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape": round(mape, 2),
            "wape": round(wape, 2),
            "samples": int(np.sum(mask))
        }
    
    @staticmethod
    def calculate_revenue_metrics(
        sales_records: List[dict],
        forecast_demand: List[float]
    ) -> Optional[dict]:
        """Calculate revenue-related business metrics."""
        if not sales_records or not forecast_demand:
            return None
        
        total_actual_revenue = sum(
            float(r.get("revenue", 0) or 0) for r in sales_records
        )
        total_forecast_demand = sum(forecast_demand)
        
        if total_actual_revenue == 0 and total_forecast_demand == 0:
            return None
        
        return {
            "total_actual_revenue": round(total_actual_revenue, 2),
            "total_forecast_demand": round(total_forecast_demand, 2),
            "revenue_growth_rate": 0.0,  # Would calculate from historical data
            "forecast_efficiency": round(
                total_actual_revenue / total_forecast_demand * 100, 2
            ) if total_forecast_demand > 0 else 0.0
        }