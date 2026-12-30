import json
from pathlib import Path

FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total", "line_items"]


# Format a score as a right-aligned percentage, or "-" for old result files without it.
def percent(value):
    return f"{value:>8.0%}" if value is not None else f"{'-':>8}"


results = []
for path in sorted(Path("evals").glob("results_*.json")):
    results.append(json.loads(path.read_text(encoding="utf-8")))

header = f"{'model':18} {'set':20} {'docs':>4} {'fail':>4} {'sec/doc':>8} "
header += " ".join(f"{('lines' if name == 'line_items' else name[:8]):>8}" for name in FIELDS)
print(header)

for r in results:
    # .get returns None instead of crashing when a field was not scored in that run
    scores = " ".join(percent(r["accuracy"].get(name)) for name in FIELDS)
    folder = r.get("folder", "samples")
    print(f"{r['model']:18} {folder:20} {r['documents']:>4} {r['failed']:>4} {r['seconds_per_document']:>8} {scores}")