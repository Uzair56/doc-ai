# Tests for the validation rules of the Invoice schema.

import pytest
from pydantic import ValidationError

from app.schemas.invoice import Invoice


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