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
   - f sutununda "(non-)oxidative / okside edici (olmayan)" varken saç boyasi alt tipi kapsamda ve sinirda var mi?
   - (BILGI) kapsam ["all"] ama sinirlar urun tipine ozel: motor scope ve limits'i birlikte okumali
   - (BILGI) ust tip genislemesi: f'te alt tipi olan urun adi var ama kapsamda/sinirda yalniz ust tipi var
   - v1.0: value'lu requirement'ta operator var mi (needs_review muaf), eski inclusive alaniyla celisiyor mu?
   - v1.2: Ek II'de nanomaterial_covered=false, form=nano iken false, ya da nano anilmadan explicitly_mentioned -> HATA
   - v1.3: informative dipnotta hukum ifadesi, scope_extension <-> covers_* tutarsizligi -> HATA;
           definitions/precedence.json (Ek II onceligi) yok ya da bicimi bozuk -> dur
   - v1.4: raw_columns (Ek III-VI dort anahtar, Ek II'de yok), metin alanlarinda yer tutucu / AB'de Turkce harf,
           footnote_ref hedefi, hizasiz cas/ec (components ya da cas_ec_pairing yoksa) -> HATA
   - v1.6: product_type tek tanim ve definitions/product_type_kinds.json ile birebir (yoksa dur); isaret degerleri
           yalniz izinli alanlarda -> HATA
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nanomaterial import NANO_WORD_RE, exempt_annexes, nano_texts  # noqa: E402
import product_forms as PF  # noqa: E402
from subparts import split_subparts  # noqa: E402
from rule_protection import protection_reason  # noqa: E402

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
# v1.7: maruziyet yolu ile bicim yasagi ayrildi
EXPOSURE_RE_V = re.compile(r"inhalation|lungs|solunum|akciğer", re.I)
FORM_BAN_RE = re.compile(r"(?:not to be used in|no use in|do not use in)[^.;]*?\b(?:aerosol|spray)\w*|"
                         r"(?:aerosol\w*|sprey\w*)[^.;]{0,40}?kullanılma", re.I)
BAN_SEG_RE = re.compile(r"(?:not to be used|no use|do not use|kullanılma|kullanılmaz)[^.;]*?"
                        r"(?:inhalation|lungs|solunum|akciğer|aerosol|spray|sprey)|"
                        r"(?:inhalation|lungs|solunum|akciğer|aerosol|spray|sprey)[^.;]*?(?:kullanılma|kullanılmaz)", re.I)
SUBGROUP_EXCLUSION_RE = re.compile(r"children under (?:three|\d+)|\d+ yaş altı|üç yaşın alt|yaşın altındaki|nappy area|bebek bezi|bez bölge", re.I)
FOOTNOTE_RESIDUE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
BROKEN_INCI_TOKENS = {"bromide", "chloride", "saccharinate", "sodium", "potassium", "acid", "salts", "ester"}
NON_PRODUCT_APPLIES_TO = {"all"}  # v1.6: ester halleri sozlukten kalkti (V-12: sinir + group_total_max)

ALL_PRODUCTS_RE = re.compile(r"all cosmetic products|all products|tüm kozmetik ürünler|bütün kozmetik ürünler", re.I)
PERCENT_ONLY_RE = re.compile(r"^\s*(%\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*%)\s*$")
NUMBER_ONLY_RE = re.compile(r"^\s*\d+(?:[.,]\d+)?\s*$")
MARKER_RESIDUE_RE = re.compile(r"▼|—{3,}")
# v0.8: okside edici / okside edici olmayan saç boyasi niteleyicileri (Ek III f sutunu)
HAIR_DYE_QUALIFIERS = (
    ("non_oxidative_hair_dye_products", re.compile(r"non[- ]?oxidative|okside edici olmayan|oksidatif olmayan", re.I)),
    ("oxidative_hair_dye_products",
     re.compile(r"(?<![\w-])oxidative|okside edici(?!\s+olmayan)|oksidatif(?!\s+olmayan)", re.I)),
)
# Dislama ifadeleri. Ingilizcede urun anahtar kelimeden SONRA, Turkcede ONCE gelir.
EN_NEG_RE = re.compile(r"(with the exception of|except for\b|except\b|other than\b|excluding\b|not to be used (?:in|on|for)\b)([^.;:|()]*)", re.I)
TR_NEG_RE = re.compile(r"([^.;:|()]*?)(hariç|haricinde|dışında\w*|kullanılma-?malıdır|kullanılmamalı|kullanılmaz)", re.I)


# v0.9: sozlukte alt tipi olan urun adlari. f'te gecip kapsamda yalniz UST tipi varsa sinir mevzuatin saymadigi
# urunlere de uygulanir (or. "Toothpaste" -> oral_products). Tipler/ust tipler product_type_hierarchy.json'dan.
SUBTYPE_HINTS = {
    "toothpaste": r"tooth ?pastes?|diş macun",
    "shampoo": r"shampoo|şampuan",
    "antidandruff_shampoo": r"anti-?dandruff shampoo|kepek önleyici şampuan|kepeğe karşı şampuan",
    "hair_lotion": r"hair lotion|saç losyon",
    "face_cream": r"face creams?|yüz krem",
    "mouthwash": r"mouthwash|mouth ?rinse|ağız çalkalama|gargara",
    "soap": r"\bsoaps?\b|sabun",
    "body_lotion": r"body lotion|vücut losyon",
    "body_cream": r"body cream|vücut krem",
    "bath_shower_products": r"shower gel|bath product|duş jel|banyo ürün",
    "fine_fragrance": r"fine fragrance|saf koku",
    "eau_de_toilette": r"eau de toilette|tuvalet su",
    "self_tanning_products": r"self[- ]tann|otobronz",
    "hair_dye_products": r"hair dye|saç boya",
    "eyelash_dye_products": r"eyelash dye|colou?ring (?:the )?eyelashes|kirpik\w* boya",
}
_HIER = None


def _hierarchy():
    global _HIER
    if _HIER is None:
        p = Path("definitions/product_type_hierarchy.json")
        _HIER = json.loads(p.read_text(encoding="utf-8"))["parents"] if p.exists() else {}
    return _HIER


def widened_subtypes(text, types):
    """text'te adi gecen alt tipler: types'ta ne kendisi ne bir alt tipi var, ama bir UST tipi var -> [(alt, ust)]."""
    hier, out = _hierarchy(), []
    for sub, rx in SUBTYPE_HINTS.items():
        if not re.search(rx, text, re.I) or sub in types:
            continue
        if any(sub in hier.get(t, []) for t in types):  # daha ozel bir alt tip zaten var
            continue
        parents = [t for t in hier.get(sub, []) if t in types]
        if parents:
            out.append((sub, parents))
    return out


# v1.4 (H5/H7)
RAW_KEYS = ("product_type_body_parts", "max_concentration", "other", "label_warnings")
# Yer tutucu kalibi TUM yargi alanlarinda; Turkce harf kontrolu yalniz AB kurallarinda (TR mevzuat metni Turkcedir)
PLACEHOLDER_RE = re.compile(r"dipnot \(|ELLE KONTROL", re.I)
TR_LETTERS_RE = re.compile(r"[ğşıöüçİĞŞÖÜÇ]")

# v1.3 (H6): hukum ifadesi. effect=informative ("hicbir hukuki sonuc dogurmaz") olan dipnotta gecmemeli.
LEGAL_EFFECT_RE = re.compile(r"\b(?:permitted|shall|must)\b|izin verilir|olmalıdır|kullanılmaz|edilemez", re.I)


# v1.6: sozluge baglanan TUM alanlar (sema taramasi, 2026-12-04). Isaretlerin allowed_in degerleri bu adlari kullanir.
VOCAB_LOCATIONS = {
    "scope.product_types": lambda r: r.get("scope", {}).get("product_types", []),
    "scope.excluded_product_types": lambda r: r.get("scope", {}).get("excluded_product_types", []),
    "limits.applies_to": lambda r: [l["applies_to"] for l in r.get("limits", []) if "applies_to" in l],
    "limits.applies_to_all_of": lambda r: [t for l in r.get("limits", []) for t in l.get("applies_to_all_of", [])],
    "limits.except_product_types": lambda r: [t for l in r.get("limits", []) for t in l.get("except_product_types", [])],
    "requirements.product_types": lambda r: [t for q in r.get("requirements", []) for t in q.get("product_types", [])],
    "requirements.except_product_types": lambda r: [t for q in r.get("requirements", [])
                                                     for t in q.get("except_product_types", [])],
    "requirements.product_types_all_of": lambda r: [t for q in r.get("requirements", [])
                                                     for t in q.get("product_types_all_of", [])],
    "scope.product_type_forms": lambda r: list(r.get("scope", {}).get("product_type_forms", {})),
    "conditions.excluded_product_types": lambda r: [t for c in r.get("conditions", [])
                                                     for t in c.get("excluded_product_types", [])],
    "conditions.exception_product_types": lambda r: [t for c in r.get("conditions", [])
                                                      for t in c.get("exception_product_types", [])],
}


STRUCTURING_COLUMNS = {"limits": "max_concentration", "other_conditions": "other", "label_warnings": "label_warnings"}


def structuring_value_problems(rule: dict) -> list[str]:
    """
    v1.9 structuring dort deger (sema aciklamasi): none = icerik VAR ama yapilandirilmadi; not_applicable = icerik YOK.
    Iki yonlu: kaynak sutun bos ama "none" -> HATA; kaynak sutun dolu ama "not_applicable" -> HATA (Ek III-VI,
    raw_columns olan kayitlar). structuring.footnotes footnotes[].effect'ten hesaplananla ayni olmali.
    """
    st = rule.get("structuring")
    if not st:
        # v2.2 (kapanis turu G2.3): her Ek III-VI kaydinda structuring zorunlu; korunan pilotlar da (defterli eklendi)
        if rule.get("annex") in ("III", "IV", "V", "VI") and "status" in rule:
            return ["structuring yok: Ek III-VI'da her kayitta zorunlu (v2.2; korunan pilotlar dahil)"]
        return []
    out = []
    raw = rule.get("raw_columns")
    # v2.2 structuring.scope: urun tipi sutunu ile iki yonlu; Ek II'de daima not_applicable; complete iken
    # hicbir yerde unmapped_scope olamaz, partial/none iken unparsed'da "f: " parcasi olmali
    if rule.get("annex") == "II" and st.get("scope") != "not_applicable":
        out.append("structuring.scope Ek II'de not_applicable olmali (urun tipi sutunu yok)")
    unm = "unmapped_scope" in ((rule.get("scope") or {}).get("product_types") or []) or any(
        l.get("applies_to") == "unmapped_scope" for l in rule.get("limits") or [])
    if unm and st.get("scope") in ("complete", "not_applicable"):
        out.append(f"structuring.scope={st.get('scope')} ama kapsamda/sinir hedefinde unmapped_scope var")
    if st.get("scope") in ("partial", "none") and not any(u.startswith("f: ") for u in st.get("unparsed") or []):
        out.append(f"structuring.scope={st.get('scope')} ama eslenemeyen f parcasi structuring.unparsed'da yok")
    if raw is not None:
        f_empty = not (raw.get("product_type_body_parts") or "").strip()
        if f_empty and st.get("scope") not in ("not_applicable",):
            out.append(f"structuring.scope={st.get('scope')} ama urun tipi sutunu bos: not_applicable olmali")
        if not f_empty and st.get("scope") == "not_applicable":
            out.append("structuring.scope=not_applicable ama urun tipi sutunu dolu")
    if raw is not None:
        for dim, col in STRUCTURING_COLUMNS.items():
            empty = not (raw.get(col) or "").strip()
            if empty and st.get(dim) == "none":
                out.append(f"structuring.{dim}=none ama kaynak sutun (raw_columns.{col}) bos: icerik yoksa not_applicable")
            if not empty and st.get(dim) == "not_applicable":
                out.append(f"structuring.{dim}=not_applicable ama kaynak sutun (raw_columns.{col}) dolu: icerik var")
    fns = rule.get("footnotes") or []
    un = sum(f.get("effect") == "unstructured" for f in fns)
    want = "not_applicable" if not fns else "none" if un == len(fns) else "partial" if un else "complete"
    # G2.3: elle modellenmis pilotta footnotes[] yok ama kaynak hucrede dipnot isareti var -> none (unparsed'da)
    pilot_none = not fns and st.get("footnotes") == "none" and protection_reason(rule) and any(
        u.startswith("pilot: dipnot (") for u in st.get("unparsed") or [])
    if st.get("footnotes") != want and not pilot_none:
        out.append(f"structuring.footnotes={st.get('footnotes')} ama footnotes[].effect'e gore {want} olmali")
    return out


_X_VERSION = None


def provenance_problems(rule: dict) -> list[str]:
    """v2.4 (kapanis turu G4.1): notes'ta ice aktarici surum ibaresi olmamali; provenance.importer notes'taki betikle,
    provenance.version schema x-version ile ayni; elle kayitta version/generated null."""
    global _X_VERSION
    if _X_VERSION is None:
        _X_VERSION = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))["x-version"]
    out = []
    notes = rule.get("notes") or ""
    if re.match(r"Otomatik aktarım \([\w]+\.py v\d", notes):
        out.append("notes'ta ice aktarici surum ibaresi var (surum yalniz provenance.version'da)")
    prov = rule.get("provenance")
    if not prov:
        return out
    m = re.match(r"Otomatik aktarım \(([\w]+\.py)", notes)
    if prov.get("importer") == "elle":
        if prov.get("version") is not None or prov.get("generated") is not None:
            out.append("provenance: elle kayitta version/generated null olmali")
    else:
        if not m or m.group(1) != prov.get("importer"):
            out.append(f"provenance.importer ({prov.get('importer')}) notes'taki betikle ayni degil")
        if prov.get("version") != _X_VERSION:
            out.append(f"provenance.version ({prov.get('version')}) schema x-version ({_X_VERSION}) degil")
        if not prov.get("generated"):
            out.append("provenance.generated bos")
    return out


def subpart_ban_problems(rule: dict) -> list[str]:
    """v1.7: alt bende ait (onekli) yasaktan kural duzeyinde dislama yazilmis mi?"""
    sc = rule.get("scope", {})
    raw = rule.get("raw_columns") or {}
    rule_level = "inhalation_exposure_products" in sc.get("excluded_product_types", []) or sc.get("product_form")
    f_labels = {lab for labels, _ in split_subparts(raw.get("product_type_body_parts", "")) for lab in labels}
    if not rule_level or not f_labels:
        return []
    bans = [(labels, seg) for labels, seg in split_subparts(raw.get("other", "")) if BAN_SEG_RE.search(seg)]
    if bans and not any(not labels or f_labels <= set(labels) for labels, _ in bans):
        lab = ", ".join("(" + ",".join(l) + ")" for l, _ in bans)
        return [f"alt bende ait yasak {lab} kural duzeyinde dislama olarak yazilmis (onek tum bentleri kapsamiyor; "
                f"f bentleri {sorted(f_labels)})"]
    return []


def marker_problems(rule: dict, kinds: dict) -> list[str]:
    """Isaret degerleri yalniz product_type_kinds.json'daki allowed_in alanlarinda gecebilir."""
    out = []
    for loc, get in VOCAB_LOCATIONS.items():
        for v in get(rule):
            k = kinds.get(v, {})
            if k.get("kind") == "marker" and loc not in k.get("allowed_in", []):
                out.append(f"{loc}: isaret '{v}' bu alanda gecemez (izinli: {k.get('allowed_in')})")
    return out


def check_vocabulary(schema: dict, kinds_path: Path) -> list[str]:
    """Tek sozluk ($defs/product_type) + tur siniflamasi (definitions/product_type_kinds.json) tutarliligi."""
    bad = []
    enum = schema["$defs"]["product_type"]["enum"]
    if schema["$defs"]["limit"]["properties"]["applies_to"].get("$ref") != "#/$defs/product_type":
        bad.append("limits.applies_to tek tanima ($ref #/$defs/product_type) bagli degil")

    def inline_enums(node, path=""):  # sozlugun ikinci bir kopyasi acilmasin
        if isinstance(node, dict):
            if isinstance(node.get("enum"), list) and set(node["enum"]) & set(enum) and path != "$defs.product_type":
                yield path
            for k, v in node.items():
                yield from inline_enums(v, f"{path}.{k}" if path else k)
        elif isinstance(node, list):
            for v in node:
                yield from inline_enums(v, path)
    bad += [f"sozlugun satir ici kopyasi: {p}" for p in inline_enums(schema)]
    if not kinds_path.exists():
        return bad + ["definitions/product_type_kinds.json yok"]
    kinds = json.loads(kinds_path.read_text(encoding="utf-8")).get("values", {})
    bad += [f"siniflamada yok: {v}" for v in enum if v not in kinds]
    bad += [f"sozlukte yok ama siniflamada var: {v}" for v in kinds if v not in enum]
    for v, k in kinds.items():
        if k.get("kind") not in ("product_type", "marker"):
            bad.append(f"{v}: kind product_type|marker degil")
        if k.get("kind") == "marker":
            if not (isinstance(k.get("meaning"), str) and k["meaning"].strip()):
                bad.append(f"{v}: isaretin anlami (meaning) yok")
            unknown = set(k.get("allowed_in") or []) - set(VOCAB_LOCATIONS)
            if not k.get("allowed_in") or unknown:
                bad.append(f"{v}: allowed_in bos ya da bilinmeyen alan {sorted(unknown)}")
    return bad


def check_precedence(path: Path) -> list[str]:
    """definitions/precedence.json: Ek II onceligi genel kural (kayit bazinda yazilmaz). Sorun listesi doner."""
    if not path.exists():
        return ["dosya yok (Ek II onceligi genel kural olarak tanimlanmali)"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"JSON bozuk: {e}"]
    rule = data.get("annex_ii_overrides")
    if not isinstance(rule, dict):
        return ["annex_ii_overrides nesnesi yok"]
    bad = [f"{k} bos ya da metin degil" for k in ("rule", "basis", "EU", "TR")
           if not (isinstance(rule.get(k), str) and rule[k].strip())]
    if rule.get("applies_to_annexes") != ["III", "IV", "V", "VI"]:
        bad.append(f"applies_to_annexes {rule.get('applies_to_annexes')} != ['III', 'IV', 'V', 'VI']")
    if "14(1)(a)" not in str(rule.get("basis", "")) or "17(1)(a)" not in str(rule.get("basis", "")):
        bad.append("basis AB Article 14(1)(a) ve TR Madde 17(1)(a) dayanaklarini anmiyor")
    if "Annex II" not in str(rule.get("EU", "")) or "Ek II" not in str(rule.get("TR", "")):
        bad.append("EU/TR dayanak metni Ek II'yi anmiyor")
    return bad


def check_article_mapping(path: Path, precedence: Path = Path("definitions/precedence.json")) -> list[str]:
    """v2.4 (kapanis turu G4.3) definitions/article_mapping.json: AB madde <-> TR madde eslemesi; her satirda iki kaynak
    metni (scripts/build_article_mapping.py). Varlik ve sekil; Ek II onceligi satirinin metni precedence.json ile ayni."""
    if not path.exists():
        return ["dosya yok (scripts/build_article_mapping.py ile uretilir)"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"JSON bozuk: {e}"]
    rows = data.get("mappings")
    if not isinstance(rows, list) or not rows:
        return ["mappings listesi yok ya da bos"]
    bad = []
    if set((data.get("sources") or {})) != {"EU", "TR"}:
        bad.append("sources EU ve TR anahtarlarini tasimali")
    for i, r in enumerate(rows):
        if not (isinstance(r.get("topic"), str) and r["topic"].strip()):
            bad.append(f"mappings[{i}].topic bos")
        for side, rx in (("eu", r"^Article \d+(\(\d+\))?(\([a-z]\))?$"), ("tr", r"^Madde \d+(\(\d+\))?(\([a-zçğıöşü]\))?$")):
            o = r.get(side) or {}
            if not re.match(rx, str(o.get("article", ""))):
                bad.append(f"mappings[{i}].{side}.article bicimi: {o.get('article')!r}")
            if not (isinstance(o.get("text"), str) and len(o["text"].strip()) > 20):
                bad.append(f"mappings[{i}].{side}.text bos ya da cok kisa")
    pre = json.loads(precedence.read_text(encoding="utf-8")).get("annex_ii_overrides", {}) if precedence.exists() else {}
    row = next((r for r in rows if (r.get("eu") or {}).get("article") == "Article 14(1)(a)"), None)
    if row is None or (row.get("tr") or {}).get("article") != "Madde 17(1)(a)":
        bad.append("Article 14(1)(a) <-> Madde 17(1)(a) satiri yok")
    elif pre and (row["eu"]["text"].strip() != pre.get("EU", "").strip() or row["tr"]["text"].strip() != pre.get("TR", "").strip()):
        bad.append("Ek II onceligi metni precedence.json ile ayni degil")
    return bad


def _hint_categories(text):
    low = text.lower()
    return {cat for cat, kws in SCOPE_HINTS.items()
            if any(re.search(rf"\b{re.escape(kw)}", low) for kw in kws)}


def inverted_scope_categories(product_txt, other_txt):
    """
    Kaynakta dislama ifadesi icinde gecen, ama urun tipi sutununun dislama disindaki
    kisminda gecmeyen kategoriler. Bunlar scope.product_types icinde olmamalidir.
    """
    suspects = set()
    residue = product_txt
    for txt in (product_txt, other_txt):
        for m in EN_NEG_RE.finditer(txt):
            if re.match(r"\s*(the )?(normal content|natural)", m.group(2), re.I):
                continue
            suspects |= _hint_categories(m.group(2))
            if txt is product_txt:
                residue = residue.replace(m.group(0), " ")
        for m in TR_NEG_RE.finditer(txt):
            suspects |= _hint_categories(m.group(1))
            if txt is product_txt:
                residue = residue.replace(m.group(0), " ")
    return suspects - _hint_categories(residue)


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
    #    (istisna: "All cosmetic products ..." / "Tum kozmetik urunler" ya da sutun yalnizca dislama iceriyorsa)
    # 2026-11-26: "(a) X (b) Diger urunler" bentleri birlikte tum urunleri kapsar; "Rust inhibitor" islev ifadesidir
    subparted_all = bool(
        re.search(r"other (?:cosmetic |non-spray cosmetic |leave-on and rinse-off )?products|diğer (?:kozmetik )?ürünler"
                  # v2.0 (2026-12-11, ADIMLAR 3): III-15a "(d) Other uses as pH adjuster" her ürün tipinde kullanım
                  r"|other uses as ph adjuster|diğer ph ayarlayıcısı olarak kullanımlar"
                  # v2.1 (kapanis turu G1.2): scope_parser.OTHER_RE ile ayni "diger kullanimlar" bendi (III-15c)
                  r"|other uses\b|diğer (?:[\wçğıöşü]+ ){0,3}?kullanımlar",
                  raw_pt, re.I))  # v1.6: EU-III-376 "(b) other leave-on and rinse-off products" = other_products
    function_only = bool(re.fullmatch(r"\s*(?:rust inhibitor|anti-?corrosive agent|korozyon önleyici|pas önleyici|pas giderici)\s*",
                                      raw_pt, re.I))
    if "all" in ptypes and raw_pt and not (excluded or ALL_PRODUCTS_RE.search(raw_pt) or subparted_all or function_only):
        problems.append(
            f"kapsam celiskisi: scope.product_types=['all'] ama product_type_body_parts dolu ('{raw_pt[:50]}')"
        )

    # 1b) Ters kapsam supheliligi: dislama ifadesindeki urun kategorisi izinli kapsamda yaziyor
    for cat in inverted_scope_categories(raw_pt, other_txt):
        if cat in ptypes:
            problems.append(
                f"ters kapsam suphesi: '{cat}' kaynakta dislanmis (haric/kullanilmamalidir/except) "
                f"ama scope.product_types icinde"
            )

    # 1c) Sutun kaymasi: urun tipi sutununda yuzde degeri ya da yalnizca sayidan olusan hucre
    if raw_pt and PERCENT_ONLY_RE.match(raw_pt):
        problems.append(f"sutun kaymasi suphesi: product_type_body_parts yalnizca deger iceriyor ('{raw_pt}')")
    for key, val in raw.items():
        if key != "max_concentration" and NUMBER_ONLY_RE.match(val):
            problems.append(f"sutun kaymasi suphesi: raw_columns.{key} yalnizca sayi ('{val}')")

    # 2) scope=['all'] iken alt metinde spesifik urun tipi gecerken dislanmamissa uyar
    #    h sutunundaki olumlu ifadeler (ör. alerjen etiket esikleri "leave-on %0,001 / rinse-off %0,01")
    #    kapsam degil kosuldur; h'den yalnizca dislama cumleleri kontrol edilir.
    if "all" in ptypes:
        has_subgroup_excl = bool(SUBGROUP_EXCLUSION_RE.search(other_txt)) or bool(rule.get("unrepresentable_conditions"))
        neg_other = " ".join(m.group(0) for rx in (EN_NEG_RE, TR_NEG_RE) for m in rx.finditer(other_txt))
        blob = f"{'' if (subparted_all or function_only) else raw_pt} {'' if has_subgroup_excl else neg_other}".lower()
        if "mouthwash" in excluded:  # yalniz agiz gargarasi haric: kelimenin kendisi celiski degil (EU-V-23)
            blob = re.sub(r"mouthwash\w*|ağız (?:çalkalama|gargara)\w*", " ", blob)
        # Bende ozgu dislamalar requirements'ta kayitliysa genel kapsam celiskisi sayilmaz
        req_excl = {t for q in rule.get("requirements", []) if q.get("type") == "excluded_product_types"
                    for t in q.get("product_types", [])}
        for cat, kws in SCOPE_HINTS.items():
            if cat in excluded or cat in req_excl:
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
        if "applies_to_all_of" in lim:  # v1.6: kesisim yalniz applies_to_all_of ile; her tipi kapsamda olmali
            outside = [t for t in lim["applies_to_all_of"] if t not in ptypes]
            if outside and not ({"all", "unmapped_scope"} & ptypes):
                problems.append(f"kesisim siniri kapsam disinda: applies_to_all_of {outside} scope.product_types icinde yok")
            continue
        if not applies_to:
            continue
        # Alt bent sinirlari (enrich_conditions.py): genel kapsamdan dar olabilir; 'diger urunler' ve
        # eslestirilemeyen alt bent kapsamin icinde sayilir. Somut tip, somut kapsamda yoksa yine HATA.
        if "subpart" in lim or applies_to in ("other_products", "unmapped_scope") or (subparted_all and "all" in ptypes):
            if applies_to in ("other_products", "unmapped_scope", "all") or "all" in ptypes \
                    or "unmapped_scope" in ptypes or applies_to in ptypes:
                continue
            problems.append(
                f"alt bent siniri kapsam disinda: limits.applies_to='{applies_to}' (alt bent "
                f"{lim.get('subpart', '-')}) scope.product_types icinde yok ({sorted(ptypes)})")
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

    # 4b) v0.8: f sutununda okside edici (olmayan) niteleyicisi varsa alt tip kapsamda olmali. Kapsam
    #     ["all"]/unmapped ise ("(d) Other products", III-297) alt tip kapsamda yazilamaz; o zaman limits'te aranir.
    #     Niteleyicili alt bent metnine (product_text) yazilmis her sinir da ayni alt tipe yazilmalidir.
    lim_types = {t for lim in rule.get("limits", []) for t in [lim.get("applies_to"), *lim.get("applies_to_all_of", [])]}
    for subtype, rx in HAIR_DYE_QUALIFIERS:
        if not rx.search(raw_pt):
            continue
        if {"all", "unmapped_scope"} & ptypes:
            if rule.get("limits") and subtype not in lim_types:
                problems.append(f"saç boyası alt tipi eksik: f sütununda '{rx.search(raw_pt).group(0)}' geçiyor, "
                                f"kapsam {sorted(ptypes)} ve limits.applies_to içinde '{subtype}' yok")
        elif subtype not in ptypes:
            problems.append(f"saç boyası alt tipi eksik: f sütununda '{rx.search(raw_pt).group(0)}' geçiyor "
                            f"ama scope.product_types içinde '{subtype}' yok ({sorted(ptypes)})")
    for i, lim in enumerate(rule.get("limits", [])):
        ptext = lim.get("product_text", "")
        for subtype, rx in HAIR_DYE_QUALIFIERS:
            if rx.search(ptext) and lim.get("applies_to") not in (subtype, "unmapped_scope") \
                    and subtype not in lim.get("applies_to_all_of", []):
                problems.append(f"limits[{i}] saç boyası alt tipi eksik: product_text '{ptext[:60]}' ama "
                                f"applies_to='{lim.get('applies_to')}' ('{subtype}' bekleniyordu)")

    # 4c) Degismez (2026-12-02): kapsam ["all"] ama sinirlar urun tipine ozel (or. III-297: alt bentler limits'te).
    #     Gecerli sekil, ama motor izin sorusunu scope VE limits[].applies_to'yu birlikte okuyarak yanitlamali.
    #     Kesisim sinirlari (applies_to_all_of) da urun tipine ozeldir.
    if scope.get("product_types") == ["all"]:
        specific = sorted(({lim.get("applies_to") for lim in rule.get("limits", [])} - NON_PRODUCT_APPLIES_TO - {None})
                          | {" & ".join(lim["applies_to_all_of"]) for lim in rule.get("limits", [])
                             if lim.get("applies_to_all_of")})
        if specific:
            notes.append(f"kapsam genel ama sinirlar urun tipine ozel ({', '.join(specific)}); "
                         f"motor scope ve limits[].applies_to alanlarinin ikisini de okumali")

    # 4d) v0.9 Ust tip genislemesi (BILGI): f'te sozlukte alt tipi olan bir urun adi geciyor ama kapsamda (ya da o
    #     alt bendin sinirinda) yalniz ust tipi var. Dislama ifadeleri ("except shower gel") olumlu metinden cikarilir.
    positive_pt = raw_pt
    for rx in (EN_NEG_RE, TR_NEG_RE):
        positive_pt = rx.sub(" ", positive_pt)
    if not ({"all", "unmapped_scope"} & ptypes):
        for sub, parents in widened_subtypes(positive_pt, ptypes):
            notes.append(f"ust tip genislemesi: f'te '{sub}' urunu geciyor ama kapsamda yalniz ust tipi var ({', '.join(parents)})")
    # Sinirlar alt bent metnine gore gruplanir: ayni metinden bolunmus kardes sinirlar birlikte degerlendirilir
    # ("..., shampoo, hair conditioner" -> shampoo + hair_products: hair_products sac kremi icin dogru).
    bents: dict = {}
    for lim in rule.get("limits", []):
        if lim.get("product_text"):
            key = (lim.get("subpart") or "-", lim["product_text"])
            bents.setdefault(key, set()).update([lim.get("applies_to"), *lim.get("applies_to_all_of", [])])
    for (subpart, ptext_raw), types in bents.items():
        ptext = ptext_raw
        for rx in (EN_NEG_RE, TR_NEG_RE):
            ptext = rx.sub(" ", ptext)
        for sub, parents in widened_subtypes(ptext, types):
            notes.append(f"ust tip genislemesi: limits (bent {subpart}) '{ptext_raw[:50]}' -> "
                         f"applies_to {', '.join(parents)} ('{sub}' alt tipi var)")

    # 5) h (other) sutununda inhalasyon/sprey yasagi varken kor limit uretilmisse hata ver
    #    Alt bende ozgu yasak (requirements icinde subparts ile) da gecerli kayittir (or. III-44 yalniz (a)).
    inhal_req = any(q.get("type") in ("no_inhalation_exposure", "no_aerosol_spray")
                    or (q.get("type") == "excluded_product_types"
                        and "inhalation_exposure_products" in q.get("product_types", []))
                    for q in rule.get("requirements", []))
    # Elle modellenmis pilot kurallar yasagi conditions[] icinde tasiyabilir (EU/TR-V-3). v1.5: yalniz kanonik deger
    # (inhalation_exposure_products) taninir; esanlamli "inhalation_exposure" sozlukten kaldirildi.
    inhal_req = inhal_req or any(
        "inhalation_exposure_products" in c.get("excluded_product_types", []) for c in rule.get("conditions", []))
    inhal_req = inhal_req or any(q.get("type") == "excluded_product_types"
                                 and "inhalation_exposure_products" in q.get("product_types_all_of", [])
                                 for q in rule.get("requirements", []))
    # v1.7: maruziyet yolu yasagi (lungs / inhalation) -> inhalation_exposure_products; BICIM yasagi
    # ("aerosol dispensers (sprays)") -> kip (scope.product_form, limits[].product_form ya da no_aerosol_spray)
    form_req = scope.get("product_form") in ("non_spray", "non_aerosol") or any(
        q.get("type") == "no_aerosol_spray" for q in rule.get("requirements", []))
    if EXPOSURE_RE_V.search(other_txt) and "inhalation_exposure_products" not in excluded and rule.get("limits") \
            and not inhal_req:
        problems.append("eksik kisit: raw_columns.other icinde solunum maruziyeti yasagi var ama limits tanimlanmis ve "
                        "scope kisitlanmamis")
    if FORM_BAN_RE.search(other_txt) and rule.get("limits") and not (form_req or inhal_req
                                                                     or "inhalation_exposure_products" in excluded):
        problems.append("eksik kisit: raw_columns.other icinde sprey/aerosol BICIM yasagi var ama kip "
                        "(scope.product_form / no_aerosol_spray) yazilmamis")

    # 5b) v1.7 DENETIM KURALI: h'deki yasak bir alt bent onekiyle sinirliysa ve onek kuralin TUM bentlerini
    #     kapsamiyorsa kural duzeyinde dislama (inhalation_exposure_products / scope.product_form) HATA.
    #     ("(a) to (e):" ve "For (a) and (b):" tum bentleri kapsar; EU-III-381 "For (q):" kapsamaz.)
    problems += subpart_ban_problems(rule)

    # 5c) v1.7 kip alanlari: birlesim degismezine uygunluk (definitions/product_forms.json combination_rule)
    tf = scope.get("product_type_forms", {})
    for t in tf:
        if t not in ptypes:
            problems.append(f"product_type_forms[{t}]: tip scope.product_types icinde yok")
    problems += PF.contradictions(rule)
    for i, lim in enumerate(rule.get("limits", [])):
        if lim.get("product_form") and PF.ALL_FORMS_RE.search(lim.get("product_text", "")):
            problems.append(f"limits[{i}]: kaynak 'spray and non-spray' (butun bicimler) diyor ama product_form="
                            f"{lim['product_form']} yazilmis")

    # 6) INCI bolunme hatasi ve dipnot artigi kontrolu
    sub = rule.get("substance", {})
    if FOOTNOTE_RESIDUE_RE.search(sub.get("name", "")):
        notes.append(f"madde adinda dipnot artigi var: '{sub.get('name')}'")
    for inci in sub.get("inci") or []:
        if inci.strip().lower() in BROKEN_INCI_TOKENS:
            problems.append(f"bozuk bolunmus INCI parcasi tespit edildi: '{inci}'")

    # 7) EUR-Lex degisiklik isareti (▼B, ▼M49, —————) kalintisi
    texts = [("substance.name", sub.get("name", ""))]
    texts += [("substance.inci", x) for x in sub.get("inci") or []]
    texts += [(f"raw_columns.{k}", v) for k, v in raw.items()]
    for where, txt in texts:
        if MARKER_RESIDUE_RE.search(txt or ""):
            problems.append(f"degisiklik isareti kalintisi (▼/—————): {where}")

    # 8) CAS ve EC sayilari esit degilse hiza kaybolmus olabilir (yalniz bilgi; components varsa hiza orada)
    # v1.4 (H8): BILGI degil HATA. zip(cas, ec) yapan kod yanlis eslestirir; ya components ya da
    # cas_ec_pairing=not_in_source (eslesme kaynakta yok, diziler kume olarak dogru) olmali.
    comps = sub.get("components")
    misaligned = not comps and rule.get("annex") != "II" and sub.get("cas") and sub.get("ec") \
        and len(sub["cas"]) != len(sub["ec"])
    if misaligned and sub.get("cas_ec_pairing") != "not_in_source":
        problems.append(f"CAS ({len(sub['cas'])}) ve EC ({len(sub['ec'])}) sayilari esit degil, components yok ve "
                        f"cas_ec_pairing isareti yok: zip(cas, ec) yanlis eslestirir")
    if sub.get("cas_ec_pairing") and not misaligned:
        problems.append("substance.cas_ec_pairing var ama dizi hizasizligi yok (components var ya da sayilar esit): bayat isaret")

    # 9) components varsa birlesimi duz cas/ec dizileriyle birebir ayni olmali
    if comps:
        ccas = {c for comp in comps for c in comp.get("cas", [])}
        cec = {e for comp in comps for e in comp.get("ec", [])}
        if ccas != set(sub.get("cas", [])):
            problems.append(f"components CAS kumesi duz cas ile ayni degil: fark {sorted(ccas ^ set(sub.get('cas', [])))}")
        if cec != set(sub.get("ec", [])):
            problems.append(f"components EC kumesi duz ec ile ayni degil: fark {sorted(cec ^ set(sub.get('ec', [])))}")
        if any(not (comp.get("cas") or comp.get("ec") or comp.get("inci") or comp.get("name")) for comp in comps):
            problems.append("components icinde tamamen bos bilesen var")

    return problems, notes


def main():
    if not SCHEMA_PATH.exists():
        sys.exit(f"HATA: {SCHEMA_PATH} bulunamadi. Betigi proje klasorunden calistirin.")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    # On aciklamalar (definitions/preamble.json): urun tipi karsiliklari semadaki sozlukte olmali
    preamble_path = Path("definitions/preamble.json")
    if preamble_path.exists():
        known = set(schema["$defs"]["product_type"]["enum"])
        pre = json.loads(preamble_path.read_text(encoding="utf-8"))
        bad = [d["key"] for d in pre.get("definitions", []) if d.get("product_type") and d["product_type"] not in known]
        missing = [d["key"] for d in pre.get("definitions", []) if not (d.get("EU", {}).get("text") and d.get("TR", {}).get("text"))]
        if bad or missing:
            sys.exit(f"HATA: definitions/preamble.json tutarsiz: sozlukte olmayan urun tipi {bad}, metni eksik {missing}")
    exempt_annexes()  # v1.2: nano hukmunun ek listesi metindeki "Annexes III to VI" ile tutarli mi (degilse durur)
    bad = check_article_mapping(Path("definitions/article_mapping.json"))  # v2.4 (G4.3): AB <-> TR madde eslemesi
    if bad:
        sys.exit("HATA: definitions/article_mapping.json: " + "; ".join(bad))
    bad = check_precedence(Path("definitions/precedence.json"))  # v1.3: Ek II onceligi genel kural olarak tanimli mi
    if bad:
        sys.exit("HATA: definitions/precedence.json: " + "; ".join(bad))
    # v1.7: kip sozlugu definitions/product_forms.json ile birebir
    pf_defs = json.loads(Path("definitions/product_forms.json").read_text(encoding="utf-8"))
    if set(pf_defs["forms"]) != set(schema["$defs"]["product_form"]["enum"]) or any(
            not set(v["admits"]) <= set(pf_defs["states"]) for v in pf_defs["forms"].values()):
        sys.exit("HATA: definitions/product_forms.json sema $defs/product_form ile tutarsiz")
    # v1.6: tek sozluk + tur siniflamasi
    bad = check_vocabulary(schema, Path("definitions/product_type_kinds.json"))
    if bad:
        sys.exit("HATA: sozluk / definitions/product_type_kinds.json: " + "; ".join(bad))
    kinds = json.loads(Path("definitions/product_type_kinds.json").read_text(encoding="utf-8"))["values"]
    hier_path = Path("definitions/product_type_hierarchy.json")
    if hier_path.exists():
        known = set(schema["$defs"]["product_type"]["enum"])
        hier = json.loads(hier_path.read_text(encoding="utf-8"))["parents"]
        bad = sorted({x for k, vs in hier.items() for x in [k, *vs] if x not in known})
        if bad:
            sys.exit(f"HATA: definitions/product_type_hierarchy.json sozlukte olmayan tip: {bad}")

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

        # v0.7: ek madde atiflari (grup uyeleri, dipnot atiflari) ayni yargi alaninda var olmali
        entry_refs = [(f"requirements[{i}]", e) for i, q in enumerate(rule.get("requirements", []))
                      for e in q.get("related_entries", [])]
        entry_refs += [(f"footnotes[{i}]", e) for i, n in enumerate(rule.get("footnotes", []))
                       for e in n.get("related_entries", [])]
        for where, e in entry_refs:
            if f"{jur}-{e}" not in existing_ids:
                problems.append(f"{where}.related_entries: {jur}-{e} kural dosyasi yok")
        for i, lim in enumerate(rule.get("limits", [])):
            if lim.get("applies_to") in lim.get("except_product_types", []):
                problems.append(f"limits[{i}]: except_product_types kendi applies_to tipini ({lim['applies_to']}) iceriyor")
        # v1.2 (H10): nano hukmu (on aciklama 3) Ek II'yi kapsamaz; yasakli maddenin nano formu da yasaktir
        sc = rule.get("scope", {})
        covered = sc.get("nanomaterial_covered")
        if rule.get("annex") == "II" and covered is False:
            problems.append("nanomaterial_covered=false ama Ek II: on aciklama (3) istisnasi Ek II'ye uygulanmaz; "
                            "yasakli maddenin nano formu serbest gorunur")
        if rule.get("substance", {}).get("form") == "nano" and covered is False:
            problems.append("substance.form='nano' ama nanomaterial_covered=false")
        mention = rule.get("substance", {}).get("form") == "nano" or any(
            NANO_WORD_RE.search(t) for t in nano_texts(rule))
        if sc.get("nanomaterial_basis") == "explicitly_mentioned" and not mention:
            problems.append("nanomaterial_basis=explicitly_mentioned ama kayitta nano anilmiyor "
                            "(kelime ici eslesme? or. 'nonanoate')")
        if rule.get("annex") != "II" and covered is False and mention:
            notes.append("nano metinde geciyor ama nanomaterial_covered=false (olumsuz anma mi? elle bakin)")

        # v1.6: isaret degerleri (all, other_products, unmapped_scope) yalniz siniflamadaki allowed_in alanlarinda
        problems += marker_problems(rule, kinds)

        # v1.4 (H5): raw_columns sekli. Ek III-VI'da dort anahtar; Ek II'de raw_columns yok
        if rule.get("annex") == "II":
            if "raw_columns" in rule:
                problems.append("Ek II kaydinda raw_columns var (Ek II'de f/g/h/i sutunu yoktur)")
        else:
            missing = [k for k in RAW_KEYS if k not in (rule.get("raw_columns") or {})]
            if "raw_columns" not in rule:
                problems.append("Ek III-VI kaydinda raw_columns yok")
            elif missing:
                problems.append(f"raw_columns eksik anahtar: {missing} (bos sutun \"\" yazilmali)")

        # v1.4 (H7): yapilandirilmis metin alanlari yalniz mevzuat metni tasir
        fn_nos = {n.get("no") for n in rule.get("footnotes", [])}
        text_fields = [(f"requirements[{i}].{f}", q.get(f)) for i, q in enumerate(rule.get("requirements", []))
                       for f in ("text", "source_text")]
        text_fields += [(f"limits[{i}].{f}", l.get(f)) for i, l in enumerate(rule.get("limits", []))
                        for f in ("product_text", "source_text")]
        for where, val in text_fields:
            if not isinstance(val, str):
                continue
            if PLACEHOLDER_RE.search(val):
                problems.append(f"{where}: betik yer tutucusu/aciklamasi ('{PLACEHOLDER_RE.search(val).group(0)}'); "
                                f"mevzuat metni olmali (dipnot bagi icin footnote_ref)")
            if jur == "EU" and TR_LETTERS_RE.search(val):
                problems.append(f"{where}: AB kuralinda Turkce harf ('{TR_LETTERS_RE.search(val).group(0)}'): "
                                f"betik metni karismis olabilir")
        for i, q in enumerate(rule.get("requirements", [])):
            if "footnote_ref" in q and q["footnote_ref"] not in fn_nos:
                problems.append(f"requirements[{i}].footnote_ref={q['footnote_ref']} bu kaydin footnotes[] listesinde yok")

        raw_cols = rule.get("raw_columns") or {}
        for i, q in enumerate(rule.get("requirements", [])):
            # v1.0 (H4): sayisal kosulun yonu kaynaktan okunmus olmali; needs_review olanlar muaf (elle kontrolde)
            if "value" in q and "operator" not in q and not q.get("needs_review"):
                problems.append(f"requirements[{i}] ({q.get('type')}): value={q['value']} var ama operator yok "
                                f"(yon kaynaktan okunamadiysa needs_review gerekir)")
            # v1.1: sutun basligindan gelen yon yalniz Ek III/V/VI g sutunu degerleri icin gecerlidir
            if q.get("operator_source") == "column_g_header" and not (
                    rule.get("annex") in ("III", "V", "VI") and q.get("source_text")
                    and q["source_text"] in raw_cols.get("max_concentration", "")):
                problems.append(f"requirements[{i}] ({q.get('type')}): operator_source=column_g_header ama deger "
                                f"Ek III/V/VI g sutunundan (max_concentration) gelmiyor")
            if "operator" in q and "inclusive" in q and q["operator"] != "between" \
                    and q["inclusive"] != (q["operator"] in ("<=", ">=")):
                problems.append(f"requirements[{i}] ({q.get('type')}): inclusive={q['inclusive']} ile "
                                f"operator='{q['operator']}' celisiyor")
            cr = q.get("concentration_range")
            if cr and cr["min_percent"] > cr["max_percent"]:
                problems.append(f"requirements[{i}].concentration_range: min > max")
        # v1.3 (H6): dipnot etkisi siniflamasi
        exts = [n for n in rule.get("footnotes", []) if n.get("effect") == "scope_extension"]
        covers = [k for k in ("covers_salts", "covers_free_base") if rule.get("scope", {}).get(k)]
        if exts and not covers:
            problems.append(f"dipnot ({exts[0]['no']}) effect=scope_extension ama scope.covers_salts/covers_free_base yok")
        if covers and not exts:
            # v2.0 (2026-12-11, ADIMLAR 2a): covers_salts=true'nin dayanagi baslik metni de olabilir
            # ("and its salts" / "ve tuzlari"; src/kozmetik/kurallar/tuzlar.py). Dayanaksiz true yine hata.
            baslik_dayanagi = False
            if covers == ["covers_salts"]:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
                from kozmetik.kurallar.tuzlar import covers_salts as _baslik_tuz
                baslik_dayanagi = _baslik_tuz(rule.get("substance", {}).get("name") or "")[0] is True
            if not baslik_dayanagi:
                problems.append(f"scope.{covers[0]}=true ama scope_extension etkili dipnot da baslikta genel tuz "
                                f"ifadesi de yok (dayanaksiz genisleme)")
        for i, n in enumerate(rule.get("footnotes", [])):
            if n.get("effect") == "informative" and LEGAL_EFFECT_RE.search(n.get("text", "")):
                problems.append(f"footnotes[{i}] dipnot ({n['no']}) effect=informative ama metni hukum doguruyor "
                                f"('{LEGAL_EFFECT_RE.search(n['text']).group(0)}')")
            if n.get("effect") == "scope_restriction":
                notes.append(f"footnotes[{i}] dipnot ({n['no']}) effect=scope_restriction: veride ilk ornek olabilir "
                             f"(DECISIONS: kayda deger olay), kapsamdan cikarma modellendi mi?")
        for i, n in enumerate(rule.get("footnotes", [])):
            if n.get("effect") == "unstructured" and not any(
                    f"dipnot ({n['no']})" in u for u in rule.get("structuring", {}).get("unparsed", [])):
                problems.append(f"footnotes[{i}]: islenemeyen dipnot ({n['no']}) structuring.unparsed'da yok")
        problems.extend(structuring_value_problems(rule))
        problems.extend(provenance_problems(rule))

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