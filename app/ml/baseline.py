from typing import Optional, Tuple, List
import numpy as np
import pandas as pd
from datetime import date, datetime, timedelta

from app.domain.models import Product, ProductCategory, Region, SalesRecord


class BaselineForecast:
    """Base class for baseline forecasting models."""
    
    def __init__(self, product_id: str, history: pd.Series):
        self.product_id = product_id
        self.history = history
        self.forecast_horizon: Optional[int] = None
        self.forecast: Optional[np.ndarray] = None
        self.forecast_dates: Optional[np.ndarray] = None
    
    def fit(self, horizon: int) -> "BaselineForecast":
        """Fit the model and generate forecast."""
        self.forecast_horizon = horizon
        self._generate_forecast()
        return self
    
    def _generate_forecast(self):
        """Generate forecast - to be implemented by subclasses."""
        raise NotImplementedError
    
    def get_forecast(self) -> Tuple[np.ndarray, np.ndarray]:
        """Get forecast values and dates."""
        if self.forecast is None or self.forecast_dates is None:
            raise ValueError("Model not fitted yet")
        return self.forecast, self.forecast_dates


class NaiveForecast(BaselineForecast):
    """Naive Forecast: forecast(t) = sales(t-1)
    
    The simplest baseline - yesterday's sales as today's forecast.
    """
    
    def _generate_forecast(self):
        n = len(self.history)
        forecast_values = self.history.values[:-1]  # sales(t-1)
        forecast_horizon = self.forecast_horizon or len(forecast_values)
        
        # Pad or truncate to match horizon
        if len(forecast_values) >= forecast_horizon:
            self.forecast = forecast_values[:forecast_horizon]
        else:
            # Repeat the last value
            last_value = forecast_values[-1] if len(forecast_values) > 0 else 0
            self.forecast = np.full(forecast_horizon, last_value)
        
        # Generate forecast dates
        last_date = self.history.index[-1]
        self.forecast_dates = np.array([
            last_date + timedelta(days=i+1) for i in range(forecast_horizon)
        ])


class SeasonalNaiveForecast(BaselineForecast):
    """Seasonal Naive Forecast: forecast(t) = sales(t-7)
    
    Uses the same day from the previous week as the forecast.
    """
    
    def _generate_forecast(self):
        forecast_horizon = self.forecast_horizon or 7
        
        # Get the last 7 days of history for each forecast point
        history_values = self.history.values
        
        forecasts = []
        forecast_dates_list = []
        
        for i in range(forecast_horizon):
            # Get sales from 7 periods ago
            if i + 7 < len(history_values):
                forecasts.append(history_values[i + 7])
            else:
                # Fall back to last available value
                forecasts.append(history_values[-1] if len(history_values) > 0 else 0)
            
            # Generate forecast date
            last_date = self.history.index[-1]
            forecast_dates_list.append(last_date + timedelta(days=i+1))
        
        self.forecast = np.array(forecasts)
        self.forecast_dates = np.array(forecast_dates_list)


class BaselineEvaluator:
    """Evaluates baseline models against metrics."""
    
    @staticmethod
    def calculate_mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Mean Absolute Error."""
        return float(np.mean(np.abs(y_true - y_pred)))
    
    @staticmethod
    def calculate_rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Root Mean Squared Error."""
        return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    
    @staticmethod
    def calculate_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Mean Absolute Percentage Error."""
        mask = y_true != 0
        if not np.any(mask):
            return 0.0
        return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)
    
    @staticmethod
    def calculate_wape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """Weighted Absolute Percentage Error."""
        return float(np.sum(np.abs(y_true - y_pred)) / np.sum(np.abs(y_true))) * 100
    
    @staticmethod
    def evaluate(
        y_true: np.ndarray,
        y_pred: np.ndarray,
    ) -> dict:
        """Evaluate forecast with all metrics."""
        mae = BaselineEvaluator.calculate_mae(y_true, y_pred)
        rmse = BaselineEvaluator.calculate_rmse(y_true, y_pred)
        mape = BaselineEvaluator.calculate_mape(y_true, y_pred)
        wape = BaselineEvaluator.calculate_wape(y_true, y_pred)
        
        return {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "mape": round(mape, 2) if mape > 0 else 0.0,
            "wape": round(wape, 2),
        }


class TemporalSplitter:
    """Provides temporal train/test split strategies for time series."""
    
    @staticmethod
    def walk_forward_split(
        data: pd.DataFrame,
        train_size: float = 0.7,
        test_size: float = 0.3,
        gap: int = 0,
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """Walk-forward validation split.
        
        Splits data chronologically, training on earlier data and testing on later data.
        Includes an optional gap between train and test to prevent look-ahead bias.
        
        Returns list of (train, test) tuples.
        """
        n = len(data)
        train_count = int(n * train_size)
        
        splits = []
        train_end = train_count
        test_start = train_end + gap
        
        while test_start < n:
            train_data = data.iloc[:train_end].copy()
            test_data = data.iloc[test_start:min(test_start + int(n * test_size), n)].copy()
            
            splits.append((train_data, test_data))
            
            # Move window forward
            train_end = train_end + int(n * test_size) - gap
            test_start = train_end + gap
        
        return splits
    
    @staticmethod
    def time_series_split(
        data: pd.DataFrame,
        n_splits: int = 5,
        test_size: float = 0.2,
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """TimeSeriesSplit cross-validation.
        
        Creates n_splits train/test splits with increasing train sizes.
        
        Returns list of (train, test) tuples.
        """
        from sklearn.model_selection import TimeSeriesSplit
        
        tscv = TimeSeriesSplit(n_splits=n_splits, test_size=test_size)
        splits = []
        
        for train_index, test_index in tscv.split(data):
            train_data = data.iloc[train_index].copy()
            test_data = data.iloc[test_index].copy()
            splits.append((train_data, test_data))
        
        return splits


class BaselineComparison:
    """Compares baseline models against each other and against ML models."""
    
    def __init__(self, product_id: str):
        self.product_id = product_id
        self.baseline_results: dict = {}
    
    def compare_baselines(
        self,
        history: pd.Series,
        horizons: list[int] = [7, 30, 90],
    ) -> dict:
        """Compare Naive vs Seasonal Naive baselines across multiple horizons."""
        results = {}
        
        for horizon in horizons:
            # Naive forecast
            naive = NaiveForecast(product_id=self.product_id, history=history)
            naive.fit(horizon)
            naive_forecast, _ = naive.get_forecast()
            
            # Seasonal Naive forecast
            seasonal = SeasonalNaiveForecast(product_id=self.product_id, history=history)
            seasonal.fit(horizon)
            seasonal_forecast, _ = seasonal.get_forecast()
            
            # If we have actual values to compare against (for training data evaluation)
            # We'll use the history values shifted appropriately
            actual = history.values[horizon:] if len(history.values) > horizon else history.values
            
            naive_results = BaselineEvaluator.evaluate(
                actual[:len(naive_forecast)], naive_forecast
            ) if len(actual) >= len(naive_forecast) else {"mae": None, "rmse": None, "mape": None, "wape": None}
            
            seasonal_results = BaselineEvaluator.evaluate(
                actual[:len(seasonal_forecast)], seasonal_forecast
            ) if len(actual) >= len(seasonal_forecast) else {"mae": None, "rmse": None, "mape": None, "wape": None}
            
            results[horizon] = {
                "naive": naive_results,
                "seasonal_naive": seasonal_results,
                "naive_forecast": naive_forecast.tolist() if naive_forecast is not None else None,
                "seasonal_forecast": seasonal_forecast.tolist() if seasonal_forecast is not None else None,
            }
        
        self.baseline_results = results
        return results