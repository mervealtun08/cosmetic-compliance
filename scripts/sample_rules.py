"""
Rastgele kural ornegi secer (elle kaynakla karsilastirmak icin).
Kullanim:  py scripts/sample_rules.py TR-II 20
Ayni tohum (seed) ile her calistirmada ayni ornek gelir; boylece secim tekrarlanabilir.
"""
import json
import random
import sys
from pathlib import Path

prefix = sys.argv[1] if len(sys.argv) > 1 else "TR-II"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
folder = Path("rules") / prefix.split("-")[0].lower()

files = sorted(folder.glob(f"{prefix}-*.json"))
auto = [f for f in files
        if "ELLE KONTROL" not in json.loads(f.read_text(encoding="utf-8")).get("notes", "")
        and "Otomatik" in json.loads(f.read_text(encoding="utf-8")).get("notes", "")]
random.seed(2026)
sample = random.sample(auto, min(n, len(auto)))

print(f"Isaretlenmemis otomatik kural sayisi: {len(auto)}  |  Ornek: {len(sample)}\n")
print("| Kural | Madde | CAS | EC | Dogru mu? |")
print("|---|---|---|---|---|")
for f in sorted(sample, key=lambda p: int("".join(c for c in p.stem.split("-")[2] if c.isdigit()))):
    r = json.loads(f.read_text(encoding="utf-8"))
    s = r["substance"]
    print(f"| {r['rule_id']} | {s['name'][:60]} | {', '.join(s['cas']) or '-'} | {', '.join(s['ec']) or '-'} |  |")