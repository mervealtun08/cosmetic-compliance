"""
H10 (sema v1.2): scope.nanomaterial_covered / scope.nanomaterial_basis.

Dayanak: Preamble to Annexes II to VI, (3) -- definitions/preamble.json general_rules[key=nano_not_covered]:
  AB: "Substances listed in Annexes III to VI do not cover nanomaterials, except where specifically mentioned."
  TR: "Spesifik olarak belirtildiği durumlar hariç olmak üzere, Ek III'den Ek VI'ya kadar olan eklerde listelenen
       maddeler nanomateryalleri kapsamaz."

Hukmun kapsadigi ekler preamble.json'dan okunur (kodda sabitlenmez) ve metindeki "Annexes III to VI" araligiyla
tutarliligi denetlenir. Hukum Ek II'yi KAPSAMAZ: yasakli bir maddenin nano formu da yasaktir.

  ek, hukmun disinda (Ek II)                   -> True,  "annex_ii_not_exempted"
  ek, hukmun icinde VE nano acikca aniliyor    -> True,  "explicitly_mentioned"
  ek, hukmun icinde, nano anilmiyor            -> False, "preamble_exemption"

Guvenli yon: Ek II'de True (yasak nano formunu da kapsar); Ek III-VI'da False (giris nano formuna izin vermez).
Ek III-VI'da True gevsetir; bu yuzden yalniz acik anmada yazilir: substance.form == "nano" ya da ad / INCI / kosul
metninde KELIME BASINDA "nano" ("(nano)", "nanomaterial", "nanomateryal"). "Allyl nonanoate" gibi kelime ici
eslesmeler sayilmaz; olumsuz anma ("non-nano", "nano ... haric/olmayan") da acik kapsam sayilmaz.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

PREAMBLE = Path(__file__).resolve().parent.parent / "definitions" / "preamble.json"
RULE_KEY = "nano_not_covered"

NANO_WORD_RE = re.compile(r"\bnano", re.I)
NEGATED_NANO_RE = re.compile(r"\bnon[- ]?nano\w*|\bnot\s+(?:in\s+)?(?:the\s+)?nano\w*|"
                             r"\bnano\w*(?:\s+\w+)?\s+(?:hariç|olmayan|dışında)", re.I)

# EU/TR-VI-29 "1,3,5-Triazine, ..., including as nanomaterial" / "..., nanomateryal olarak içeren": giris HEM konvansiyonel
# HEM nano formu kapsar (INCI'de iki ad). substance.form = "nano" yazilirsa motor kurali yalniz nano forma uygular,
# konvansiyonel form kuraldisi kalir (yanlis negatif). Nano kapsami scope.nanomaterial_covered ile zaten belirtilir.
INCLUDING_NANO_RE = re.compile(r"\bincluding\s+as\s+nano\w*|\bnano\w*\s+olarak\s+içeren", re.I)


def nano_only_form(name: str, inci_col: str) -> bool:
    """substance.form = 'nano' yalniz giris YALNIZ nano formu kapsiyorsa (INCI'de kelime basi 'nano', adda
    'including as nanomaterial' yok). Ayri non-nano kardes girdisi olan VI-23a/27a/30a gibi kayitlar nano kalir."""
    return bool(NANO_WORD_RE.search(inci_col or "")) and not INCLUDING_NANO_RE.search(name or "")


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]


@lru_cache(maxsize=1)
def exempt_annexes(path: Path = PREAMBLE) -> tuple[str, ...]:
    """Hukmun gecerli oldugu ekler (preamble.json). Metindeki 'Annexes X to Y' ile celisirse durur."""
    pre = json.loads(path.read_text(encoding="utf-8"))
    rule = next((g for g in pre.get("general_rules", []) if g.get("key") == RULE_KEY), None)
    if rule is None:
        raise SystemExit(f"HATA: {path} icinde '{RULE_KEY}' hukmu yok; nanomateryal kapsami turetilemez")
    m = re.search(r"Annexes\s+([IVX]+)\s+to\s+([IVX]+)", rule.get("EU", ""))
    if not m:
        raise SystemExit(f"HATA: '{RULE_KEY}' AB metninde ek araligi okunamadi: {rule.get('EU')!r}")
    span = ROMAN[ROMAN.index(m.group(1)): ROMAN.index(m.group(2)) + 1]
    if list(rule["annexes"]) != span:
        raise SystemExit(f"HATA: '{RULE_KEY}' annexes {rule['annexes']} metindeki aralikla ({span}) celisiyor")
    return tuple(rule["annexes"])


def nano_texts(rule: dict) -> list[str]:
    """Acik anmanin arandigi metinler: madde adi, INCI, kaynak kosul sutunlari, yapilandirilmis kosul metinleri."""
    s = rule.get("substance") or {}
    out = [s.get("name") or ""] + list(s.get("inci") or [])
    out += [v for v in (rule.get("raw_columns") or {}).values() if isinstance(v, str)]
    out += [q.get("text", "") for q in rule.get("requirements", []) if isinstance(q.get("text"), str)]
    return out


def explicitly_mentioned(rule: dict) -> bool:
    if (rule.get("substance") or {}).get("form") == "nano":
        return True
    for t in nano_texts(rule):
        positive = NEGATED_NANO_RE.sub(" ", t)
        if NANO_WORD_RE.search(positive):
            return True
    return False


def nano_scope(rule: dict) -> tuple[bool, str]:
    """(nanomaterial_covered, nanomaterial_basis)."""
    annex = rule.get("annex")
    if annex not in exempt_annexes():
        if annex != "II":
            raise ValueError(f"{rule.get('rule_id')}: ek {annex} icin nanomateryal kurali tanimli degil")
        return True, "annex_ii_not_exempted"
    if explicitly_mentioned(rule):
        return True, "explicitly_mentioned"
    return False, "preamble_exemption"


def insert_scope_keys(text: str, covered: bool, basis: str) -> str | None:
    """
    Elle bicimlendirilmis (kanonik olmayan) dosyada iki anahtari scope nesnesinin SONUNA metin icinde ekler; baska
    hicbir satira dokunmaz (DECISIONS 48 emsali: elle bicimli dosyada yalniz ilgili satirlar yerinde degisir).
    scope nesnesi bulunamazsa ya da anahtarlar zaten varsa None.
    """
    m = re.search(r'"scope"\s*:\s*\{', text)
    if not m or '"nanomaterial_covered"' in text:
        return None
    depth, i, in_str = 1, m.end(), False
    while i < len(text) and depth:
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    if depth:
        return None
    close = i - 1
    body = text[m.end():close]
    last = m.end() + len(body.rstrip())  # son ozelligin bittigi yer
    vals = f'"nanomaterial_covered": {json.dumps(covered)}', f'"nanomaterial_basis": {json.dumps(basis)}'
    if "\n" in body:
        line_start = text.rfind("\n", 0, last) + 1
        indent = re.match(r"[ \t]*", text[line_start:]).group(0)
        ins = "".join(f",\n{indent}{v}" for v in vals)
    else:
        ins = "".join(f", {v}" for v in vals)
    return text[:last] + ins + text[last:]


def set_nano_scope(rule: dict) -> dict:
    """scope'a iki alani (product_types / excluded_product_types'tan sonra) yazar; idempotent."""
    covered, basis = nano_scope(rule)
    scope = {k: v for k, v in (rule.get("scope") or {}).items()
             if k not in ("nanomaterial_covered", "nanomaterial_basis")}
    scope["nanomaterial_covered"] = covered
    scope["nanomaterial_basis"] = basis
    rule["scope"] = scope
    return rule
