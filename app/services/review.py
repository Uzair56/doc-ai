# Compares two readings of the same invoice to find the fields a human should check.

from app.schemas.invoice import Invoice

# Every field that gets compared.
REVIEW_FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]
# Amounts are compared as numbers with a small tolerance.
MONEY_FIELDS = {"net_total", "vat", "total"}


# Returns the names of the fields where the two invoices differ.
def fields_that_disagree(first: Invoice, second: Invoice) -> list[str]:
    flagged = []
    for field in REVIEW_FIELDS:
        # getattr reads a field by its name, e.g. first.supplier.
        a = getattr(first, field)
        b = getattr(second, field)
        if field in MONEY_FIELDS:
            # Decimal numbers are not stored exactly, so allow less than half a penny.
            same = abs(a - b) < 0.005
        elif isinstance(a, str):
            # Text: ignore upper/lower case and spaces at the ends.
            same = a.strip().lower() == b.strip().lower()
        else:
            # Anything else (the date) must match exactly.
            same = a == b
        if not same:
            flagged.append(field)
    return flagged