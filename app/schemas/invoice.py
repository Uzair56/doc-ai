import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


class Invoice(BaseModel):
    supplier: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)   
    date: datetime.date
    net_total: float = Field(ge=0)
    vat: float = Field(ge=0)
    total: float = Field(gt=0)

    @model_validator(mode="after")
    def totals_add_up(self):
        if abs(self.net_total + self.vat - self.total) > 0.02:
            raise ValueError("net_total + vat does not equal total")
        return self
    
    @field_validator("date")
    @classmethod
    def date_is_plausible(cls, value):
        if value.year < 2000:
            raise ValueError("date is not plausible")
        return value