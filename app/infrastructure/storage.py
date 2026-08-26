from typing import Optional, List
import json
from datetime import datetime

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy import select, insert, update, delete, and_
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.infrastructure.database import engine, async_session_maker
from app.domain.models import Product, ProductCategory, Region, SalesRecord


class ProductStorage:
    """Handles product data storage in PostgreSQL."""
    
    @staticmethod
    async def create_product(product_data: dict) -> Product:
        """Create a new product in the database."""
        async with async_session_maker() as session:
            # Check if product already exists
            stmt = select(Product).where(Product.id == product_data.get("id"))
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()
            
            if existing:
                # Update existing product
                for key, value in product_data.items():
                    setattr(existing, key, value)
                await session.commit()
                await session.refresh(existing)
                return existing
            
            # Create new product
            product = Product(**product_data)
            session.add(product)
            await session.commit()
            await session.refresh(product)
            return product
    
    @staticmethod
    async def get_product(product_id: str) -> Optional[Product]:
        """Get a product by ID."""
        async with async_session_maker() as session:
            stmt = select(Product).where(Product.id == product_id)
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    
    @staticmethod
    async def list_products(
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        region: Optional[str] = None,
    ) -> tuple[list[Product], int]:
        """List products with optional filtering."""
        async with async_session_maker() as session:
            stmt = select(Product)
            
            if category:
                stmt = stmt.where(Product.category == category)
            if region:
                stmt = stmt.where(Product.region == region)
            
            stmt = stmt.offset(skip).limit(limit)
            
            result = await session.execute(stmt)
            products = result.scalars().all()
            
            # Count total
            count_stmt = select(Product)
            if category:
                count_stmt = count_stmt.where(Product.category == category)
            if region:
                count_stmt = count_stmt.where(Product.region == region)
            count_result = await session.execute(count_stmt)
            total = count_result.scalar()
            
            return list(products), total


class SalesRecordStorage:
    """Handles sales record storage in PostgreSQL."""
    
    @staticmethod
    async def create_sales_record(record_data: dict) -> SalesRecord:
        """Create a new sales record."""
        async with async_session_maker() as session:
            record = SalesRecord(**record_data)
            session.add(record)
            await session.commit()
            await session.refresh(record)
            return record
    
    @staticmethod
    async def get_sales_history(
        product_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 1000,
    ) -> list[SalesRecord]:
        """Get sales history for a product."""
        async with async_session_maker() as session:
            stmt = select(SalesRecord).where(SalesRecord.product_id == product_id)
            
            if start_date:
                stmt = stmt.where(SalesRecord.date >= start_date)
            if end_date:
                stmt = stmt.where(SalesRecord.date <= end_date)
            
            stmt = stmt.order_by(SalesRecord.date.desc()).limit(limit)
            
            result = await session.execute(stmt)
            return list(result.scalars().all())


class DataStorage:
    """Main storage class for all data operations."""
    
    @staticmethod
    async def export_to_csv(df: pd.DataFrame, filepath: str, **kwargs) -> None:
        """Export DataFrame to CSV."""
        df.to_csv(filepath, index=False, **kwargs)
    
    @staticmethod
    async def export_to_parquet(df: pd.DataFrame, filepath: str, **kwargs) -> None:
        """Export DataFrame to Parquet."""
        df.to_parquet(filepath, index=False, **kwargs)
    
    @staticmethod
    async def import_from_csv(filepath: str, **kwargs) -> pd.DataFrame:
        """Import data from CSV."""
        return pd.read_csv(filepath, **kwargs)