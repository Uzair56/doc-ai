# Prints one table with the scores of every saved evaluation run.
# Run with: python -m evals.compare

import json
from pathlib import Path

# The score columns, in display order.
FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]

results = []
# Load every result file written by evals/run_eval.py.
for path in sorted(Path("evals").glob("results_*.json")):
    results.append(json.loads(path.read_text(encoding="utf-8")))

# Column titles. ">8" means right-aligned in 8 characters, so the columns line up.
header = f"{'model':18} {'set':14} {'docs':>4} {'fail':>4} {'sec/doc':>8} "
header += " ".join(f"{name[:8]:>8}" for name in FIELDS)
print(header)

# One row per result file.
for r in results:
    # ".0%" shows 0.95 as 95%.
    scores = " ".join(f"{r['accuracy'][name]:>8.0%}" for name in FIELDS)
    # Older result files have no "folder" value; those runs used the clean samples.
    folder = r.get("folder", "samples")
    print(f"{r['model']:18} {folder:14} {r['documents']:>4} {r['failed']:>4} {r['seconds_per_document']:>8} {scores}")