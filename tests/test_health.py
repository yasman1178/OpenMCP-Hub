from fastapi.testclient import TestClient

from app.main import app, _has_valid_image_signature

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ocr_requires_authentication():
    response = client.post("/v1/ocr/jobs", files={"file": ("sample.pdf", b"%PDF-1.7", "application/pdf")})
    assert response.status_code == 401


def test_image_signatures_match_the_declared_extension():
    assert _has_valid_image_signature(".webp", b"RIFF0000WEBP")
    assert _has_valid_image_signature(".png", b"\x89PNG\r\n\x1a\n")
    assert not _has_valid_image_signature(".png", b"\xff\xd8\xff")
    assert not _has_valid_image_signature(".webp", b"RIFF0000NOPE")
