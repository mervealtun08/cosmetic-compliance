"""
Ek III-VI kosul sutunlarini (raw_columns) yapilandirir (ice aktarmadan SONRA, idempotent).

  f product_type_body_parts + g max_concentration -> limits[] (alt bent, urun tipi, %)
  h other                                          -> requirements[] (tipli kosullar) + oksidatif sac boyasi sinirlari
  i label_warnings                                 -> requirements[type=label_warning] (alt bent bazinda yasal metin)

Her kurala structuring alani yazilir: hangi sutunun tam / kismi yapilandirildigi ve ayristirilamayan
parcalar (unparsed). Motor 'partial' gordugunde ilgili kosulu elle kontrole birakmalidir.

Ilkeler:
- Yalniz taninan kaliplar yapilandirilir; tanimayan her parca unparsed'a yazilir (tahmin yok).
- Ice aktaricinin ya da elle girilmis limits (source_text'siz) dokunulmaz.
- Betik once kendi onceki ciktisini (source_text'li limits, requirements, structuring) siler, sonra yeniden uretir.
- Elle bicimlendirilmis (kanonik olmayan) dosyalara yazilmaz; raporda listelenir.

Calistirma:  py scripts/enrich_conditions.py
Rapor:       docs/import-reports/conditions.md
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from scope_parser import parse_scope

REPORT = Path("docs/import-reports/conditions.md")

NUM = r"\d+(?:[.,]\d+)?"
LABEL_RE = re.compile(r"(?<![\w(])\(?\s*([a-n])\s*\)")
ROMAN_NESTED_RE = re.compile(r"\(\s*ii\s*\)")
GROUP_GLUE_RE = re.compile(r"^[\s,;:]*(?:(?:and|ve|or|veya|,)\s*)?$", re.I)
FOR_PREFIX_RE = re.compile(r"(?:^|\s)(?:For|için)\s*[:]?\s*$", re.I)


# ---------------- alt bent bolme ----------------

REF_LABEL_RE = re.compile(r"(\(\d+\)\s*,?\s*(?:point\s*)?)\(([a-z])\)")


def protect_refs(text):
    """'Article 19(1), point (g)' / 'Madde 22 (1)(g)' icindeki (g) alt bent degildir."""
    return REF_LABEL_RE.sub(lambda m: f"{m.group(1)}⟨{m.group(2)}⟩", text)


def restore_refs(text):
    return re.sub(r"⟨([a-z])⟩", lambda m: f"({m.group(1)})", text)


def split_subparts(text):
    """
    'For (a) and (b): X (c) Y' -> [(['a','b'], 'X'), (['c'], 'Y')]
    Etiketsiz bas kismi ([], metin) olarak doner. (i)/(ii) ic ice numaralandirma varsa (i) bolunmez.
    Madde atiflari ('Article 19(1)(g)') ve kaynaktaki '|' sutun ayiricilari bolmeyi etkilemez.
    """
    text = protect_refs(re.sub(r"\s*\|\s*", " ", text or "")).strip()
    if not text:
        return []
    return [(labels, restore_refs(seg)) for labels, seg in _split(text)]


def _split(text):
    nested = bool(ROMAN_NESTED_RE.search(text))
    marks = [m for m in LABEL_RE.finditer(text) if not (nested and m.group(1) == "i")]
    if not marks:
        return [([], text)]
    out = []
    head = text[:marks[0].start()]
    head = FOR_PREFIX_RE.sub("", head).strip(" :;,")
    if head:
        out.append(([], head))
    i = 0
    while i < len(marks):
        labels = [marks[i].group(1)]
        j = i
        while j + 1 < len(marks) and GROUP_GLUE_RE.match(text[marks[j].end():marks[j + 1].start()]):
            j += 1
            labels.append(marks[j].group(1))
        end = marks[j + 1].start() if j + 1 < len(marks) else len(text)
        seg = text[marks[j].end():end]
        seg = re.sub(r"^\s*(?:için)?\s*:?\s*", "", seg)
        seg = FOR_PREFIX_RE.sub("", seg).strip(" ;,")
        out.append((labels, seg))
        i = j + 1
    return out


def subpart_map(text):
    """{harf: metin} ; etiketsiz bas metni '*' anahtarina."""
    m = {}
    for labels, seg in split_subparts(text):
        for lab in labels or ["*"]:
            m[lab] = (m.get(lab, "") + " " + seg).strip()
    return m


# ---------------- sinir degeri ----------------

def to_float(s):
    return float(s.replace(",", "."))


PCT_RE = re.compile(rf"^(?:max(?:imum)?\.?\s*)?(?:%\s*({NUM})|({NUM})\s*%)")
PPM_RE = re.compile(rf"^({NUM})\s*ppm\b", re.I)


def parse_value(seg):
    """
    Bir g parcasi -> (deger_yuzde, basis, equivalent_to, in_text, kalan) ya da None.
    Taninan kuyruk bicimleri: '(as X)', 'calculated as X', '(of X)', '(acid)', '(X olarak)', 'X olarak hesaplanmis',
    'in <urun>' (deger urune ozgu).
    """
    s = re.sub(r"^As from \d{1,2} \w+ \d{4}\s*[:,]\s*", "", seg.strip())  # tarih raporda ayrica listelenir
    pre_eq = None
    mp = re.match(r"^(.+?) olarak hesaplandığında\s*(?=%)", s, re.I)
    if mp:
        pre_eq, s = mp.group(1).strip(), s[mp.end():]
    m = PCT_RE.match(s)
    ppm = None
    if not m:
        m2 = PPM_RE.match(s)
        if not m2:
            return None
        ppm = to_float(m2.group(1))
        val, rest = ppm / 10000.0, s[m2.end():]
    else:
        val, rest = to_float(m.group(1) or m.group(2)), s[m.end():]
    rest = re.sub(r"^\(\s*\d{1,2}\s*\)\s*", "", rest.strip())  # dipnot atfi "( 13 )"
    # ilk cumleden sonrasi ayri parca (or. "When mixed with ... must not exceed 0,15 %")
    tail = ""
    sm = re.search(r"(?:^|(?<=[\w)%]))\.\s+(?=[A-ZÇĞİÖŞÜ])", rest)
    if sm:
        rest, tail = rest[:sm.start()].strip(), rest[sm.end():].strip()
    rest = rest.rstrip(" .;,")
    basis, eq, in_text = "as_is", None, None
    if rest.startswith("("):
        # Dengeli parantez: yalniz TEK bir aciklama parantezi kabul edilir; arkasinda metin kalirsa
        # (or. "20 % (as X) 5,4 % (as Y)") iki deger vardir -> ayristirilamadi.
        depth, close = 0, -1
        for k, ch in enumerate(rest):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0:
                close = k
                break
        after = rest[close + 1:].strip(" .;,")
        if close < 0:
            return None
        if after:
            if not re.match(r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]", after):  # ikinci bir deger ya da taninmayan kuyruk
                return None
            tail = (after + (" " + tail if tail else "")).strip()  # noktasiz baslayan yeni cumle
            rest = rest[:close + 1]
    if rest:
        pats = [
            (r"^\((?:as\s+)?acid\)$|^\(asit(?: olarak)?\)$", "acid"),
            (r"^\(\s*(?:as|calculated as|expressed as|of)\s+(.+)\)$", "eq"),
            (r"^(?:calculated|expressed) as\s+(.+)$", "eq"),
            (r"^\(\s*(.+?)\s+olarak(?: hesaplanmış| hesaplanmıştır)?\s*\)$", "eq"),
            (r"^(.+?)\s+olarak hesaplanmış(?:tır)?$", "eq"),
            (r"^in\s+(.+)$", "in"),
        ]
        for pat, kind in pats:
            mm = re.match(pat, rest, re.I)
            if mm:
                if kind == "acid":
                    basis = "as_acid"
                elif kind == "eq":
                    basis, eq = "as_equivalent", mm.group(1).strip()
                else:
                    in_text = mm.group(1).strip()
                rest = ""
                break
    if pre_eq and basis == "as_is":
        basis, eq = "as_equivalent", pre_eq
    if rest and re.search(r"\d", rest):
        return None
    if rest:  # rakamsiz ama taninmayan kuyruk -> sinir guvenilir degil
        return None
    return val, basis, eq, in_text, tail


def product_type_for(text):
    """Alt bent metni -> semadaki applies_to degeri."""
    t = (text or "").strip()
    if re.fullmatch(r"(?:all )?other (?:cosmetic )?products|diğer (?:tüm )?(?:kozmetik )?ürünler", t, re.I):
        return "other_products"
    scope, _ = parse_scope(t, "")
    pts = scope.get("product_types", [])
    if len(pts) == 1 and not scope.get("excluded_product_types"):
        return pts[0]
    if pts == ["all"]:
        return "all"
    return "unmapped_scope"


GROUP_RE = re.compile(
    rf"(?:When|If) (?:mixed|present|used) (?:with|together with) other (?:permitted )?(?P<group>[\w\s-]+? compounds)"
    rf"(?: (?:permitted|authorised) (?:under this Annex|by this Regulation))?,? (?:the )?(?:total|maximum) [\w\s]*?"
    rf"(?:concentration|content)(?: of \w+)? (?:must not exceed|shall not exceed|remains fixed at)\s*(?P<v>{NUM})\s*%"
    rf"|(?:Bu (?:ekte|Yönetmelikte) izin verilen (?:diğer|başka)|İzin verilen diğer) (?P<group_tr>[\w\s-]+?(?:bileşikleri|ürünleri))"
    rf"(?:yle| ile)? (?:karışım halinde kullanıldığında|karıştırıldığında|karıştırılırsa),? (?:toplam|maksimum) [\w\s-]+? "
    rf"(?:konsantrasyonu|içeriği)\s*%\s*(?P<v_tr>{NUM})\s*[‘’']?\s*\w*\s*(?:geçmemelidir|aşmamalıdır|sabit olmalıdır)", re.I)


def build_limits(rule, raw):
    f, g = raw.get("product_type_body_parts", ""), raw.get("max_concentration", "")
    if not g:
        return [], [], []
    fmap = subpart_map(f)
    unparsed, limits, reqs = [], [], []
    for labels, seg in split_subparts(g):
        pv = parse_value(seg)
        if pv is None:
            unparsed.append(f"g: {('(' + ','.join(labels) + ') ') if labels else ''}{seg}")
            continue
        val, basis, eq, in_text, tail = pv
        n_reqs = len(reqs)
        if tail:
            gm = GROUP_RE.search(tail)
            if gm:
                reqs.append({"type": "group_total_max", **({"subparts": labels} if labels else {}),
                             "text": re.sub(r"\s+", " ", gm.group("group") or gm.group("group_tr")).strip(),
                             "value": to_float(gm.group("v") or gm.group("v_tr")), "unit": "%", "source_text": gm.group(0).strip()})
                tail = (tail[:gm.start()] + tail[gm.end():]).strip(" .;,")
            if tail:
                unparsed.append(f"g: {tail}")
        targets = labels or ([k for k in fmap if k != "*"] or ["*"])
        if not labels and tail and re.search(r"\d", tail):
            # Etiketsiz g parcasinda ayristirilamayan ikinci bir deger var (or. "3,5 % ... 2,1 % ..."):
            # hangi degerin hangi urune ait oldugu belirsiz -> bu parcadan sinir ya da grup kosulu uretilmez
            del reqs[n_reqs:]
            unparsed[-1] = f"g: etiketsiz birden cok deger, yapilandirilmadi: {seg.strip()}"
            continue
        for lab in targets:
            ptext = in_text or fmap.get(lab) or fmap.get("*") or ""
            if lab == "*" and not in_text:
                pts = rule["scope"]["product_types"]
                applies = pts[0] if len(pts) == 1 else "unmapped_scope"
                if rule["scope"].get("excluded_product_types") and pts == ["all"]:
                    applies = "all"
            else:
                applies = product_type_for(ptext)
            lim = {"applies_to": applies, "max_percent": val, "basis": basis}
            if eq:
                lim["equivalent_to"] = eq
            lim["concentration_in"] = "ready_for_use_preparation"
            if lab != "*":
                lim["subpart"] = lab
            if ptext:
                lim["product_text"] = ptext
            lim["source_text"] = seg.strip()
            limits.append(lim)
    return limits, unparsed, reqs


# ---------------- diger kosullar (h) ----------------

def _num(m, i=1):
    return to_float(m.group(i))


# (tip, desen, kurucu) -- desenler sira ile denenir; eslesen parca metinden cikarilir
H_PATTERNS = [
    ("after_mixing", re.compile(
        rf"(?:As from \d+ \w+ \d{{4}},?\s*)?after mixing under oxidative conditions the maximum concentration applied to "
        rf"(?:hair|eyelashes|hair or eyelashes)(?: or eyelashes)? must not exceed\s*({NUM})\s*%"
        rf"(?:\s*\((?:calculated |expressed )?as ([^)]+)\))?", re.I)),
    ("after_mixing", re.compile(
        rf"Oksidatif koşullar altında karıştırıl(?:dıktan sonra|dığında) (?:saça|kirpiklere)(?: veya kirpiklere)? uygulanan"
        rf"(?:,? serbest baz olarak hesaplanan)? maksimum konsantrasyon\s*%\s*({NUM})\s*[‘’']?\s*\w*\s*aşmamalıdır"
        rf"(?:\s*\(([^)]+?) olarak(?: hesaplanmış)?\))?", re.I)),
    ("ingredient_list_declaration", re.compile(
        rf"The presence of the substance(?: or substances)? (?:shall|must) be indicated(?: as [‘']([^’']+)[’'])? in the list of "
        rf"ingredients referred to in Article 19\s*\(1\)\s*,?\s*(?:point )?\(?g\)?,? when (?:its|the) concentration"
        rf"(?: of the substance or substances)? exceeds:?\s*[—-]?\s*({NUM})\s*% in leave-on products\s*[—-]?\s*({NUM})\s*% "
        rf"in rinse-off products\.?", re.I)),
    ("ingredient_list_declaration_tr", re.compile(
        rf"Konsantrasyonunun\s*[—-]?\s*durulanmayan ürünlerde\s*%\s*({NUM})\s*[—-]?\s*durulanan ürünlerde\s*%\s*({NUM})\s*"
        rf"oranlarını aşması durumunda,? bu maddenin(?: veya maddelerin)? varlığı,?.*?listesinde(?:\s*[‘']([^’']+)[’']\s*olarak)?\s*belirtilmiş olmalıdır\.?", re.I | re.S)),
    ("no_nitrosating_agents", re.compile(r"Do not use with nitrosating (?:agents|systems)|Nitroza edici (?:madde/maddelerle|maddelerle|sistemlerle) kullanmayınız", re.I)),
    ("nitrite_free_container", re.compile(r"Keep in nitrite[- ]?free containers|Nitrit içermeyen kaplarda saklayınız", re.I)),
    ("avoid_nitrosamine_formation", re.compile(r"Avoid formation of nitrosamines|Nitrözamin oluşumundan kaçınılmalıdır", re.I)),
    ("max_impurity_content", re.compile(
        rf"Maximum ([^:]+?) (?:concentration|content)(?: in the colouring agent)?:\s*({NUM})\s*(ppm|%)"
        rf"|Boya maddesindeki maksimum ([^:]+?) konsantrasyon(?:u)?:\s*({NUM})\s*(ppm)", re.I)),
    ("max_nitrosamine_content", re.compile(rf"Maximum nitrosamine content:?\s*({NUM})\s*μg\s*/\s*kg|Maksimum nitrozamin içeriği:?\s*({NUM})\s*μg\s*/\s*kg", re.I)),
    ("max_secondary_amine_content", re.compile(rf"Maximum secondary amine content:?\s*({NUM})\s*%\s*(?:\(applies to raw materials\))?|Maksimum sekonder amin içeriği:?\s*%\s*({NUM})\s*(?:\(ham madde için geçerlidir\))?", re.I)),
    ("max_peroxide_value", re.compile(rf"(?:The )?peroxide value(?: for each substance)? (?:shall be )?less than\s*({NUM})\s*mmoles?\s*/\s*L|Peroksit değeri\s*({NUM})\s*mmol\s*/+\s*L[’']den az", re.I)),
    ("max_free_allyl_alcohol_in_ester", re.compile(rf"Level of free allyl alcohol in the ester shall be less than\s*({NUM})\s*%|Esterdeki serbest allil alkol düzeyi\s*%\s*({NUM})\s*[’']?den az olmalıdır", re.I)),
    ("ph_range", re.compile(rf"(?:ready for use )?pH(?: value)?\s*(?:from\s*)?({NUM})\s*(?:to|-|–)\s*({NUM})", re.I)),
    ("ph_max", re.compile(rf"pH(?: value)?\s*(<|≤|=<)\s*({NUM})", re.I)),
    ("ph_min", re.compile(rf"pH(?: value)?\s*(>|≥|=>)\s*({NUM})", re.I)),
    ("purity_criteria_reference", re.compile(r"Purity criteria as set out in Commission Directive [\d/]+/EC\s*\(E\s*\d+[a-z]?\)|E\s*\d+[a-z]?(?:-[a-z])?\s*\(\*\)", re.I)),
    ("no_inhalation_exposure", re.compile(r"Not to be used in applications that may lead to exposure of the end[- ]user[’']s lungs by inhalation|Solunum yoluyla nihai kullanıcının akciğerlerinin maruz kalmasına neden olabilecek uygulamalarda kullanılmamalıdır", re.I)),
    ("no_aerosol_spray", re.compile(r"(?:Not to be used|No use) in aerosol dispensers \(sprays\)|Aerosol dağıtıcılarda \(spreylerde\) kullanılma(?:malıdır|z)", re.I)),
    ("not_for_children_under_age", re.compile(rf"Not to be used in (?:preparations|products) for children under ({NUM}|three) years(?: of age)?|({NUM}) yaş altı çocuklara yönelik ürünlerde kullanılmamalıdır", re.I)),
    ("purpose_not_preservative", re.compile(r"For purposes other than inhibiting the development of micro-?organisms in the product|Üründe mikroorganizma gelişimini önlemek dışındaki amaçlarla kullanılmalıdır", re.I)),
    ("purpose_apparent_from_presentation", re.compile(r"Th(?:is|e) purpose has to be apparent from the presentation of the product|Bu amaç,? ürünün sunumundan açıkça anlaşılmalıdır", re.I)),
    ("professional_use_only", re.compile(r"(?:For )?professional use(?: only)?|Sadece profesyonel kullanım içindir|Profesyonel kullanım", re.I)),
    ("general_use", re.compile(r"General use|Genel kullanım", re.I)),
]


OXIDATIVE_RE = re.compile(r"oxidative|okside edici|oksidatif|eyelash|kirpik", re.I)
NON_OXIDATIVE_RE = re.compile(r"non-oxidative|okside edici olmayan|oksidatif olmayan", re.I)


def build_requirements_h(rule, h, fmap):
    reqs, limits, unparsed = [], [], []
    for labels, seg in split_subparts(h):
        if ROMAN_NESTED_RE.search(seg):  # (i)/(ii) ic ice bentler: kosulu hangi alt-alt bende ait belirsiz
            unparsed.append(f"h: {('(' + ','.join(labels) + ') ') if labels else ''}{seg.strip()}")
            continue
        rest = seg
        for kind, pat in H_PATTERNS:
            while True:
                m = pat.search(rest)
                if not m:
                    break
                src = m.group(0).strip()
                rest = rest[:m.start()] + " " + rest[m.end():]
                if kind == "after_mixing":
                    targets = labels or ([k for k in fmap if k != "*"] or ["*"])
                    if not labels and len(targets) > 1:
                        # Etiketsiz cumle: karistirma sonrasi sinir tanimi geregi yalniz oksidatif urun bendine uygulanir
                        ox = [k for k in targets if OXIDATIVE_RE.search(fmap.get(k, ""))
                              and not NON_OXIDATIVE_RE.search(fmap.get(k, ""))]
                        targets = ox or targets
                    for lab in targets:
                        ptext = fmap.get(lab) or fmap.get("*") or ""
                        lim = {"applies_to": product_type_for(ptext) if ptext else "hair_dye_products",
                               "max_percent": to_float(m.group(1)),
                               "basis": "as_equivalent" if m.group(2) else "as_is"}
                        if m.group(2):
                            lim["equivalent_to"] = m.group(2).strip()
                        lim["concentration_in"] = "after_mixing_oxidative"
                        if lab != "*":
                            lim["subpart"] = lab
                        if ptext:
                            lim["product_text"] = ptext
                        lim["source_text"] = src
                        limits.append(lim)
                    continue
                r = {"type": kind}
                if kind == "ingredient_list_declaration":
                    if m.group(1):
                        r["declared_as"] = m.group(1)
                    r["leave_on_above_percent"] = to_float(m.group(2))
                    r["rinse_off_above_percent"] = to_float(m.group(3))
                elif kind == "ingredient_list_declaration_tr":
                    r["type"] = "ingredient_list_declaration"
                    if m.group(3):
                        r["declared_as"] = m.group(3)
                    r["leave_on_above_percent"] = to_float(m.group(1))
                    r["rinse_off_above_percent"] = to_float(m.group(2))
                elif kind in ("max_nitrosamine_content", "max_secondary_amine_content", "max_peroxide_value",
                              "max_free_allyl_alcohol_in_ester"):
                    r["value"] = to_float(m.group(1) or m.group(2))
                    r["unit"] = {"max_nitrosamine_content": "μg/kg", "max_secondary_amine_content": "%",
                                 "max_peroxide_value": "mmol/L", "max_free_allyl_alcohol_in_ester": "%"}[kind]
                elif kind == "ph_range":
                    r["value"], r["value_max"] = to_float(m.group(1)), to_float(m.group(2))
                elif kind == "max_impurity_content":
                    r["text"] = re.sub(r"\s+", " ", (m.group(1) or m.group(4))).strip()
                    r["value"] = to_float(m.group(2) or m.group(5))
                    r["unit"] = m.group(3) or m.group(6)
                elif kind in ("ph_max", "ph_min"):
                    r["value"] = to_float(m.group(2))
                    r["inclusive"] = m.group(1) not in ("<", ">")
                elif kind == "not_for_children_under_age":
                    v = m.group(1) or m.group(2)
                    r["value"] = 3.0 if v.lower() == "three" else to_float(v)
                    r["unit"] = "years"
                if labels:
                    r["subparts"] = labels
                r["source_text"] = src
                reqs.append(r)
        left = re.sub(r"\(\s*\d{1,2}\s*\)", " ", rest)  # dipnot atfi "(15)" kosul degildir
        left = re.sub(r"[\s.,;:—–\-‘’'\"“”()]+", " ", left).strip()
        if re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}|\d", left):
            unparsed.append(f"h: {('(' + ','.join(labels) + ') ') if labels else ''}{re.sub(r'\s+', ' ', rest).strip(' .;,')}")
    return reqs, limits, unparsed


# ---------------- etiket uyarilari (i) ----------------

def build_label_warnings(i_text):
    reqs = []
    for labels, seg in split_subparts(i_text):
        seg = re.sub(r"\s+", " ", seg).strip(" ;")
        if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}", seg):
            continue
        r = {"type": "label_warning"}
        if labels:
            r["subparts"] = labels
        r["text"] = seg
        r["source_text"] = seg
        reqs.append(r)
    return reqs


# ---------------- kurala uygulama ----------------

def strip_own(rule):
    new = json.loads(json.dumps(rule))
    if "limits" in new:
        kept = [x for x in new["limits"] if "source_text" not in x]
        if kept:
            new["limits"] = kept
        else:
            new.pop("limits")
    new.pop("requirements", None)
    new.pop("structuring", None)
    return new


def status(has_text, parsed_any, unparsed_any):
    if not has_text:
        return "not_applicable"
    if unparsed_any:
        return "partial" if parsed_any else "none"
    return "complete"


def enrich(rule):
    base = strip_own(rule)
    raw = base.get("raw_columns") or {}
    if base["annex"] == "II" or not any(raw.get(k) for k in ("max_concentration", "other", "label_warnings")):
        return base, None
    fmap = subpart_map(raw.get("product_type_body_parts", ""))
    owned_limits = bool(base.get("limits"))  # ice aktarici / elle: dokunma
    unparsed = []

    limits_g, un_g, reqs_g = ([], [], []) if owned_limits else build_limits(base, raw)
    reqs_h, limits_h, un_h = build_requirements_h(base, raw.get("other", ""), fmap)
    reqs_i = build_label_warnings(raw.get("label_warnings", ""))
    if owned_limits:
        limits_h = [l for l in limits_h if not any(
            o.get("concentration_in") == "after_mixing_oxidative" for o in base["limits"])]
        un_g = []
    unparsed = un_g + un_h

    new_limits = (base.get("limits") or []) + limits_g + limits_h
    if new_limits:
        base["limits"] = new_limits
    reqs = reqs_g + reqs_h + reqs_i
    if reqs:
        base["requirements"] = reqs
    st = {
        "limits": status(bool(raw.get("max_concentration")), owned_limits or bool(limits_g), bool(un_g)),
        "other_conditions": status(bool(raw.get("other")), bool(reqs_h or limits_h), bool(un_h)),
        "label_warnings": status(bool(raw.get("label_warnings")), bool(reqs_i), False),
    }
    if any(l["applies_to"] == "unmapped_scope" for l in limits_g + limits_h):
        if st["limits"] == "complete":
            st["limits"] = "partial"
        unparsed.append("limits: alt bent urun tipi eslestirilemedi (applies_to=unmapped_scope)")
    if unparsed:
        st["unparsed"] = unparsed
    base["structuring"] = st
    return base, st


def order_keys(rule):
    """Alanlari sabit sirada yazar (raw_columns'tan sonra limits/requirements/structuring)."""
    order = ["rule_id", "jurisdiction", "annex", "entry", "rule_type", "substance", "scope", "raw_columns",
             "limits", "requirements", "structuring"]
    out = {k: rule[k] for k in order if k in rule}
    out.update({k: v for k, v in rule.items() if k not in out})
    return out


def main():
    counts = {"limits": Counter(), "other_conditions": Counter(), "label_warnings": Counter()}
    req_types, manual, written = Counter(), [], 0
    unparsed_examples = []
    for path in sorted(Path("rules").glob("*/*.json")):
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        new, st = enrich(rule)
        if st:
            for k in counts:
                counts[k][st[k]] += 1
            for r in new.get("requirements", []):
                req_types[r["type"]] += 1
            for u in st.get("unparsed", []):
                unparsed_examples.append((rule["rule_id"], u))
        new = order_keys(new)
        if new == rule:
            continue
        canonical = json.dumps(rule, ensure_ascii=False, indent=2) + "\n" == text
        if not canonical:
            manual.append(rule["rule_id"])
            continue
        path.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written += 1

    lines = ["# Koşul yapılandırma raporu (Ek III–VI)", "",
             "Üreten: `scripts/enrich_conditions.py`. Her kuralın `structuring` alanı ayrıntıyı verir.", "",
             "| Sütun | tam | kısmi | hiç | uygulanamaz |", "|---|---|---|---|---|"]
    names = {"limits": "Maks. konsantrasyon (g)", "other_conditions": "Diğer koşullar (h)",
             "label_warnings": "Etiket uyarıları (i)"}
    for k, c in counts.items():
        lines.append(f"| {names[k]} | {c['complete']} | {c['partial']} | {c['none']} | {c['not_applicable']} |")
    lines += ["", "## Üretilen koşul tipleri", ""] + [f"- {t}: {n}" for t, n in req_types.most_common()]
    lines += ["", "## Elle biçimlendirilmiş dosyalar (yazılmadı)", ""] + ([f"- {r}" for r in manual] or ["Yok."])
    lines += ["", "## Ayrıştırılamayan parçalar (elle yapılandırılacak)", ""]
    lines += [f"- {r}: {u[:300]}" for r, u in unparsed_examples] or ["Yok."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = ", ".join(f"{k}: tam {c['complete']} kismi {c['partial']} hic {c['none']}" for k, c in counts.items())
    print(f"kosullar: {summary}; elle bicimli {len(manual)}; degisen {written} -> {REPORT}")


if __name__ == "__main__":
    sys.exit(main())
