import json
import random
from datetime import date, timedelta
from pathlib import Path

from fpdf import FPDF

random.seed(42)

OUT_DIR = Path("data/samples")
OUT_DIR.mkdir(parents=True, exist_ok=True)

SUPPLIERS = [
    "Northfield Plumbing Ltd", "Brightside Cleaning Services", "Calder Valley Timber",
    "Pennine Print & Copy", "Harbour Lane Catering", "Oakridge Electrical Ltd",
    "Steel City Couriers", "Greenway Landscaping", "Millstone Office Supplies",
    "Tidewater IT Support",
]
ITEMS = [
    ("Labour (hours)", 45.00), ("Materials", 120.00), ("Call-out fee", 60.00),
    ("Delivery", 15.00), ("Consultation", 80.00), ("Equipment hire", 95.00),
    ("Printing", 32.50), ("Maintenance", 150.00),
]
LABELS = [
    {"num": "Invoice No:", "date": "Date:", "total": "Total"},
    {"num": "Invoice #", "date": "Invoice date:", "total": "Amount due"},
    {"num": "Ref:", "date": "Date issued:", "total": "Total due"},
]
DATE_FORMATS = ["%d/%m/%Y", "%d %B %Y", "%d-%b-%Y"]


def money(x):
    return f"£{x:,.2f}"


def make_invoice():
    lines = [(name, random.randint(1, 5), price)
             for name, price in random.sample(ITEMS, random.randint(1, 4))]
    net = round(sum(qty * price for _, qty, price in lines), 2)
    vat = round(net * 0.20, 2)
    return {
        "supplier": random.choice(SUPPLIERS),
        "invoice_number": f"INV-{random.randint(1000, 9999)}",
        "date": date(2026, 1, 1) + timedelta(days=random.randint(0, 330)),
        "lines": lines,
        "net_total": net,
        "vat": vat,
        "total": round(net + vat, 2),
    }


def render(inv, layout):
    lab = LABELS[layout]
    align = "C" if layout == 1 else "L"
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, inv["supplier"], align=align, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, "TAX INVOICE" if layout == 2 else "INVOICE", align=align, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.cell(0, 7, f"{lab['num']} {inv['invoice_number']}", new_x="LMARGIN", new_y="NEXT")
    date_text = inv["date"].strftime(DATE_FORMATS[layout])
    pdf.cell(0, 7, f"{lab['date']} {date_text}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(90, 8, "Description", border=1)
    pdf.cell(25, 8, "Qty", border=1, align="R")
    pdf.cell(35, 8, "Unit price", border=1, align="R")
    pdf.cell(35, 8, "Amount", border=1, align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for name, qty, price in inv["lines"]:
        pdf.cell(90, 8, name, border=1)
        pdf.cell(25, 8, str(qty), border=1, align="R")
        pdf.cell(35, 8, money(price), border=1, align="R")
        pdf.cell(35, 8, money(qty * price), border=1, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    rows = [("Subtotal", inv["net_total"]), ("VAT (20%)", inv["vat"]), (lab["total"], inv["total"])]
    for label, value in rows:
        pdf.cell(150, 8, label, align="R")
        pdf.cell(35, 8, money(value), align="R", new_x="LMARGIN", new_y="NEXT")
    return pdf


labels = {}
for i in range(1, 21):
    inv = make_invoice()
    filename = f"invoice_{i:02d}.pdf"
    render(inv, (i - 1) % 3).output(str(OUT_DIR / filename))
    labels[filename] = {
        "supplier": inv["supplier"],
        "invoice_number": inv["invoice_number"],
        "date": inv["date"].isoformat(),
        "net_total": inv["net_total"],
        "vat": inv["vat"],
        "total": inv["total"],
    }

Path("data/labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
print(f"Created {len(labels)} invoices and data/labels.json")