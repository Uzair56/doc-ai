# Upload endpoint: receives a file, runs the pipeline, and turns every known
# failure into a clear HTTP error for the caller.

import pytesseract
from fastapi import APIRouter, HTTPException, UploadFile
from openai import OpenAIError
from pydantic import ValidationError

from app.schemas.extraction import ExtractionResult
from app.services.document_reader import UnsupportedDocumentError
from app.services.pipeline import NoTextError, UnreadableFileError, process_upload

router = APIRouter()
# Largest accepted upload: 10 MB.
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


# response_model makes FastAPI validate the response and describe it in the docs.
# This is a normal "def" (not async), so FastAPI runs it in a worker thread and the
# slow OCR/LLM calls do not block other requests.
@router.post("/extract", response_model=ExtractionResult)
def extract_document(file: UploadFile):
    # Read one byte more than the limit: enough to know the file is too big
    # without loading a huge upload into memory.
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        # 413 = payload too large.
        raise HTTPException(status_code=413, detail="File too large (10 MB maximum).")
    try:
        # The filename can be missing, so fall back to "" (treated as an unknown type).
        return process_upload(data, file.filename or "")
    # 415 = unsupported media type, e.g. an .exe file.
    except UnsupportedDocumentError as error:
        raise HTTPException(status_code=415, detail=str(error))
    # 503 = server problem: Tesseract is missing, the user's file is not to blame.
    except pytesseract.TesseractNotFoundError:
        raise HTTPException(status_code=503, detail="OCR engine is not installed on the server.")
    # 422 = the type is supported, but this file could not be opened.
    except UnreadableFileError:
        raise HTTPException(status_code=422, detail="Could not read this file. It may be corrupted.")
    # 422 = the file opened fine but contains no text (e.g. a blank page).
    except NoTextError:
        raise HTTPException(status_code=422, detail="No readable text found in this document.")
    # 422 = the model's answer still failed the Invoice checks after the retry.
    except ValidationError:
        raise HTTPException(status_code=422, detail="Could not extract a valid invoice.")
    # 502 = the LLM service failed (network, bad key, rate limit, ...).
    except OpenAIError:
        raise HTTPException(status_code=502, detail="The language model service is unavailable.")