from prometheus_client import Counter, Histogram, Gauge, Info
from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import time

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)

PREDICTION_COUNT = Counter(
    "predictions_total",
    "Total predictions made",
    ["model_version", "product_id"],
)

PREDICTION_ERRORS = Counter(
    "prediction_errors_total",
    "Total prediction errors",
    ["model_version", "error_type"],
)

MODEL_VERSION_INFO = Info("model_version", "Current model version info")

ACTIVE_CONNECTIONS = Gauge("active_connections", "Active database connections")


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response: Response = await call_next(request)
        duration = time.time() - start_time

        endpoint = request.url.path
        method = request.method
        status_code = response.status_code

        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status_code).inc()
        REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)

        return response


def create_metrics_middleware(app: FastAPI) -> None:
    app.add_middleware(MetricsMiddleware)

    @app.get("/metrics/info")
    async def metrics_info():
        return {
            "request_count": "Total HTTP requests by method, endpoint, status",
            "request_latency": "HTTP request latency in seconds",
            "prediction_count": "Total predictions by model version and product",
            "prediction_errors": "Total prediction errors by model version and error type",
            "model_version": "Current model version information",
        }