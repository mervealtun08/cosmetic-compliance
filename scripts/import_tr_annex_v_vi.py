"""
TR Kozmetik Urunler Yonetmeligi Ek V (koruyucular) ve Ek VI (UV filtreleri) tablolarini
Word dosyasindan okuyup her referans numarasi icin rules/tr/TR-V-<no>.json ve
rules/tr/TR-VI-<no>.json kural dosyasi uretir.

Duzeltmeler (v0.2):
- TR-V-54 INCI bolunmesi duzeltildi: Word hucreleri ONCE birlestirilip SONRA virgulle ayrilir.
- Madde adindaki dipnot numaralari (orn. "( 10)") temizlenir.
- "% 0,1 (Benzalkonyum klorür olarak)" gibi esdeger bazli limitler desteklenir.
- f ve h sutunlari ortak parse_scope(f, h) ile ayristirilir; f doluyken ASLA ["all"] atanmaz.
- h (other) sutunu doluysa kor `limits` uretilmez.

Calistirma (proje klasorundeyken):  py scripts/import_tr_annex_v_vi.py
"""
import json
import re
from docx_text import cell_text, paragraph_text
import sys
from pathlib import Path

from nanomaterial import nano_only_form, set_nano_scope
from rawcols import add_missing_raw_columns, raw_columns
from rule_protection import Guard, is_protected
from substance_group import set_group_fields
from source_text import split_inci_joiners

try:
    import docx
except ImportError:
    sys.exit("HATA: python-docx paketi kurulu degil:  py -m pip install python-docx")

try:
    from scope_parser import parse_scope
except ImportError:
    from scripts.scope_parser import parse_scope

SOURCE = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
OUT_DIR = Path("rules/tr")
IDENTIFIER = "RG 08.05.2023/32184 mük. + RG 05.03.2024/32480"
SCRIPT = "import_tr_annex_v_vi.py"  # G4.1: notlarda yalniz betik adi; surum provenance.version'da
from pipeline_version import PIPELINE_VERSION  # noqa: E402
VERSION = f"{SCRIPT} (zincir {PIPELINE_VERSION})"  # yalniz raporlarda

ANNEXES = {
    "V": {"tables": range(224, 237), "title": "EK V, İzin Verilen Koruyucuların Listesi"},
    "VI": {"tables": range(237, 239), "title": "EK VI, İzin Verilen UV Filtrelerin Listesi"},
}

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
REF_RE = re.compile(r"^(\d+[a-z]?)\b\s*(.*)$")
ANNOT_RE = re.compile(r"\((Ek satır|Değişik satır|Mülga satır|Mülga)\s*:\s*RG-(\d{1,2})/(\d{1,2})/(\d{4})-(\d+)\)")
PERCENT_RE = re.compile(r"%\s*(\d+(?:,\d+)?)|(\d+(?:,\d+)?)\s*%")
FOOTNOTE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
HEADER_FIRST = re.compile(r"^(Referans|Refera|a$)", re.I)
SUBITEM_RE = re.compile(r"(?:^|\s)\([a-z]\)", re.I)


def clean(text):
    return re.sub(r"\s+", " ", text.replace("\xad", "")).strip()


def row_cells(row):
    out, prev = [], None
    for c in row.cells:
        if c._tc is prev:
            continue
        prev = c._tc
        out.append(clean(cell_text(c)))
    return out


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


def read_entries(document, tables):
    """Her referans numarasi icin a-i sutunlarini toplar. Ayni numarali ardisik satirlar birlestirilir."""
    entries, order, current = {}, [], None
    for t in tables:
        for row in document.tables[t].rows:
            cells = row_cells(row)
            if len(cells) != 9 or HEADER_FIRST.match(cells[0]):
                continue
            m = REF_RE.match(cells[0])
            if m:
                ref = m.group(1)
                if ref not in entries:
                    entries[ref] = {"ref": ref, "ref_raw": cells[0], "cols": [[] for _ in range(9)],
                                    "rows": 0}
                    order.append(ref)
                current = entries[ref]
            elif current is None:
                continue
            current["rows"] += 1
            for i, text in enumerate(cells):
                if text and (not current["cols"][i] or current["cols"][i][-1] != text):
                    current["cols"][i].append(text)
    return [entries[r] for r in order]


def simple_limit(f_text, g_text, h_text, scope):
    """Yalnizca h (other) bosken ve scope tek bir gecerli kategoriye cozulmusken limit uretir."""
    if h_text or SUBITEM_RE.search(f_text) or SUBITEM_RE.search(g_text):
        return None
    ptypes = scope.get("product_types", [])
    if len(ptypes) != 1 or ptypes[0] == "unmapped_scope":
        return None
    g_clean = FOOTNOTE_RE.sub("", g_text).strip()
    found = PERCENT_RE.findall(g_clean)
    if len(found) != 1:
        return None
    rest = PERCENT_RE.sub("", g_clean).strip()
    val = float((found[0][0] or found[0][1]).replace(",", "."))
    applies_to = ptypes[0]

    if rest.lower() in ("", "(asit)", "(asit olarak)", "(acid)", "(as acid)"):
        basis = "as_acid" if ("asit" in rest.lower() or "acid" in rest.lower()) else "as_is"
        return {"applies_to": applies_to, "max_percent": val,
                "basis": basis, "concentration_in": "ready_for_use_preparation"}
    m_equiv = re.fullmatch(r"\((.+?)\s+olarak\)", rest, re.I)
    if m_equiv:
        return {"applies_to": applies_to, "max_percent": val,
                "basis": "as_equivalent", "equivalent_to": m_equiv.group(1).strip(),
                "concentration_in": "ready_for_use_preparation"}
    return None


def build_rule(annex, e):
    a, b, c, d, ecol, f, g, h, i = (" ".join(x) for x in e["cols"])
    cas, ec = numbers(CAS_RE, d), numbers(EC_RE, ecol)
    flags = []

    annot = ANNOT_RE.search(e["ref_raw"])
    if annot:
        kind, day, month, year, rg_no = annot.groups()
        applies_from = f"{year}-{int(month):02d}-{int(day):02d}"
        introduced_by = f"RG {int(day):02d}.{int(month):02d}.{year}/{rg_no} ({kind})"
    else:
        kind = None
        applies_from = "2023-11-08"
        introduced_by = "RG 08.05.2023/32184 mük. (asıl metin)"
    if kind and kind.startswith("Mülga"):
        return None, ["mulga"]
    if not b and not c and not d:
        return None, ["bos satir"]

    # INCI hucrelerini ONCE birlestir, dipnotu ve tirelemeyi duzelt, SONRA virgul ile bol
    inci_joined = FOOTNOTE_RE.sub("", " ".join(e["cols"][2]))
    inci_joined = re.sub(r"-\s+", "-", inci_joined).strip()
    if inci_joined:
        if len(cas) > 1 and "," in inci_joined:
            inci = [x.strip() for x in inci_joined.split(",") if x.strip()]
        else:
            inci = [inci_joined]
    else:
        inci = None

    b_clean = FOOTNOTE_RE.sub("", b)
    b_clean = re.sub(r"(?<=\w)-\s+(?=[\d(])", "-", b_clean).strip()
    inci = [y for x in inci for y in split_inci_joiners(x)] or None if inci else None  # "+"/"," baglac artigi (III-250)
    substance = {"name": b_clean or inci_joined, "inci": inci, "cas": cas, "ec": ec}
    if nano_only_form(substance["name"], c):  # kelime basi: "Allyl nonanoate" / "Isononanoate" nano DEGIL; 'including as nanomaterial' -> form yok (VI-29)
        substance["form"] = "nano"
    set_group_fields(substance, "TR")  # is_group adin metninden, matching tanimlayicidan (birbirini belirlemez)

    bad = [x for x in cas if not cas_ok(x)]
    if bad:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad)}")

    scope, scope_flags = parse_scope(f, h)
    flags.extend(scope_flags)

    limit = simple_limit(f, g, h, scope)
    if limit is None:
        flags.append("sinir degeri yapilandirilmadi (g/f/h sutunu karmasik)")
    if f:
        flags.append("urun tipi kosulu var (f)")
    if h:
        flags.append("diger kosul var (h)")
    if i:
        flags.append("etiket uyarisi var (i)")

    raw = raw_columns(f, g, h, i)  # v1.4 (H5): dort anahtar HER ZAMAN; bos sutun ""
    rule = {
        "rule_id": f"TR-{annex}-{e['ref']}",
        "jurisdiction": "TR",
        "annex": annex,
        "entry": e["ref"],
        "rule_type": "restriction",
        "substance": substance,
        "scope": scope,
    }
    if limit:
        rule["limits"] = [limit]
    rule["raw_columns"] = raw
    rule.update({
        "dates": {"applies_from": applies_from, "placing_prohibited_from": None,
                  "availability_prohibited_from": None},
        "source": {
            "file": SOURCE.name,
            "identifier": IDENTIFIER,
            "location": f"Ek {annex}, referans numarası {e['ref']}",
            "introduced_by": introduced_by,
            "verbatim": " | ".join([a, b, c, d, ecol, f, g, h, i]),
        },
        "status": "draft",
        "verified_by": None,
        "verified_date": None,
        "notes": f"Otomatik aktarım ({SCRIPT})."
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    })
    return rule, flags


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
    document = docx.Document(str(SOURCE))
    for annex, cfg in ANNEXES.items():
        entries = read_entries(document, cfg["tables"])
        written, kept, skipped, flagged, structured, comparisons = 0, 0, [], [], 0, []
        guard = Guard(f"import_tr_annex_v_vi.py {annex}")
        for e in entries:
            rule, flags = build_rule(annex, e)
            if rule is None:
                skipped.append(f"{e['ref']} ({flags[0]})")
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

        report = Path(f"docs/import-reports/tr-annex-{annex.lower()}.md")
        lines = [f"# TR Ek {annex} otomatik aktarım raporu", "",
                 f"- Program: {VERSION}", f"- Kaynak: `{SOURCE.name}` ({cfg['title']})",
                 f"- Okunan referans numarası: **{len(entries)}**",
                 f"- Atlanan (mülga/boş): **{len(skipped)}** {', '.join(skipped)}",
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
        print(f"Atlanan (mulga/bos)      : {len(skipped)}")
        print(f"Yazilan dosya            : {written}  (siniri sayiya cevrilen: {structured})")
        print(f"Korunan (elle yazilmis)  : {kept}")
        print(f"Elle kontrol listesinde  : {len(flagged)}")
        for rid, d in comparisons:
            print(f"Karsilastirma {rid}: " + ("AYNI" if not d else "FARK -> " + " | ".join(d)))
        print(f"Rapor: {report}")


if __name__ == "__main__":
    main()