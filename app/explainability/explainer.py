from typing import Optional, List, Dict, Any
import numpy as np
import pandas as pd

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

from app.domain.models import (
    FeatureImportance, ForecastExplanation, Product
)
from app.ml.baseline import BaselineEvaluator


class ModelExplainer:
    """ML explainability using SHAP and feature importance."""
    
    def __init__(self, model, X_data: np.ndarray, feature_names: List[str]):
        self.model = model
        self.X_data = X_data
        self.feature_names = feature_names
        self.shap_values = None
        self.hasp_shap = HAS_SHAP
    
    def explain_shap(self, instance_index: int = 0) -> Dict[str, Any]:
        """Generate SHAP explanation for a specific instance."""
        if not self.hasp_shap:
            return self._fallback_feature_importance()
        
        try:
            # Create Explainer
            explainer = shap.TreeExplainer(self.model) if hasattr(self.model, 'feature_importances_') else shap.Explainer(self.model, self.X_data)
            
            # Calculate SHAP values
            self.shap_values = explainer(self.X_data[:5])
            
            # Get explanation for specific instance
            instance_shap = self.shap_values[instance_index]
            
            # Format feature importance
            feature_importance = []
            for i, (feature_name, shap_value) in enumerate(zip(self.feature_names, instance_shap)):
                feature_importance.append({
                    "feature": feature_name,
                    "importance": float(shap_value),
                    "direction": "increase" if shap_value > 0 else "decrease"
                })
            
            # Sort by absolute importance
            feature_importance.sort(key=lambda x: abs(x["importance"]), reverse=True)
            
            return {
                "method": "shap",
                "instance_index": instance_index,
                "feature_importance": feature_importance,
                "base_value": float(self.shap_values.base_values[instance_index]) if self.shap_values else 0.0
            }
            
        except Exception as e:
            # Fall back to feature importance if SHAP fails
            return self._fallback_feature_importance()
    
    def _fallback_feature_importance(self) -> Dict[str, Any]:
        """Fallback feature importance using model's built-in importance."""
        if hasattr(self.model, 'feature_importances_'):
            importances = self.model.feature_importances_
        elif hasattr(self.model, 'coef_'):
            importances = np.abs(self.model.coef_)
        else:
            importances = np.zeros(len(self.feature_names))
        
        feature_importance = []
        for i, (feature_name, importance) in enumerate(zip(self.feature_names, importances)):
            feature_importance.append({
                "feature": feature_name,
                "importance": float(importance),
                "rank": i + 1
            })
        
        # Sort by importance descending
        feature_importance.sort(key=lambda x: x["importance"], reverse=True)
        
        return {
            "method": "feature_importance_fallback",
            "instance_index": 0,
            "feature_importance": feature_importance,
            "base_value": 0.0
        }


class ForecastExplainer:
    """Generates natural language explanations for forecasts using structured context."""
    
    @staticmethod
    def explain_forecast(
        product: Product,
        forecast_change_pct: Optional[float],
        historical_trend: str,
        promotion_active: bool,
        price_change_pct: Optional[float],
        top_features: List[FeatureImportance],
        stockout_risk: Optional[float] = None,
        llm_context: Optional[Dict[str, Any]] = None
    ) -> ForecastExplanation:
        """Generate forecast explanation based on structured context."""
        
        # Determine trend label
        trend_labels = {
            "increasing": "increasing",
            "decreasing": "decreasing", 
            "stable": "stable"
        }
        trend = trend_labels.get(historical_trend, "stable")
        
        # Determine promotion status
        promo_status = "active" if promotion_active else "inactive"
        
        # Build top factors string
        top_factors_str = ""
        if top_features:
            factors = []
            for i, feat in enumerate(top_features[:3]):
                sign = "+" if feat.importance > 0 else ""
                factors.append(f"{sign}{feat.importance:.1f}% {feat.feature_name}")
            top_factors_str = ". " + ". ".join(factors) + "."
        
        # Build explanation text
        explanation_parts = []
        
        # Forecast change
        if forecast_change_pct is not None:
            explanation_parts.append(
                f"The forecast {'increased' if forecast_change_pct > 0 else 'decreased'} by {abs(forecast_change_pct):.1f}%"
            )
        
        # Trend
        explanation_parts.append(f"the {trend} historical trend")
        
        # Promotion
        explanation_parts.append(f"the {promo_status} promotional campaign")
        
        # Price change
        if price_change_pct is not None:
            explanation_parts.append(
                f"a {abs(price_change_pct):.1f}% {'price increase' if price_change_pct < 0 else 'price decrease'}"
            )
        
        # Top factors
        if top_factors_str:
            explanation_parts.append(f"due to {top_factors_str.strip('.')}")
        
        # Stockout risk
        if stockout_risk is not None:
            risk_pct = stockout_risk * 100
            explanation_parts.append(
                f"with a {risk_pct:.0f}% stockout risk"
            )
        
        # Combine into final explanation
        explanation_text = " ".join(explanation_parts) + "." if explanation_parts else "No significant changes detected."
        
        # Generate timestamp
        from datetime import datetime
        generated_at = datetime.utcnow()
        
        # Create ForecastExplanation object
        explanation = ForecastExplanation(
            product_id=product.id,
            forecast_change_pct=forecast_change_pct,
            historical_trend=trend,
            promotion_active=promotion_active,
            price_change_pct=price_change_pct,
            top_features=top_features,
            stockout_risk=stockout_risk,
            explanation_text=explanation_text,
            generated_at=generated_at,
            llm_model="rule-based"
        )
        
        return explanation


class LLMSafetyChecker:
    """Checks LLM explanations for safety boundaries."""
    
    @staticmethod
    def check_explanation(explanation_text: str, data_available: bool) -> bool:
        """Verify explanation doesn't violate LLM safety rules."""
        violations = []
        
        # Check for invented data
        if "invented" in explanation_text.lower() or "hallucinated" in explanation_text.lower():
            violations.append("mentions invented data")
        
        # Check for causal claims without evidence
        if "because" in explanation_text.lower() and data_available is False:
            violations.append("asserts causality without evidence")
        
        # Check for correlation presented as causality
        if "associated with" in explanation_text.lower() or "linked to" in explanation_text.lower():
            # This is allowed with proper qualification
            pass
        
        # Check for hidden uncertainty
        if "however" in explanation_text.lower() and "uncertain" not in explanation_text.lower():
            violations.append("potentially hides uncertainty")
        
        if violations:
            # Log but don't block - these are warnings
            import warnings
            warnings.warn(f"Explanation safety concerns: {violations}")
            return False
        
        return True