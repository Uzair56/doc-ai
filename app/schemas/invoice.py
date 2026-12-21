import datetime

from pydantic import BaseModel, Field, model_validator


class Invoice(BaseModel):
    supplier: str
    invoice_number: str
    date: datetime.date
    net_total: float = Field(ge=0)
    vat: float = Field(ge=0)
    total: float = Field(ge=0)

    @model_validator(mode="after")
    def totals_add_up(self):
        if abs(self.net_total + self.vat - self.total) > 0.02:
            raise ValueError("net_total + vat does not equal total")
        return self