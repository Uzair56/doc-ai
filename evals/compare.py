import json
from pathlib import Path

FIELDS = ["supplier", "invoice_number", "date", "net_total", "vat", "total"]

results = []
for path in sorted(Path("evals").glob("results_*.json")):
    results.append(json.loads(path.read_text(encoding="utf-8")))

header = f"{'model':18} {'docs':>4} {'fail':>4} {'sec/doc':>8} "
header += " ".join(f"{name[:8]:>8}" for name in FIELDS)
print(header)

for r in results:
    scores = " ".join(f"{r['accuracy'][name]:>8.0%}" for name in FIELDS)
    print(f"{r['model']:18} {r['documents']:>4} {r['failed']:>4} {r['seconds_per_document']:>8} {scores}")