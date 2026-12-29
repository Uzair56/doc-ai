from pathlib import Path

import pytesseract
from pydantic import ValidationError

from app import config
from app.schemas.extraction import ExtractionResult
from app.services.document_reader import UnsupportedDocumentError, read_document
from app.services.extractor import extract_invoice, extract_invoice_from_image
from app.services.review import REVIEW_FIELDS, fields_that_disagree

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


def _read_text(data: bytes, filename: str) -> str:
    try:
        return read_document(data, filename)
    except (UnsupportedDocumentError, pytesseract.TesseractNotFoundError):
        raise
    except Exception as error:
        raise UnreadableFileError() from error


def _verified(data: bytes, filename: str, mime: str) -> ExtractionResult:
    vision_invoice = extract_invoice_from_image(data, mime)

    text = _read_text(data, filename)
    if not text:
        return ExtractionResult(invoice=vision_invoice, method="vision", needs_review=list(REVIEW_FIELDS))
    try:
        text_invoice = extract_invoice(text)
    except ValidationError:
        return ExtractionResult(invoice=vision_invoice, method="vision", needs_review=list(REVIEW_FIELDS))

    flagged = fields_that_disagree(vision_invoice, text_invoice)
    return ExtractionResult(
        invoice=vision_invoice,
        method="both",
        needs_review=flagged,
        alternatives={field: str(getattr(text_invoice, field)) for field in flagged},
    )

def process_upload(data: bytes, filename: str) -> ExtractionResult:
    mime = IMAGE_MIME_TYPES.get(Path(filename).suffix.lower())
    mode = config.IMAGE_MODE if mime else "text"

    if mode == "vision":
        return _from_image(data, mime)

    if mode == "verify":
        return _verified(data, filename, mime)

    try:
        text = _read_text(data, filename)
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