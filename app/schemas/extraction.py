from typing import Literal

from pydantic import BaseModel

from app.schemas.invoice import Invoice


class ExtractionResult(BaseModel):
    invoice: Invoice
    method: Literal["text", "vision"]