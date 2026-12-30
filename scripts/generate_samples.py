# Creates 20 synthetic invoice PDFs and data/labels.json with the correct answers.
# Run with: python scripts/generate_samples.py

import json
import random
from datetime import date, timedelta
from pathlib import Path

from fpdf import FPDF

# A fixed seed produces the same invoices every time, so scores stay comparable.
random.seed(42)

OUT_DIR = Path("data/samples")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Made-up company names.
SUPPLIERS = [
    "Northfield Plumbing Ltd", "Brightside Cleaning Services", "Calder Valley Timber",
    "Pennine Print & Copy", "Harbour Lane Catering", "Oakridge Electrical Ltd",
    "Steel City Couriers", "Greenway Landscaping", "Millstone Office Supplies",
    "Tidewater IT Support",
]
# Possible invoice lines: (description, unit price).
ITEMS = [
    ("Labour (hours)", 45.00), ("Materials", 120.00), ("Call-out fee", 60.00),
    ("Delivery", 15.00), ("Consultation", 80.00), ("Equipment hire", 95.00),
    ("Printing", 32.50), ("Maintenance", 150.00),
]
# Three layouts, each with its own wording for the same fields.
LABELS = [
    {"num": "Invoice No:", "date": "Date:", "total": "Total"},
    {"num": "Invoice #", "date": "Invoice date:", "total": "Amount due"},
    {"num": "Ref:", "date": "Date issued:", "total": "Total due"},
]
# One date style per layout, e.g. 05/01/2026, 05 January 2026, 05-Jan-2026.
DATE_FORMATS = ["%d/%m/%Y", "%d %B %Y", "%d-%b-%Y"]


# Format an amount, e.g. 1234.5 -> £1,234.50.
def money(x):
    return f"£{x:,.2f}"


# Build the random data for one invoice.
def make_invoice():
    # Pick 1 to 4 different items, each with a quantity from 1 to 5.
    lines = [(name, random.randint(1, 5), price)
             for name, price in random.sample(ITEMS, random.randint(1, 4))]
    # Net = sum of quantity x price; VAT is 20% of that.
    net = round(sum(qty * price for _, qty, price in lines), 2)
    vat = round(net * 0.20, 2)
    return {
        "supplier": random.choice(SUPPLIERS),
        "invoice_number": f"INV-{random.randint(1000, 9999)}",
        # A random day from 1 January 2026 up to 330 days later.
        "date": date(2026, 1, 1) + timedelta(days=random.randint(0, 330)),
        "lines": lines,
        "net_total": net,
        "vat": vat,
        "total": round(net + vat, 2),
    }


# Draw one invoice as a PDF in the chosen layout (0, 1 or 2).
def render(inv, layout):
    lab = LABELS[layout]
    # Layout 1 has a centred heading; the others are left-aligned.
    align = "C" if layout == 1 else "L"
    pdf = FPDF()
    pdf.add_page()

    # Heading: the supplier name in large bold text.
    # new_x/new_y move the cursor to the start of the next line.
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, inv["supplier"], align=align, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, "TAX INVOICE" if layout == 2 else "INVOICE", align=align, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    # Invoice number and date, using this layout's wording and date style.
    pdf.cell(0, 7, f"{lab['num']} {inv['invoice_number']}", new_x="LMARGIN", new_y="NEXT")
    date_text = inv["date"].strftime(DATE_FORMATS[layout])
    pdf.cell(0, 7, f"{lab['date']} {date_text}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Header row of the items table.
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(90, 8, "Description", border=1)
    pdf.cell(25, 8, "Qty", border=1, align="R")
    pdf.cell(35, 8, "Unit price", border=1, align="R")
    pdf.cell(35, 8, "Amount", border=1, align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    # One table row per invoice line.
    for name, qty, price in inv["lines"]:
        pdf.cell(90, 8, name, border=1)
        pdf.cell(25, 8, str(qty), border=1, align="R")
        pdf.cell(35, 8, money(price), border=1, align="R")
        pdf.cell(35, 8, money(qty * price), border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    # Totals at the bottom, right-aligned.
    rows = [("Subtotal", inv["net_total"]), ("VAT (20%)", inv["vat"]), (lab["total"], inv["total"])]
    for label, value in rows:
        pdf.cell(150, 8, label, align="R")
        pdf.cell(35, 8, money(value), align="R", new_x="LMARGIN", new_y="NEXT")
    return pdf


# Create the 20 invoices and remember the correct answers for each one.
labels = {}
for i in range(1, 21):
    inv = make_invoice()
    # 02d pads the number with a zero: invoice_01.pdf, invoice_02.pdf, ...
    filename = f"invoice_{i:02d}.pdf"
    # (i - 1) % 3 cycles through the three layouts.
    render(inv, (i - 1) % 3).output(str(OUT_DIR / filename))
    # Save the true values, with the date as YYYY-MM-DD.
    labels[filename] = {
        "supplier": inv["supplier"],
        "invoice_number": inv["invoice_number"],
        "date": inv["date"].isoformat(),
        "net_total": inv["net_total"],
        "vat": inv["vat"],
        "total": inv["total"],
        # The true lines, in the order they appear on the invoice. The amount is
        # recomputed with round() so it matches the printed value exactly.
        "line_items": [
            {"description": name, "quantity": qty, "unit_price": price, "amount": round(qty * price, 2)}
            for name, qty, price in inv["lines"]
        ],
    }

# Write all the answers to one JSON file, used by the evals and the tests.
Path("data/labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
print(f"Created {len(labels)} invoices and data/labels.json")
