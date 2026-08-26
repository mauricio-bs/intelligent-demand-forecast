"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2024-01-15 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("region", sa.String(50), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("cost_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("current_stock", sa.Integer(), nullable=False, default=0),
        sa.Column("reorder_point", sa.Integer(), nullable=False, default=0),
        sa.Column("lead_time_days", sa.Integer(), nullable=False, default=7),
        sa.Column("safety_stock_days", sa.Integer(), nullable=False, default=7),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    op.create_table(
        "sales",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("discount", sa.Numeric(5, 4), nullable=False, default=0),
        sa.Column("promotion", sa.Boolean(), nullable=False, default=False),
        sa.Column("revenue", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_index("ix_sales_product_date", "sales", ["product_id", "date"])

    op.create_table(
        "inventory",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("stock_level", sa.Integer(), nullable=False),
        sa.Column("reserved_stock", sa.Integer(), nullable=False, default=0),
        sa.Column("available_stock", sa.Integer(), nullable=False),
        sa.Column("incoming_stock", sa.Integer(), nullable=False, default=0),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_index("ix_inventory_product_date", "inventory", ["product_id", "date"])

    op.create_table(
        "forecasts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("forecast_horizon", sa.Integer(), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_index("ix_forecasts_product_generated", "forecasts", ["product_id", "generated_at"])

    op.create_table(
        "forecast_points",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("forecast_id", sa.Integer(), sa.ForeignKey("forecasts.id"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("predicted_demand", sa.Numeric(10, 2), nullable=False),
        sa.Column("lower_bound", sa.Numeric(10, 2), nullable=True),
        sa.Column("upper_bound", sa.Numeric(10, 2), nullable=True),
    )

    op.create_index("ix_forecast_points_forecast_date", "forecast_points", ["forecast_id", "date"])

    op.create_table(
        "forecast_metrics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("forecast_id", sa.Integer(), sa.ForeignKey("forecasts.id"), nullable=False),
        sa.Column("metric_name", sa.String(50), nullable=False),
        sa.Column("metric_value", sa.Numeric(10, 4), nullable=False),
        sa.Column("dataset_version", sa.String(50), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "model_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("version", sa.String(50), nullable=False),
        sa.Column("model_type", sa.String(50), nullable=False),
        sa.Column("parameters", postgresql.JSONB(), nullable=False),
        sa.Column("features", postgresql.JSONB(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(), nullable=False),
        sa.Column("dataset_version", sa.String(50), nullable=False),
        sa.Column("mlflow_run_id", sa.String(100), nullable=True),
        sa.Column("stage", sa.String(20), nullable=False, default="Development"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("recommended_quantity", sa.Integer(), nullable=False),
        sa.Column("expected_demand_lead_time", sa.Numeric(10, 2), nullable=False),
        sa.Column("safety_stock", sa.Numeric(10, 2), nullable=False),
        sa.Column("current_inventory", sa.Integer(), nullable=False),
        sa.Column("coverage_days", sa.Numeric(10, 2), nullable=False),
        sa.Column("urgency", sa.String(20), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("calculated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "explanations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.String(50), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("forecast_id", sa.Integer(), sa.ForeignKey("forecasts.id"), nullable=False),
        sa.Column("forecast_change_pct", sa.Numeric(10, 2), nullable=True),
        sa.Column("historical_trend", sa.String(50), nullable=False),
        sa.Column("promotion_active", sa.Boolean(), nullable=False, default=False),
        sa.Column("price_change_pct", sa.Numeric(10, 2), nullable=True),
        sa.Column("top_features", postgresql.JSONB(), nullable=False),
        sa.Column("stockout_risk", sa.Numeric(5, 4), nullable=True),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("llm_model", sa.String(100), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("explanations")
    op.drop_table("recommendations")
    op.drop_table("model_versions")
    op.drop_table("forecast_metrics")
    op.drop_table("forecast_points")
    op.drop_table("forecasts")
    op.drop_table("inventory")
    op.drop_table("sales")
    op.drop_table("products")