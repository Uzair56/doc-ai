from pydantic import BaseModel, Field, model_validator


class LineItem(BaseModel):
    """One row of the invoice table."""

    description: str = Field(min_length=1)  # must not be empty
    quantity: float = Field(gt=0)           # gt = "greater than": 0 items makes no sense
    unit_price: float = Field(ge=0)         # ge = "greater or equal": a free item is allowed
    amount: float = Field(ge=0)             # the line total as printed on the invoice

    @model_validator(mode="after")
    def amount_matches_quantity_times_price(self):
        # Runs after every field passed its own check, so we can compare fields to each other.
        # We allow 2p of tolerance because decimals can carry tiny rounding errors.
        if abs(self.quantity * self.unit_price - self.amount) > 0.02:
            raise ValueError("line amount does not equal quantity x unit price")
        return self  # an "after" validator must hand the object back