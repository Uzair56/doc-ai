# Central settings. Every value comes from environment variables or the .env file,
# so secrets and machine-specific paths never need to be written in the code.

import os

from dotenv import load_dotenv

# Copy the values from .env into the environment (real environment variables win).
load_dotenv()

# Address of the LLM server. Empty means None, which makes the client use OpenAI.
# For a local Ollama server use http://localhost:11434/v1.
LLM_BASE_URL = os.getenv("LLM_BASE_URL") or None
# Secret key for the LLM service.
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
# Name of the model used to turn text into invoice fields.
LLM_MODEL = os.getenv("LLM_MODEL", "")
# Optional randomness setting. None means "do not send it, use the model's default".
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE")) if os.getenv("LLM_TEMPERATURE") else None
# Full path to the Tesseract program, only needed when it is not on PATH.
TESSERACT_CMD = os.getenv("TESSERACT_CMD") or None

# How photos and scans are read:
#   text     = OCR, then the LLM
#   fallback = OCR + LLM first, vision model only if that fails
#   vision   = vision model only
#   verify   = both readers, and flag the fields where they disagree (default)
IMAGE_MODE = os.getenv("IMAGE_MODE", "verify").lower()
# Stop at startup if the mode is misspelled, instead of failing on the first upload.
if IMAGE_MODE not in {"text", "fallback", "vision", "verify"}:
    raise ValueError("IMAGE_MODE must be text, fallback, vision or verify")


# Optional separate model for images. None means LLM_MODEL is used for images too.
VISION_MODEL = os.getenv("VISION_MODEL") or None