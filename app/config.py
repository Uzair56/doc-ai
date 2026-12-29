import os

from dotenv import load_dotenv

load_dotenv()

LLM_BASE_URL = os.getenv("LLM_BASE_URL") or None
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE")) if os.getenv("LLM_TEMPERATURE") else None
TESSERACT_CMD = os.getenv("TESSERACT_CMD") or None

IMAGE_MODE = os.getenv("IMAGE_MODE", "verify").lower()
if IMAGE_MODE not in {"text", "fallback", "vision", "verify"}:
    raise ValueError("IMAGE_MODE must be text, fallback, vision or verify")


VISION_MODEL = os.getenv("VISION_MODEL") or None