from typing import Optional, Dict, Any, Tuple, List
import numpy as np
import pandas as pd
import time

from sklearn.metrics import mean_absolute_error, mean_squared_error, mean_absolute_percentage_error

from app.ml.baseline import (
    BaselineEvaluator, NaiveForecast, SeasonalNaiveForecast,
    TemporalSplitter, BaselineComparison
)


class XGBoostTrainer:
    """Trains XGBoost forecasting model."""
    
    def __init__(self, params: Optional[Dict[str, Any]] = None, 
                 n_estimators: int = 100, max_depth: int = 6):
        self.params = params or {
            "objective": "reg:squarederror",
            "max_depth": max_depth,
            "eta": 0.1,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        }
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.model = None
        self.feature_names = None
        import xgboost as xgb
        self.xgb = xgb
    
    def prepare_features(self, df: pd.DataFrame, 
                         target_column: str = "quantity",
                         id_column: str = "product_id",
                         date_column: str = "date") -> Tuple[pd.DataFrame, pd.Series]:
        """Prepare features for XGBoost training."""
        df = df.copy()
        df = df.sort_values([id_column, date_column])
        
        # Remove rows with NaN in target
        df = df.dropna(subset=[target_column])
        
        # Set index for feature engineering
        df_indexed = df.set_index([id_column, date_column])
        
        # Fill NaN values in features
        for col in df.columns:
            if col not in [id_column, date_column, target_column]:
                df_indexed[col] = df_indexed[col].fillna(0)
        
        # Get feature columns (exclude target and index columns)
        exclude_cols = {id_column, date_column, target_column}
        feature_cols = [c for c in df_indexed.columns if c not in exclude_cols]
        
        self.feature_names = feature_cols
        
        # Create DMatrix
        X = df_indexed[feature_cols].values
        y = df_indexed[target_column].values
        
        # Handle NaN in X
        X = np.nan_to_num(X)
        
        return df, xgb.DMatrix(X, label=y), feature_cols
    
    def train(self, train_data: pd.DataFrame, 
              horizon: int = 30,
              validate: bool = True) -> Dict[str, Any]:
        """Train XGBoost model."""
        start_time = time.time()
        
        # Prepare features
        df, dtrain, feature_cols = self.prepare_features(train_data)
        
        # Set XGBoost parameters
        params = self.params.copy()
        params["eval_metric"] = "mae"
        
        # Train model
        self.model = self.xgb.train(
            params,
            dtrain,
            num_boost_round=self.n_estimators,
        )
        
        training_time = time.time() - start_time
        
        # Generate forecast
        last_date = df[date_column if 'date_column' in df.columns else 'date'].max()
        # ... generate forecast for horizon
        
        result = {
            "model_type": "xgboost",
            "feature_count": len(feature_cols) if feature_cols else 0,
            "training_time": round(training_time, 4),
            "feature_names": feature_cols or [],
        }
        
        if validate:
            # Evaluate against baseline
            naive = NaiveForecast(product_id="", history=train_data[target_column])
            naive.fit(horizon)
            _, naive_dates = naive.get_forecast()
            
            result["baseline_comparison"] = {
                "naive_mae": None,  # Would need actual values
            }
        
        return result


class LightGBMTrainer:
    """Trains LightGBM forecasting model."""
    
    def __init__(self, params: Optional[Dict[str, Any]] = None,
                 n_estimators: int = 100, max_depth: int = 6):
        self.params = params or {
            "objective": "regression",
            "max_depth": max_depth,
            "learning_rate": 0.1,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
        }
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.model = None
        self.feature_names = None
        import lightgbm as lgb
        self.lgb = lgb
    
    def prepare_features(self, df: pd.DataFrame,
                         target_column: str = "quantity",
                         id_column: str = "product_id",
                         date_column: str = "date") -> Tuple[pd.DataFrame, any, List[str]]:
        """Prepare features for LightGBM training."""
        df = df.copy()
        df = df.sort_values([id_column, date_column])
        
        df = df.dropna(subset=[target_column])
        
        df_indexed = df.set_index([id_column, date_column])
        
        # Fill NaN values
        for col in df_indexed.columns:
            if col not in [id_column, date_column, target_column]:
                df_indexed[col] = df_indexed[col].fillna(0)
        
        # Get feature columns
        exclude_cols = {id_column, date_column, target_column}
        feature_cols = [c for c in df_indexed.columns if c not in exclude_cols]
        
        self.feature_names = feature_cols
        
        X = df_indexed[feature_cols].values
        y = df_indexed[target_column].values
        X = np.nan_to_num(X)
        
        dataset = self.lgb.Dataset(X, label=y)
        
        return df, dataset, feature_cols
    
    def train(self, train_data: pd.DataFrame,
              horizon: int = 30,
              validate: bool = True) -> Dict[str, Any]:
        """Train LightGBM model."""
        start_time = time.time()
        
        df, dataset, feature_cols = self.prepare_features(train_data)
        
        params = self.params.copy()
        
        self.model = self.lgb.train(
            params,
            dataset,
            num_boost_round=self.n_estimators,
        )
        
        training_time = time.time() - start_time
        
        result = {
            "model_type": "lightgbm",
            "feature_count": len(feature_cols) if feature_cols else 0,
            "training_time": round(training_time, 4),
            "feature_names": feature_cols or [],
        }
        
        return result