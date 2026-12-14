"""
AB ve TR kurallarini verilen eklerde (varsayilan: V ve VI) referans numarasi uzerinden
eslestirir ve karsilastirir.

Calistirma:  py scripts/compare_annexes.py          (Ek V ve VI)
             py scripts/compare_annexes.py III IV   (baska ekler)
"""
import json
import re
import sys
from pathlib import Path

from rule_protection import Guard

EU_DIR, TR_DIR = Path("rules/eu"), Path("rules/tr")
COLS = {"product_type_body_parts": "f (ürün tipi)", "other": "h (diğer)", "label_warnings": "i (uyarı)"}


def load(folder, prefix, annex):
    out = {}
    for f in folder.glob(f"{prefix}-{annex}-*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        out[r["entry"]] = (f, r)
    return out


def sort_key(entry):
    m = re.match(r"(\d+)([a-z]?)", entry)
    return (int(m.group(1)), m.group(2))


def has_col(rule, key):
    """Kolon dolu mu? raw_columns yoksa (elle yazilmis kural) yapilandirilmis alanlara bakar."""
    if "raw_columns" in rule:
        return bool(rule["raw_columns"].get(key))
    if key == "label_warnings":
        return bool(rule.get("warnings")) or "label_requirement" in rule
    if key == "other":
        return bool(rule.get("conditions")) or bool(rule.get("unrepresentable_conditions")) \
            or bool(rule["scope"].get("excluded_product_types"))
    return len(rule.get("limits", [])) > 1 or any(limit_target(l) != "all" for l in rule.get("limits", []))


def limit_target(l):
    """Sinirin hedefi: applies_to ya da (v1.6) kesisim icin applies_to_all_of ("a & b")."""
    return l.get("applies_to") or " & ".join(l.get("applies_to_all_of", [])) or "all"


def short(text, n=60):
    return (text[:n] + "…") if len(text) > n else text


def compare_annex(annex):
    eu, tr = load(EU_DIR, "EU", annex), load(TR_DIR, "TR", annex)
    only_eu, only_tr, cas_diff, lim_diff, col_diff, scope_diff = [], [], [], [], [], []
    same, linked = 0, 0
    guard = Guard(f"compare_annexes.py {annex}")
    for entry in sorted(set(eu) | set(tr), key=sort_key):
        if entry not in tr:
            only_eu.append(eu[entry][1])
            continue
        if entry not in eu:
            only_tr.append(tr[entry][1])
            continue
        (_, e), (tr_path, t) = eu[entry], tr[entry]
        problem = False
        e_cas, t_cas = set(e["substance"]["cas"]), set(t["substance"]["cas"])
        if e_cas != t_cas:
            cas_diff.append((entry, sorted(e_cas - t_cas), sorted(t_cas - e_cas), e["substance"]["name"]))
            problem = True
        e_lim = sorted((limit_target(l), l.get("max_percent", -1)) for l in e.get("limits", []))
        t_lim = sorted((limit_target(l), l.get("max_percent", -1)) for l in t.get("limits", []))
        if e_lim and t_lim and e_lim != t_lim:
            lim_diff.append((entry, e_lim, t_lim, e["substance"]["name"]))
            problem = True
        if e["scope"] != t["scope"]:
            scope_diff.append((entry, e["scope"], t["scope"], e["substance"]["name"]))
            problem = True
        for key, label in COLS.items():
            if has_col(e, key) != has_col(t, key):
                col_diff.append((entry, label, "dolu" if has_col(e, key) else "boş",
                                 "dolu" if has_col(t, key) else "boş", e["substance"]["name"]))
                problem = True
        same += 0 if problem else 1
        if (not e_cas or not t_cas or e_cas & t_cas) and "Otomatik aktarım" in t.get("notes", "") \
                and t.get("eu_counterpart") != e["rule_id"]:
            old = json.loads(tr_path.read_text(encoding="utf-8"))
            t["eu_counterpart"] = e["rule_id"]
            if guard.write(tr_path, old, t, json.dumps(t, indent=2, ensure_ascii=False) + "\n"):
                linked += 1

    L = [f"# AB–TR Ek {annex} karşılaştırması", "",
         f"- AB: **{len(eu)}** kural  |  TR: **{len(tr)}** kural",
         f"- İki tarafta da olan ve karşılaştırılan alanlarda fark bulunmayan: **{same}**",
         f"- Yalnızca AB'de: **{len(only_eu)}**  |  Yalnızca TR'de: **{len(only_tr)}**",
         f"- CAS farkı: **{len(cas_diff)}**  |  Sınır farkı: **{len(lim_diff)}**  |  Kapsam farkı: **{len(scope_diff)}**  |  Koşul sütunu farkı: **{len(col_diff)}**",
         f"- Eklenen eu_counterpart bağlantısı: **{linked}**", "",
         "Not: Koşul metinleri farklı dilde olduğu için içerik değil, sütunun dolu/boş olması karşılaştırıldı. "
         "\"Fark yok\" sonucu, koşul metinlerinin aynı olduğu anlamına gelmez.", "",
         "## Yalnızca AB'de", "", "| No | Madde | CAS | Ekleyen |", "|---|---|---|---|"]
    L += [f"| {r['entry']} | {short(r['substance']['name'])} | {', '.join(r['substance']['cas']) or '-'} | {r['source']['introduced_by']} |" for r in only_eu]
    L += ["", "## Yalnızca TR'de", "", "| No | Madde | CAS |", "|---|---|---|"]
    L += [f"| {r['entry']} | {short(r['substance']['name'])} | {', '.join(r['substance']['cas']) or '-'} |" for r in only_tr]
    L += ["", "## CAS farkları", "", "| No | Yalnız AB | Yalnız TR | Madde |", "|---|---|---|---|"]
    L += [f"| {n} | {', '.join(a) or '-'} | {', '.join(b) or '-'} | {short(m)} |" for n, a, b, m in cas_diff]
    L += ["", "## Sınır farkları (iki tarafta da sayıya çevrilmiş olanlar)", "", "| No | AB % | TR % | Madde |", "|---|---|---|---|"]
    L += [f"| {n} | {a} | {b} | {short(m)} |" for n, a, b, m in lim_diff]
    L += ["", "## Kapsam (ürün tipi) farkları", "", "| No | AB | TR | Madde |", "|---|---|---|---|"]
    L += [f"| {n} | {a} | {b} | {short(m)} |" for n, a, b, m in scope_diff]
    L += ["", "## Koşul sütunu farkları", "", "| No | Sütun | AB | TR | Madde |", "|---|---|---|---|---|"]
    L += [f"| {n} | {c} | {a} | {b} | {short(m)} |" for n, c, a, b, m in col_diff]
    report = Path(f"docs/import-reports/eu-tr-annex-{annex.lower()}-comparison.md")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(L) + "\n", encoding="utf-8")
    guard.finish()

    print(f"--- Ek {annex} ---  AB: {len(eu)}  |  TR: {len(tr)}")
    print(f"Fark bulunmayan       : {same}")
    print(f"Yalnizca AB'de        : {len(only_eu)}")
    print(f"Yalnizca TR'de        : {len(only_tr)}")
    print(f"CAS farki             : {len(cas_diff)}")
    print(f"Sinir farki           : {len(lim_diff)}")
    print(f"Kapsam farki          : {len(scope_diff)}")
    print(f"Kosul sutunu farki    : {len(col_diff)}")
    print(f"Eklenen baglanti      : {linked}")
    print(f"Rapor: {report}")


def main():
    for annex in (sys.argv[1:] or ["V", "VI"]):
        compare_annex(annex.upper())


if __name__ == "__main__":
    main()