from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index_page_is_served():
    response = client.get("/")
    assert response.status_code == 200
    assert "Vaani" in response.text


def test_settings_use_test_environment():
    settings = get_settings()
    assert settings.sarvam_api_key == ""
    assert "vaani.db" not in settings.database_url
    assert settings.token_ttl_seconds == 7200
