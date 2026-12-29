# Tests for reading text out of each supported file type.

import io

import docx
import pytest
import pytesseract
from PIL import Image, ImageDraw, ImageFont

from app.services.document_reader import UnsupportedDocumentError, read_document


# Checks whether the Tesseract program is installed on this machine.
def tesseract_available() -> bool:
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


# Marker that skips the OCR tests when Tesseract is missing, instead of failing them.
needs_ocr = pytest.mark.skipif(not tesseract_available(), reason="Tesseract not installed")


# Draws a simple picture containing "INVOICE 4821" (also used by the debug scripts).
def make_text_image() -> Image.Image:
    image = Image.new("RGB", (900, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.text((20, 60), "INVOICE 4821", fill="black", font=ImageFont.load_default(size=48))
    return image


def test_text_file():
    assert read_document(b"hello", "note.txt") == "hello"


# Builds a small Word file in memory and reads it back.
def test_docx_file():
    document = docx.Document()
    document.add_paragraph("Supplier: Acme Ltd")
    buffer = io.BytesIO()
    document.save(buffer)
    assert "Acme Ltd" in read_document(buffer.getvalue(), "inv.docx")


# A digital PDF is read directly, without OCR.
def test_text_pdf():
    with open("data/samples/invoice_01.pdf", "rb") as f:
        text = read_document(f.read(), "invoice_01.pdf")
    assert "INV-" in text


# The old .doc format is not supported and must raise our own error.
def test_unsupported_type():
    with pytest.raises(UnsupportedDocumentError):
        read_document(b"x", "old.doc")


# A PNG has no stored text, so finding the number proves that OCR ran.
@needs_ocr
def test_image_uses_ocr():
    buffer = io.BytesIO()
    make_text_image().save(buffer, format="PNG")
    assert "4821" in read_document(buffer.getvalue(), "photo.png")


# A PDF that only contains a picture must fall back to OCR.
@needs_ocr
def test_scanned_pdf_falls_back_to_ocr():
    buffer = io.BytesIO()
    make_text_image().save(buffer, format="PDF")
    assert "4821" in read_document(buffer.getvalue(), "scan.pdf")