import argparse
import json
from pathlib import Path
from collections import Counter

from app import config
from app.services.pipeline import process_upload
from evals.run_eval import FIELDS, find_document, is_correct


def main():
    parser = argparse.ArgumentParser(description="How good are the review flags?")
    parser.add_argument("--folder", default="data/photos_rough")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    config.IMAGE_MODE = "verify"
    folder = Path(args.folder)
    labels = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))
    items = list(labels.items())[: args.limit]

    checked = wrong = caught = false_alarms = 0
    false_by_field = Counter()

    for label_name, truth in items:
        path = find_document(folder, label_name)
        if path is None:
            continue
        try:
            result = process_upload(path.read_bytes(), path.name)
        except Exception as error:
            print(f"{path.name}: FAILED ({type(error).__name__})")
            continue

        for field in FIELDS:
            checked += 1
            is_wrong = not is_correct(field, getattr(result.invoice, field), truth[field])
            is_flagged = field in result.needs_review
            wrong += is_wrong
            caught += is_wrong and is_flagged
            false_alarms += is_flagged and not is_wrong
            if is_flagged and not is_wrong:
                false_by_field[field] += 1
            if is_wrong and not is_flagged:
                got = getattr(result.invoice, field)
                print(f"MISSED {path.name} {field}: got {got!r}, expected {truth[field]!r}")

    right = checked - wrong
    print(f"\nFolder: {folder.name} | fields checked: {checked}")
    print(f"Wrong fields:   {wrong}")
    print(f"  caught by flags: {caught} ({caught / wrong:.0%})" if wrong else "  none wrong")
    print(f"  missed:          {wrong - caught}")
    print(f"Correct fields flagged by mistake: {false_alarms} ({false_alarms / right:.0%} of correct fields)")
    print("False alarms by field:", dict(false_by_field))


if __name__ == "__main__":
    main()