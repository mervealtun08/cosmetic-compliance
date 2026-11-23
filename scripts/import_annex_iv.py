"""
Ek IV (izin verilen boyar maddeler) tablosunu hem AB (EUR-Lex HTML) hem TR (Word) kaynagindan
okuyup rules/eu/EU-IV-<no>.json ve rules/tr/TR-IV-<no>.json uretir.

Ek IV'te urun tipi sutunu (g) birkac standart ifadeden olusur; bunlar kapali sozluge cevrilir:
  bos                                   -> product_types: ["all"]
  Rinse-off products / Durulanan urunler -> product_types: ["rinse_off_products"]
  ...mucous membranes / Mukoz membrana... -> excluded_product_types: ["mucous_membrane_products"]
  ...eye products / Goz urunlerinde...    -> excluded_product_types: ["eye_products"]
Taninmayan ifadeler raw_columns'ta kalir ve elle kontrol listesine duser.
Elle yazilmis kural dosyalarina DOKUNMAZ, yalnizca karsilastirir.

Calistirma:  py scripts/import_annex_iv.py
"""
import json
import re
import sys
import warnings
from pathlib import Path

try:
    import docx
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
except ImportError:
    sys.exit("HATA: paketler eksik:  py -m pip install python-docx beautifulsoup4 lxml")

EU_SOURCE = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html")
TR_SOURCE = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
TR_TABLES = range(204, 224)          # Word dosyasinda Ek IV tablolari
VERSION = "import_annex_iv.py v0.1"

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
CI_RE = re.compile(r"\b(\d{5})\b")
REF_RE = re.compile(r"^(\d+[a-z]?)\b")
ANNOT_RE = re.compile(r"\((Ek satır|Değişik satır|Mülga satır|Mülga)\s*:\s*RG-(\d{1,2})/(\d{1,2})/(\d{4})-(\d+)\)")
MARKER_RE = re.compile(r"▼\s*(B|M\d+)")
PERCENT_RE = re.compile(r"%\s*(\d+(?:,\d+)?)|(\d+(?:,\d+)?)\s*%")

COLOURS = {
    "green": "green", "yeşil": "green", "yellow": "yellow", "sarı": "yellow",
    "orange": "orange", "turuncu": "orange", "red": "red", "kırmızı": "red",
    "blue": "blue", "mavi": "blue", "violet": "violet", "mor": "violet", "menekşe": "violet",
    "brown": "brown", "kahverengi": "brown", "black": "black", "siyah": "black",
    "white": "white", "beyaz": "white",
}
SCOPE_PHRASES = [
    (re.compile(r"^rinse-off products\.?$|^durulanan ürünler\.?$", re.I), "only", "rinse_off_products"),
    (re.compile(r"mucous membrane|mukoz membran", re.I), "exclude", "mucous_membrane_products"),
    (re.compile(r"eye products|göz ürün", re.I), "exclude", "eye_products"),
]


def clean(text):
    text = text.replace("\xad", "").replace("\xa0", " ")
    text = re.sub(r"[►◄]\s*C\d*\s*|◄", "", text)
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


# ---------- kaynak okuma ----------

def eu_rows():
    soup = BeautifulSoup(EU_SOURCE.read_text(encoding="utf-8"), "lxml")
    heading = soup.find(string=re.compile(r"^\s*ANNEX IV\s*$"))
    table = next(t for t in heading.find_all_next("table")
                 if any(len(tr.find_all(["td", "th"])) == 10 for tr in t.find_all("tr")))
    text = soup.get_text(" ")
    names = {}
    for m in re.finditer(r"►(M\d+)\s+((?:Commission\s+)?Regulation\s+\(E[UC]\)\s+(?:No\s+)?\d+/\d+)", text, re.I):
        names.setdefault(m.group(1), re.sub(r"\s+", " ", m.group(2)).title().replace("(Eu)", "(EU)").replace("(Ec)", "(EC)"))
    marker = "B"
    for tr in table.find_all("tr"):
        tds = [clean(td.get_text(" ", strip=True)) for td in tr.find_all(["td", "th"])]
        if len(tds) == 1:
            m = MARKER_RE.search(tds[0])
            marker = m.group(1) if m else marker
            continue
        if len(tds) == 10 and REF_RE.match(tds[0]):
            yield tds, marker, names


def tr_rows():
    document = docx.Document(str(TR_SOURCE))
    for t in TR_TABLES:
        for row in document.tables[t].rows:
            out, prev = [], None
            for c in row.cells:
                if c._tc is prev:
                    continue
                prev = c._tc
                out.append(clean(c.text))
            if len(out) == 10:
                yield out


def merge(rows):
    """Ayni referans numarasina ait ardisik satirlari birlestirir."""
    entries, order, current = {}, [], None
    for item in rows:
        cells = item[0] if isinstance(item, tuple) else item
        m = REF_RE.match(cells[0])
        if m:
            ref = m.group(1)
            if ref not in entries:
                entries[ref] = {"ref": ref, "ref_raw": cells[0], "cols": [[] for _ in range(10)],
                                "marker": item[1] if isinstance(item, tuple) else None}
                order.append(ref)
            current = entries[ref]
        elif current is None or any(cells[0].startswith(x) for x in ("a", "Referans", "Reference")):
            continue
        for i, text in enumerate(cells):
            if text and text not in current["cols"][i]:
                current["cols"][i].append(text)
    return [entries[r] for r in order]


# ---------- kural uretme ----------

def build(jur, e, names=None):
    a, b, c, d, ecol, f, g, h, i, j = (" ".join(x) for x in e["cols"])
    if re.match(r"^(Moved or deleted|Mülga)", b, re.I) or not (b or c):
        return None, ["kaldirilmis/bos"]
    flags = []
    if jur == "EU":
        src_file, ident = EU_SOURCE.name, "CELEX 02009R1223-20260518"
        if e["marker"] == "B":
            applies_from, introduced_by = "2013-07-11", "Regulation (EC) No 1223/2009 (B, asıl metin)"
        else:
            applies_from = None
            introduced_by = f"{names.get(e['marker'], 'değişiklik')} ({e['marker']})"
        location = f"Annex IV, reference number {e['ref']}"
    else:
        src_file, ident = TR_SOURCE.name, "RG 08.05.2023/32184 mük. + RG 05.03.2024/32480"
        annot = ANNOT_RE.search(e["ref_raw"])
        if annot:
            kind, day, month, year, rg = annot.groups()
            if kind.startswith("Mülga"):
                return None, ["mulga"]
            applies_from = f"{year}-{int(month):02d}-{int(day):02d}"
            introduced_by = f"RG {int(day):02d}.{int(month):02d}.{year}/{rg} ({kind})"
        else:
            applies_from, introduced_by = "2023-11-08", "RG 08.05.2023/32184 mük. (asıl metin)"
        location = f"Ek IV, referans numarası {e['ref']}"

    cis = CI_RE.findall(c)
    substance = {"name": b, "inci": None, "cas": nums(CAS_RE, d), "ec": nums(EC_RE, ecol)}
    if cis:
        substance["colour_index"] = cis[0]
        if len(set(cis)) > 1:
            flags.append(f"birden fazla CI numarasi: {', '.join(dict.fromkeys(cis))}")
    else:
        substance["inci"] = [c] if c else None
        flags.append("CI numarasi yok (c sutununda ad var)")
    colour = COLOURS.get(re.sub(r"\s+", "", f).lower().rstrip("."))
    if colour:
        substance["colour"] = colour
    elif f:
        flags.append(f"renk taninmadi: '{f}'")
    bad = [x for x in substance["cas"] if not cas_ok(x)]
    if bad:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad)}")

    scope = {"product_types": ["all"]}
    for part in [p for p in re.split(r"(?<=\.)\s+", g) if p] if g else []:
        for rx, kind, value in SCOPE_PHRASES:
            if rx.search(part):
                if kind == "only":
                    scope["product_types"] = [value]
                else:
                    scope.setdefault("excluded_product_types", []).append(value)
                break
        else:
            flags.append(f"urun tipi ifadesi taninmadi: '{part[:60]}'")

    rule = {"rule_id": f"{jur}-IV-{e['ref']}", "jurisdiction": jur, "annex": "IV", "entry": e["ref"],
            "rule_type": "permitted_with_conditions", "substance": substance, "scope": scope}
    if h:
        found = PERCENT_RE.findall(h)
        if len(found) == 1 and len(h) < 15:
            val = found[0][0] or found[0][1]
            rule["limits"] = [{"applies_to": "all", "max_percent": float(val.replace(",", ".")),
                               "basis": "as_is", "concentration_in": "ready_for_use_preparation"}]
        else:
            flags.append("sinir degeri yapilandirilmadi (h)")
    if i:
        flags.append("diger kosul var (i)")
    if j:
        flags.append("etiket uyarisi var (j)")
    rule["raw_columns"] = {k: v for k, v in (("product_type_body_parts", g), ("max_concentration", h),
                                              ("other", i), ("label_warnings", j)) if v}
    rule.update({
        "dates": {"applies_from": applies_from, "placing_prohibited_from": None,
                  "availability_prohibited_from": None},
        "source": {"file": src_file, "identifier": ident, "location": location,
                   "introduced_by": introduced_by,
                   "verbatim": " | ".join([e["ref_raw"], b, c, d, ecol, f, g, h, i, j])},
        "status": "draft", "verified_by": None, "verified_date": None,
        "notes": f"Otomatik aktarım ({VERSION})."
                 + ("" if applies_from else " applies_from: değişiklik tüzüğünün uygulama tarihi kontrol edilecek.")
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    })
    return rule, flags


def compare(manual, auto):
    diffs = []
    for key in ("colour_index",):
        if manual["substance"].get(key) != auto["substance"].get(key):
            diffs.append(f"{key}: elle {manual['substance'].get(key)} / otomatik {auto['substance'].get(key)}")
    if manual["scope"] != auto["scope"]:
        diffs.append(f"scope: elle {manual['scope']} / otomatik {auto['scope']}")
    return diffs


def run(jur, entries, names=None):
    out_dir = Path("rules") / jur.lower()
    written, kept, skipped, flagged, comparisons = 0, 0, [], [], []
    for e in entries:
        rule, flags = build(jur, e, names)
        if rule is None:
            skipped.append(e["ref"])
            continue
        path = out_dir / f"{rule['rule_id']}.json"
        if path.exists():
            manual = json.loads(path.read_text(encoding="utf-8"))
            if "Otomatik aktarım" not in manual.get("notes", ""):
                kept += 1
                comparisons.append((rule["rule_id"], compare(manual, rule)))
                continue
        path.write_text(json.dumps(rule, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written += 1
        if flags:
            flagged.append((rule["rule_id"], rule["substance"]["name"], flags))
    report = Path(f"docs/import-reports/{jur.lower()}-annex-iv.md")
    lines = [f"# {jur} Ek IV otomatik aktarım raporu", "", f"- Program: {VERSION}",
             f"- Okunan referans numarası: **{len(entries)}**",
             f"- Kaldırılmış/boş: **{len(skipped)}** {', '.join(skipped)}",
             f"- Yazılan dosya: **{written}**  |  Korunan (elle yazılmış): **{kept}**",
             f"- Elle kontrol listesinde: **{len(flagged)}**", "", "## Elle yazılmış kurallarla karşılaştırma", ""]
    lines += [f"- {rid}: " + ("AYNI ✅" if not d else "FARK ❗ " + " | ".join(d)) for rid, d in comparisons] or ["- yok"]
    lines += ["", "## Elle kontrol edilecek satırlar", "", "| Kural | Madde | Neden |", "|---|---|---|"]
    lines += [f"| {rid} | {n[:60].replace('|', '/')} | {'; '.join(fl).replace('|', '/')} |" for rid, n, fl in flagged]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"--- {jur} Ek IV ---")
    print(f"Okunan referans numarasi : {len(entries)}")
    print(f"Kaldirilmis/bos          : {len(skipped)}")
    print(f"Yazilan dosya            : {written}")
    print(f"Korunan (elle yazilmis)  : {kept}")
    print(f"Elle kontrol listesinde  : {len(flagged)}")
    for rid, d in comparisons:
        print(f"Karsilastirma {rid}: " + ("AYNI" if not d else "FARK -> " + " | ".join(d)))
    print(f"Rapor: {report}")


def main():
    for p in (EU_SOURCE, TR_SOURCE):
        if not p.exists():
            sys.exit(f"HATA: {p} bulunamadi. Betigi proje klasorunden calistirin.")
    eu_list = list(eu_rows())
    names = eu_list[0][2] if eu_list else {}
    run("EU", merge([(r, m) for r, m, _ in eu_list]), names)
    run("TR", merge(list(tr_rows())))


if __name__ == "__main__":
    main()
