# Tests for the comparison of two invoice readings.

from app.schemas.invoice import Invoice
from app.services.review import describe_value, fields_that_disagree

# One correct line: 2 x 50 = 100, which matches the default net total of 100 in make().
LINE = dict(description="Delivery", quantity=2, unit_price=50, amount=100)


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


# Identical lines agree.
def test_identical_lines_agree():
    assert fields_that_disagree(make(line_items=[LINE]), make(line_items=[LINE])) == []


# Only the numbers of a line are compared. Different wording changes no money.
def test_line_wording_differences_are_ignored():
    reworded = {**LINE, "description": "Deliverv"}  # copy of LINE with one value changed
    assert fields_that_disagree(make(line_items=[LINE]), make(line_items=[reworded])) == []


# Same line total (100) but a different quantity and price: exactly the misread that matters.
def test_different_quantity_and_price_are_flagged():
    other = dict(description="Delivery", quantity=4, unit_price=25, amount=100)
    assert fields_that_disagree(make(line_items=[LINE]), make(line_items=[other])) == ["line_items"]


# Two lines (60 + 40) against one line (100): the line counts differ, so it is flagged.
def test_different_line_counts_are_flagged():
    two_lines = [
        dict(description="Design", quantity=3, unit_price=20, amount=60),
        dict(description="Hosting", quantity=2, unit_price=20, amount=40),
    ]
    assert fields_that_disagree(make(line_items=two_lines), make(line_items=[LINE])) == ["line_items"]


# describe_value turns a field into readable text for the API's "alternatives".
def test_describe_value_for_a_normal_field():
    assert describe_value(make(), "invoice_number") == "INV-1"


def test_describe_value_for_lines():
    assert describe_value(make(line_items=[LINE]), "line_items") == "Delivery 2.0 x 50.0 = 100.0"


def test_describe_value_without_lines():
    assert describe_value(make(), "line_items") == "(none)"