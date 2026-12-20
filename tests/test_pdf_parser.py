import json
from pathlib import Path

from app.services.pdf_parser import extract_text

LABELS = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))


def test_text_contains_supplier_number_and_total():
    for filename, expected_data in LABELS.items():
        text = extract_text(Path("data/samples") / filename)
        assert expected_data["supplier"] in text
        assert expected_data["invoice_number"] in text
        assert f"{expected_data['total']:,.2f}" in text