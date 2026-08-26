.PHONY: help install test lint format typecheck run-api run-dashboard run-pipeline train evaluate forecast clean docker-up docker-down docker-logs

# Default target
help:
	@echo "Intelligent Demand Forecasting - Available commands:"
	@echo ""
	@echo "Setup:"
	@echo "  install          Install dependencies with uv"
	@echo "  install-dev      Install development dependencies"
	@echo "  pre-commit       Install pre-commit hooks"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint             Run ruff linter"
	@echo "  format           Format code with ruff"
	@echo "  typecheck        Run mypy type checking"
	@echo "  check            Run all quality checks (lint, format, typecheck)"
	@echo ""
	@echo "Testing:"
	@echo "  test             Run all tests"
	@echo "  test-unit        Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  test-e2e         Run e2e tests only"
	@echo "  test-cov         Run tests with coverage"
	@echo ""
	@echo "Development:"
	@echo "  run-api          Run FastAPI server locally"
	@echo "  run-dashboard    Run Streamlit dashboard locally"
	@echo "  run-pipeline     Run data pipeline"
	@echo "  train            Train model"
	@echo "  evaluate         Evaluate model"
	@echo "  forecast         Generate forecast (usage: make forecast PRODUCT=SKU-001 HORIZON=30)"
	@echo ""
	@echo "Docker:"
	@echo "  docker-up        Start all services with docker compose"
	@echo "  docker-down      Stop all services"
	@echo "  docker-logs      View docker logs"
	@echo "  docker-build     Build docker images"
	@echo "  docker-shell     Open shell in api container"
	@echo ""
	@echo "Database:"
	@echo "  db-migrate       Run database migrations"
	@echo "  db-revision      Create new migration"
	@echo "  db-reset         Reset database (drop and recreate)"
	@echo ""
	@echo "MLflow:"
	@echo "  mlflow-ui        Open MLflow UI"
	@echo ""
	@echo "Cleanup:"
	@echo "  clean            Clean cache and build artifacts"

# Setup
install:
	uv sync --frozen

install-dev:
	uv sync --frozen --all-extras

pre-commit:
	uv run pre-commit install

# Code Quality
lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run mypy .

check: lint format typecheck

# Testing
test:
	uv run pytest

test-unit:
	uv run pytest tests/unit -v

test-integration:
	uv run pytest tests/integration -v

test-e2e:
	uv run pytest tests/e2e -v

test-cov:
	uv run pytest --cov=app --cov-report=term-missing --cov-report=html

# Development
run-api:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

run-dashboard:
	uv run streamlit run dashboard/app.py --server.port 8501

run-pipeline:
	uv run python -m app.cli pipeline

train:
	uv run python -m app.cli train

evaluate:
	uv run python -m app.cli evaluate

forecast:
	uv run python -m app.cli forecast --product $(PRODUCT) --horizon $(HORIZON)

# Docker
docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

docker-build:
	docker compose build

docker-shell:
	docker compose exec api bash

# Database
db-migrate:
	uv run alembic upgrade head

db-revision:
	uv run alembic revision --autogenerate -m "$(MSG)"

db-reset:
	docker compose down -v postgres
	docker compose up -d postgres
	sleep 5
	uv run alembic upgrade head

# MLflow
mlflow-ui:
	open http://localhost:5000

# Cleanup
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .coverage