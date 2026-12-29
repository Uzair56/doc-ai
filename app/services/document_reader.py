# Turns any supported file (PDF, image, Word, text) into plain text.
# Images and scanned PDFs go through OCR with Tesseract.

import io
from pathlib import Path

import docx
import pdfplumber
import pytesseract
from PIL import Image, ImageOps, ImageFilter

from app import config
from app.services.pdf_parser import extract_text

# Use the configured Tesseract path; otherwise pytesseract looks for it on PATH.
if config.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD

# File extensions that are treated as images.
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
# A PDF with less text than this is assumed to be a scan and is sent to OCR.
MIN_PDF_TEXT_CHARS = 20
# OCR is slow, so only the first 10 pages of a scanned PDF are read.
MAX_OCR_PAGES = 10
# Smaller images are enlarged to this width (pixels); Tesseract misreads tiny text.
MIN_OCR_WIDTH = 2000
# Page mode 6 = "treat the page as one block of text". The default mode returned
# nothing on tilted phone photos.
OCR_CONFIG = "--psm 6"


# Raised when the file extension is not one we can read.
class UnsupportedDocumentError(Exception):
    pass


# Clean up an image so that Tesseract reads it more accurately.
def _prepare_for_ocr(image):
    # Apply the rotation the phone saved in the photo, then convert to grayscale ("L").
    image = ImageOps.exif_transpose(image).convert("L")
    # Enlarge small images, keeping the same proportions.
    if image.width < MIN_OCR_WIDTH:
        scale = MIN_OCR_WIDTH / image.width
        # LANCZOS is a high-quality resize filter that keeps letter edges clear.
        image = image.resize((MIN_OCR_WIDTH, round(image.height * scale)), Image.LANCZOS)
    # Stretch the contrast so faint text stands out. Sharpening is left out on purpose:
    # testing showed it could erase text.
    image = ImageOps.autocontrast(image)
    return image

# Main function of this file: choose the right reader from the file extension.
def read_document(data: bytes, filename: str) -> str:
    # Lowercase, so ".PDF" and ".pdf" are treated the same.
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return _read_pdf(data)
    if suffix in IMAGE_TYPES:
        # BytesIO makes the raw bytes behave like an open file.
        return _ocr_image(Image.open(io.BytesIO(data)))
    if suffix == ".docx":
        return _read_docx(data)
    if suffix == ".txt":
        # Bytes that are not valid UTF-8 become a replacement character, not an error.
        return data.decode("utf-8", errors="replace").strip()
    # Nothing matched. "unknown" is used when the file has no extension.
    raise UnsupportedDocumentError(f"Unsupported file type: {suffix or 'unknown'}")


# Read the PDF's own text first (fast and exact); use OCR only if there is hardly any.
def _read_pdf(data: bytes) -> str:
    text = extract_text(io.BytesIO(data))
    if len(text) >= MIN_PDF_TEXT_CHARS:
        return text
    return _ocr_pdf(data)


# For scanned PDFs: turn each page into a picture and run OCR on it.
def _ocr_pdf(data: bytes) -> str:
    pages = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages[:MAX_OCR_PAGES]:
            # Render at 200 dpi; ".original" is the plain Pillow image of the page.
            image = page.to_image(resolution=200).original
            pages.append(_ocr_image(image))
    return "\n".join(pages).strip()


# Clean the image, then let Tesseract read it.
def _ocr_image(image: Image.Image) -> str:
    image = _prepare_for_ocr(image)
    return pytesseract.image_to_string(image, config=OCR_CONFIG).strip()


# Word files: collect the normal paragraphs first, then the contents of the tables.
def _read_docx(data: bytes) -> str:
    document = docx.Document(io.BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs]
    # Tables are stored separately from paragraphs, so they need their own loop.
    for table in document.tables:
        for row in table.rows:
            # One line per table row, with cells separated by " | " so columns stay readable.
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts).strip()