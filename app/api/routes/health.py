# Simple "is the server running?" endpoint for monitoring tools.

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
# Does not touch the LLM or OCR, so it only proves the web server itself is up.
def health():
    return {"status": "ok"}