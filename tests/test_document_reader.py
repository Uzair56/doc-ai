import io

import docx
import pytest
import pytesseract
from PIL import Image, ImageDraw, ImageFont

from app.services.document_reader import UnsupportedDocumentError, read_document


def tesseract_available() -> bool:
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


needs_ocr = pytest.mark.skipif(not tesseract_available(), reason="Tesseract not installed")


def make_text_image() -> Image.Image:
    image = Image.new("RGB", (900, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 60), "INVOICE 4821", fill="black", font=ImageFont.load_default(size=48))
    return image


def test_text_file():
    assert read_document(b"hello", "note.txt") == "hello"


def test_docx_file():
    document = docx.Document()
    document.add_paragraph("Supplier: Acme Ltd")
    buffer = io.BytesIO()
    document.save(buffer)
    assert "Acme Ltd" in read_document(buffer.getvalue(), "inv.docx")


def test_text_pdf():
    with open("data/samples/invoice_01.pdf", "rb") as f:
        text = read_document(f.read(), "invoice_01.pdf")
    assert "INV-" in text


def test_unsupported_type():
    with pytest.raises(UnsupportedDocumentError):
        read_document(b"x", "old.doc")


@needs_ocr
def test_image_uses_ocr():
    buffer = io.BytesIO()
    make_text_image().save(buffer, format="PNG")
    assert "4821" in read_document(buffer.getvalue(), "photo.png")


@needs_ocr
def test_scanned_pdf_falls_back_to_ocr():
    buffer = io.BytesIO()
    make_text_image().save(buffer, format="PDF")
    assert "4821" in read_document(buffer.getvalue(), "scan.pdf")