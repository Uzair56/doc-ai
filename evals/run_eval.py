# Measures accuracy: runs the extractor on a folder of documents, compares each field
# with data/labels.json and saves the scores to evals/results_*.json.
# Run with: python -m evals.run_eval [--folder ...] [--limit N] [--vision]

import argparse
import json
import time
from pathlib import Path

from pydantic import ValidationError

from app import config
from app.services.document_reader import read_document
from app.services.extractor import extract_invoice, extract_invoice_from_image

# The fields that are scored.
FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total", "line_items"]
# Amounts are compared as numbers with a small tolerance.
MONEY_FIELDS = {"net_total", "vat", "total"}


# Image types that can be sent straight to the vision model.
MIME_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


# A document's lines are correct when the count matches and every line's numbers match.
# Descriptions are not compared: the wording does not change any money, and exact-match
# scoring of free text would punish harmless differences.
def lines_correct(predicted, expected):
    if len(predicted) != len(expected):
        return False
    # zip walks both lists in step: our line 1 against the true line 1, and so on
    for item, truth in zip(predicted, expected):
        for name in ("quantity", "unit_price", "amount"):
            # predicted lines are objects (item.amount), true lines are dicts (truth["amount"])
            if abs(getattr(item, name) - truth[name]) >= 0.005:
                return False
    return True


def is_correct(field, predicted, expected):
    if field == "line_items":
        return lines_correct(predicted, expected)
    if field in MONEY_FIELDS:
        return abs(predicted - expected) < 0.005
    if field == "date":
        return predicted.isoformat() == expected
    return predicted.strip().lower() == expected.strip().lower()


# Labels are named "invoice_01.pdf", but a photo set holds "invoice_01.jpg", so match on
# the name without its extension.
def find_document(folder: Path, label_name: str) -> Path | None:
    matches = sorted(folder.glob(f"{Path(label_name).stem}.*"))
    return matches[0] if matches else None


def main():
    # Command line options.
    parser = argparse.ArgumentParser(description="Score invoice extraction.")
    parser.add_argument("--folder", default="data/samples", help="folder with the documents")
    parser.add_argument("--limit", type=int, default=None, help="only the first N documents")
    parser.add_argument("--vision", action="store_true", help="send images straight to the model")
    args = parser.parse_args()

    folder = Path(args.folder)
    # Name of this run, e.g. "photos_rough+vision"; also used in the result filename.
    label = folder.name + ("+vision" if args.vision else "")
    labels = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))
    # Keep the first N documents (all of them when --limit is not given).
    items = list(labels.items())[: args.limit]

    # Number of correct answers per field, starting at 0.
    correct = {field: 0 for field in FIELDS}
    failed = 0
    started = time.time()

    for label_name, truth in items:
        path = find_document(folder, label_name)
        # A missing file counts as a failed document.
        if path is None:
            failed += 1
            print(f"{label_name}: no matching file in {folder}")
            continue

        # None for non-images, which then use the text path even with --vision.
        mime = MIME_TYPES.get(path.suffix.lower())
        try:
            # Vision: send the picture itself to the model.
            if args.vision and mime:
                invoice = extract_invoice_from_image(path.read_bytes(), mime)
            else:
                # Text path: read the text (with OCR if needed), then ask the LLM.
                text = read_document(path.read_bytes(), path.name)
                if not text:
                    failed += 1
                    print(f"{path.name}: FAILED (no text found)")
                    continue
                invoice = extract_invoice(text)
        # Still invalid after the retry: count it and show the start of the error.
        except ValidationError as error:
            failed += 1
            print(f"{path.name}: FAILED ({str(error)[:150]})")
            continue

        # Score each field separately and print every mistake.
        for field in FIELDS:
            predicted = getattr(invoice, field)
            if is_correct(field, predicted, truth[field]):
                correct[field] += 1
            else:
                print(f"{path.name} {field}: got {predicted!r}, expected {truth[field]!r}")

    seconds = time.time() - started
    total = len(items)
    print(f"\nModel: {config.LLM_MODEL} | Set: {label}")
    print(f"Documents: {total} | failed: {failed} | {seconds / total:.1f}s per document")
    # Failed documents stay in the total, so they lower the accuracy of every field.
    accuracy = {}
    for field in FIELDS:
        # Share of correct answers, e.g. 0.95, printed as a percentage.
        accuracy[field] = round(correct[field] / total, 3)
        print(f"{field:15} {correct[field]}/{total} = {accuracy[field]:.0%}")

    # Everything evals/compare.py needs to build its table.
    # NOTE: "model" is always LLM_MODEL, even if --vision used a different VISION_MODEL.
    result = {
        "model": config.LLM_MODEL,
        "folder": label,
        "documents": total,
        "failed": failed,
        "seconds_per_document": round(seconds / total, 1),
        "accuracy": accuracy,
    }
    # Model names can contain ":" or "/", which are not allowed in filenames.
    name = config.LLM_MODEL.replace(":", "_").replace("/", "_")
    Path(f"evals/results_{name}_{label}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()