"""
Kaynak hucrelerindeki alt bentleri ((a), (b), "For (a) and (b):", "(a) ve (b) için:") ayirir.
enrich_conditions.py ve scope_parser.py ortak kullanir.

- Madde atiflari ('Article 19(1), point (g)', 'Madde 22 (1)(g)') alt bent sayilmaz.
- (i)/(ii) ic ice numaralandirma varsa (i) bolunmez.
- Kaynaktaki '|' sutun ayiricilari yok sayilir.
"""
import re

# "/": TR-V-52 "(a/a)" agirlikca orani; "-": EU-IV-146 "(E 150a-d)" E numarasi araligi -- etiket degildir
LABEL_RE = re.compile(r"(?<![\w(/\-])\(?\s*([a-n])\s*\)")
ROMAN_NESTED_RE = re.compile(r"\(\s*ii\s*\)")
GROUP_GLUE_RE = re.compile(r"^[\s,;:]*(?:(?:and|ve|or|veya|,)\s*)?$", re.I)
FOR_PREFIX_RE = re.compile(r"(?:^|\s)(?:For|için)\s*[:]?\s*$", re.I)

REF_LABEL_RE = re.compile(r"(\(\d+\)\s*,?\s*(?:point\s*)?)\(([a-z])\)")
# III-324: "with the exception of (k) 'Toothpaste'" / "“Diş Macunu” (k) hariç" -- istisnaya atif, yeni bent degil
EXCEPT_LABEL_RE = re.compile(r"(with the exception of\s*)\(([a-z])\)|()\(([a-z])\)(?=\s*hariç)", re.I)


def protect_refs(text):
    """'Article 19(1), point (g)' / 'Madde 22 (1)(g)' ve istisna atiflari icindeki (g) alt bent degildir."""
    text = REF_LABEL_RE.sub(lambda m: f"{m.group(1)}⟨{m.group(2)}⟩", text)
    return EXCEPT_LABEL_RE.sub(lambda m: f"{m.group(1) or m.group(3) or ''}⟨{m.group(2) or m.group(4)}⟩", text)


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
    text = expand_ranges(text)
    # v1.7: metnin BASINDAKI "For (q):" / "(q) için:" oneki, harf (a)-(n) disinda olsa da alt bent etiketidir
    # (EU-III-381 h "For (q): Not to be used in sunscreen products ..."). LABEL_RE'nin (a)-(n) siniri bilerek
    # genisletilmedi: (o)-(r) bent bolmesi ayri is (III-381 (n)-(r) sinirlari, acik konu).
    m = LEADING_FOR_RE.match(text)
    if m and any(c > "n" for c in re.findall(r"\(\s*([a-z])\s*\)", m.group(0))) \
            and not LABEL_RE.search(text[m.end():]):
        return [(re.findall(r"\(\s*([a-z])\s*\)", m.group(0)), restore_refs(text[m.end():].strip()))]
    return [(labels, restore_refs(seg)) for labels, seg in _split(text)]


LEADING_FOR_RE = re.compile(r"^\s*(?:For\s+)?\(\s*[a-z]\s*\)(?:\s*(?:,|and|ve)\s*\(\s*[a-z]\s*\))*\s*(?:için\s*)?:\s*",
                            re.I)


RANGE_RE = re.compile(r"\(\s*([a-n])\s*\)\s*(?:to|-|–|[’']?\s*(?:dan|den|tan|ten))\s*\(\s*([a-n])\s*\)"
                      r"(?:\s*[’']?\s*(?:ye|ya|e|a)\b)?", re.I)


def expand_ranges(text):
    """'(a) to (e)' / '(a) – (e)' / '(a) dan (e) ye' -> '(a) (b) (c) (d) (e)' (III-297, III-382)."""
    def rep(m):
        lo, hi = m.group(1).lower(), m.group(2).lower()
        if hi <= lo:
            return m.group(0)
        return " ".join(f"({chr(c)})" for c in range(ord(lo), ord(hi) + 1))
    return RANGE_RE.sub(rep, text)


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
