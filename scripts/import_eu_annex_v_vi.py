"""
AB 1223/2009 konsolide metninin Ek V (koruyucular) ve Ek VI (UV filtreleri) tablolarini
EUR-Lex HTML dosyasindan okuyup rules/eu/EU-V-<no>.json ve rules/eu/EU-VI-<no>.json uretir.

Duzeltmeler (v0.2):
- f ve h sutunlari ortak parse_scope(f, h) ile ayristirilir; f doluyken ASLA ["all"] atanmaz.
- EU-VI-32 gibi h (other) sutununda inhalasyon/ek kosul iceren kurallarda kor `limits`
  uretilmez; motor belirsizlikte "uzman incelemesi" dondurur.
- Dipnot numaralari madde adi ve INCI alanlarindan temizlenir.

Calistirma (proje klasorundeyken):  py scripts/import_eu_annex_v_vi.py
"""
import json
import re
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
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
except ImportError:
    sys.exit("HATA: beautifulsoup4 paketi kurulu degil:  py -m pip install beautifulsoup4 lxml")

try:
    from scope_parser import parse_scope
except ImportError:
    from scripts.scope_parser import parse_scope

SOURCE = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html")
OUT_DIR = Path("rules/eu")
IDENTIFIER = "CELEX 02009R1223-20260518"
SCRIPT = "import_eu_annex_v_vi.py"  # G4.1: notlarda yalniz betik adi; surum provenance.version'da
from pipeline_version import PIPELINE_VERSION  # noqa: E402
VERSION = f"{SCRIPT} (zincir {PIPELINE_VERSION})"  # yalniz raporlarda

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
REF_RE = re.compile(r"^(\d+[a-z]?)$")
MARKER_RE = re.compile(r"▼\s*(B|M\d+|C\d+)")
# Yalniz degisiklik isareti (ve silinmis satir cizgisi) iceren satir: "▼B", "▼M32 —————"
MARKER_ONLY_RE = re.compile(r"^\s*(?:▼\s*(?:B|M\d+|C\d+|A\d+)\s*)+(?:—+\s*)?$")
PERCENT_RE = re.compile(r"(\d+(?:,\d+)?)\s*%")
FOOTNOTE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
SUBITEM_RE = re.compile(r"(?:^|\s)\([a-z]\)", re.I)


def clean(text):
    text = text.replace("\xad", "").replace("\xa0", " ")
    text = re.sub(r"[►◄]\s*C\d*\s*|◄", "", text)
    return re.sub(r"\s+", " ", text).strip()


def cas_ok(cas):
    a, b, c = cas.split("-")
    digits = (a + b)[::-1]
    return sum((i + 1) * int(d) for i, d in enumerate(digits)) % 10 == int(c)


def numbers(regex, text):
    out = []
    for m in regex.findall(text):
        n = re.sub(r"\s+", "", m)
        if n not in out:
            out.append(n)
    return out


def annex_table(soup, annex):
    """'ANNEX V' basligindan sonraki ilk 9 sutunlu tabloyu bulur."""
    heading = soup.find(string=re.compile(rf"^\s*ANNEX {annex}\s*$"))
    for table in heading.find_all_next("table"):
        if any(len(tr.find_all(["td", "th"])) == 9 for tr in table.find_all("tr")):
            return table
    sys.exit(f"HATA: ANNEX {annex} tablosu bulunamadi")


def grid_rows(table):
    """rowspan'li hucreleri asagi kopyalayarak her satiri 9 sutuna tamamlar."""
    carry = {}
    for tr in table.find_all("tr"):
        tds = tr.find_all(["td", "th"])
        texts = [clean(td.get_text(" ", strip=True)) for td in tds]
        if len(tds) == 1 and (not carry or MARKER_ONLY_RE.match(texts[0])):
            m = MARKER_RE.search(texts[0])
            if m:
                yield ("marker", m.group(1))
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
            td, text = nxt
            span = int(td.get("rowspan", 1))
            if span > 1:
                carry[col] = [span - 1, text]
            row.append(text)
        yield ("row", row)


def read_entries(table):
    entries, order, current, marker = {}, [], None, "B"
    for kind, data in grid_rows(table):
        if kind == "marker":
            marker = data
            continue
        row = data
        if row[0] in ("a", "Reference number") or row[1].startswith("Chemical name"):
            continue
        m = REF_RE.match(row[0])
        if not m:
            continue
        ref = m.group(1)
        if ref not in entries:
            entries[ref] = {"ref": ref, "marker": marker, "subrows": []}
            order.append(ref)
            current = entries[ref]
        elif current is None or current["ref"] != ref:
            continue
        entries[ref]["subrows"].append(row)
    return [entries[r] for r in order]


def joined(subrows, col):
    out = []
    for r in subrows:
        if r[col] and r[col] not in out:
            out.append(r[col])
    return out


def simple_limit(subrows, h_text, scope):
    """Yalnizca h (other) bosken ve scope tek bir gecerli kategoriye cozulmusken limit uretir."""
    if h_text:
        return None
    gs = joined(subrows, 6)
    if len(gs) != 1:
        return None
    ptypes = scope.get("product_types", [])
    if len(ptypes) != 1 or ptypes[0] == "unmapped_scope":
        return None
    g = FOOTNOTE_RE.sub("", gs[0]).strip()
    if SUBITEM_RE.search(g):
        return None
    found = PERCENT_RE.findall(g)
    if len(found) != 1:
        return None
    rest = PERCENT_RE.sub("", g).strip()
    val = float(found[0].replace(",", "."))
    applies_to = ptypes[0]
    if rest in ("", "(acid)", "(as acid)"):
        return {"applies_to": applies_to, "max_percent": val,
                "basis": "as_acid" if "acid" in rest else "as_is",
                "concentration_in": "ready_for_use_preparation"}
    m_en = re.fullmatch(r"\(as\s+(.+?)\)", rest, re.I)
    if m_en:
        return {"applies_to": applies_to, "max_percent": val,
                "basis": "as_equivalent", "equivalent_to": m_en.group(1).strip(),
                "concentration_in": "ready_for_use_preparation"}
    return None


def build_rule(annex, e, amendment_names):
    sub = e["subrows"]
    b, c, d, ecol = (" ".join(joined(sub, i)) for i in (1, 2, 3, 4))
    if re.match(r"^Moved or deleted", b, re.I) or not (b or c or d):
        return None, ["kaldirilmis/bos"]
    if len(sub) > 1 and any(r[5] for r in sub):
        f = " | ".join(f"{r[5]}: {r[6]}" for r in sub if r[5] or r[6])
        g = " | ".join(joined(sub, 6))
    else:
        f, g = " ".join(joined(sub, 5)), " ".join(joined(sub, 6))
    h, i = " ".join(joined(sub, 7)), " ".join(joined(sub, 8))
    b, c, d, ecol, f, g, h, i = (strip_markers(x) for x in (b, c, d, ecol, f, g, h, i))
    cas, ec = numbers(CAS_RE, d), numbers(EC_RE, ecol)
    flags = []

    if e["marker"] == "B":
        applies_from, introduced_by = "2013-07-11", "Regulation (EC) No 1223/2009 (B, asıl metin)"
    else:
        applies_from = None
        introduced_by = amendment_introduced_by(e["marker"], default_index())

    b_clean = re.sub(r"\s+", " ", FOOTNOTE_RE.sub("", b)).strip()
    c_clean = re.sub(r"\s+", " ", FOOTNOTE_RE.sub("", c)).strip()
    if len(cas) > 1 and "," in c_clean:
        inci = [x.strip() for x in c_clean.split(",") if x.strip()]
    else:
        inci = [c_clean] if c_clean else None
    inci = [y for x in inci for y in split_inci_joiners(x)] or None if inci else None  # "+"/"," baglac artigi (III-250)
    substance = {"name": b_clean or c_clean, "inci": inci, "cas": cas, "ec": ec}
    if nano_only_form(substance["name"], c):  # kelime basi: "Allyl nonanoate" / "Isononanoate" nano DEGIL; 'including as nanomaterial' -> form yok (VI-29)
        substance["form"] = "nano"
    set_group_fields(substance, "EU")  # is_group adin metninden, matching tanimlayicidan (birbirini belirlemez)

    bad = [x for x in cas if not cas_ok(x)]
    if bad:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad)}")

    scope, scope_flags = parse_scope(f, h)
    flags.extend(scope_flags)

    limit = simple_limit(sub, h, scope)
    if limit is None:
        flags.append("sinir degeri yapilandirilmadi (g/f/h sutunu karmasik)")
    if f:
        flags.append("urun tipi kosulu var (f)")
    if h:
        flags.append("diger kosul var (h)")
    if i:
        flags.append("etiket uyarisi var (i)")

    rule = {
        "rule_id": f"EU-{annex}-{e['ref']}",
        "jurisdiction": "EU",
        "annex": annex,
        "entry": e["ref"],
        "rule_type": "restriction",
        "substance": substance,
        "scope": scope,
    }
    if limit:
        rule["limits"] = [limit]
    # v1.4 (H5): dort anahtar HER ZAMAN; bos sutun ""
    rule["raw_columns"] = raw_columns(f, g, h, i)
    rule.update({
        "dates": {"applies_from": applies_from, "placing_prohibited_from": None,
                  "availability_prohibited_from": None},
        "source": {
            "file": SOURCE.name,
            "identifier": IDENTIFIER,
            "location": f"Annex {annex}, reference number {e['ref']}",
            "introduced_by": introduced_by,
            "verbatim": " | ".join([e["ref"], b, c, d, ecol, f, g, h, i]),
        },
        "status": "draft",
        "verified_by": None,
        "verified_date": None,
        "notes": f"Otomatik aktarım ({SCRIPT})."
                 + ("" if applies_from else " applies_from: değişiklik tüzüğünün uygulama tarihi kontrol edilecek.")
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    })
    return rule, flags


def amendment_list(soup):
    text = soup.get_text(" ")
    names = {}
    pattern = r"►(M\d+)\s+((?:Commission\s+)?(?:Implementing\s+)?Regulation\s+\(E[UC]\)\s+(?:No\s+)?\d+/\d+)"
    for m in re.finditer(pattern, text, re.I):
        name = re.sub(r"\s+", " ", m.group(2))
        names.setdefault(m.group(1), name[0] + name[1:].lower().replace("(eu)", "(EU)").replace("(ec)", "(EC)")
                         .replace("regulation", "Regulation").replace("commission", "Commission").replace(" no ", " No "))
    return names


def compare(manual, auto):
    diffs = []
    if sorted(manual["substance"]["cas"]) != sorted(auto["substance"]["cas"]):
        diffs.append(f"cas: elle {manual['substance']['cas']} / otomatik {auto['substance']['cas']}")
    m_lim = sorted(l["max_percent"] for l in manual.get("limits", []))
    a_lim = sorted(l["max_percent"] for l in auto.get("limits", []))
    if a_lim and m_lim != a_lim:
        diffs.append(f"max_percent: elle {m_lim} / otomatik {a_lim}")
    if not a_lim:
        diffs.append(f"otomatik sınır çıkarılamadı (elle: {m_lim})")
    return diffs


def main():
    if not SOURCE.exists():
        sys.exit(f"HATA: {SOURCE} bulunamadi. Betigi proje klasorunden calistirin.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    soup = BeautifulSoup(SOURCE.read_text(encoding="utf-8"), "lxml")
    names = amendment_list(soup)
    for annex in ("V", "VI"):
        entries = read_entries(annex_table(soup, annex))
        written, kept, skipped, flagged, structured, comparisons = 0, 0, [], [], 0, []
        guard = Guard(f"import_eu_annex_v_vi.py {annex}")
        for e in entries:
            rule, flags = build_rule(annex, e, names)
            if rule is None:
                skipped.append(e["ref"])
                continue
            path = OUT_DIR / f"{rule['rule_id']}.json"
            set_nano_scope(rule)  # v1.2: scope dogdugu yerde tam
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
            if flags:
                flagged.append((rule["rule_id"], rule["substance"]["name"], flags))
        guard.finish()

        report = Path(f"docs/import-reports/eu-annex-{annex.lower()}.md")
        lines = [f"# AB Ek {annex} otomatik aktarım raporu", "",
                 f"- Program: {VERSION}", f"- Kaynak: `{SOURCE.name}`",
                 f"- Okunan referans numarası: **{len(entries)}**",
                 f"- Kaldırılmış/boş (dosya üretilmedi): **{len(skipped)}** {', '.join(skipped)}",
                 f"- Yazılan dosya: **{written}**  |  Sınırı sayıya çevrilen: **{structured}**",
                 f"- Elle yazılmış olduğu için korunan: **{kept}**",
                 f"- Elle kontrol listesinde: **{len(flagged)}**", "",
                 "## Elle yazılmış kurallarla karşılaştırma", ""]
        lines += [f"- {rid}: " + ("AYNI ✅" if not d else "FARK ❗ " + " | ".join(d)) for rid, d in comparisons] or ["- yok"]
        lines += ["", "## Elle kontrol edilecek satırlar", "", "| Kural | Madde | Neden |", "|---|---|---|"]
        for rid, name, flags in flagged:
            short = (name[:60] + "…") if len(name) > 60 else name
            lines.append(f"| {rid} | {short.replace('|', '/')} | {'; '.join(flags)} |")
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")

        print(f"--- Ek {annex} ---")
        print(f"Okunan referans numarasi : {len(entries)}")
        print(f"Kaldirilmis/bos          : {len(skipped)}")
        print(f"Yazilan dosya            : {written}  (siniri sayiya cevrilen: {structured})")
        print(f"Korunan (elle yazilmis)  : {kept}")
        print(f"Elle kontrol listesinde  : {len(flagged)}")
        for rid, d in comparisons:
            print(f"Karsilastirma {rid}: " + ("AYNI" if not d else "FARK -> " + " | ".join(d)))
        print(f"Rapor: {report}")


if __name__ == "__main__":
    main()