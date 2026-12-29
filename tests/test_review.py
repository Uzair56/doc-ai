# Tests for the comparison of two invoice readings.

from app.schemas.invoice import Invoice
from app.services.review import fields_that_disagree


# Builds a valid invoice; pass keyword arguments to change single fields.
def make(**changes):
    values = dict(
        supplier="Acme Ltd", invoice_number="INV-1", date="2026-01-05",
        net_total=100, vat=20, total=120,
    )
    values.update(changes)
    return Invoice(**values)


def test_identical_invoices_agree():
    assert fields_that_disagree(make(), make()) == []


# Upper/lower case and extra spaces are not real differences.
def test_case_and_spaces_are_ignored():
    assert fields_that_disagree(make(), make(supplier=" ACME ltd ")) == []


def test_different_values_are_flagged():
    assert fields_that_disagree(make(), make(invoice_number="INV-2")) == ["invoice_number"]
    assert fields_that_disagree(make(), make(date="2026-01-06")) == ["date"]