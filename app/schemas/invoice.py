# The invoice data model. Pydantic checks every value the LLM returns against these
# rules, so impossible answers are rejected instead of being passed on.

import datetime

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.line_item import LineItem

class Invoice(BaseModel):
    # min_length=1 rejects empty strings, which a model may return for a missing field.
    supplier: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)   
    # Must be a real calendar date; ISO text such as "2026-01-05" is converted.
    date: datetime.date
    # Amount before VAT. ge=0 means "greater than or equal to 0".
    net_total: float = Field(ge=0)
    # VAT may be 0 (zero-rated invoices).
    vat: float = Field(ge=0)
    # Amount including VAT. gt=0 means it must be above 0, which blocks empty
    # extractions where 0 + 0 = 0 would otherwise look correct.
    total: float = Field(gt=0)

    # default_factory=list gives every invoice its own new empty list.
    # Old invoices and tests without lines therefore still work.
    line_items: list[LineItem] = Field(default_factory=list)

    @model_validator(mode="after")
    def lines_add_up(self):
        if self.line_items:  # an empty list counts as False, so no lines means no check
            # sum() over a generator expression: a compact loop that yields each line's amount
            lines_total = sum(item.amount for item in self.line_items)
            # 5p tolerance, because rounding differences can add up across several lines
            if abs(lines_total - self.net_total) > 0.05:
                raise ValueError("line items do not add up to the net total")
        return self

    # Runs after all the fields are valid, because it compares them with each other.
    @model_validator(mode="after")
    def totals_add_up(self):
        # Allow a 0.02 difference for rounding of pennies.
        if abs(self.net_total + self.vat - self.total) > 0.02:
            # Pydantic turns this into a ValidationError, and the extractor shows the message
            # to the model when asking it to correct its answer.
            raise ValueError("net_total + vat does not equal total")
        return self
    
    # Runs for the date field only.
    @field_validator("date")
    @classmethod
    def date_is_plausible(cls, value):
        # Catches placeholder dates such as 0001-01-01 that models return for "unknown".
        if value.year < 2000:
            raise ValueError("date is not plausible")
        return value