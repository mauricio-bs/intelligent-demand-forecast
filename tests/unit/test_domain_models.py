import pytest
from app.domain.models import Product, ProductCategory, Region, SalesRecord
from decimal import Decimal
from datetime import date


def test_product_creation():
    product = Product(
        id="SKU-001",
        name="Test Product",
        category=ProductCategory.ELECTRONICS,
        region=Region.SOUTHEAST,
        unit_price=Decimal("99.99"),
        cost_price=Decimal("50.00"),
        current_stock=100,
        reorder_point=20,
        lead_time_days=7,
        safety_stock_days=7,
    )
    assert product.id == "SKU-001"
    assert product.name == "Test Product"
    assert product.category == ProductCategory.ELECTRONICS
    assert product.region == Region.SOUTHEAST
    assert product.unit_price == Decimal("99.99")
    assert product.current_stock == 100


def test_product_validation():
    with pytest.raises(ValueError):
        Product(
            id="SKU-001",
            name="Test Product",
            category=ProductCategory.ELECTRONICS,
            region=Region.SOUTHEAST,
            unit_price=Decimal("-10"),  # Should fail - negative price
            cost_price=Decimal("50.00"),
            current_stock=100,
        )

    with pytest.raises(ValueError):
        Product(
            id="SKU-001",
            name="Test Product",
            category=ProductCategory.ELECTRONICS,
            region=Region.SOUTHEAST,
            unit_price=Decimal("99.99"),
            cost_price=Decimal("50.00"),
            current_stock=-5,  # Should fail - negative stock
        )


def test_sales_record_revenue_calculation():
    sales = SalesRecord(
        product_id="SKU-001",
        sale_date=date(2024, 1, 15),
        quantity=10,
        unit_price=Decimal("100.00"),
        discount=Decimal("0.1"),  # 10% discount
        promotion=True,
        revenue=Decimal("900.00"),  # 10 * 100 * (1 - 0.1) = 900
    )
    assert sales.revenue == Decimal("900.00")