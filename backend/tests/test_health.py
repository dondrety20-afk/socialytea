from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_private_owner_routes_require_authentication():
    response = client.get("/owner/overview")
    assert response.status_code == 401
