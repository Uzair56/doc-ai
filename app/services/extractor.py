from openai import OpenAI
from pydantic import ValidationError

from app import config
from app.schemas.invoice import Invoice

import base64

SYSTEM_PROMPT = """You extract data from invoices.
Reply with a single JSON object and nothing else.
Fields: supplier (string), invoice_number (string), date (YYYY-MM-DD),
net_total (number, before VAT), vat (number), total (number, including VAT).
Convert dates to YYYY-MM-DD. Use plain numbers without currency symbols or commas."""


def get_client() -> OpenAI:
    return OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)


def _run(messages: list, client: OpenAI | None, max_retries: int, model: str | None = None) -> Invoice:
    client = client or get_client()
    last_error = None
    options = {}
    if config.LLM_TEMPERATURE:
        options["temperature"] = float(config.LLM_TEMPERATURE)
    for _ in range(max_retries + 1):
        response = client.chat.completions.create(
            model=model or config.LLM_MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            **options
        )
        reply = response.choices[0].message.content
        try:
            return Invoice.model_validate_json(reply)
        except ValidationError as error:
            last_error = error
            messages.append({"role": "assistant", "content": reply})
            messages.append({
                "role": "user",
                "content": f"That was invalid: {error}. Reply with the corrected JSON only.",
            })
    raise last_error


def extract_invoice(text: str, client: OpenAI | None = None, max_retries: int = 1) -> Invoice:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    return _run(messages, client, max_retries)


def extract_invoice_from_image(
    data: bytes, mime_type: str, client: OpenAI | None = None, max_retries: int = 1
) -> Invoice:
    encoded = base64.b64encode(data).decode("ascii")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Extract the invoice fields from this image."},
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{encoded}"}},
                
            ],
        },
    ]
    return _run(messages, client, max_retries, model=config.VISION_MODEL)