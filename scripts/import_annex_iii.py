"""
Ek III (asagidaki sinirlamalar disinda kozmetik urunlerin icermemesi gereken maddeler) tablosunu
hem AB (EUR-Lex HTML) hem TR (Word) kaynagindan okuyup
rules/eu/EU-III-<no>.json ve rules/tr/TR-III-<no>.json uretir.

Duzeltmeler (v0.2):
- f ve h sutunlari parse_scope(f, h) ile ayristirilir; f doluyken ASLA ["all"] atanmaz.
- Tek bir urun kategorisine bagli basit yuzde sinirlari limits[].applies_to ile eslestirilir.
- h (other) sutunu doluysa veya coklu alt bent ((a), (b)) varsa limits otomatik uretilmez.
- Dipnot numaralari madde adindan temizlenir.

Calistirma:  py scripts/import_annex_iii.py
"""
import json
import re
from docx_text import cell_text, paragraph_text
import sys
import warnings
from pathlib import Path

from nanomaterial import nano_only_form, set_nano_scope
from rawcols import add_missing_raw_columns, raw_columns
from rule_protection import Guard, is_protected
from amendments import default_index, introduced_by as amendment_introduced_by
from source_text import strip_markers, split_inci_joiners
from substance_group import set_group_fields

try:
    import docx
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
except ImportError:
    sys.exit("HATA: paketler eksik:  py -m pip install python-docx beautifulsoup4 lxml")

try:
    from scope_parser import parse_scope
except ImportError:
    from scripts.scope_parser import parse_scope

EU_SOURCE = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html")
TR_SOURCE = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
TR_TABLES = range(2, 204)
SCRIPT = "import_annex_iii.py"  # G4.1: notlarda yalniz betik adi; surum provenance.version'da
from pipeline_version import PIPELINE_VERSION  # noqa: E402
VERSION = f"{SCRIPT} (zincir {PIPELINE_VERSION})"  # yalniz raporlarda

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
REF_RE = re.compile(r"^(\d+[a-z]?)\b")
ANNOT_RE = re.compile(r"\((Ek satır|Değişik satır|Mülga satır|Mülga)\s*:\s*RG-(\d{1,2})/(\d{1,2})/(\d{4})-(\d+)\)")
MULGA_RE = re.compile(r"Mülga", re.I)
MARKER_RE = re.compile(r"▼\s*(B|M\d+|C\d+)")
# Yalniz degisiklik isareti (ve silinmis satir cizgisi) iceren satir: "▼B", "▼M32 —————"
MARKER_ONLY_RE = re.compile(r"^\s*(?:▼\s*(?:B|M\d+|C\d+|A\d+)\s*)+(?:—+\s*)?$")
PERCENT_RE = re.compile(r"%\s*(\d+(?:,\d+)?)|(\d+(?:,\d+)?)\s*%")
FOOTNOTE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
HEADER_RE = re.compile(r"^(a|Reference|Referans)", re.I)
SUBITEM_RE = re.compile(r"(?:^|\s)\([a-z]\)", re.I)


def clean(text):
    text = text.replace("\xad", "").replace("\xa0", " ")
    text = re.sub(r"►\s*[MC]\d+\s*|►|◄", "", text)
    return re.sub(r"\s+", " ", text).strip()


def cas_ok(cas):
    a, b, c = cas.split("-")
    digits = (a + b)[::-1]
    return sum((i + 1) * int(d) for i, d in enumerate(digits)) % 10 == int(c)


def nums(regex, text):
    out = []
    for m in regex.findall(text):
        n = re.sub(r"\s+", "", m)
        if n not in out:
            out.append(n)
    return out


# ---------- AB (HTML) ----------

def eu_entries():
    soup = BeautifulSoup(EU_SOURCE.read_text(encoding="utf-8"), "lxml")
    text = soup.get_text(" ")
    names = {}
    for m in re.finditer(r"►(M\d+)\s+((?:Commission\s+)?Regulation\s+\(E[UC]\)\s+(?:No\s+)?\d+/\d+)", text, re.I):
        names.setdefault(m.group(1), re.sub(r"\s+", " ", m.group(2)).title().replace("(Eu)", "(EU)").replace("(Ec)", "(EC)"))
    heading = soup.find(string=re.compile(r"^\s*ANNEX III\s*$"))
    table = next(t for t in heading.find_all_next("table")
                 if any(len(tr.find_all(["td", "th"])) == 9 for tr in t.find_all("tr")))
    entries, order, marker, carry, current = {}, [], "B", {}, None
    for tr in table.find_all("tr"):
        tds = tr.find_all(["td", "th"])
        raw_first = tds[0].get_text(" ", strip=True) if tds else ""
        inline = re.match(r"^\s*►\s*(M\d+)\s+\d", raw_first)
        texts = [clean(td.get_text(" ", strip=True)) for td in tds]
        if len(tds) == 1 and (not carry or MARKER_ONLY_RE.match(texts[0])):
            m = MARKER_RE.search(texts[0])
            marker = m.group(1) if m else marker
            # rowspan bu isaret satirini da kapsar; tasinan hucrelerin sayacini dusur
            for col in list(carry):
                carry[col][0] -= 1
                if carry[col][0] == 0:
                    del carry[col]
            continue
        row, it = [], iter(zip(tds, texts))
        for col in range(9):
            if col in carry:
                row.append(carry[col][1])
                carry[col][0] -= 1
                if carry[col][0] == 0:
                    del carry[col]
                continue
            nxt = next(it, None)
            if nxt is None:
                row.append("")
                continue
            td, t = nxt
            span = int(td.get("rowspan", 1))
            if span > 1:
                carry[col] = [span - 1, t]
            row.append(t)
        if HEADER_RE.match(row[0]) or row[1].startswith("Chemical name"):
            continue
        m = re.match(r"^(\d+[a-z]?)$", row[0])
        if m:
            ref = m.group(1)
            if ref not in entries:
                entries[ref] = {"ref": ref, "ref_raw": ref, "rows": [],
                                "marker": inline.group(1) if inline else marker}
                order.append(ref)
            current = entries[ref]
        if current is not None:
            current["rows"].append(row)
    return [entries[r] for r in order], names


# ---------- TR (Word) ----------

def tr_entries():
    document = docx.Document(str(TR_SOURCE))
    entries, order, current = {}, [], None
    for t in TR_TABLES:
        for row in document.tables[t].rows:
            cells, prev = [], None
            for c in row.cells:
                if c._tc is prev:
                    continue
                prev = c._tc
                cells.append(clean(cell_text(c)))
            if len(cells) == 10:
                cells = cells[:2] + [cells[2] + " " + cells[3]] + cells[4:]
            elif len(cells) == 6:
                cells = [""] * 5 + cells[2:]
            if len(cells) != 9 or HEADER_RE.match(cells[0]):
                continue
            m = REF_RE.match(cells[0])
            if m:
                ref = m.group(1)
                if ref not in entries:
                    entries[ref] = {"ref": ref, "ref_raw": cells[0], "rows": [], "marker": None}
                    order.append(ref)
                current = entries[ref]
            if current is not None:
                current["rows"].append(cells)
    return [entries[r] for r in order]


# ---------- kural uretme ----------

NUMBER_COLUMNS = (2, 3, 4)  # c: INCI, d: CAS, e: EC -- tekrar eden onekler/parcalar korunur


def column(rows, i):
    """
    Bir girisin satirlarindaki i. sutunu birlestirir. rowspan tekrarlarini atar.
    CAS/EC sutunlarinda yalniz ART ARDA tekrar atilir: Word'de satir sonunda bolunmus numaralarin
    parcalari ("61789-" / "56-8", "61789-" / "57-9") tekrar edebilir; hepsini atmak numara kaybettirir.
    """
    out = []
    for r in rows:
        if not r[i]:
            continue
        if i in NUMBER_COLUMNS:
            if not out or out[-1] != r[i]:
                out.append(r[i])
        elif r[i] not in out:
            out.append(r[i])
    return " ".join(out)


def simple_limit(f, g, h, scope):
    """
    Yalnizca h (other) bosken, coklu alt bent yokken ve scope tek bir gecerli kategoriye
    (veya 'all'a) cozulmusken tek yuzdelik siniri yapilandirir.
    """
    if h or SUBITEM_RE.search(f) or SUBITEM_RE.search(g):
        return None
    ptypes = scope.get("product_types", [])
    if len(ptypes) != 1 or ptypes[0] == "unmapped_scope":
        return None
    g_clean = FOOTNOTE_RE.sub("", g).strip()
    found = PERCENT_RE.findall(g_clean)
    if len(found) != 1:
        return None
    rest = PERCENT_RE.sub("", g_clean).strip()
    val = float((found[0][0] or found[0][1]).replace(",", "."))
    applies_to = ptypes[0]

    if rest.lower() in ("", "(acid)", "(as acid)", "(asit)", "(asit olarak)"):
        return {
            "applies_to": applies_to,
            "max_percent": val,
            "basis": "as_acid" if "a" in rest.lower() else "as_is",
            "concentration_in": "ready_for_use_preparation",
        }
    m_tr = re.fullmatch(r"\((.+?)\s+olarak\)", rest, re.I)
    if m_tr:
        return {
            "applies_to": applies_to,
            "max_percent": val,
            "basis": "as_equivalent",
            "equivalent_to": m_tr.group(1).strip(),
            "concentration_in": "ready_for_use_preparation",
        }
    m_en = re.fullmatch(r"\(as\s+(.+?)\)", rest, re.I)
    if m_en:
        return {
            "applies_to": applies_to,
            "max_percent": val,
            "basis": "as_equivalent",
            "equivalent_to": m_en.group(1).strip(),
            "concentration_in": "ready_for_use_preparation",
        }
    return None


REDIRECT_RE = re.compile(r"^\s*(see\s+\d+[a-z]?|\d+[a-z]?\s*[’']\s*\w*\s+bakınız)\s*\.?\s*$", re.I)
TRAILING_CAS_RE = re.compile(r"\s+(\d{2,7}\s*-\s*\d{2}\s*-\s*\d)\s*$")
BARE_NUMBER_RE = re.compile(r"^\s*\d+(?:[.,]\d+)?\s*$")


def fix_merged_inci_cas(a, b, c, d, ecol, f, g, h, i):
    """
    TR .docx'te bazı satırlarda INCI ve CAS aynı hücrede ("HC Red No 17 1449471-67-3"),
    bu yüzden sonraki tüm sütunlar bir sola kayar (ör. TR-III-298, TR-III-305).
    Bu durumda CAS'ı INCI'den ayırıp sütunları bir sağa kaydırır. Kayan h hücresi
    yalnızca bir sayıysa (ör. "50"), bölünmüş "μg/kg" ifadesinin içine geri yerleştirilir.
    """
    m = TRAILING_CAS_RE.search(c)
    if not m or CAS_RE.search(d):
        return a, b, c, d, ecol, f, g, h, i, False
    new_c = c[:m.start()].strip()
    new_d = m.group(1)
    new_ecol, new_f, new_g = d, ecol, f
    new_h, new_i = g, i
    if h:
        if BARE_NUMBER_RE.match(h) and "μg/kg" in new_h:
            new_h = new_h.replace(": μg/kg", f": {h.strip()} μg/kg", 1)
            if h.strip() not in new_h:
                new_h = f"{new_h} {h}"
        else:
            new_h = f"{new_h} {h}".strip()
    return a, b, new_c, new_d, new_ecol, new_f, new_g, new_h, new_i, True


def build(jur, e, names):
    rows = e["rows"]
    a, b, c, d, ecol, f, g, h, i = (strip_markers(column(rows, k)) for k in range(9))
    if re.match(r"^Moved or deleted", b, re.I) or (jur == "TR" and MULGA_RE.search(e["ref_raw"])):
        return None, ["kaldirilmis"]
    if not (b or c or d):
        return None, ["bos"]
    if not (c or d or f or g) and REDIRECT_RE.match(b):
        # "See 226" / "226'ya bakınız": başka satıra yönlendirme, kural değil
        return None, ["yonlendirme"]
    flags = []
    if jur == "TR":
        a, b, c, d, ecol, f, g, h, i, shifted = fix_merged_inci_cas(a, b, c, d, ecol, f, g, h, i)
        if shifted:
            flags.append("Word'de INCI ve CAS ayni hucredeydi; sutunlar yeniden hizalandi")
    if jur == "EU":
        src, ident, loc = EU_SOURCE.name, "CELEX 02009R1223-20260518", f"Annex III, reference number {e['ref']}"
        if e["marker"] == "B":
            applies_from, introduced_by = "2013-07-11", "Regulation (EC) No 1223/2009 (B, asıl metin)"
        else:
            applies_from = None
            introduced_by = amendment_introduced_by(e["marker"], default_index())
    else:
        src, ident, loc = TR_SOURCE.name, "RG 08.05.2023/32184 mük. + RG 05.03.2024/32480", f"Ek III, referans numarası {e['ref']}"
        annot = ANNOT_RE.search(e["ref_raw"])
        if annot:
            kind, day, month, year, rg = annot.groups()
            applies_from = f"{year}-{int(month):02d}-{int(day):02d}"
            introduced_by = f"RG {int(day):02d}.{int(month):02d}.{year}/{rg} ({kind})"
        else:
            applies_from, introduced_by = "2023-11-08", "RG 08.05.2023/32184 mük. (asıl metin)"

    b_clean = FOOTNOTE_RE.sub("", b)
    b_clean = re.sub(r"(?<=\w)-\s+(?=[\d(])", "-", b_clean).strip()
    cas, ec = nums(CAS_RE, d), nums(EC_RE, ecol)
    c_clean = FOOTNOTE_RE.sub("", c)
    c_clean = re.sub(r"-\s+", "-", c_clean).strip()
    if len(cas) > 1 and re.search(r",\s+(?=[A-Za-z])", c_clean):
        # Yalniz "virgul + bosluk + harf" ayractir; "3-Amino-2,4-dichlorophenol" icindeki virgul bolunmez (TR-III-227)
        inci = [x.strip() for x in re.split(r",\s+(?=[A-Za-z])", c_clean) if x.strip()]
    else:
        inci = [c_clean] if c_clean else None
    inci = [y for x in inci for y in split_inci_joiners(x)] or None if inci else None  # "+"/"," baglac artigi (III-250)
    substance = {"name": b_clean or c_clean, "inci": inci, "cas": cas, "ec": ec}
    if nano_only_form(substance["name"], c):  # kelime basi: EU/TR-III-149 "Allyl nonanoate" nano DEGIL (eski alt dize hatasi); 'including as nanomaterial' -> form yok (VI-29)
        substance["form"] = "nano"
    set_group_fields(substance, jur)  # is_group adin metninden, matching tanimlayicidan (birbirini belirlemez)
    bad = [x for x in cas if not cas_ok(x)]
    if bad:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad)}")

    scope, scope_flags = parse_scope(f, h)
    flags.extend(scope_flags)

    limit = simple_limit(f, g, h, scope)
    rule = {"rule_id": f"{jur}-III-{e['ref']}", "jurisdiction": jur, "annex": "III", "entry": e["ref"],
            "rule_type": "restriction", "substance": substance, "scope": scope}
    if limit:
        rule["limits"] = [limit]
    elif g:
        flags.append("sinir degeri yapilandirilmadi (g)")
    if f:
        flags.append("urun tipi kosulu var (f)")
    if h:
        flags.append("diger kosul var (h)")
    if i:
        flags.append("etiket uyarisi var (i)")
    # v1.4 (H5): dort anahtar HER ZAMAN; bos sutun "" (anahtar yoksa "sutun bos" ile "okunamadi" ayirt edilemezdi)
    rule["raw_columns"] = raw_columns(f, g, h, i)
    rule.update({
        "dates": {"applies_from": applies_from, "placing_prohibited_from": None,
                  "availability_prohibited_from": None},
        "source": {"file": src, "identifier": ident, "location": loc, "introduced_by": introduced_by,
                   "verbatim": " | ".join([e["ref_raw"], b, c, d, ecol, f, g, h, i])[:4000]},
        "status": "draft", "verified_by": None, "verified_date": None,
        "notes": f"Otomatik aktarım ({SCRIPT}, Katman 1). Koşullar raw_columns'ta."
                 + ("" if applies_from else " applies_from: değişiklik tüzüğünün uygulama tarihi kontrol edilecek.")
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    })
    return rule, flags


def compare(manual, auto):
    diffs = []
    if sorted(manual["substance"]["cas"]) != sorted(auto["substance"]["cas"]):
        diffs.append(f"cas: elle {manual['substance']['cas']} / otomatik {auto['substance']['cas']}")
    return diffs


def run(jur, entries, names):
    out_dir = Path("rules") / jur.lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    written, kept, skipped, structured, comparisons = 0, 0, [], 0, []
    guard = Guard(f"import_annex_iii.py {jur}")
    for e in entries:
        rule, flags = build(jur, e, names)
        if rule is None:
            skipped.append(e["ref"])
            continue
        path = out_dir / f"{rule['rule_id']}.json"
        set_nano_scope(rule)  # v1.2: scope dogdugu yerde tam (karsilastirmalar yalanci fark gostermesin)
        if path.exists():
            manual = json.loads(path.read_text(encoding="utf-8"))
            if is_protected(manual):
                kept += 1
                comparisons.append((rule["rule_id"], compare(manual, rule)))
                add_missing_raw_columns(path, manual, rule, guard)  # v1.4: sema geregi, kaynaktan; deftere
                continue
        path.write_text(json.dumps(rule, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written += 1
        structured += 1 if "limits" in rule else 0
    guard.finish()
    report = Path(f"docs/import-reports/{jur.lower()}-annex-iii.md")
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {jur} Ek III otomatik aktarım raporu (Katman 1)", "", f"- Program: {VERSION}",
             f"- Okunan referans numarası: **{len(entries)}**",
             f"- Kaldırılmış/boş/yönlendirme (dosya üretilmedi): **{len(skipped)}** {', '.join(skipped)}",
             f"- Yazılan dosya: **{written}**  |  Sınırı sayıya çevrilen: **{structured}**",
             f"- Korunan (elle yazılmış): **{kept}**", "",
             "Koşulları yapılandırılmamış her kural notes alanında ELLE KONTROL ile işaretli; "
             "Katman 2'de seçilen satırlar yapılandırılacak.", "",
             "## Elle yazılmış kurallarla karşılaştırma", ""]
    lines += [f"- {rid}: " + ("AYNI ✅" if not d else "FARK ❗ " + " | ".join(d)) for rid, d in comparisons] or ["- yok"]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"--- {jur} Ek III ---")
    print(f"Okunan referans numarasi : {len(entries)}")
    print(f"Kaldirilmis/bos          : {len(skipped)}")
    print(f"Yazilan dosya            : {written}  (siniri sayiya cevrilen: {structured})")
    print(f"Korunan (elle yazilmis)  : {kept}")
    for rid, d in comparisons:
        print(f"Karsilastirma {rid}: " + ("AYNI" if not d else "FARK -> " + " | ".join(d)))
    print(f"Rapor: {report}")


def main():
    for p in (EU_SOURCE, TR_SOURCE):
        if not p.exists():
            sys.exit(f"HATA: {p} bulunamadi. Betigi proje klasorunden calistirin.")
    eu, names = eu_entries()
    run("EU", eu, names)
    run("TR", tr_entries(), names)


if __name__ == "__main__":
    main()