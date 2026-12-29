from app.schemas.invoice import Invoice

REVIEW_FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]
MONEY_FIELDS = {"net_total", "vat", "total"}


def fields_that_disagree(first: Invoice, second: Invoice) -> list[str]:
    flagged = []
    for field in REVIEW_FIELDS:
        a = getattr(first, field)
        b = getattr(second, field)
        if field in MONEY_FIELDS:
            same = abs(a - b) < 0.005
        elif isinstance(a, str):
            same = a.strip().lower() == b.strip().lower()
        else:
            same = a == b
        if not same:
            flagged.append(field)
    return flagged