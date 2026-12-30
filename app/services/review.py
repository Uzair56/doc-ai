from app.schemas.invoice import Invoice

REVIEW_FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total", "line_items"]
MONEY_FIELDS = {"net_total", "vat", "total"}  # a set: fast "is it in here?" checks
LINE_NUMBERS = ("quantity", "unit_price", "amount")  # the numeric parts of a line


def _items_match(first, second) -> bool:
    # The leading underscore marks this as an internal helper, not part of the public API.
    if len(first) != len(second):
        return False  # a different number of lines is always a disagreement
    # zip pairs the lists up: line 1 with line 1, line 2 with line 2, and so on
    for a, b in zip(first, second):
        for name in LINE_NUMBERS:
            if abs(getattr(a, name) - getattr(b, name)) >= 0.005:
                return False
    # Descriptions are deliberately not compared. Two readers often word them slightly
    # differently ("Delivery" vs "Deliverv") and it changes no money, so it would only
    # create false alarms.
    return True


def fields_that_disagree(first: Invoice, second: Invoice) -> list[str]:
    flagged = []
    for field in REVIEW_FIELDS:
        a = getattr(first, field)   # getattr reads an attribute by its name as a string
        b = getattr(second, field)
        if field == "line_items":   # lists need their own comparison
            same = _items_match(a, b)
        elif field in MONEY_FIELDS:
            same = abs(a - b) < 0.005   # equal to within half a penny
        elif isinstance(a, str):
            same = a.strip().lower() == b.strip().lower()  # ignore case and edge spaces
        else:
            same = a == b           # the date: must match exactly
        if not same:
            flagged.append(field)
    return flagged


def describe_value(invoice: Invoice, field: str) -> str:
    # Turns a field into readable text for the "alternatives" part of the API response.
    value = getattr(invoice, field)
    if field == "line_items":
        lines = [f"{i.description} {i.quantity} x {i.unit_price} = {i.amount}" for i in value]
        return "; ".join(lines) or "(none)"  # an empty string is falsy, so "or" supplies a fallback
    return str(value)