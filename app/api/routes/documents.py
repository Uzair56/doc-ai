import pytesseract
from fastapi import APIRouter, HTTPException, UploadFile
from openai import OpenAIError
from pydantic import ValidationError

from app.schemas.invoice import Invoice
from app.services.document_reader import UnsupportedDocumentError, read_document
from app.services.extractor import extract_invoice

router = APIRouter()

MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.post("/extract", response_model=Invoice)
def extract_document(file: UploadFile):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (10 MB maximum).")

    try:
        text = read_document(data, file.filename or "")
    except UnsupportedDocumentError as error:
        raise HTTPException(status_code=415, detail=str(error))
    except pytesseract.TesseractNotFoundError:
        raise HTTPException(status_code=503, detail="OCR engine is not installed on the server.")
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this file. It may be corrupted.")

    if not text:
        raise HTTPException(status_code=422, detail="No readable text found in this document.")

    try:
        return extract_invoice(text)
    except ValidationError:
        raise HTTPException(status_code=422, detail="Could not extract a valid invoice.")
    except OpenAIError:
        raise HTTPException(status_code=502, detail="The language model service is unavailable.")