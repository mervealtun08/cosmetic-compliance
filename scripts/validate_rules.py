"""
rules/ klasorundeki tum kural dosyalarini kontrol eder.

1) Sablon kontrolu: her dosya schema/rule.schema.json kalibina uyuyor mu?
2) Ek kontroller (sablonla yapilamayanlar):
   - dosya adi ile rule_id ayni mi?
   - dosya dogru klasorde mi? (EU -> rules/eu, TR -> rules/tr)
   - CAS numaralarinin kontrol hanesi dogru mu?
   - eu_counterpart / refers_to / related_rules ile gosterilen kural dosyasi var mi?

Calistirma (proje klasorundeyken):  py scripts/validate_rules.py
"""
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("HATA: jsonschema paketi kurulu degil. Once su komutu calistirin:\n"
             "  py -m pip install jsonschema")

SCHEMA_PATH = Path("schema/rule.schema.json")
RULES_DIR = Path("rules")


def cas_checksum_ok(cas):
    a, b, c = cas.split("-")
    digits = (a + b)[::-1]
    total = sum((i + 1) * int(d) for i, d in enumerate(digits))
    return total % 10 == int(c)


def all_cas(rule):
    yield from rule.get("substance", {}).get("cas", [])
    for exc in rule.get("exceptions", []):
        yield from exc.get("cas", [])


def references(rule):
    if "eu_counterpart" in rule:
        yield "eu_counterpart", rule["eu_counterpart"]
    if rule.get("tr_counterpart"):
        yield "tr_counterpart", rule["tr_counterpart"]
    for exc in rule.get("exceptions", []):
        if "refers_to" in exc:
            yield "exceptions.refers_to", exc["refers_to"]
    for rel in rule.get("related_rules", []):
        yield "related_rules", rel["rule_id"]


def main():
    if not SCHEMA_PATH.exists():
        sys.exit(f"HATA: {SCHEMA_PATH} bulunamadi. Betigi proje klasorunden calistirin.")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    files = sorted(RULES_DIR.rglob("*.json"))
    existing_ids = {f.stem for f in files}
    errors, warnings = 0, 0

    for f in files:
        problems, notes = [], []
        try:
            rule = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"\n[HATA] {f}\n   JSON bicimi bozuk: satir {e.lineno}, sutun {e.colno}: {e.msg}")
            errors += 1
            continue

        # 1) Sablon kontrolu
        for err in sorted(validator.iter_errors(rule), key=lambda e: list(e.path)):
            where = "/".join(str(p) for p in err.path) or "(dosyanin kendisi)"
            problems.append(f"{where}: {err.message}")

        # 2) Ek kontroller
        rid = rule.get("rule_id")
        if rid and rid != f.stem:
            problems.append(f"dosya adi ({f.stem}) ile rule_id ({rid}) ayni degil")
        jur = rule.get("jurisdiction")
        if jur and f.parent.name != jur.lower():
            problems.append(f"jurisdiction {jur} ama dosya '{f.parent.name}' klasorunde")
        for cas in all_cas(rule):
            if isinstance(cas, str) and cas.count("-") == 2 and cas.replace("-", "").isdigit():
                if not cas_checksum_ok(cas):
                    if cas in rule.get("notes", ""):
                        notes.append(f"CAS kontrol hanesi hatali ama notes alaninda kayitli (kaynak hatasi): {cas}")
                    else:
                        problems.append(f"CAS kontrol hanesi hatali: {cas}")                
        for field, ref in references(rule):
            if ref not in existing_ids:
                notes.append(f"{field} -> {ref} dosyasi henuz yok")

        if problems:
            errors += 1
            print(f"\n[HATA] {f}")
            for p in problems:
                print(f"   - {p}")
        if notes:
            warnings += 1
            print(f"\n[BILGI] {f}")
            for n in notes:
                print(f"   - {n}")

    print("\n" + "=" * 50)
    print(f"Kontrol edilen dosya: {len(files)}")
    print(f"Hatali dosya:         {errors}")
    print(f"Bilgi notu olan:      {warnings}")
    if errors == 0:
        print("SONUC: Tum kural dosyalari sablona uygun.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()