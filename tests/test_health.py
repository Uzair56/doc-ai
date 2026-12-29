# Test for the health check endpoint.

from fastapi.testclient import TestClient

from app.main import app

# Sends requests to the app directly, without starting a real server.
client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}