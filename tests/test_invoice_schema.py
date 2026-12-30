# Tests for the validation rules of the Invoice schema.

import pytest
from pydantic import ValidationError

from app.schemas.invoice import Invoice

# Values shared by the line item tests: a correct invoice with a net total of 100.
# A dict can be unpacked into named arguments with ** (see the tests below).
INVOICE = dict(supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
               net_total=100, vat=20, total=120)
# One correct line: 2 x 50 = 100, which matches the net total above.
LINE = dict(description="Consulting", quantity=2, unit_price=50, amount=100)


# A correct invoice is accepted and the date text becomes a real date.
def test_valid_invoice():
    inv = Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
                  net_total=100, vat=20, total=120)
    assert inv.date.year == 2026


# 100 + 20 is not 150, so this must be rejected.
def test_bad_totals_rejected():
    with pytest.raises(ValidationError):
        Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
                net_total=100, vat=20, total=150)


# A date that is not in ISO format must be rejected.
def test_bad_date_rejected():
    with pytest.raises(ValidationError):
        Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="14th of March",
                net_total=100, vat=20, total=120)


# An invoice with no lines is still valid, so older data and tests keep working.
def test_invoice_without_lines_is_valid():
    assert Invoice(**INVOICE).line_items == []


# One line that adds up to the net total is accepted.
def test_invoice_with_matching_line_is_valid():
    inv = Invoice(**INVOICE, line_items=[LINE])
    assert inv.line_items[0].amount == 100


# Several lines are accepted when together they add up to the net total: 60 + 40 = 100.
def test_several_lines_adding_up_are_valid():
    lines = [
        dict(description="Design", quantity=3, unit_price=20, amount=60),
        dict(description="Hosting", quantity=2, unit_price=20, amount=40),
    ]
    inv = Invoice(**INVOICE, line_items=lines)
    assert len(inv.line_items) == 2


# 2 x 50 is 100, not 90, so a line with the wrong amount must be rejected.
def test_line_with_wrong_amount_rejected():
    # {**LINE, "amount": 90} is a copy of LINE with one value changed.
    with pytest.raises(ValidationError):
        Invoice(**INVOICE, line_items=[{**LINE, "amount": 90}])


# Two lines of 100 make 200, but the net total is 100, so this must be rejected.
def test_lines_not_adding_up_to_net_total_rejected():
    with pytest.raises(ValidationError):
        Invoice(**INVOICE, line_items=[LINE, LINE])


# A line with quantity 0 must be rejected.
def test_line_with_zero_quantity_rejected():
    with pytest.raises(ValidationError):
        Invoice(**INVOICE, line_items=[{**LINE, "quantity": 0, "amount": 0}])