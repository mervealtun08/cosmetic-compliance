"""
rules/ klasorundeki tum kural dosyalarini kontrol eder.

1) Sablon kontrolu: her dosya schema/rule.schema.json kalibina uyuyor mu?
2) Yapisal ve anlamsal tutarlilik kontrolleri:
   - dosya adi ile rule_id ayni mi?
   - dosya dogru klasorde mi? (EU -> rules/eu, TR -> rules/tr)
   - CAS numaralarinin kontrol hanesi dogru mu?
   - eu_counterpart / refers_to / related_rules ile gosterilen kural dosyasi var mi?
   - scope.product_types=["all"] iken alt sutunlarda spesifik urun kategorisi celiskisi var mi?
   - limits[].applies_to ile scope.product_types birbiriyle uyumlu mu?
   - raw_columns.other icinde inhalasyon/sprey yasagi varken kor limit uretilmis mi?
   - Word satir kirilmasindan bolunmus tek kelimelik INCI parcasi veya dipnot artigi var mi?

Calistirma (proje klasorundeyken):  py scripts/validate_rules.py
"""
import json
import re
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("HATA: jsonschema paketi kurulu degil. Once su komutu calistirin:\n"
             "  py -m pip install jsonschema")

SCHEMA_PATH = Path("schema/rule.schema.json")
RULES_DIR = Path("rules")

SCOPE_HINTS = {
    "lip_products": ("lip", "lips", "dudak"),
    "eye_products": ("eye", "eyes", "göz"),
    "oral_products": ("oral", "mouth", "tooth", "toothpaste", "mouthwash", "ağız", "diş"),
    "nail_products": ("nail", "nails", "tırnak"),
    "rinse_off_products": ("rinse-off", "rinse off", "durulanan"),
    "leave_on_products": ("leave-on", "leave on", "durulanmayan"),
    "hair_dye_products": ("hair dye", "saç boya"),
    "eyelash_dye_products": ("eyelash", "kirpik"),
}

INHALATION_RE = re.compile(r"inhalation|lungs by inhalation|solunum|akciğer|spray|aerosol", re.I)
SUBGROUP_EXCLUSION_RE = re.compile(r"children under three|3 yaş altı|nappy area|bebek bezi", re.I)
FOOTNOTE_RESIDUE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
BROKEN_INCI_TOKENS = {"bromide", "chloride", "saccharinate", "sodium", "potassium", "acid", "salts", "ester"}
NON_PRODUCT_APPLIES_TO = {"all", "single_ester", "mixture_of_esters"}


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


def check_semantic_consistency(rule: dict) -> tuple[list[str], list[str]]:
    """Kapsam, limit ve INCI tutarsizliklarini tespit eder."""
    problems: list[str] = []
    notes: list[str] = []

    scope = rule.get("scope", {})
    ptypes = set(scope.get("product_types", []))
    excluded = set(scope.get("excluded_product_types", []))
    raw = rule.get("raw_columns", {})
    raw_pt = raw.get("product_type_body_parts", "").strip()
    other_txt = raw.get("other", "").strip()

    # 1) Ham urun tipi sutunu doluyken scope ['all'] olamaz
    if "all" in ptypes and raw_pt:
        problems.append(
            f"kapsam celiskisi: scope.product_types=['all'] ama product_type_body_parts dolu ('{raw_pt[:50]}')"
        )

    # 2) scope=['all'] iken alt metinde spesifik urun tipi gecerken dislanmamissa uyar
    if "all" in ptypes:
        has_subgroup_excl = bool(SUBGROUP_EXCLUSION_RE.search(other_txt)) or bool(rule.get("unrepresentable_conditions"))
        blob = f"{raw_pt} {'' if has_subgroup_excl else other_txt}".lower()
        for cat, kws in SCOPE_HINTS.items():
            if cat in excluded:
                continue
            if any(re.search(rf"\b{re.escape(kw)}\b", blob) for kw in kws):
                problems.append(
                    f"kapsam celiskisi: scope.product_types=['all'] ama kosul metninde '{cat}' geciyor"
                )

    # 3) unmapped_scope bilgi notu olarak raporlanir
    if "unmapped_scope" in ptypes:
        notes.append(f"urun tipi henuz eslestirilmedi ('unmapped_scope'): '{raw_pt[:60]}'")

    # 4) limits[].applies_to ile scope.product_types tutarliligi
    for lim in rule.get("limits", []):
        applies_to = lim.get("applies_to")
        if not applies_to or applies_to in ("single_ester", "mixture_of_esters"):
            continue
        if applies_to != "all" and "all" in ptypes:
            problems.append(
                f"limit/scope celiskisi: limits.applies_to='{applies_to}' ama scope.product_types=['all']"
            )
        elif applies_to == "all" and "all" not in ptypes and ptypes:
            problems.append(
                f"limit/scope celiskisi: limits.applies_to='all' ama scope.product_types={sorted(ptypes)}"
            )
        elif applies_to not in NON_PRODUCT_APPLIES_TO and "all" not in ptypes and applies_to not in ptypes:
            problems.append(
                f"limit/scope uyumsuzlugu: limits.applies_to='{applies_to}' scope.product_types icinde yok ({sorted(ptypes)})"
            )

    # 5) h (other) sutununda inhalasyon/sprey yasagi varken kor limit uretilmisse hata ver
    if INHALATION_RE.search(other_txt) and "inhalation_exposure_products" not in excluded and rule.get("limits"):
        problems.append(
            "eksik kisit: raw_columns.other icinde inhalasyon/sprey yasagi var ama limits tanimlanmis ve scope kisitlanmamis"
        )

    # 6) INCI bolunme hatasi ve dipnot artigi kontrolu
    sub = rule.get("substance", {})
    if FOOTNOTE_RESIDUE_RE.search(sub.get("name", "")):
        notes.append(f"madde adinda dipnot artigi var: '{sub.get('name')}'")
    for inci in sub.get("inci") or []:
        if inci.strip().lower() in BROKEN_INCI_TOKENS:
            problems.append(f"bozuk bolunmus INCI parcasi tespit edildi: '{inci}'")

    return problems, notes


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

        # 2) Dosya/klasor/CAS/referans kontrolleri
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

        # 3) Anlamsal kapsam / limit / INCI tutarlilik kontrolleri
        sem_problems, sem_notes = check_semantic_consistency(rule)
        problems.extend(sem_problems)
        notes.extend(sem_notes)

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
        print("SONUC: Tum kural dosyalari sablona ve tutarlilik kontrollerine uygun.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()