from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import settings
from app.api.routes import health, products, forecasts, inventory, recommendations, explanations
from app.infrastructure.database import init_db, close_db
from app.infrastructure.metrics import create_metrics_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Intelligent Demand Forecasting API",
        description="Predictive Intelligence for demand forecasting with ML explainability and AI-powered insights",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.is_development else ["http://localhost:8501"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    create_metrics_middleware(app)

    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    app.include_router(health.router, prefix="/health", tags=["health"])
    app.include_router(products.router, prefix="/products", tags=["products"])
    app.include_router(forecasts.router, prefix="/forecasts", tags=["forecasts"])
    app.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
    app.include_router(recommendations.router, prefix="/recommendations", tags=["recommendations"])
    app.include_router(explanations.router, prefix="/explanations", tags=["explanations"])

    return app


app = create_app()