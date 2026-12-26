import argparse
import json
import time
from pathlib import Path

from pydantic import ValidationError

from app import config
from app.services.document_reader import read_document
from app.services.extractor import extract_invoice, extract_invoice_from_image

FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]
MONEY_FIELDS = {"net_total", "vat", "total"}


MIME_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def is_correct(field, predicted, expected):
    if field in MONEY_FIELDS:
        return abs(predicted - expected) < 0.005
    if field == "date":
        return predicted.isoformat() == expected
    return predicted.strip().lower() == expected.strip().lower()


def find_document(folder: Path, label_name: str) -> Path | None:
    matches = sorted(folder.glob(f"{Path(label_name).stem}.*"))
    return matches[0] if matches else None


def main():
    parser = argparse.ArgumentParser(description="Score invoice extraction.")
    parser.add_argument("--folder", default="data/samples", help="folder with the documents")
    parser.add_argument("--limit", type=int, default=None, help="only the first N documents")
    parser.add_argument("--vision", action="store_true", help="send images straight to the model")
    args = parser.parse_args()

    folder = Path(args.folder)
    label = folder.name + ("+vision" if args.vision else "")
    labels = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))
    items = list(labels.items())[: args.limit]

    correct = {field: 0 for field in FIELDS}
    failed = 0
    started = time.time()

    for label_name, truth in items:
        path = find_document(folder, label_name)
        if path is None:
            failed += 1
            print(f"{label_name}: no matching file in {folder}")
            continue

        mime = MIME_TYPES.get(path.suffix.lower())
        try:
            if args.vision and mime:
                invoice = extract_invoice_from_image(path.read_bytes(), mime)
            else:
                text = read_document(path.read_bytes(), path.name)
                if not text:
                    failed += 1
                    print(f"{path.name}: FAILED (no text found)")
                    continue
                invoice = extract_invoice(text)
        except ValidationError as error:
            failed += 1
            print(f"{path.name}: FAILED ({str(error)[:150]})")
            continue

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
    accuracy = {}
    for field in FIELDS:
        accuracy[field] = round(correct[field] / total, 3)
        print(f"{field:15} {correct[field]}/{total} = {accuracy[field]:.0%}")

    result = {
        "model": config.LLM_MODEL,
        "folder": label,
        "documents": total,
        "failed": failed,
        "seconds_per_document": round(seconds / total, 1),
        "accuracy": accuracy,
    }
    name = config.LLM_MODEL.replace(":", "_").replace("/", "_")
    Path(f"evals/results_{name}_{label}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()