"""
Kaynak tablolarin satir dipnotlari (AB konsolide HTML, TR Word) -> kural.footnotes + hukuki etkileri.

Dipnot metni once siniflandirilir (kind), sonra etkisi isaretin bulundugu sutun/alt bentteki ogeye islenir:
  substance_not_product   "This limit applies to the substance and not to the finished cosmetic product" (III-15)
                          -> o sutundaki kosul applies_to_raw_materials=true (peroksit degeri)
  children_products_only  "Solely for products (other than X) which might be used for children under 3 years"
                          -> label_warning.children_under_age / children_relation / except_product_types
  large_body_area         "Concerns any products aimed to be applied on a large part of the body" (V-56 b)
                          -> ayni alt bentte ek excluded_product_types {body_area: large_body_area}
  label_threshold         "Only if the concentration exceeds 0,05 %" -> label_warning.above_percent
  label_exemption         "Not required if concentration is 0,5 % or less and ... product protection"
                          -> label_warning.exempt_if
  combined_use_sum        "In case of combined use of X and X (nano), the sum shall not exceed ..." /
                          "The sum of those substances used in combination ..." -> group_total_max (dipnotu
                          paylasan satirlar = uyeler)
  sum_of_ratios           "... sum of the ratios ... does not exceed 1" -> sum_of_ratios_max
  hydroxide_basis         "expressed as weight of sodium hydroxide. In case of mixtures, the sum ..." -> limits esasi +
                          group_total_max (ayni turden dipnot tasiyan satirlar)
  mutually_exclusive      "also regulated in entry 57 ... mutually exclusive" -> mutually_exclusive_with
  subject_to_entry        "subject to the restriction on peroxide value set out in entry 130" -> subject_to_entry
  salts_permitted         "The free base and salts of this hair colouring ingredient ... are permitted" (III dipnot 17)
                          -> effect=scope_extension, scope.covers_salts / covers_free_base (v1.3)
  cross_reference / informative -> yalniz kayit (hukuki sonuc yok; capraz atifin hedefi related_entries'te)
  transitional_dates      -> effect=dates (tarihler enrich_dates'te)
Taninmayan ya da hedefi bulunamayan dipnot effect=unstructured olur ve structuring.unparsed'a yazilir.
effect tanimlari: schema/rule.schema.json footnotes.effect.
"""
import re
from pathlib import Path

NUM = r"\d+(?:[.,]\d+)?"
# salts_permitted: kapsama giren bicimler (dipnot metninden)
SALTS_RE = re.compile(r"\bsalts?\b|\btuz\w*", re.I)
FREE_BASE_RE = re.compile(r"\bfree base\b|\bserbest baz\w*", re.I)
TR_DOCX = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
ANNEXES = ("II", "III", "IV", "V", "VI")


def to_float(s):
    return float(s.replace(",", "."))


def clean(text):
    t = re.sub(r"[►◄]\s*(?:[MCA]\d+)?", " ", text.replace("\xa0", " "))
    t = re.sub(r"^\s*\(\s*\d+\s*\)\s*", "", t)
    t = re.sub(r"^\s*\((?:Ek|Değişik):RG-[^)]*\)\s*", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.rstrip("’'").strip()


def mark_re(no):
    # Dipnot isareti: "( 13 )", "kreminde.( 13)", "Fenilendiamin(1) 'in". Isaret DEGIL: "19(1)" / "Madde 22 (1)(g)"
    # (madde/fikra atfi), "(1), (2) ve (3)" / "(1) 9,10-..." (bilesen numaralamasi).
    return re.compile(rf"(?<!\d)\(\s*{no}\s*\)(?!\(\s*[a-z]\s*\))(?!\s*(?:,|ve\b|and\b|\d))")


# ---------------- siniflandirma ----------------

ENTRY = r"(?P<e>\d+[a-z]?)"
PATTERNS = (
    ("substance_not_product", re.compile(
        r"limit applies to the substance and not to the finished|limit maddeye uygulanır, bitmiş", re.I)),
    ("children_products_only", re.compile(
        r"^Solely for products(?:, other than (?P<exc>.+?),)? which might be used for children under (?P<age>\d+) years? "
        r"of age(?P<prol> and which remain in prolonged contact with the skin)?\.?$"
        r"|^Yalnızca (?P<age_tr>\d+) yaş\w* (?:altı|altındaki|küçük) çocuk\w*(?: için)? (?:kullanabileceği|kullanılabilecek)"
        r"(?P<prol_tr> ve ciltle uzun süre temas halinde kalan)?(?: (?P<exc_tr>.+?) dışındaki)? ürünler için\.?$", re.I)),
    ("large_body_area", re.compile(
        r"applied on a large part of the body|Vücudun büyük bir kısmına uygulanması amaçlanan", re.I)),
    ("label_threshold", re.compile(
        rf"^Only if the concentration exceeds (?P<v>{NUM})\s*%\.?$|^Yalnızca konsantrasyonu\s*%\s*(?P<v_tr>{NUM})\s*[’']?\w* aşarsa\.?$",
        re.I)),
    ("label_exemption", re.compile(
        rf"^Not required if concentration is (?P<v>{NUM})\s*% or less and when it is used only for product protection "
        rf"purposes\.?$|^Sadece ürünü koruma amaçlı kullanıldığında ve konsantrasyon\s*%\s*(?P<v_tr>{NUM}) veya daha az ise "
        rf"gerekli değildir\.?$", re.I)),
    ("combined_use_sum", re.compile(
        rf"^In case of combined use of .+?, the sum shall not exceed (?:the limit given in column g|(?P<v>{NUM})\s*%)\.?$"
        rf"|^The sum of those substances used in combination should not exceed the limits given as"
        rf"|(?:kombine kullanımı durumunda|birlikte kullanılması durumunda|kombinasyonu kullanıldığında),? toplam,? "
        rf"(?:g sütununda verilen limiti|%\s*(?P<v_tr>{NUM})\s*[’']?\w*) aşmamalıdır\.?$"
        rf"|^Bu maddeler kombine olarak kullanıldığında, toplamları", re.I)),
    ("sum_of_ratios", re.compile(
        r"sum of the ratios of the levels of each of them .* does not exceed 1\b|kombinasyondaki bileşen oranları 1 ?i geçmeyecektir",
        re.I)),
    ("hydroxide_basis", re.compile(r"expressed as weight of sodium hydroxide|sodyum hidroksit ağırlığı cinsinden", re.I)),
    ("mutually_exclusive", re.compile(
        rf"also regulated in entry {ENTRY}(?: of Annex (?P<a>[IVX]+))?.*mutually exclusive"
        rf"|(?:aynı zamanda )?(?:Ek (?P<a_tr>[IVX]+)[’']\w+ )?(?P<e_tr>\d+[a-z]?) numaralı satır(?:ın)?da (?:da )?düzenlenmiştir.*uygun değildir",
        re.I)),
    ("subject_to_entry", re.compile(
        rf"subject to the restriction on peroxide value set out in entry {ENTRY}"
        rf"|satır (?P<e_tr>\d+[a-z]?)[’']?\w* belirtilen peroksit değeri kısıtlamasına tabidir", re.I)),
    ("salts_permitted", re.compile(
        r"free base and salts of this hair colouring ingredient|serbest baz ve tuzlarının kullanımına izin verilir", re.I)),
    ("cross_reference", re.compile(r"\bsee\b|bakınız|bknz", re.I)),
    ("informative", re.compile(
        r"^OJ L \d+|^Directive \d+/\d+/EC of the European Parliament|^Modified INNM|^Değiştirilmiş INNM|Resmi ?Gazete", re.I)),
)
XREF_RE = re.compile(
    r"(?:Annex|Ek)\s*(?P<a>VI|IV|V|III|II)\b[’']?\w*,?\s*(?:entry\s*)?(?:No\.?\s*)?(?P<e>\d+[a-z]?)"
    r"(?:\s*(?:and|ve)\s*(?:No\.?\s*)?(?P<e2>\d+[a-z]?))?"
    r"|reference number (?P<e3>\d+[a-z]?) in Annex (?P<a3>II)\b|Ek (?P<a4>II)[’']de (?P<e4>\d+[a-z]?) referans", re.I)


def classify(text, annex, footnote_dates=None):
    """-> (kind, params). footnote_dates: tarih dipnotunu taniyan islev (enrich_dates)."""
    if footnote_dates and footnote_dates(text):
        return "transitional_dates", {}
    for kind, rx in PATTERNS:
        m = rx.search(text)
        if not m:
            continue
        g = {k: v for k, v in m.groupdict().items() if v}
        if kind == "cross_reference":
            refs = []
            for x in XREF_RE.finditer(text):
                a = x.group("a") or x.group("a3") or x.group("a4")
                for e in (x.group("e"), x.group("e2"), x.group("e3"), x.group("e4")):
                    if e:
                        refs.append(f"{a.upper()}-{e}")
            return kind, {"related_entries": refs}
        if kind in ("mutually_exclusive", "subject_to_entry"):
            a = (g.get("a") or g.get("a_tr") or annex).upper()
            return kind, {"related_entries": [f"{a}-{g.get('e') or g.get('e_tr')}"]}
        return kind, g
    return "unrecognized", {}


# ---------------- kaynak dizinleri ----------------

class FootnoteIndex:
    """(jurisdiction, annex, entry) -> [(no, text)] ve dipnotu paylasan satirlar."""

    def __init__(self, eu=None, tr=None, tr_rules=None):
        self.rows = {}   # (jur, annex, entry) -> [(no, text)]
        self.shared = {}  # (jur, annex, no, text) -> [entry, ...]
        for (annex, ref), lst in (eu or {}).items():
            for no, text in lst:
                self._add("EU", annex, ref, no, clean(text))
        tr = tr or {}
        for rule in tr_rules or []:
            annex = rule["annex"]
            notes = tr.get(annex, {})
            if not notes:
                continue
            cols = (rule.get("source", {}).get("verbatim") or "").split(" | ")[1:]
            hay = " | ".join(cols + [str(v) for v in (rule.get("raw_columns") or {}).values()])
            for no, text in notes.items():
                if mark_re(no).search(hay):
                    self._add("TR", annex, rule["entry"], no, clean(text))

    def _add(self, jur, annex, ref, no, text):
        lst = self.rows.setdefault((jur, annex, ref), [])
        if (no, text) not in lst:
            lst.append((no, text))
        self.shared.setdefault((jur, annex, no, text), [])
        if ref not in self.shared[(jur, annex, no, text)]:
            self.shared[(jur, annex, no, text)].append(ref)

    def for_rule(self, rule):
        return self.rows.get((rule["jurisdiction"], rule["annex"], rule["entry"]), [])

    def members(self, rule, no, text):
        return [f"{rule['annex']}-{e}" for e in self.shared.get((rule["jurisdiction"], rule["annex"], no, text), [])]

    def members_by_kind(self, rule, kind, classify_fn):
        out = []
        for (jur, annex, no, text), refs in self.shared.items():
            if jur == rule["jurisdiction"] and annex == rule["annex"] and classify_fn(text, annex)[0] == kind:
                out += [f"{annex}-{e}" for e in refs if f"{annex}-{e}" not in out]
        return out


def load_tr_notes():
    """{annex: {no: text}} -- Word'de ek tablolarindan sonra gelen '(N) ...' paragraflari."""
    import docx
    from docx.text.paragraph import Paragraph
    from docx_text import paragraph_text
    head = re.compile(r"^EK[\s-]*(I|II|III|IV|V|VI|VII|VIII|IX)(?:/[AB])?$", re.I)
    document = docx.Document(str(TR_DOCX))
    annex, out = None, {}
    for el in document.element.body.iterchildren():
        if not el.tag.endswith("}p"):
            continue
        t = paragraph_text(Paragraph(el, document)).strip()
        m = head.match(t)
        if m:
            annex = m.group(1).upper()
            continue
        m = re.match(r"^\((\d+)\)\s*\S", t)
        if m and annex in ANNEXES:
            out.setdefault(annex, {}).setdefault(m.group(1), t)
    return out


# ---------------- kurala uygulama ----------------

COLUMNS = ("label_warnings", "other", "max_concentration", "product_type_body_parts")
# Sutuna bagli dipnot o sutunun boyutunu da dusurur; satir duzeyindeki dipnot YALNIZ structuring.footnotes'u (v1.9).
# (Eskiden satir dipnotu other_conditions'a dusuyordu: EU/TR-VI-10'da h sutunu bosken "none" yaziyordu.)
DIMENSION = {"max_concentration": "limits", "other": "other_conditions", "label_warnings": "label_warnings"}


def locate(rule, no, split_subparts):
    """Dipnot isaretinin sutunu ve alt bent etiketleri."""
    rx = mark_re(no)
    raw = rule.get("raw_columns") or {}
    for col in COLUMNS:
        if raw.get(col) and rx.search(raw[col]):
            for labels, seg in split_subparts(raw[col]):
                if rx.search(seg):
                    return col, labels
            return col, []
    if rx.search(rule["substance"].get("name", "")):
        return "name", []
    return "row", []


def _targets(items, labels, rx, pred):
    cand = [q for q in items if pred(q) and (not labels or not q.get("subparts") or set(q["subparts"]) & set(labels))]
    marked = [q for q in cand if rx.search(q.get("source_text", ""))]
    return marked or cand


def apply_footnotes(rule, index, split_subparts, except_types, footnote_dates):
    """rule (enrich ciktisi) yerinde guncellenir. -> [(boyut, unparsed metni)]"""
    notes = index.for_rule(rule) if index else []
    if not notes:
        return []
    reqs = rule.setdefault("requirements", [])
    # G1.2: no_maximum girdileri (sayisal siniri olmayan bent) esas / toplam hesabina girmez
    limits = [lim for lim in rule.get("limits", []) if "max_percent" in lim]
    records, unparsed = [], []

    def cls(text, annex):
        return classify(text, annex, footnote_dates)

    for no, text in sorted(notes, key=lambda x: int(x[0])):
        kind, p = cls(text, rule["annex"])
        col, labels = locate(rule, no, split_subparts)
        rx = mark_re(no)
        sub = {"subparts": labels} if labels else {}
        rec = {"no": no, "text": text, "column": col, "kind": kind}
        effect = "unstructured"
        if kind == "transitional_dates":
            effect = "dates"
        elif kind in ("cross_reference", "informative"):
            effect = "informative"
            if p.get("related_entries"):
                rec["related_entries"] = p["related_entries"]
        elif kind == "salts_permitted":
            # v1.3 (H6): "The free base and salts of this hair colouring ingredient, unless prohibited under Annex II,
            # are permitted for use." -> kapsam GENISLETICI. Kapsanan bicimler metinden okunur. "unless prohibited
            # under Annex II" kayda yazilmaz: Ek II onceligi geneldir (definitions/precedence.json).
            ext = {k: True for k, rx_ in (("covers_salts", SALTS_RE), ("covers_free_base", FREE_BASE_RE))
                   if rx_.search(text)}
            if ext:
                rule.setdefault("scope", {}).update(ext)
                effect = "scope_extension"
        elif kind == "substance_not_product":
            cand = [q for q in reqs if q["type"] != "label_warning"]
            ts = [q for q in cand if rx.search(q.get("source_text", ""))] or \
                [q for q in cand if q["type"] == "max_peroxide_value"]
            for q in ts:
                q["applies_to_raw_materials"] = True
            effect = "applied" if ts else effect
        elif kind in ("children_products_only", "label_threshold", "label_exemption"):
            ts = _targets(reqs, labels, rx, lambda q: q["type"] == "label_warning")
            for q in ts:
                if kind == "children_products_only":
                    q["children_under_age"] = float(p.get("age") or p.get("age_tr"))
                    q["children_relation"] = "may_be_used_by"
                    exc = except_types(p.get("exc") or p.get("exc_tr") or "")
                    if exc:
                        q["except_product_types"] = exc
                    if p.get("prol") or p.get("prol_tr"):
                        q["prolonged_skin_contact"] = True
                elif kind == "label_threshold":
                    q["above_percent"] = to_float(p.get("v") or p.get("v_tr"))
                else:
                    q["exempt_if"] = {"max_percent": to_float(p.get("v") or p.get("v_tr")),
                                      "purpose": "product_protection_only"}
            effect = "applied" if ts else effect
        elif kind == "large_body_area":
            ts = _targets(reqs, labels, rx, lambda q: q["type"] == "excluded_product_types")
            if ts:
                new = {"type": "excluded_product_types", **({"subparts": ts[0]["subparts"]} if ts[0].get("subparts") else sub),
                       "body_area": "large_body_area", "source_text": text}
                reqs.insert(reqs.index(ts[-1]) + 1, new)
                effect = "applied"
        elif kind in ("combined_use_sum", "hydroxide_basis"):
            members = index.members(rule, no, text) if kind == "combined_use_sum" else \
                index.members_by_kind(rule, kind, cls)
            own = f"{rule['annex']}-{rule['entry']}"
            if own not in members:
                members.append(own)
            if kind == "hydroxide_basis":
                eq = "sodium hydroxide" if rule["jurisdiction"] == "EU" else "sodyum hidroksit"
                for lim in limits:
                    if lim.get("basis", "as_is") == "as_is":
                        lim["basis"], lim["equivalent_to"] = "as_equivalent", eq
            v = p.get("v") or p.get("v_tr")
            vals = [(to_float(v), {})] if v else \
                [(lim["max_percent"], {"subparts": [lim["subpart"]]} if lim.get("subpart") else {}) for lim in limits]
            seen = set()
            for val, sp in vals:
                key = (val, tuple(sp.get("subparts", [])))
                if key in seen:
                    continue
                seen.add(key)
                basis = next(({k: lim[k] for k in ("basis", "equivalent_to") if lim.get(k)} for lim in limits
                              if lim["max_percent"] == val), {})
                # v1.4 (H7): metin tek yerde (footnotes[]); burada yalniz yapilandirilmis bag. "text" alani yalniz
                # mevzuat metni tasir, "dipnot (N)" gibi betik yer tutucusu yazilmaz.
                reqs.append({"type": "group_total_max", **sp, "footnote_ref": no, "value": val, "unit": "%",
                             "related_entries": sorted(members, key=_entry_key), **basis, "source_text": text})
            effect = "applied" if vals and len(members) > 1 else effect
            rec["related_entries"] = sorted(members, key=_entry_key)
        elif kind == "sum_of_ratios":
            members = sorted(index.members(rule, no, text), key=_entry_key)
            reqs.append({"type": "sum_of_ratios_max", "value": 1.0, "related_entries": members, "source_text": text})
            rec["related_entries"] = members
            effect = "applied"
        elif kind in ("mutually_exclusive", "subject_to_entry"):
            typ = "mutually_exclusive_with" if kind == "mutually_exclusive" else "subject_to_entry"
            reqs.append({"type": typ, "related_entries": p["related_entries"], "source_text": text})
            rec["related_entries"] = p["related_entries"]
            effect = "applied"
        rec["effect"] = effect
        records.append(rec)
        if effect == "unstructured":
            unparsed.append((DIMENSION.get(col, "footnotes"), f"dipnot ({no}): {text}"))
    if not reqs:
        rule.pop("requirements")
    rule["footnotes"] = records
    return unparsed


def _entry_key(ref):
    annex, e = ref.split("-", 1)
    m = re.match(r"(\d+)([a-z]?)", e)
    return (ANNEXES.index(annex), int(m.group(1)), m.group(2))
