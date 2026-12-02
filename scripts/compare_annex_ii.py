"""
AB ve TR Ek II kurallarini referans numarasi uzerinden eslestirir ve karsilastirir.

- Ayni numarada CAS numaralari ortusuyorsa (ya da ikisinde de CAS yoksa) TR kuralina
  "eu_counterpart" yazar. Elle yazilmis kurallara dokunmaz.
- Sonucu docs/import-reports/eu-tr-annex-ii-comparison.md raporuna yazar.

Calistirma (proje klasorundeyken):  py scripts/compare_annex_ii.py
"""
import json
import re
from pathlib import Path

from rule_protection import Guard

EU_DIR, TR_DIR = Path("rules/eu"), Path("rules/tr")
REPORT = Path("docs/import-reports/eu-tr-annex-ii-comparison.md")


def load(folder, prefix):
    rules = {}
    for f in folder.glob(f"{prefix}-II-*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        rules[r["entry"]] = (f, r)
    return rules


def sort_key(entry):
    m = re.match(r"(\d+)([a-z]?)", entry)
    return (int(m.group(1)), m.group(2))


def main():
    eu, tr = load(EU_DIR, "EU"), load(TR_DIR, "TR")
    only_eu, only_tr, cas_diff, ec_diff, scope_diff, other_substance = [], [], [], [], [], []
    linked, same = 0, 0
    guard = Guard("compare_annex_ii.py")

    for entry in sorted(set(eu) | set(tr), key=sort_key):
        if entry not in tr:
            only_eu.append(eu[entry][1])
            continue
        if entry not in eu:
            only_tr.append(tr[entry][1])
            continue
        (_, e), (tr_path, t) = eu[entry], tr[entry]
        e_cas, t_cas = set(e["substance"]["cas"]), set(t["substance"]["cas"])
        e_ec, t_ec = set(e["substance"]["ec"]), set(t["substance"]["ec"])

        if e_cas and t_cas and not (e_cas & t_cas):
            other_substance.append((entry, e, t))
            continue

        problem = False
        if e_cas != t_cas:
            cas_diff.append((entry, sorted(e_cas - t_cas), sorted(t_cas - e_cas), e, t))
            problem = True
        if e_ec != t_ec:
            ec_diff.append((entry, sorted(e_ec - t_ec), sorted(t_ec - e_ec)))
            problem = True
        if e["scope"] != t["scope"]:
            scope_diff.append((entry, e["scope"], t["scope"]))
            problem = True
        if not problem:
            same += 1

        if "Otomatik aktarım" in t.get("notes", "") and t.get("eu_counterpart") != e["rule_id"]:
            old = json.loads(tr_path.read_text(encoding="utf-8"))
            t["eu_counterpart"] = e["rule_id"]
            if guard.write(tr_path, old, t, json.dumps(t, indent=2, ensure_ascii=False) + "\n"):
                linked += 1

    def short(text, n=70):
        return (text[:n] + "…") if len(text) > n else text

    L = ["# AB–TR Ek II karşılaştırması", "",
         f"- AB Ek II kural sayısı: **{len(eu)}**",
         f"- TR Ek II kural sayısı: **{len(tr)}**",
         f"- Her iki tarafta da olan ve CAS/EC/kapsamı aynı: **{same}**",
         f"- Yalnızca AB'de: **{len(only_eu)}**",
         f"- Yalnızca TR'de: **{len(only_tr)}**",
         f"- CAS farkı: **{len(cas_diff)}**  |  EC farkı: **{len(ec_diff)}**  |  Kapsam farkı: **{len(scope_diff)}**",
         f"- Aynı numara, farklı madde (CAS örtüşmüyor): **{len(other_substance)}**",
         f"- TR kurallarına eklenen eu_counterpart bağlantısı: **{linked}**", "",
         "## Yalnızca AB'de olan girişler (TR'de yok)", "",
         "| Numara | Madde | CAS | Ekleyen AB düzenlemesi |", "|---|---|---|---|"]
    for r in only_eu:
        L.append(f"| {r['entry']} | {short(r['substance']['name'])} | {', '.join(r['substance']['cas']) or '-'} | {r['source']['introduced_by']} |")
    L += ["", "## Yalnızca TR'de olan girişler (AB'de yok)", "",
          "| Numara | Madde | CAS |", "|---|---|---|"]
    for r in only_tr:
        L.append(f"| {r['entry']} | {short(r['substance']['name'])} | {', '.join(r['substance']['cas']) or '-'} |")
    L += ["", "## CAS farkları", "", "| Numara | Yalnız AB'de | Yalnız TR'de | Madde (AB) |", "|---|---|---|---|"]
    for entry, a, b, e, _ in cas_diff:
        L.append(f"| {entry} | {', '.join(a) or '-'} | {', '.join(b) or '-'} | {short(e['substance']['name'])} |")
    L += ["", "## EC farkları", "", "| Numara | Yalnız AB'de | Yalnız TR'de |", "|---|---|---|"]
    for entry, a, b in ec_diff:
        L.append(f"| {entry} | {', '.join(a) or '-'} | {', '.join(b) or '-'} |")
    L += ["", "## Kapsam (ürün tipi) farkları", "", "| Numara | AB | TR |", "|---|---|---|"]
    for entry, a, b in scope_diff:
        L.append(f"| {entry} | {json.dumps(a, ensure_ascii=False)} | {json.dumps(b, ensure_ascii=False)} |")
    L += ["", "## Aynı numara, farklı madde", "", "| Numara | AB | TR |", "|---|---|---|"]
    for entry, e, t in other_substance:
        L.append(f"| {entry} | {short(e['substance']['name'], 50)} ({', '.join(e['substance']['cas'])}) | "
                 f"{short(t['substance']['name'], 50)} ({', '.join(t['substance']['cas'])}) |")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    guard.finish()

    print(f"AB Ek II: {len(eu)}  |  TR Ek II: {len(tr)}")
    print(f"Ayni                  : {same}")
    print(f"Yalnizca AB'de        : {len(only_eu)}")
    print(f"Yalnizca TR'de        : {len(only_tr)}")
    print(f"CAS farki             : {len(cas_diff)}")
    print(f"EC farki              : {len(ec_diff)}")
    print(f"Kapsam farki          : {len(scope_diff)}")
    print(f"Ayni no, farkli madde : {len(other_substance)}")
    print(f"Eklenen baglanti      : {linked}")
    print(f"Rapor: {REPORT}")


if __name__ == "__main__":
    main()