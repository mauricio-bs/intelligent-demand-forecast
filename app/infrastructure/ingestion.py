from typing import Optional, List
import pandas as pd
import numpy as np

from app.infrastructure.pipeline import (
    DataQualityReport,
    DataIssue,
    DataQualityLevel,
    validate_missing_values,
    validate_negative_values,
    validate_duplicate_records,
    validate_product_existence,
    clean_missing_values,
    add_business_flags,
    engineer_temporal_features,
)


class DataIngestionError(Exception):
    """Custom exception for data ingestion errors."""
    pass


class DataIngestion:
    """Handles data ingestion from various sources."""
    
    def __init__(self, valid_products: Optional[List[str]] = None):
        self.valid_products = valid_products or []
    
    def load_csv(self, filepath: str, **kwargs) -> tuple[pd.DataFrame, DataQualityReport]:
        """Load data from CSV file with validation."""
        report = DataQualityReport()
        
        try:
            df = pd.read_csv(filepath, **kwargs)
        except Exception as e:
            raise DataIngestionError(f"Failed to read CSV file: {e}")
        
        # Standardize column names
        df.columns = df.columns.str.strip().str.lower()
        
        # Validate required columns
        required_columns = {"product_id", "date", "quantity", "unit_price"}
        missing_required = required_columns - set(df.columns)
        if missing_required:
            for col in missing_required:
                report.add_issue(
                    DataQualityLevel.ERROR,
                    f"Missing required column: '{col}'",
                    column=col,
                )
        
        # Run validations
        validate_missing_values(df, report)
        validate_negative_values(df, ["quantity", "unit_price"], report)
        validate_duplicate_records(df, report=report)
        validate_product_existence(df, valid_products=self.valid_products, report=report)
        
        # Compute derived columns
        df = compute_revenue(df)
        
        return df, report
    
    def load_from_dataframe(
        self, 
        df: pd.DataFrame, 
        add_features: bool = True
    ) -> tuple[pd.DataFrame, DataQualityReport]:
        """Load and validate data from a pandas DataFrame."""
        report = DataQualityReport()
        
        # Standardize column names
        df.columns = df.columns.str.strip().str.lower()
        
        # Run validations
        validate_missing_values(df, report)
        validate_negative_values(df, ["quantity", "unit_price"], report)
        validate_duplicate_records(df, report=report)
        validate_product_existence(df, valid_products=self.valid_products, report=report)
        
        # Compute derived columns
        df = compute_revenue(df)
        
        # Add business flags
        if add_features:
            from datetime import date as d_date
            current = d_date.today()
            df = add_business_flags(df, current_date=current)
        
        # Engineer temporal features
        df = engineer_temporal_features(df)
        
        return df, report
    
    def validate_and_clean(
        self, 
        df: pd.DataFrame
    ) -> tuple[pd.DataFrame, DataQualityReport]:
        """Full validation and cleaning pipeline."""
        report = DataQualityReport()
        
        # Standardize column names
        df.columns = df.columns.str.strip().str.lower()
        
        # Validate
        validate_missing_values(df, report)
        validate_negative_values(df, ["quantity", "unit_price"], report)
        validate_duplicate_records(df, report=report)
        validate_product_existence(df, valid_products=self.valid_products, report=report)
        
        # Clean missing values
        df = clean_missing_values(df, strategy="fill", fill_value=0)
        
        # Compute revenue
        df = compute_revenue(df)
        
        # Add business flags
        from datetime import date as d_date
        current = d_date.today()
        df = add_business_flags(df, current_date=current)
        
        # Engineer temporal features
        df = engineer_temporal_features(df)
        
        return df, report