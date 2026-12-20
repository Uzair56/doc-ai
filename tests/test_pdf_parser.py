import json
from pathlib import Path

from app.services.pdf_parser import extract_text

LABELS = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))


def test_text_contains_supplier_number_and_total():
    for filename, truth in LABELS.items():
        text = extract_text(Path("data/samples") / filename)
        assert truth["supplier"] in text
        assert truth["invoice_number"] in text
        assert f"{truth['total']:,.2f}" in text