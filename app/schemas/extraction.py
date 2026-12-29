# The shape of the API response: the invoice plus how far it can be trusted.

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.invoice import Invoice


class ExtractionResult(BaseModel):
    # The extracted (and validated) invoice fields.
    invoice: Invoice
    # Which reader produced the result: "text" (text/OCR + LLM), "vision" (image sent
    # to the model) or "both" (the two were cross-checked).
    method: Literal["text", "vision", "both"]
    # Names of the fields a human should check. default_factory gives each result its
    # own new list.
    needs_review: list[str] = Field(default_factory=list)
    # What the second reader saw for each flagged field, e.g. {"total": "48.0"}.
    alternatives: dict[str, str] = Field(default_factory=dict)