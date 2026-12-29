from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.invoice import Invoice


class ExtractionResult(BaseModel):
    invoice: Invoice
    method: Literal["text", "vision", "both"]
    needs_review: list[str] = Field(default_factory=list)
    alternatives: dict[str, str] = Field(default_factory=dict)