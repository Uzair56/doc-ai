# Checks that the text of every sample PDF contains the values from its label.

import json
from pathlib import Path

from app.services.pdf_parser import extract_text

# The correct answers created by scripts/generate_samples.py.
LABELS = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))


def test_text_contains_supplier_number_and_total():
    for filename, expected_data in LABELS.items():
        text = extract_text(Path("data/samples") / filename)
        assert expected_data["supplier"] in text
        assert expected_data["invoice_number"] in text
        # Format the total the way it is printed on the invoice, e.g. 1,234.50.
        assert f"{expected_data['total']:,.2f}" in text