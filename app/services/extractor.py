# Asks the LLM for the invoice fields, from text or directly from an image, and
# validates the answer. An invalid answer is sent back to the model for correction.

from openai import OpenAI
from pydantic import ValidationError

from app import config
from app.schemas.invoice import Invoice

import base64

# Instructions sent with every request. The field names must match the Invoice schema.
SYSTEM_PROMPT = """You extract data from invoices.
Reply with a single JSON object and nothing else.
Fields: supplier (string), invoice_number (string), date (YYYY-MM-DD),
net_total (number, before VAT), vat (number), total (number, including VAT).
Convert dates to YYYY-MM-DD. Use plain numbers without currency symbols or commas.
Also include "line_items": a list with one object per invoice line, each with "description", "quantity", "unit_price" and "amount" (plain numbers). Use an empty list if there are no lines."""


# The OpenAI client also works with compatible servers such as Ollama (via base_url).
def get_client() -> OpenAI:
    return OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)


# Shared by the text and image versions: call the model, validate, retry if needed.
# "client" can be passed in, e.g. a fake one for tests.
def _run(messages: list, client: OpenAI | None, max_retries: int, model: str | None = None) -> Invoice:
    client = client or get_client()
    # Remember the latest validation error, to raise it if every attempt fails.
    last_error = None
    # Only send a temperature when one is set.
    # NOTE: 0 counts as "not set" here, so LLM_TEMPERATURE=0 is not sent to the model.
    options = {}
    if config.LLM_TEMPERATURE:
        options["temperature"] = float(config.LLM_TEMPERATURE)
    # One first attempt plus max_retries more.
    for _ in range(max_retries + 1):
        response = client.chat.completions.create(
            # Use the given model (vision), or the default LLM_MODEL.
            model=model or config.LLM_MODEL,
            messages=messages,
            # Ask the API to return a JSON object rather than free text.
            response_format={"type": "json_object"},
            **options
        )
        # The text of the model's answer.
        reply = response.choices[0].message.content
        try:
            # Parse and check the JSON in one step. If it is valid, we are done.
            return Invoice.model_validate_json(reply)
        except ValidationError as error:
            last_error = error
            # Show the model its own wrong answer, followed by the exact error to fix.
            messages.append({"role": "assistant", "content": reply})
            messages.append({
                "role": "user",
                "content": f"That was invalid: {error}. Reply with the corrected JSON only.",
            })
    # Every attempt was invalid, so let the caller decide what to do.
    raise last_error


# Extract from plain text (digital PDF, Word, text file or OCR output).
def extract_invoice(text: str, client: OpenAI | None = None, max_retries: int = 1) -> Invoice:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    return _run(messages, client, max_retries)


# Extract by sending the picture itself to a vision model, with no OCR involved.
def extract_invoice_from_image(
    data: bytes, mime_type: str, client: OpenAI | None = None, max_retries: int = 1
) -> Invoice:
    # Images travel inside the JSON request, so the bytes are encoded as base64 text.
    encoded = base64.b64encode(data).decode("ascii")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            # An image message has two parts: an instruction and the picture.
            "content": [
                {"type": "text", "text": "Extract the invoice fields from this image."},
                # A "data:" URL carries the image itself, so it does not have to be hosted anywhere.
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{encoded}"}},
                
            ],
        },
    ]
    # VISION_MODEL may be None; then _run uses LLM_MODEL.
    return _run(messages, client, max_retries, model=config.VISION_MODEL)