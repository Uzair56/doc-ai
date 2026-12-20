import pytest
from pydantic import ValidationError

from app.schemas.invoice import Invoice


def test_valid_invoice():
    inv = Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
                  net_total=100, vat=20, total=120)
    assert inv.date.year == 2026


def test_bad_totals_rejected():
    with pytest.raises(ValidationError):
        Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="2026-03-14",
                net_total=100, vat=20, total=150)


def test_bad_date_rejected():
    with pytest.raises(ValidationError):
        Invoice(supplier="Acme Ltd", invoice_number="INV-1", date="14th of March",
                net_total=100, vat=20, total=120)