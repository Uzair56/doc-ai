from openai import OpenAI
from pydantic import ValidationError

from app import config
from app.schemas.invoice import Invoice

SYSTEM_PROMPT = """You extract data from invoices.
Reply with a single JSON object and nothing else.
Fields: supplier (string), invoice_number (string), date (YYYY-MM-DD),
net_total (number, before VAT), vat (number), total (number, including VAT).
Convert dates to YYYY-MM-DD. Use plain numbers without currency symbols or commas."""


def get_client() -> OpenAI:
    return OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)


def extract_invoice(text: str, client: OpenAI | None = None, max_retries: int = 1) -> Invoice:
    client = client or get_client()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": text},
    ]
    last_error = None
    options = {}
    if config.LLM_TEMPERATURE:
        options["temperature"] = float(config.LLM_TEMPERATURE)
    for _ in range(max_retries + 1):
        response = client.chat.completions.create(
            model=config.LLM_MODEL,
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