from datetime import date
from enum import Enum
from typing import Optional, Tuple
import pandas as pd
import numpy as np

from app.domain.models import ProductCategory, Region


class DataQualityLevel(str, Enum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class DataIssue:
    def __init__(
        self,
        level: DataQualityLevel,
        message: str,
        column: Optional[str] = None,
        row_index: Optional[int] = None,
        value: Optional = None,
    ):
        self.level = level
        self.message = message
        self.column = column
        self.row_index = row_index
        self.value = value

    def __repr__(self):
        return f"[{self.level.value}] {self.message}"


class DataQualityReport:
    def __init__(self):
        self.issues: list[DataIssue] = []

    def add_issue(self, level: DataQualityLevel, message: str, **kwargs):
        self.issues.append(DataIssue(level, message, **kwargs))

    def has_errors(self) -> bool:
        return any(issue.level == DataQualityLevel.ERROR for issue in self.issues)

    def has_warnings(self) -> bool:
        return any(issue.level == DataQualityLevel.WARNING for issue in self.issues)

    def summary(self) -> dict:
        return {
            "total_issues": len(self.issues),
            "errors": sum(1 for i in self.issues if i.level == DataQualityLevel.ERROR),
            "warnings": sum(1 for i in self.issues if i.level == DataQualityLevel.WARNING),
            "info": sum(1 for i in self.issues if i.level == DataQualityLevel.INFO),
        }


# Type aliases for validation results
ValidationResult = Tuple[pd.DataFrame, DataQualityReport]


def validate_missing_values(df: pd.DataFrame, report: DataQualityReport) -> None:
    """Validate and report missing values."""
    for col in df.columns:
        missing_count = df[col].isnull().sum()
        if missing_count > 0:
            if missing_count > len(df) * 0.5:
                report.add_issue(
                    DataQualityLevel.ERROR,
                    f"Column '{col}' has {missing_count} missing values ({missing_count/len(df)*100:.1f}%)",
                    column=col,
                )
            elif missing_count > len(df) * 0.2:
                report.add_issue(
                    DataQualityLevel.WARNING,
                    f"Column '{col}' has {missing_count} missing values ({missing_count/len(df)*100:.1f}%)",
                    column=col,
                )
            else:
                report.add_issue(
                    DataQualityLevel.INFO,
                    f"Column '{col}' has {missing_count} missing values ({missing_count/len(df)*100:.1f}%)",
                    column=col,
                )


def validate_negative_values(
    df: pd.DataFrame, 
    columns: list[str], 
    report: DataQualityReport
) -> None:
    """Validate no negative values in specified columns."""
    for col in columns:
        if col in df.columns:
            negative_count = (df[col] < 0).sum()
            if negative_count > 0:
                report.add_issue(
                    DataQualityLevel.ERROR,
                    f"Column '{col}' has {negative_count} negative values",
                    column=col,
                )


def validate_future_dates(
    df: pd.DataFrame, 
    date_column: str, 
    reference_date: date,
    report: DataQualityReport
) -> None:
    """Validate no future dates relative to reference date."""
    if date_column in df.columns:
        future_count = (df[date_column] > reference_date).sum()
        if future_count > 0:
            report.add_issue(
                DataQualityLevel.ERROR,
                f"Column '{date_column}' has {future_count} future dates",
                column=date_column,
            )


def validate_duplicate_records(
    df: pd.DataFrame, 
    subset: Optional[list[str]] = None,
    report: Optional[DataQualityReport] = None
) -> DataQualityReport:
    """Validate no duplicate records."""
    report = report or DataQualityReport()
    
    dupes = df.duplicated(subset=subset).sum()
    if dupes > 0:
        report.add_issue(
            DataQualityLevel.ERROR,
            f"Found {dupes} duplicate records",
        )
    
    return report


def validate_product_existence(
    df: pd.DataFrame, 
    product_column: str = "product_id",
    valid_products: Optional[list[str]] = None,
    report: Optional[DataQualityReport] = None
) -> DataQualityReport:
    """Validate all products exist in the valid products list."""
    report = report or DataQualityReport()
    
    if valid_products and product_column in df.columns:
        invalid_products = set(df[product_column].unique()) - set(valid_products)
        if invalid_products:
            report.add_issue(
                DataQualityLevel.ERROR,
                f"Found {len(invalid_products)} invalid product IDs",
                column=product_column,
            )
    
    return report


def clean_missing_values(
    df: pd.DataFrame, 
    strategy: str = "fill",
    fill_value: Optional[float] = None
) -> pd.DataFrame:
    """Handle missing values using specified strategy."""
    df = df.copy()
    
    if strategy == "fill":
        if fill_value is not None:
            df = df.fillna(fill_value)
        else:
            df = df.fillna(0)
    elif strategy == "drop":
        df = df.dropna()
    elif strategy == "interpolate":
        df = df.interpolate()
    
    return df


def compute_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Compute revenue column from quantity and price."""
    df = df.copy()
    if "quantity" in df.columns and "unit_price" in df.columns:
        df["revenue"] = df["quantity"] * df["unit_price"]
    return df


def add_business_flags(
    df: pd.DataFrame,
    current_date: Optional[date] = None
) -> pd.DataFrame:
    """Add business-related derived features."""
    df = df.copy()
    
    if "date" in df.columns:
        df["year"] = df["date"].dt.year
        df["month"] = df["date"].dt.month
        df["day_of_week"] = df["date"].dt.dayofweek
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
    
    if "promotion" in df.columns:
        df["is_promotion_active"] = df["promotion"].astype(int)
    
    if current_date and "date" in df.columns:
        df["days_since_ref"] = (current_date - df["date"]).dt.days
    
    return df


def engineer_temporal_features(
    df: pd.DataFrame,
    date_column: str = "date",
    value_column: str = "quantity",
    product_id_column: str = "product_id",
    lags: list[int] = None,
    rolling_windows: list[int] = None,
) -> pd.DataFrame:
    """Engineer temporal features for time series forecasting."""
    df = df.sort_values([product_id_column, date_column]).copy()
    
    if lags is None:
        lags = [1, 7, 14, 28]
    
    if rolling_windows is None:
        rolling_windows = [7, 14, 28]
    
    df = df.set_index([product_id_column, date_column])
    
    # Lag features
    for lag in lags:
        df[f"{value_column}_lag_{lag}"] = df[value_column].shift(lag)
    
    # Rolling mean features
    for window in rolling_windows:
        df[f"{value_column}_rolling_mean_{window}"] = (
            df[value_column].rolling(window, min_periods=1).mean()
        )
        df[f"{value_column}_rolling_std_{window}"] = (
            df[value_column].rolling(window, min_periods=1).std()
        )
    
    # Reset index
    df = df.reset_index()
    
    # Day of week feature
    if date_column in df.columns:
        df["day_of_week"] = df[date_column].dt.dayofweek
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
    
    # Month feature
    if date_column in df.columns:
        df["month"] = df[date_column].dt.month
    
    return df