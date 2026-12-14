"""
TR Kozmetik Urunler Yonetmeligi Ek II'yi (yasakli maddeler) Word dosyasindan okuyup
her satir icin rules/tr/TR-II-<no>.json kural dosyasi uretir.

- Elle yazilmis bir dosya zaten varsa ONU DEGISTIRMEZ; sadece otomatik sonucla karsilastirir.
- Elle kontrol edilmesi gereken satirlari docs/import-reports/tr-annex-ii.md raporuna yazar.

Calistirma (proje klasorundeyken):  py scripts/import_tr_annex_ii.py
"""
import json
import re
from docx_text import cell_text, paragraph_text
import sys
from pathlib import Path

from nanomaterial import set_nano_scope
from rule_protection import is_protected
from substance_group import set_group_fields

try:
    import docx
except ImportError:
    sys.exit("HATA: python-docx paketi kurulu degil. Once su komutu calistirin:\n"
             "  py -m pip install python-docx")

try:
    from scope_parser import parse_scope
except ImportError:
    from scripts.scope_parser import parse_scope

SOURCE = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
OUT_DIR = Path("rules/tr")
REPORT = Path("docs/import-reports/tr-annex-ii.md")
IDENTIFIER = "RG 08.05.2023/32184 mük. + RG 05.03.2024/32480"
SCRIPT = "import_tr_annex_ii.py"  # G4.1: notlarda yalniz betik adi; surum provenance.version'da
from pipeline_version import PIPELINE_VERSION  # noqa: E402
VERSION = f"{SCRIPT} (zincir {PIPELINE_VERSION})"  # yalniz raporlarda

ANNEX_II_TABLES = (0, 1)

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
REF_RE = re.compile(r"^(\d+[a-z]?)\b\s*(.*)$")
ANNOT_RE = re.compile(r"\((Ek satır|Değişik satır|Mülga)\s*:\s*RG-(\d{1,2})/(\d{1,2})/(\d{4})-(\d+)\)")
FOOTNOTE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")

REVIEW_WORDS = {
    "istisna/kosul": re.compile(r"hariç|istisna|koşuluyla|koşulu ile|aşağıdaki|dışında", re.I),
    "sinir degeri": re.compile(r"ppm|%|mg/kg", re.I),
    "kullanim baglami": re.compile(r"kullanıldığında|olarak kullanıl", re.I),
}
INDEX_NO_RE = re.compile(r"\b\d{3}-\d{3}-\d{2}-[\dX]\b")
MARKER_RE = re.compile(r"\[\d+\]|[—–-]")


def clean(text):
    return re.sub(r"\s+", " ", text.replace("\t", " ")).strip()


def row_cells(row):
    """Birlestirilmis hucreleri tek sayarak satirdaki hucre metinlerini dondurur."""
    out, prev = [], None
    for c in row.cells:
        if c._tc is prev:
            continue
        prev = c._tc
        out.append(clean(cell_text(c)))
    return out


def split_cells(cells):
    """Hucreleri (no, ad, cas, ec) dortlusune cevirir. Sondaki bos hucre kaymasini onler."""
    trimmed = list(cells)
    while len(trimmed) > 4 and trimmed[-1] == "":
        trimmed.pop()
    if len(trimmed) == 4:
        return trimmed, False
    if len(trimmed) > 4:
        return [trimmed[0], " ".join(trimmed[1:-2]), trimmed[-2], trimmed[-1]], True
    return (trimmed + ["", "", "", ""])[:4], True


def norm_numbers(regex, text):
    return [re.sub(r"\s+", "", m) for m in regex.findall(text)]


def cas_ok(cas):
    a, b, c = cas.split("-")
    digits = (a + b)[::-1]
    return sum((i + 1) * int(d) for i, d in enumerate(digits)) % 10 == int(c)


def read_entries(document):
    """Ek II tablolarini okuyup her referans numarasi icin bir kayit dondurur."""
    entries, order, current = {}, [], None
    for t_index in ANNEX_II_TABLES:
        for row in document.tables[t_index].rows:
            cells, irregular = split_cells(row_cells(row))
            ref_cell, name, cas_raw, ec_raw = cells
            m = REF_RE.match(ref_cell)
            if m:
                ref = m.group(1)
                if ref in entries:
                    current = entries[ref]
                    current["merged_rows"] = True
                else:
                    current = {"ref": ref, "ref_raw": ref_cell, "name": [], "cas_raw": [],
                               "ec_raw": [], "irregular": False, "merged_rows": False}
                    entries[ref] = current
                    order.append(ref)
            elif ref_cell == "" and current is not None and (name or cas_raw or ec_raw):
                pass
            else:
                continue
            if name:
                current["name"].append(name)
            if cas_raw:
                current["cas_raw"].append(cas_raw)
            if ec_raw:
                current["ec_raw"].append(ec_raw)
            current["irregular"] = current["irregular"] or irregular
    return [entries[r] for r in order]


def build_rule(e):
    raw_name = " ".join(e["name"])
    name = re.sub(r"\s+", " ", FOOTNOTE_RE.sub("", raw_name)).strip()
    cas_raw = " ".join(e["cas_raw"])
    ec_raw = " ".join(e["ec_raw"])
    cas = norm_numbers(CAS_RE, cas_raw)
    ec = norm_numbers(EC_RE, ec_raw)

    flags = []
    annot = ANNOT_RE.search(e["ref_raw"])
    if annot:
        kind, day, month, year, rg_no = annot.groups()
        applies_from = f"{year}-{int(month):02d}-{int(day):02d}"
        introduced_by = f"RG {int(day):02d}.{int(month):02d}.{year}/{rg_no} ({kind})"
        if kind == "Mülga":
            flags.append("mulga (yururlukten kaldirilmis) satir")
    else:
        applies_from = "2023-11-08"
        introduced_by = "RG 08.05.2023/32184 mük. (asıl metin)"
        if "(" in e["ref_raw"]:
            flags.append(f"taninmayan referans notu: {e['ref_raw']}")

    scope, scope_flags = parse_scope(name, is_annex_ii=True)
    flags.extend(scope_flags)

    for label, rx in REVIEW_WORDS.items():
        if label == "kullanim baglami" and scope["product_types"] != ["all"] and not re.search("koku", name, re.I):
            continue
        if rx.search(name):
            flags.append(label)
    if e["irregular"]:
        flags.append("Word tablosunda bozuk hucre duzeni (ad sirasi kontrol edilmeli)")
    if e["merged_rows"]:
        flags.append("ayni referans numarasi birden fazla satirda")
    bad_cas = [c for c in cas if not cas_ok(c)]
    if bad_cas:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad_cas)}")
    if not cas and not ec and EC_RE.fullmatch(cas_raw.strip() or "x") and CAS_RE.fullmatch(ec_raw.strip() or "x"):
        flags.append(f"CAS ve EC sutunlari yer degistirmis olabilir: CAS='{cas_raw}', EC='{ec_raw}'")
    else:
        leftover = MARKER_RE.sub("", CAS_RE.sub("", cas_raw))
        if re.search(r"\d", leftover):
            flags.append(f"CAS sutununda taninmayan ifade: '{leftover.strip()}'")
        index_nos = INDEX_NO_RE.findall(ec_raw)
        if index_nos:
            flags.append(f"EC sutununda CLP indeks numarasi var (EC degil): {', '.join(index_nos)}")
        leftover_ec = MARKER_RE.sub("", EC_RE.sub("", INDEX_NO_RE.sub("", ec_raw)))
        if re.search(r"\d|[’']", leftover_ec):
            flags.append(f"EC sutununda taninmayan ifade: '{leftover_ec.strip()}'")

    substance = {"name": name, "inci": None, "cas": cas, "ec": ec}
    set_group_fields(substance, "TR")  # is_group adin metninden, matching tanimlayicidan (birbirini belirlemez)

    rule = {
        "rule_id": f"TR-II-{e['ref']}",
        "jurisdiction": "TR",
        "annex": "II",
        "entry": e["ref"],
        "rule_type": "prohibition",
        "substance": substance,
        "scope": scope,
        "dates": {
            "applies_from": applies_from,
            "placing_prohibited_from": None,
            "availability_prohibited_from": None,
        },
        "source": {
            "file": SOURCE.name,
            "identifier": IDENTIFIER,
            "location": f"Ek II, referans numarası {e['ref']}",
            "introduced_by": introduced_by,
            "verbatim": f"{e['ref_raw']} | {raw_name} | {cas_raw} | {ec_raw}",
        },
        "status": "draft",
        "verified_by": None,
        "verified_date": None,
        "notes": f"Otomatik aktarım ({SCRIPT})."
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    }
    return rule, flags


def compare(manual, auto):
    diffs = []
    for key in ("cas", "ec"):
        if sorted(manual["substance"].get(key, [])) != sorted(auto["substance"].get(key, [])):
            diffs.append(f"{key}: elle {manual['substance'].get(key)} / otomatik {auto['substance'].get(key)}")
    if manual["dates"]["applies_from"] != auto["dates"]["applies_from"]:
        diffs.append(f"applies_from: elle {manual['dates']['applies_from']} / otomatik {auto['dates']['applies_from']}")
    return diffs


def main():
    if not SOURCE.exists():
        sys.exit(f"HATA: {SOURCE} bulunamadi. Betigi proje klasorunden calistirin.")
    document = docx.Document(str(SOURCE))
    entries = read_entries(document)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    written, kept, flagged, comparisons = 0, 0, [], []
    for e in entries:
        rule, flags = build_rule(e)
        path = OUT_DIR / f"{rule['rule_id']}.json"
        set_nano_scope(rule)  # v1.2: scope dogdugu yerde tam (Ek II: daima true)
        if path.exists():
            manual = json.loads(path.read_text(encoding="utf-8"))
            if is_protected(manual):
                kept += 1
                comparisons.append((rule["rule_id"], compare(manual, rule)))
                continue
        path.write_text(json.dumps(rule, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written += 1
        if flags:
            flagged.append((rule["rule_id"], rule["substance"]["name"], flags))

    groups = sum(1 for e in entries if not norm_numbers(CAS_RE, " ".join(e["cas_raw"])))
    lines = [
        "# TR Ek II otomatik aktarım raporu", "",
        f"- Program: {VERSION}",
        f"- Kaynak: `{SOURCE.name}`",
        f"- Okunan referans numarası: **{len(entries)}**",
        f"- Yazılan/güncellenen dosya: **{written}**",
        f"- Elle yazılmış olduğu için korunan dosya: **{kept}**",
        f"- CAS numarası olmayan satır: **{groups}**",
        f"- Elle kontrol listesine düşen satır: **{len(flagged)}**", "",
        "## Elle yazılmış kurallarla karşılaştırma", "",
    ]
    if comparisons:
        for rid, diffs in comparisons:
            lines.append(f"- {rid}: " + ("AYNI ✅" if not diffs else "FARK ❗ " + " | ".join(diffs)))
    else:
        lines.append("- Elle yazılmış Ek II kuralı bulunamadı.")
    lines += ["", "## Elle kontrol edilecek satırlar", "",
              "| Kural | Madde | Neden |", "|---|---|---|"]
    for rid, name, flags in flagged:
        short = (name[:70] + "…") if len(name) > 70 else name
        lines.append(f"| {rid} | {short.replace('|', '/')} | {'; '.join(flags).replace('|', '/')} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Okunan referans numarasi : {len(entries)}")
    print(f"Yazilan dosya            : {written}")
    print(f"Korunan (elle yazilmis)  : {kept}")
    print(f"Elle kontrol listesinde  : {len(flagged)}")
    for rid, diffs in comparisons:
        print(f"Karsilastirma {rid}: " + ("AYNI" if not diffs else "FARK -> " + " | ".join(diffs)))
    print(f"Rapor: {REPORT}")


if __name__ == "__main__":
    main()