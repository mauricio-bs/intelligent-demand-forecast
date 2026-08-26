# Intelligent Demand Forecasting

Predictive Intelligence for demand forecasting - a professional ML system for e-commerce demand prediction with stockout risk analysis, reorder recommendations, and AI-powered explanations.

## Architecture

```
Historical Data → Data Ingestion → Validation/Cleaning → Feature Engineering → Model Training → Evaluation → MLflow Registry → Forecast Service (FastAPI) → Business Metrics + AI Explanation → Dashboard
```

## Features

- **Multi-product forecasting** for 7, 30, 90-day horizons
- **Feature engineering** with temporal and business features (lags, rolling stats, holidays, promotions)
- **Time-series validation** with walk-forward validation
- **Baseline models** (Naive, Seasonal Naive) for comparison
- **Gradient boosting models** (XGBoost/LightGBM)
- **MLOps** with MLflow experiment tracking and model registry
- **Stockout risk** calculation with probability and estimated dates
- **Reorder recommendations** based on demand, lead time, safety stock
- **AI explanations** using LLMs with structured context (no hallucination)
- **REST API** with FastAPI and Pydantic validation
- **PostgreSQL** for data persistence
- **Observability** with Prometheus metrics and structured logging
- **Dashboard** with Streamlit for visualization
- **Docker Compose** for local development

## Tech Stack

- **Core**: Python 3.12, uv, Ruff, MyPy, Pytest
- **Data**: Polars, Pandas, NumPy
- **ML**: scikit-learn, XGBoost, LightGBM, Statsmodels, SHAP
- **API**: FastAPI, Pydantic, SQLAlchemy, asyncpg
- **MLOps**: MLflow
- **Database**: PostgreSQL
- **Monitoring**: Prometheus, Grafana
- **Containerization**: Docker, Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.12+ (for local development)

### Using Docker (Recommended)

```bash
# Copy environment file
cp .env.example .env

# Start all services
docker compose up -d

# Services available at:
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
# Dashboard: http://localhost:8501
# MLflow: http://localhost:5000
# Grafana: http://localhost:3000 (admin/admin)
# Prometheus: http://localhost:9090
# MinIO: http://localhost:9001 (minio/minio123)
```

### Local Development

```bash
# Install dependencies
make install-dev

# Install pre-commit hooks
make pre-commit

# Start database and MLflow only
docker compose up -d postgres redis mlflow minio

# Run database migrations
make db-migrate

# Start API server
make run-api

# Start dashboard (separate terminal)
make run-dashboard
```

## Commands

```bash
# Code quality
make check          # Run all checks (lint, format, typecheck)
make lint           # Run ruff linter
make format         # Format with ruff
make typecheck      # Run mypy

# Testing
make test           # Run all tests
make test-unit      # Unit tests only
make test-integration  # Integration tests
make test-e2e       # E2E tests
make test-cov       # With coverage

# ML Operations
make train          # Train model
make evaluate       # Evaluate model
make forecast PRODUCT=SKU-001 HORIZON=30  # Generate forecast
make mlflow-ui      # Open MLflow UI

# Database
make db-migrate     # Run migrations
make db-revision MSG="message"  # Create migration
make db-reset       # Reset database

# Docker
make docker-up      # Start all services
make docker-down    # Stop all services
make docker-logs    # View logs
make docker-build   # Build images
```

## Project Structure

```
intelligent-demand-forecasting/
├── app/
│   ├── api/           # FastAPI routes and schemas
│   ├── application/   # Application services
│   ├── domain/        # Domain models
│   ├── infrastructure/ # Database, metrics, logging
│   ├── ml/            # ML pipeline, models, features
│   ├── cli.py         # CLI commands
│   ├── config.py      # Configuration
│   └── main.py        # FastAPI app
├── data/
│   ├── raw/           # Raw data
│   ├── processed/     # Cleaned data
│   └── features/      # Engineered features
├── dashboard/         # Streamlit dashboard
├── docker/            # Docker configs (prometheus, grafana)
├── docs/              # Documentation
├── mlruns/            # MLflow runs
├── notebooks/         # Jupyter notebooks
├── scripts/           # Utility scripts
├── tests/
│   ├── unit/          # Unit tests
│   ├── integration/   # Integration tests
│   └── e2e/           # End-to-end tests
├── pyproject.toml     # Project config
├── docker-compose.yml # Docker services
├── Dockerfile         # Docker image
├── Makefile           # Common commands
└── .env.example       # Environment template
```

## API Endpoints

```
GET  /health                    # Health check
GET  /products                  # List products
POST /products                  # Create product
GET  /products/{id}             # Get product
PATCH /products/{id}            # Update product
DELETE /products/{id}           # Delete product
POST /products/{id}/sales       # Add sales record
GET  /products/{id}/sales       # Get sales history

POST /forecasts                 # Generate forecast
GET  /forecasts/{product_id}    # Get latest forecast
GET  /forecasts/{product_id}/history  # Forecast history
GET  /forecasts/{product_id}/metrics  # Forecast metrics

GET  /inventory/{product_id}/risk     # Stockout risk
GET  /inventory/{product_id}/projection  # Inventory projection

GET  /recommendations/{product_id}    # Reorder recommendation

GET  /explanations/{product_id}       # AI explanation
POST /explanations                    # Generate explanation
```

## Development Phases

1. **Foundation** - Project setup, dependencies, Docker, config
2. **Dataset** - Data ingestion, validation, cleaning, storage
3. **Baseline** - Naive forecasting, metrics, temporal evaluation
4. **ML** - Feature engineering, XGBoost/LightGBM, training, evaluation
5. **MLOps** - MLflow tracking, model registry, versioning
6. **Forecast Service** - FastAPI, PostgreSQL, prediction endpoints
7. **Business Intelligence** - Stockout risk, reorder recommendations, metrics
8. **Explainability** - SHAP, feature importance, LLM explanations
9. **Dashboard** - Product selection, history, forecast, risks, AI explanations
10. **Production Readiness** - Tests, logging, metrics, monitoring, docs
11. **Advanced** - Data drift, model drift, automated retraining

## Configuration

Copy `.env.example` to `.env` and configure:

```env
ENVIRONMENT=development
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/demand_forecast
MLFLOW_TRACKING_URI=http://localhost:5000
LLM_API_KEY=your-openai-key  # Optional, for AI explanations
```

## License

MIT