"""
Word (.docx) hucre/paragraf metnini, Word'un OTOMATIK NUMARALANDIRMASIYLA birlikte dondurur.

TR ekler dosyasinda alt bent etiketleri ("(a)", "(b)") ve madde isaretleri ("—") cogunlukla metin
olarak degil, Word liste numarasi (w:numPr) olarak duruyor. python-docx'in paragraph.text ozelligi
bunlari getirmez; bu yuzden TR-III-44'te (a)/(b) kaybolmustu.

Bu modul Word'un numaralandirmasini taklit eder:
- Belge sirasinda tum w:p ogeleri dolasilir (tablolar dahil).
- numId + ilvl basina sayac tutulur (bu belgede her numId'nin kendi abstractNum'u var).
- abstractNum'daki start ve num'daki lvlOverride/startOverride uygulanir;
  bir seviye artinca alt seviyeler sifirlanir.
- lvlText ("(%1)", "%1)", "%1.") ve numFmt (lowerLetter, upperLetter, lowerRoman, upperRoman,
  decimal, bullet) uygulanir.

Kullanim:
    from docx_text import cell_text, paragraph_text
    cell_text(cell)        -> "(a) Saç ürünleri\n(b) Tırnak ürünleri"
"""
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_CACHE = {}


def _roman(n):
    vals = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"),
            (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def _letter(n):
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(ord("a") + r) + s
    return s


def _fmt(n, numfmt):
    if numfmt == "lowerLetter":
        return _letter(n)
    if numfmt == "upperLetter":
        return _letter(n).upper()
    if numfmt == "lowerRoman":
        return _roman(n)
    if numfmt == "upperRoman":
        return _roman(n).upper()
    return str(n)


def _definitions(part):
    """numId -> {ilvl: (numFmt, lvlText, start)} ; startOverride uygulanmis."""
    defs = {}
    numbering = getattr(part, "numbering_part", None)
    if numbering is None:
        return defs
    root = numbering.element
    abstract = {}
    for a in root.findall(W + "abstractNum"):
        levels = {}
        for lvl in a.findall(W + "lvl"):
            f, t, s = lvl.find(W + "numFmt"), lvl.find(W + "lvlText"), lvl.find(W + "start")
            levels[int(lvl.get(W + "ilvl"))] = (
                f.get(W + "val") if f is not None else "decimal",
                t.get(W + "val") if t is not None else "",
                int(s.get(W + "val")) if s is not None else 1)
        abstract[a.get(W + "abstractNumId")] = levels
    for n in root.findall(W + "num"):
        levels = dict(abstract.get(n.find(W + "abstractNumId").get(W + "val"), {}))
        for o in n.findall(W + "lvlOverride"):
            so = o.find(W + "startOverride")
            il = int(o.get(W + "ilvl"))
            if so is not None and il in levels:
                f, t, _ = levels[il]
                levels[il] = (f, t, int(so.get(W + "val")))
        defs[n.get(W + "numId")] = levels
    return defs


def _labels(part):
    """{id(w:p ogesi): gorunen etiket} -- belgenin tamami icin bir kez hesaplanir."""
    key = id(part)
    if key in _CACHE:
        return _CACHE[key][0]
    defs = _definitions(part)
    counters, labels = {}, {}
    # lxml ogelerinin referansi tutulur: aksi halde id() degerleri yeniden kullanilir ve
    # etiketler yanlis paragraflara gider
    keep = list(part.element.body.iter(W + "p"))
    for p in keep:
        ppr = p.find(W + "pPr")
        numpr = ppr.find(W + "numPr") if ppr is not None else None
        if numpr is None:
            continue
        nid_el, il_el = numpr.find(W + "numId"), numpr.find(W + "ilvl")
        if nid_el is None:
            continue
        nid = nid_el.get(W + "val")
        il = int(il_el.get(W + "val")) if il_el is not None else 0
        levels = defs.get(nid)
        if not levels or nid == "0" or il not in levels:
            continue
        cnt = counters.setdefault(nid, {})
        cnt[il] = cnt.get(il, levels[il][2] - 1) + 1
        for deeper in [k for k in cnt if k > il]:
            del cnt[deeper]
        numfmt, text, _ = levels[il]
        if numfmt == "bullet":
            label = text
        else:
            label = text
            for lvl_i in range(il + 1):
                value = cnt.get(lvl_i, levels.get(lvl_i, ("decimal", "", 1))[2])
                label = label.replace(f"%{lvl_i + 1}", _fmt(value, levels.get(lvl_i, (numfmt,))[0]))
        if label.strip():
            labels[id(p)] = label.strip()
    _CACHE[key] = (labels, keep)
    return labels


def paragraph_text(paragraph):
    """Paragraf metni, varsa Word otomatik numarasi/madde isaretiyle: '(a) Saç ürünleri'."""
    text = paragraph.text
    label = _labels(paragraph.part).get(id(paragraph._p))
    if label and text.strip():
        return f"{label} {text}"
    return text


def cell_text(cell):
    """python-docx cell.text ile ayni (paragraflar '\\n' ile), ama numara etiketleri dahil."""
    return "\n".join(paragraph_text(p) for p in cell.paragraphs)
