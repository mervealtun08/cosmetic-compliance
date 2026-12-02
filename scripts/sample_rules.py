"""
Rastgele kural ornegi secer (elle kaynakla karsilastirmak icin).
Kullanim:  py scripts/sample_rules.py TR-II 20
           py scripts/sample_rules.py EU-III 15 --flagged
Ayni tohum (seed) ile her calistirmada ayni ornek gelir; boylece secim tekrarlanabilir.
"""
import json
import random
import sys
from pathlib import Path

prefix = sys.argv[1] if len(sys.argv) > 1 else "TR-II"
n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 20
only_flagged = "--flagged" in sys.argv
folder = Path("rules") / prefix.split("-")[0].lower()

files = sorted(folder.glob(f"{prefix}-*.json"))
pool = []
for f in files:
    data = json.loads(f.read_text(encoding="utf-8"))
    notes = data.get("notes", "")
    if "Otomatik" not in notes:
        continue
    if only_flagged and "ELLE KONTROL" in notes:
        pool.append(f)
    elif not only_flagged and "ELLE KONTROL" not in notes:
        pool.append(f)

random.seed(2026)
sample = random.sample(pool, min(n, len(pool)))

label = "Isaretlenmis (ELLE KONTROL)" if only_flagged else "Isaretlenmemis"
print(f"{label} otomatik kural sayisi: {len(pool)}  |  Ornek: {len(sample)}\n")
print("| Kural | Madde | Kapsam (product_types) | CAS | Dogru mu? |")
print("|---|---|---|---|---|")
for f in sorted(sample, key=lambda p: int("".join(c for c in p.stem.split("-")[2] if c.isdigit()) or 0)):
    r = json.loads(f.read_text(encoding="utf-8"))
    s = r["substance"]
    pt = ", ".join(r.get("scope", {}).get("product_types", []))
    print(f"| {r['rule_id']} | {s['name'][:55]} | {pt} | {', '.join(s['cas']) or '-'} |  |")