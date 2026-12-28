"""Field accuracy. Put each invoice in samples/ with a same-named .json of true values."""
import json, pathlib
from app.extract import extract, FIELDS
hit = {f: 0 for f in FIELDS}; n = 0
for p in pathlib.Path("samples").iterdir():
    truth = p.with_suffix(".json")
    if p.suffix.lower() not in (".pdf", ".png", ".jpg", ".jpeg") or not truth.exists(): continue
    want, got = json.loads(truth.read_text()), extract(p.read_bytes(), p.name); n += 1
    for f in FIELDS:
        hit[f] += str(got.get(f, "")).strip().lower() == str(want.get(f, "")).strip().lower()
if n:
    for f in FIELDS: print(f"{f:12} {hit[f]/n:.0%}")
    print(f"Overall {sum(hit.values())/(n*len(FIELDS)):.1%} on {n} invoices")
else: print("No labelled invoices found in samples/")
