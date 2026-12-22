import json
import sys
import time
from pathlib import Path

from app import config
from app.services.extractor import extract_invoice
from app.services.pdf_parser import extract_text

FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]
MONEY_FIELDS = {"net_total", "vat", "total"}


def is_correct(field, predicted, expected):
    if field in MONEY_FIELDS:
        return abs(predicted - expected) < 0.005
    if field == "date":
        return predicted.isoformat() == expected
    return predicted.strip().lower() == expected.strip().lower()


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    labels = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))
    items = list(labels.items())[:limit]

    correct = {field: 0 for field in FIELDS}
    failed = 0
    started = time.time()

    for filename, truth in items:
        text = extract_text(Path("data/samples") / filename)
        try:
            invoice = extract_invoice(text)
        except Exception as error:
            failed += 1
            print(f"{filename}: FAILED ({str(error)[:150]})")
            continue
        for field in FIELDS:
            predicted = getattr(invoice, field)
            if is_correct(field, predicted, truth[field]):
                correct[field] += 1
            else:
                print(f"{filename} {field}: got {predicted!r}, expected {truth[field]!r}")

    seconds = time.time() - started
    total = len(items)
    print(f"\nModel: {config.LLM_MODEL}")
    print(f"Documents: {total} | failed validation: {failed} | {seconds / total:.1f}s per document")
    accuracy = {}
    for field in FIELDS:
        accuracy[field] = round(correct[field] / total, 3)
        print(f"{field:15} {correct[field]}/{total} = {accuracy[field]:.0%}")

    result = {
        "model": config.LLM_MODEL,
        "documents": total,
        "failed": failed,
        "seconds_per_document": round(seconds / total, 1),
        "accuracy": accuracy,
    }
    name = config.LLM_MODEL.replace(":", "_").replace("/", "_")
    Path(f"evals/results_{name}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()