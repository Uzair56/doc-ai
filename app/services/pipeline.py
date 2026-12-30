# The main workflow: takes an uploaded file and decides which reader(s) to use,
# depending on the file type and IMAGE_MODE.

from pathlib import Path

import pytesseract
from pydantic import ValidationError

from app import config
from app.schemas.extraction import ExtractionResult
from app.services.document_reader import UnsupportedDocumentError, read_document
from app.services.extractor import extract_invoice, extract_invoice_from_image
from app.services.review import REVIEW_FIELDS, describe_value, fields_that_disagree

# Image types that can be sent to the vision model. Other images (.tif, .bmp) are not
# listed here, so they always use OCR.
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


# Vision only: the model looks at the picture directly.
def _from_image(data: bytes, mime: str) -> ExtractionResult:
    invoice = extract_invoice_from_image(data, mime)
    return ExtractionResult(invoice=invoice, method="vision")


# Get the text from the file, turning unexpected errors into UnreadableFileError.
def _read_text(data: bytes, filename: str) -> str:
    try:
        return read_document(data, filename)
    # These two already have a clear meaning (and their own HTTP status), so pass them on.
    except (UnsupportedDocumentError, pytesseract.TesseractNotFoundError):
        raise
    # Anything else means the file is broken. "from error" keeps the original cause.
    except Exception as error:
        raise UnreadableFileError() from error


# "verify" mode: read the image twice in independent ways and compare the results.
def _verified(data: bytes, filename: str, mime: str) -> ExtractionResult:
    # Reader 1: the vision model. Its values are the ones that get returned.
    vision_invoice = extract_invoice_from_image(data, mime)

    # Reader 2: OCR, then the LLM on the OCR text.
    text = _read_text(data, filename)
    # OCR found nothing, so nothing was confirmed: flag every field for review.
    if not text:
        return ExtractionResult(invoice=vision_invoice, method="vision", needs_review=list(REVIEW_FIELDS))
    try:
        text_invoice = extract_invoice(text)
    # OCR text gave no valid invoice, so again nothing was confirmed.
    except ValidationError:
        return ExtractionResult(invoice=vision_invoice, method="vision", needs_review=list(REVIEW_FIELDS))

    # Both readers worked: flag only the fields where they disagree.
    flagged = fields_that_disagree(vision_invoice, text_invoice)
    return ExtractionResult(
        invoice=vision_invoice,
        method="both",
        needs_review=flagged,
       # {key: value for ...} is a dictionary comprehension: one entry per flagged field
        alternatives={field: describe_value(text_invoice, field) for field in flagged},
    )

# Entry point, called by the API route.
def process_upload(data: bytes, filename: str) -> ExtractionResult:
    # None when the file is not an image the vision model accepts.
    mime = IMAGE_MIME_TYPES.get(Path(filename).suffix.lower())
    # IMAGE_MODE only applies to those images; everything else uses the text path.
    mode = config.IMAGE_MODE if mime else "text"

    if mode == "vision":
        return _from_image(data, mime)

    if mode == "verify":
        return _verified(data, filename, mime)

    # From here on the mode is "text" or "fallback": try the text path first.
    try:
        text = _read_text(data, filename)
    except (UnsupportedDocumentError, pytesseract.TesseractNotFoundError):
        raise
    except Exception as error:
        raise UnreadableFileError() from error

    # Text was found, so ask the LLM for the fields.
    if text:
        try:
            return ExtractionResult(invoice=extract_invoice(text), method="text")
        # In "text" mode an invalid result is an error. In "fallback" mode, carry on to vision.
        except ValidationError:
            if mode != "fallback":
                raise
    # No text at all: an error in "text" mode, while "fallback" carries on to vision.
    elif mode != "fallback":
        raise NoTextError()

    # Only reached in "fallback" mode, after the text path failed.
    return _from_image(data, mime)