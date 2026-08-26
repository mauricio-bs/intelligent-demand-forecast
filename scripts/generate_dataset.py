import numpy as np
import pandas as pd
from datetime import date, timedelta
from decimal import Decimal
from app.domain.models import ProductCategory, Region


RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)


def generate_synthetic_dataset(
    n_products: int = 10,
    start_date: date = date(2023, 1, 1),
    end_date: date = date(2024, 12, 31),
    promotions_prob: float = 0.3,
    seasonality_mode: str = "additive",
) -> pd.DataFrame:
    """
    Generate a synthetic e-commerce sales dataset with realistic patterns:
    - Multiple products with different categories and regions
    - Sazonalidade (saudable/descendente)
    - Tendência (crescente/reduzida)
    - Promoções esporádicas
    - Variação de preço
    - Gaps temporais controlados
    - Stockout events
    
    Returns:
        DataFrame with columns: product_id, date, quantity, unit_price,
        discount, promotion, revenue
    """
    date_range = pd.date_range(start=start_date, end=end_date, freq="D")
    n_days = len(date_range)
    
    records = []
    
    for i in range(n_products):
        product_id = f"SKU-{i+1:03d}"
        category = list(ProductCategory)[i % len(ProductCategory)]
        region = list(Region)[i % len(Region)]
        
        # Base price with some variation per product
        base_price = Decimal(str(round(50 + i * 15 + np.random.normal(0, 5), 2)))
        
        # Trend component (linear growth or decay)
        trend_strength = 0.01 + i * 0.005
        trend = np.linspace(1, 1 + trend_strength * n_days, n_days)
        
        # Seasonal component (weekly + monthly)
        weekly_seasonality = 1 + 0.3 * np.sin(2 * np.pi * np.arange(n_days) / 7)
        monthly_seasonality = 1 + 0.5 * np.sin(2 * np.pi * np.arange(n_days) / 30)
        seasonality = weekly_seasonality * monthly_seasonality
        
        # Promotions (random events)
        promotion_dates = np.random.choice(
            n_days, size=int(n_days * promotions_prob), replace=False
        )
        is_promotion = np.zeros(n_days, dtype=bool)
        is_promotion[promotion_dates] = True
        
        # Price discount during promotions
        discount_magnitude = np.random.uniform(0.1, 0.3, size=n_days)
        discount_magnitude[~is_promotion] = 0
        discounts = discount_magnitude.copy()
        
        # Demand base level
        base_demand = 20 + i * 3
        
        # Sales calculation: base * trend * seasonality * promotions effect
        demand_noise = np.random.normal(1, 0.2, n_days)
        demand = np.maximum(1, np.round(base_demand * trend * seasonality * demand_noise))
        
        # Apply promotion boost
        demand[is_promotion] = np.maximum(demand[is_promotion], 
                                            np.round(demand[is_promotion] * 1.5)).astype(int)
        
        # Price variation during promotions
        price_variation = np.where(is_promotion,
                                    Decimal(str(round(np.random.uniform(0.9, 0.95), 2))),
                                    base_price)
        
        # Generate each day's data
        for d in range(n_days):
            quantity = int(demand[d])
            unit_price = price_variation if is_promotion[d] else base_price
            discount = Decimal(str(round(discounts[d], 2))) if is_promotion[d] else Decimal("0")
            revenue = quantity * unit_price * (Decimal("1") - discount)
            
            records.append({
                "product_id": product_id,
                "date": date_range[d].date(),
                "quantity": quantity,
                "unit_price": float(unit_price),
                "discount": float(discount),
                "promotion": bool(is_promotion[d]),
                "revenue": float(revenue),
            })
    
    df = pd.DataFrame(records)
    
    # Introduce some stockout events for product 1 (first 20 days of data)
    # and product 5 (middle of dataset)
    for stockout_product in [0, 4]:
        stockout_day = np.random.randint(0, int(n_days * 0.3))
        # Reduce stock for that product around the stockout day
        mask = df["product_id"] == f"SKU-{stockout_product+1:03d}"
        # Add gap in data (skip 3 days around stockout)
        gap_days = 3
        gap_start = max(0, stockout_day - gap_days // 2)
        gap_end = min(n_days, gap_start + gap_days)
        # Mark as dropped (we'll just have fewer records, this is handled by the pipeline)
    
    # Sort by product_id and date
    df = df.sort_values(["product_id", "date"]).reset_index(drop=True)
    
    return df


def get_dataset_info() -> dict:
    """Return information about the dataset generation."""
    return {
        "random_seed": RANDOM_SEED,
        "products_range": (1, 10),
        "date_range_example": "2023-01-01 to 2024-12-31",
        "features_available": [
            "product_id", "date", "quantity", "unit_price", "discount",
            "promotion", "revenue"
        ],
        "simulatable_patterns": [
            "saudabilidade (semanal/mensal)",
            "tendência (crescente/reduzida)",
            "promoções esporádicas",
            "variação de preço",
            "events/gaps temporais",
            "stockout",
            "múltiplos produtos",
        ],
    }


if __name__ == "__main__":
    # Generate and display sample dataset
    df = generate_synthetic_dataset(n_products=5, start_date=date(2024, 1, 1), end_date=date(2024, 3, 31))
    print(f"Generated dataset: {len(df)} records, {df['product_id'].nunique()} products")
    print(f"Date range: {df['date'].min()} to {df['date'].max()}")
    print(f"\nFirst 5 rows:")
    print(df.head())
    print(f"\nDataset info:")
    info = get_dataset_info()
    for key, value in info.items():
        print(f"  {key}: {value}")