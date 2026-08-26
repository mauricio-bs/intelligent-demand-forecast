import pytest
from app.config import Settings


@pytest.fixture(scope="session")
def test_settings():
    return Settings(
        ENVIRONMENT="test",
        LOG_LEVEL="DEBUG",
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        MLFLOW_TRACKING_URI="http://localhost:5000",
    )