from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ocr_requires_authentication():
    response = client.post("/v1/ocr/jobs", files={"file": ("sample.pdf", b"%PDF-1.7", "application/pdf")})
    assert response.status_code == 401
