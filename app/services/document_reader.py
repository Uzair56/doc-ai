import io
from pathlib import Path

import docx
import pdfplumber
import pytesseract
from PIL import Image, ImageOps, ImageFilter

from app import config
from app.services.pdf_parser import extract_text

if config.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
MIN_PDF_TEXT_CHARS = 20
MAX_OCR_PAGES = 10
MIN_OCR_WIDTH = 2000
OCR_CONFIG = "--psm 6"


class UnsupportedDocumentError(Exception):
    pass


def _prepare_for_ocr(image):
    image = ImageOps.exif_transpose(image).convert("L")
    if image.width < MIN_OCR_WIDTH:
        scale = MIN_OCR_WIDTH / image.width
        image = image.resize((MIN_OCR_WIDTH, round(image.height * scale)), Image.LANCZOS)
    image = ImageOps.autocontrast(image)
    return image

def read_document(data: bytes, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(data)
    if suffix in IMAGE_TYPES:
        return _ocr_image(Image.open(io.BytesIO(data)))
    if suffix == ".docx":
        return _read_docx(data)
    if suffix == ".txt":
        return data.decode("utf-8", errors="replace").strip()
    raise UnsupportedDocumentError(f"Unsupported file type: {suffix or 'unknown'}")


def _read_pdf(data: bytes) -> str:
    text = extract_text(io.BytesIO(data))
    if len(text) >= MIN_PDF_TEXT_CHARS:
        return text
    return _ocr_pdf(data)


def _ocr_pdf(data: bytes) -> str:
    pages = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages[:MAX_OCR_PAGES]:
            image = page.to_image(resolution=200).original
            pages.append(_ocr_image(image))
    return "\n".join(pages).strip()


def _ocr_image(image: Image.Image) -> str:
    image = _prepare_for_ocr(image)
    return pytesseract.image_to_string(image, config=OCR_CONFIG).strip()


def _read_docx(data: bytes) -> str:
    document = docx.Document(io.BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts).strip()