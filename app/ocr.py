from pathlib import Path
import warnings

import fitz
import pytesseract
from PIL import Image, ImageOps

from app.config import settings

Image.MAX_IMAGE_PIXELS = settings.max_image_pixels
warnings.simplefilter("error", Image.DecompressionBombWarning)


def _recognize(image: Image.Image) -> str:
    # Check dimensions before conversion: RGB conversion can allocate a large buffer.
    if image.width * image.height > settings.max_image_pixels:
        raise ValueError("Image exceeds configured pixel limit")
    image = ImageOps.exif_transpose(image)
    if image.width * image.height > settings.max_image_pixels:
        raise ValueError("Image exceeds configured pixel limit")
    image = image.convert("RGB")
    text = pytesseract.image_to_string(image, lang=settings.ocr_language, config="--psm 6")
    return text[:1_000_000]


def process_document(file_path: str, suffix: str) -> dict:
    path = Path(file_path)
    try:
        pages = []
        if suffix == ".pdf":
            with fitz.open(path) as document:
                if document.is_encrypted:
                    raise ValueError("Encrypted PDFs are not supported")
                if document.page_count < 1 or document.page_count > settings.max_pdf_pages:
                    raise ValueError("PDF page count is outside configured limits")
                for index, page in enumerate(document):
                    estimated_pixels = page.rect.width * page.rect.height * 4
                    if estimated_pixels > settings.max_image_pixels:
                        raise ValueError("PDF page dimensions exceed configured pixel limit")
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    if pixmap.width * pixmap.height > settings.max_image_pixels:
                        raise ValueError("Rendered PDF page exceeds configured pixel limit")
                    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
                    pages.append({"page": index + 1, "text": _recognize(image)})
        else:
            with Image.open(path) as source:
                source.verify()
            with Image.open(path) as source:
                pages.append({"page": 1, "text": _recognize(source)})
        return {
            "pages": pages,
            "page_count": len(pages),
            "text": "\n\n".join(page["text"] for page in pages)[:1_000_000],
            "language": settings.ocr_language,
            "engine": "tesseract",
        }
    finally:
        path.unlink(missing_ok=True)
