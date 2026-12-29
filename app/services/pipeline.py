from pathlib import Path

import pytesseract
from pydantic import ValidationError

from app import config
from app.schemas.extraction import ExtractionResult
from app.services.document_reader import UnsupportedDocumentError, read_document
from app.services.extractor import extract_invoice, extract_invoice_from_image

IMAGE_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class NoTextError(Exception):
    """The document was read but contained no text."""


class UnreadableFileError(Exception):
    """The file is corrupted or could not be opened."""


def _from_image(data: bytes, mime: str) -> ExtractionResult:
    invoice = extract_invoice_from_image(data, mime)
    return ExtractionResult(invoice=invoice, method="vision")


def process_upload(data: bytes, filename: str) -> ExtractionResult:
    mime = IMAGE_MIME_TYPES.get(Path(filename).suffix.lower())
    mode = config.IMAGE_MODE if mime else "text"

    if mode == "vision":
        return _from_image(data, mime)

    try:
        text = read_document(data, filename)
    except (UnsupportedDocumentError, pytesseract.TesseractNotFoundError):
        raise
    except Exception as error:
        raise UnreadableFileError() from error

    if text:
        try:
            return ExtractionResult(invoice=extract_invoice(text), method="text")
        except ValidationError:
            if mode != "fallback":
                raise
    elif mode != "fallback":
        raise NoTextError()

    return _from_image(data, mime)