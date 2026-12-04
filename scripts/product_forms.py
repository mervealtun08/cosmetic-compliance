"""
Urun bicimi (kip) ekseni (sema v1.7). Sozluk ve iliskiler: definitions/product_forms.json.

Uc alan, uc baglanma duzeyi (hepsi "urun bu bicimde olmali" der; YOKLUK = kip kisiti yok):
  scope.product_form         kuralin tamami        (VI-3 "with the exception of propellent spray" -> non_aerosol;
                                                    h "Not to be used in aerosol dispensers (sprays)" -> non_spray)
  scope.product_type_forms   listedeki tek bir tip (V-25 "Deodorants (non-spray)" -> {deodorants: non_spray})
  limits[].product_form      bir alt bent / sinir  (III-197 (c) "deodorants, not in form of spray" -> non_spray)
Birlesim kurali (DEGISMEZ): definitions/product_forms.json combination_rule; calistirilabilir tanimi asagidaki
in_scope / applicable_limits (motorun bakis kurali; testler bunun uzerinden).
"""
import json
import re
from functools import lru_cache
from pathlib import Path

DEFS = Path(__file__).resolve().parent.parent / "definitions" / "product_forms.json"
HIER = Path(__file__).resolve().parent.parent / "definitions" / "product_type_hierarchy.json"


@lru_cache(maxsize=1)
def _defs():
    return json.loads(DEFS.read_text(encoding="utf-8"))


def forms():
    return tuple(_defs()["forms"])


def states():
    return tuple(_defs()["states"])


def admits(form):
    """Kipin kabul ettigi durumlar; None (alan yok) = butun durumlar."""
    if form is None:
        return set(states())
    return set(_defs()["forms"][form]["admits"])


def complement(form):
    for k, v in _defs()["forms"].items():
        if v.get("complement_of") == form:
            return k
        if k == form and v.get("complement_of"):
            return v["complement_of"]
    return None


def compatible(*fs):
    """Kiplerin kesisimi bos degil mi (None = kisit yok)."""
    out = set(states())
    for f in fs:
        out &= admits(f)
    return bool(out)


# ---------------- kaynak ifadesi -> kip ----------------
# Sira onemli: once 'butun bicimler', sonra olumsuz/istisna, sonra 'spray/aerosol', 'aerosol', 'spray'.
ALL_FORMS_RE = re.compile(r"spray and non-spray|sprey olan ve olmayan|sprey ve sprey olmayan|"
                          r"including[^.;|()]*spray|sprey\w*[^.;|()]*dahil", re.I)
FORM_PATTERNS = [
    (re.compile(r"non[- ]?spray(?:\s*/\s*non[- ]?aerosol)?|not in (?:the )?form of (?:an? )?spray\w*|"
                r"sprey(?:\s+formunda)?\s+olmayan", re.I), "non_spray"),
    (re.compile(r"non[- ]?aerosol", re.I), "non_aerosol"),
    (re.compile(r"(?:propellant|propellent)\s+and\s+pump\s+spray\w*|itici\s+ve\s+pompalı\s+sprey\w*|"
                r"spray\s*/\s*aerosol|sprey\s*/\s*aerosol", re.I), "spray"),
    (re.compile(r"aerosol\s+spray\w*|aerosol\s+sprey\w*|(?:propellant|propellent)\s+spray\w*|itici\s+sprey\w*|"
                r"aerosol\w*", re.I), "aerosol"),
    (re.compile(r"\bspray\w*|\bsprey\w*", re.I), "spray"),
]
FORM_WORDS_RE = re.compile("|".join(f"(?:{rx.pattern})" for rx, _ in FORM_PATTERNS) + "|" + ALL_FORMS_RE.pattern, re.I)


def detect(text):
    """Metindeki kip -> (kip | None, butun_bicimler: bool). Celiskili kipler -> (None, False)."""
    t = text or ""
    if ALL_FORMS_RE.search(t):
        return None, True
    found = []
    for rx, f in FORM_PATTERNS:
        if rx.search(t):
            found.append(f)
            t = rx.sub(" ", t)
    if not found:
        return None, False
    uniq = set(found)
    if uniq == {"spray", "aerosol"}:  # "aerosol dispensers (sprays)": parantez esitliyor -> genis olani
        return "spray", False
    return (found[0], False) if len(uniq) == 1 else (None, False)


def ban_form(span):
    """'Not to be used in aerosol dispensers (sprays)' gibi BICIM yasagi -> yasaklanan kip (spray|aerosol) ya da None."""
    f, _ = detect(span)
    return f if f in ("spray", "aerosol") else None


def strip_forms(text):
    """Kip ifadelerini metinden siler (urun tipi eslemesi kipten bagimsiz yapilsin)."""
    return re.sub(r"\s{2,}", " ", FORM_WORDS_RE.sub(" ", text or "")).strip(" ,;:")


def segment_form(text, split_fn, categories_fn):
    """
    Bir alt bent / urun metninin kipi. Disleme parcalarindaki kip yalniz parca HICBIR urun tipi icermiyorsa sayilir
    ve tumleyenine cevrilir ("Face products with the exception of propellent spray products" -> non_aerosol);
    urun tipi sayan disleme listesindeki kipler (III-324 (a) "except ... spray/aerosol deodorant") o kalemlere
    aittir, segmente degil. -> (kip | None, butun_bicimler)
    """
    if ALL_FORMS_RE.search(text or ""):
        return None, True
    residue, excl = split_fn(text or "")
    f, _ = detect(residue)
    coordinated = len(categories_fn(strip_forms(residue))) > 1 and re.search(r"\band\b|\bve\b|,", residue)
    for part in excl:
        if categories_fn(strip_forms(part)):
            continue
        pos = (text or "").find(part.strip()[:20])
        if coordinated and pos > 0 and text.count("(", 0, pos) > text.count(")", 0, pos):
            # parantez ici istisna yalniz onundeki urun ifadesine ait (III-324 (a) "... and leave on hair products
            # (except spray/aerosol)"); siralanmis bentin TAMAMINA yazilmaz
            continue
        pf = ban_form(part)
        if pf:
            c = complement(pf)
            if f is None:
                f = c
            elif not compatible(f, c):
                return None, False
    return f, False


PAREN_FORM_RE = re.compile(r"\(\s*(?:non[- ]?spray[^)]*|sprey\s+olmayan[^)]*)\)", re.I)


def item_bindings(text, split_fn, categories_fn):
    """
    Duz listede kipin baglandigi tip(ler): [(tipler | None, kip)]. None = butun segment.
      ';' ile ayrilmis liste (EU-V-25)         -> her kalem ayri
      >= 3 tip sayan ayracsiz liste + parantez  -> parantez hemen onundeki urune (TR-V-25 "Deodorantlar (sprey olmayan)")
      aksi halde                                -> segmentin tamami
    """
    if ";" in (text or ""):
        out = []
        for item in text.split(";"):
            f, _ = segment_form(item, split_fn, categories_fn)
            if f:
                out.append((categories_fn(strip_forms(item)), f))
        return out
    m = PAREN_FORM_RE.search(text or "")
    if m and len(categories_fn(strip_forms(split_fn(text)[0]))) >= 3:
        words = re.split(r"[,;]", text[:m.start()])[-1].split()
        tags = []
        for n in (1, 2, 3):  # en yakin kelimeden baslayarak: "... Duş jelleri Deodorantlar (sprey olmayan)" -> deodorant
            tags = categories_fn(" ".join(words[-n:]))
            if tags:
                break
        f, _ = detect(m.group(0))
        return [(tags, f)] if tags and f else []
    f, _ = segment_form(text, split_fn, categories_fn)
    return [(None, f)] if f else []


# ---------------- motorun bakis kurali (calistirilabilir tanim) ----------------

@lru_cache(maxsize=1)
def _parents():
    return json.loads(HIER.read_text(encoding="utf-8"))["parents"]


def closure(types):
    """Urunun ait oldugu tipler + ust tipleri."""
    out = set(types)
    for t in list(types):
        out |= set(_parents().get(t, []))
    return out


def in_scope(rule, product_types, state):
    """Kural 3: kapsam = scope.product_form VE (tip ∧ product_type_forms[tip]) birlesimi; dislanan tipler disarida."""
    sc = rule.get("scope", {})
    pt = closure(product_types)
    if state not in admits(sc.get("product_form")):
        return False
    if pt & set(sc.get("excluded_product_types", [])):
        return False
    tf = sc.get("product_type_forms", {})
    if "all" in sc.get("product_types", []):
        return True
    return any(t in pt and state in admits(tf.get(t)) for t in sc.get("product_types", []))


def _target_matches(lim, pt):
    if lim.get("applies_to_all_of"):
        return set(lim["applies_to_all_of"]) <= pt
    return lim.get("applies_to") == "all" or lim.get("applies_to") in pt


def applicable_limits(rule, product_types, state):
    """Kural 4-5: kapsamdaki urune uyan sinirlar; other_products oteki bentler (hedef+kip) eslesmezse."""
    if not in_scope(rule, product_types, state):
        return []
    pt = closure(product_types)
    lims = rule.get("limits", [])
    direct = [l for l in lims if l.get("applies_to") != "other_products" and _target_matches(l, pt)
              and state in admits(l.get("product_form"))]
    if direct:
        return direct
    return [l for l in lims if l.get("applies_to") == "other_products" and state in admits(l.get("product_form"))]


def contradictions(rule):
    """Kural 6: etkin durum kumesi bos olan sinirlar / tip haritalari -> [mesaj]."""
    sc = rule.get("scope", {})
    out = []
    tf = sc.get("product_type_forms", {})
    for t, f in tf.items():
        if not compatible(sc.get("product_form"), f):
            out.append(f"product_type_forms[{t}]={f} scope.product_form={sc.get('product_form')} ile celisiyor")
    for i, l in enumerate(rule.get("limits", [])):
        f = l.get("product_form")
        types = l.get("applies_to_all_of") or [l.get("applies_to")]
        tforms = [tf.get(t) for t in types if t in tf]
        if not compatible(sc.get("product_form"), f, *tforms):
            out.append(f"limits[{i}].product_form={f} kapsam kipleriyle (scope {sc.get('product_form')}, "
                       f"tip {tforms}) celisiyor: sinir hicbir urune uygulanamaz")
    return out
