from pathlib import Path

import pytest
from PIL import Image

from app.ocr import _recognize, process_document
from app.config import settings


def test_process_image_returns_page_and_cleans_file(tmp_path, monkeypatch):
    image_path = tmp_path / "sample.png"
    Image.new("RGB", (80, 40), "white").save(image_path)
    monkeypatch.setattr("app.ocr.pytesseract.image_to_string", lambda *args, **kwargs: "OpenMCP")
    result = process_document(str(image_path), ".png")
    assert result["page_count"] == 1
    assert result["pages"][0]["text"] == "OpenMCP"
    assert not image_path.exists()


def test_invalid_image_is_cleaned(tmp_path):
    image_path = tmp_path / "invalid.png"
    image_path.write_bytes(b"not an image")
    with pytest.raises(Exception):
        process_document(str(image_path), ".png")
    assert not image_path.exists()


def test_pixel_limit_is_checked_before_rgb_conversion(monkeypatch):
    image = Image.new("L", (4, 4), 255)
    monkeypatch.setattr(settings, "max_image_pixels", 15)

    def unexpected_conversion(*args, **kwargs):
        raise AssertionError("RGB conversion must not run for an oversized image")

    monkeypatch.setattr(Image.Image, "convert", unexpected_conversion)
    with pytest.raises(ValueError, match="pixel limit"):
        _recognize(image)
