"""
AB 1223/2009 konsolide metninin Ek II'sini (yasakli maddeler) PDF'ten okuyup
her satir icin rules/eu/EU-II-<no>.json kural dosyasi uretir.

- Elle yazilmis bir dosya zaten varsa ONU DEGISTIRMEZ; sadece otomatik sonucla karsilastirir.
- Elle kontrol edilmesi gereken satirlari docs/import-reports/eu-annex-ii.md raporuna yazar.
- AB-TR eslestirmesi ayri bir programla (compare_annex_ii.py) yapilir.

Calistirma (proje klasorundeyken):  py scripts/import_eu_annex_ii.py
"""
import json
import re
import sys
from pathlib import Path

from nanomaterial import set_nano_scope
from rule_protection import is_protected
from amendments import default_index, introduced_by as amendment_introduced_by
from substance_group import set_group_fields

try:
    import pdfplumber
except ImportError:
    sys.exit("HATA: pdfplumber paketi kurulu degil. Once su komutu calistirin:\n"
             "  py -m pip install pdfplumber")

try:
    from scope_parser import parse_scope
except ImportError:
    from scripts.scope_parser import parse_scope

SOURCE = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.pdf")
OUT_DIR = Path("rules/eu")
REPORT = Path("docs/import-reports/eu-annex-ii.md")
IDENTIFIER = "CELEX 02009R1223-20260518"
SCRIPT = "import_eu_annex_ii.py"  # G4.1: notlarda yalniz betik adi; surum provenance.version'da
from pipeline_version import PIPELINE_VERSION  # noqa: E402
VERSION = f"{SCRIPT} (zincir {PIPELINE_VERSION})"  # yalniz raporlarda

# Ek II'nin PDF'teki sayfa araligi (1'den baslayarak). docs/inventory.md'deki tabloya bakin.
FIRST_PAGE, LAST_PAGE = 35, 139

# Sutunlarin sayfadaki yatay konumu (punto cinsinden x koordinati)
NAME_X, CAS_X, EC_X = 165, 345, 402

CAS_RE = re.compile(r"\b\d{2,7}\s*-\s*\d{2}\s*-\s*\d\b")
EC_RE = re.compile(r"\b\d{3}\s*-\s*\d{3}\s*-\s*\d\b")
REF_RE = re.compile(r"^(\d+[a-z]?)\.?$")
MARKER_RE = re.compile(r"^▼(B|M\d+|C\d+|A\d+)$")
CORR_RE = re.compile(r"^[►◄]C?\d*$|^◄$|^►C\d+$")
NOISE_RE = re.compile(r"\[\d+\]|[—–\-/,;]")

REVIEW_WORDS = {
    "istisna/kosul": re.compile(r"except|with the exception|provided|unless|other than|subject to", re.I),
    "sinir degeri": re.compile(r"ppm|%|mg/kg", re.I),
    "kullanim baglami": re.compile(r"when used|used as", re.I),
}


def amendment_names(pdf):
    """PDF'in ilk sayfalarindaki degisiklik listesinden M numaralarini adlara cevirir."""
    text = "\n".join((pdf.pages[i].extract_text() or "") for i in range(4))
    names = {}
    for m in re.finditer(r"►(M\d+)\s+((?:Commission )?Regulation \(E[UC]\) (?:No )?\d+/\d+)", text):
        names[m.group(1)] = m.group(2)
    return names


def cas_ok(cas):
    a, b, c = cas.split("-")
    digits = (a + b)[::-1]
    return sum((i + 1) * int(d) for i, d in enumerate(digits)) % 10 == int(c)


def page_lines(page):
    """Sayfadaki kelimeleri satirlara (ayni yukseklik) gruplar."""
    words = page.extract_words(extra_attrs=["size"], keep_blank_chars=False)
    lines = {}
    for w in words:
        lines.setdefault(round(w["top"]), []).append(w)
    for top in sorted(lines):
        yield sorted(lines[top], key=lambda w: w["x0"])


def read_entries(pdf):
    entries, order, current, marker = {}, [], None, "B"
    for pno in range(FIRST_PAGE, LAST_PAGE + 1):
        for line in page_lines(pdf.pages[pno - 1]):
            texts = [w["text"] for w in line]
            if any("02009R1223" in t for t in texts):
                continue
            if len(line) == 1 and MARKER_RE.match(texts[0]):
                code = MARKER_RE.match(texts[0]).group(1)
                if code == "B" or code[0] in "MC":
                    marker = code
                continue
            body = [w for w in line if not (7.0 <= w["size"] < 8.0)]
            if any(7.0 <= w["size"] < 8.0 for w in line) and not any(w["size"] >= 8.0 for w in line):
                continue
            body = [w for w in body if not CORR_RE.match(w["text"]) and not MARKER_RE.match(w["text"])]
            if not body:
                continue
            ref_words = [w for w in body if w["x0"] < NAME_X and w["size"] >= 8.0]
            name_words = [w for w in body if NAME_X <= w["x0"] < CAS_X]
            cas_words = [w for w in body if CAS_X <= w["x0"] < EC_X]
            ec_words = [w for w in body if w["x0"] >= EC_X]
            ref = " ".join(w["text"] for w in ref_words).strip()
            if REF_RE.match(ref):
                ref = REF_RE.match(ref).group(1)
                current = {"ref": ref, "name": [], "cas": [], "ec": [], "marker": marker,
                           "pages": [pno]}
                if ref in entries:
                    current["duplicate"] = True
                entries[ref] = current
                order.append(ref)
            elif ref_words or current is None:
                continue
            elif pno not in current["pages"]:
                current["pages"].append(pno)
            current["name"] += [w["text"] for w in name_words]
            current["cas"] += [w["text"] for w in cas_words]
            current["ec"] += [w["text"] for w in ec_words]
    return [entries[r] for r in dict.fromkeys(order)]


def join_name(tokens):
    text = " ".join(tokens)
    text = text.replace("\xad ", "").replace("\xad", "")
    return re.sub(r"\s+", " ", text).strip()


def html_names():
    """Ayni surumun konsolide HTML'inden Ek II madde adlari {ref: ad}.
    PDF'te alt simge rakamlar yerinden kayiyor ("Alkanes, C , monochloro 10-13"; EU-II-1047'ye komsu
    satirin rakamlari yapisiyor); HTML'de dogru sirada."""
    from enrich_components import eu_grid
    out = {}
    for (annex, ref), rows in eu_grid().items():
        if annex == "II":
            out[ref] = re.sub(r"\s+", " ", " ".join(r["tight"][1] for r in rows if r["tight"][1])).strip()
    return out


HTML_NAMES = {}
NAME_DIFFS = []


def build_rule(e, amendments):
    name = join_name(e["name"])
    html = HTML_NAMES.get(e["ref"])
    if html:
        if re.sub(r"[^a-z]", "", html.lower()) != re.sub(r"[^a-z]", "", name.lower()):
            NAME_DIFFS.append((e["ref"], name, html))
        name = html
    cas_raw = " ".join(e["cas"])
    ec_raw = " ".join(e["ec"])
    cas = [re.sub(r"\s+", "", c) for c in CAS_RE.findall(cas_raw)]
    ec = [re.sub(r"\s+", "", c) for c in EC_RE.findall(ec_raw)]
    flags = []

    deleted = bool(re.match(r"^Moved or deleted", name, re.I))
    if e["marker"] == "B":
        applies_from = "2013-07-11"
        introduced_by = "Regulation (EC) No 1223/2009 (B, asıl metin)"
    else:
        applies_from = None
        introduced_by = amendment_introduced_by(e["marker"], default_index())
        if e["marker"] not in default_index():
            flags.append(f"degisiklik adi bulunamadi: {e['marker']}")

    scope, scope_flags = parse_scope(name, is_annex_ii=True)
    flags.extend(scope_flags)

    for label, rx in REVIEW_WORDS.items():
        if label == "kullanim baglami" and scope["product_types"] != ["all"]:
            continue
        if rx.search(name):
            flags.append(label)
    if e.get("duplicate"):
        flags.append("ayni referans numarasi birden fazla yerde")
    bad = [c for c in cas if not cas_ok(c)]
    if bad:
        flags.append(f"CAS kontrol hanesi hatali: {', '.join(bad)}")
    if re.search(r"\d", NOISE_RE.sub("", CAS_RE.sub("", cas_raw))):
        flags.append(f"CAS sutununda taninmayan ifade: '{cas_raw}'")
    if re.search(r"\d", NOISE_RE.sub("", EC_RE.sub("", ec_raw))):
        flags.append(f"EC sutununda taninmayan ifade: '{ec_raw}'")
    if not name:
        flags.append("madde adi okunamadi")

    substance = {"name": name or "(okunamadi)", "inci": None, "cas": cas, "ec": ec}
    set_group_fields(substance, "EU")  # is_group adin metninden, matching tanimlayicidan (birbirini belirlemez)

    rule = {
        "rule_id": f"EU-II-{e['ref']}",
        "jurisdiction": "EU",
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
            "location": f"Annex II, reference number {e['ref']} (PDF s. {', '.join(map(str, e['pages']))})",
            "introduced_by": introduced_by,
            "verbatim": f"{e['ref']} | {name} | {cas_raw} | {ec_raw}",
        },
        "status": "draft",
        "verified_by": None,
        "verified_date": None,
        "notes": f"Otomatik aktarım ({SCRIPT})."
                 + ("" if applies_from else " applies_from: değişiklik tüzüğünün uygulama tarihi kontrol edilecek.")
                 + (" ELLE KONTROL: " + "; ".join(flags) + "." if flags else ""),
    }
    return rule, flags, deleted


def compare(manual, auto):
    diffs = []
    for key in ("cas", "ec"):
        if sorted(manual["substance"].get(key, [])) != sorted(auto["substance"].get(key, [])):
            diffs.append(f"{key}: elle {manual['substance'].get(key)} / otomatik {auto['substance'].get(key)}")
    return diffs


def main():
    if not SOURCE.exists():
        sys.exit(f"HATA: {SOURCE} bulunamadi. Betigi proje klasorunden calistirin.")
    print("PDF okunuyor, bu islem 1-2 dakika surebilir...")
    with pdfplumber.open(str(SOURCE)) as pdf:
        amendments = amendment_names(pdf)
        entries = read_entries(pdf)
    HTML_NAMES.update(html_names())
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    written, kept, flagged, deleted_list, comparisons = 0, 0, [], [], []
    for e in entries:
        rule, flags, deleted = build_rule(e, amendments)
        path = OUT_DIR / f"{rule['rule_id']}.json"
        if deleted:
            deleted_list.append(rule["rule_id"])
            continue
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

    lines = [
        "# AB Ek II otomatik aktarım raporu", "",
        f"- Program: {VERSION}",
        f"- Kaynak: `{SOURCE.name}` (PDF s. {FIRST_PAGE}-{LAST_PAGE})",
        f"- Okunan referans numarası: **{len(entries)}**",
        f"- 'Moved or deleted' (kaldırılmış) giriş: **{len(deleted_list)}**",
        f"- Yazılan/güncellenen dosya: **{written}**",
        f"- Elle yazılmış olduğu için korunan dosya: **{kept}**",
        f"- Elle kontrol listesine düşen satır: **{len(flagged)}**", "",
        "## Elle yazılmış kurallarla karşılaştırma", "",
    ]
    for rid, diffs in comparisons or [("-", None)]:
        if diffs is None:
            lines.append("- Elle yazılmış Ek II kuralı bulunamadı.")
        else:
            lines.append(f"- {rid}: " + ("AYNI ✅" if not diffs else "FARK ❗ " + " | ".join(diffs)))
    seen_nums = {int(m.group(1)) for e in entries
                 for m in [re.match(r"(\d+)", str(e.get("ref", "")))] if m}
    gaps = [f"EU-II-{n}" for n in range(1, max(seen_nums) + 1) if n not in seen_nums] if seen_nums else []
    lines += ["", "## Kaldırılmış girişler (dosya üretilmedi)", "",
              ", ".join(deleted_list) or "-", "",
              "## Konsolide metinde numarası hiç görünmeyen girişler", "",
              "Konsolide metinde numara yazılmadan silinmiş (yalnızca ▼M ————— işareti kalmış) satırlar. "
              "Dosya üretilmedi.", "",
              ", ".join(gaps) or "-", "",
              "## Elle kontrol edilecek satırlar", "",
              "| Kural | Madde | Neden |", "|---|---|---|"]
    for rid, name, flags in flagged:
        short = (name[:70] + "…") if len(name) > 70 else name
        lines.append(f"| {rid} | {short.replace('|', '/')} | {'; '.join(flags).replace('|', '/')} |")
    lines += ["", "## Madde adı HTML'den alındı: PDF ile harf düzeyinde farklı olanlar", "",
              "Madde adları aynı sürümün konsolide HTML'inden alınır (PDF'te alt simge rakamlar kayıyor). "
              "Aşağıdakilerde PDF metni harf düzeyinde de farklıydı (ör. komşu satırdan kaymış metin).", ""]
    lines += [f"- EU-II-{ref}: PDF “{pdf[:90]}” → HTML “{html[:90]}”" for ref, pdf, html in NAME_DIFFS] or ["Yok."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Okunan referans numarasi : {len(entries)}")
    print(f"Kaldirilmis (deleted)    : {len(deleted_list)}")
    print(f"Yazilan dosya            : {written}")
    print(f"Korunan (elle yazilmis)  : {kept}")
    print(f"Elle kontrol listesinde  : {len(flagged)}")
    for rid, diffs in comparisons:
        print(f"Karsilastirma {rid}: " + ("AYNI" if not diffs else "FARK -> " + " | ".join(diffs)))
    print(f"Rapor: {REPORT}")


if __name__ == "__main__":
    main()