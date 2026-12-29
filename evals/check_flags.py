# Measures how useful the review flags are: how many wrong fields were flagged, and how
# many correct fields were flagged for nothing.
# Run with: python -m evals.check_flags [--folder ...] [--limit N]

import argparse
import json
from pathlib import Path
from collections import Counter

from app import config
from app.services.pipeline import process_upload
from evals.run_eval import FIELDS, find_document, is_correct


def main():
    # Command line options.
    parser = argparse.ArgumentParser(description="How good are the review flags?")
    parser.add_argument("--folder", default="data/photos_rough")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    # Flags only exist in "verify" mode, so force it whatever .env says.
    config.IMAGE_MODE = "verify"
    folder = Path(args.folder)
    # The correct answers for every document.
    labels = json.loads(Path("data/labels.json").read_text(encoding="utf-8"))
    items = list(labels.items())[: args.limit]

    # Totals: fields checked, wrong fields, wrong + flagged, correct but flagged.
    checked = wrong = caught = false_alarms = 0
    # Counts false alarms per field, to show which field causes the most.
    false_by_field = Counter()

    for label_name, truth in items:
        path = find_document(folder, label_name)
        # Skip documents that are not in this folder.
        if path is None:
            continue
        try:
            result = process_upload(path.read_bytes(), path.name)
        # One failed document should not stop the whole run. It is left out of the totals.
        except Exception as error:
            print(f"{path.name}: FAILED ({type(error).__name__})")
            continue

        for field in FIELDS:
            checked += 1
            # Compare the extracted value with the label.
            is_wrong = not is_correct(field, getattr(result.invoice, field), truth[field])
            # Did the pipeline ask a human to check this field?
            is_flagged = field in result.needs_review
            # True counts as 1 and False as 0, so these lines simply count.
            wrong += is_wrong
            caught += is_wrong and is_flagged
            false_alarms += is_flagged and not is_wrong
            if is_flagged and not is_wrong:
                false_by_field[field] += 1
            # The worst case: a wrong value that nobody was warned about, so print it.
            if is_wrong and not is_flagged:
                got = getattr(result.invoice, field)
                print(f"MISSED {path.name} {field}: got {got!r}, expected {truth[field]!r}")

    # Summary of the run.
    right = checked - wrong
    print(f"\nFolder: {folder.name} | fields checked: {checked}")
    print(f"Wrong fields:   {wrong}")
    # The "if wrong" check avoids dividing by zero when there were no mistakes.
    print(f"  caught by flags: {caught} ({caught / wrong:.0%})" if wrong else "  none wrong")
    print(f"  missed:          {wrong - caught}")
    print(f"Correct fields flagged by mistake: {false_alarms} ({false_alarms / right:.0%} of correct fields)")
    print("False alarms by field:", dict(false_by_field))


if __name__ == "__main__":
    main()