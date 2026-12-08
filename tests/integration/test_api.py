from fastapi.testclient import TestClient

from src.api.app import app


def test_health_endpoint_returns_healthy_status() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
