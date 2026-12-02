"""
AB kural dosyalarinin dates alanini doldurur (iceri aktarmadan SONRA calisir, idempotent).

Kaynaklar:
1. sources/eu_amendment_dates.json  : tuzuk duzeyi tarihler + maddeye ozgu (per_entry) hukumler
2. Konsolide HTML'de satira bagli dipnotlar: "From X ... shall not be placed ...", "may be placed ... until X"
   (madde bazindaki gecis tarihleri; tuzuk duzeyinden onceliklidir)

Kurallar:
- applies_from = satirin guncel metninin uygulandigi ilk gun (introduced_by'daki tuzugun uygulama tarihi).
- placing/availability_prohibited_from = uyumsuz urunun piyasaya arzinin / bulundurulmasinin yasak oldugu ilk gun.
  "until X" -> X+1 (DECISIONS 2026-11-19). Ayri gecis hukmu yoksa null kalir; bu durumda applies_from gecerlidir.
- Yalnizca null alanlar doldurulur. Dolu ve farkli deger ezilmez, raporda "cakisma" olarak listelenir.
- Ice aktaricinin "applies_from: ... kontrol edilecek." cumlesi, tarih dolunca kaynak notuyla degistirilir.

Calistirma:  py scripts/enrich_dates.py
Rapor:       docs/import-reports/dates.md
"""
import json
import re
from docx_text import cell_text, paragraph_text
import warnings
from datetime import date, timedelta
from pathlib import Path

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from amendments import CONSOLIDATED_HTML
from rule_protection import Guard

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

TABLE = Path("sources/eu_amendment_dates.json")
RULES = Path("rules/eu")
REPORT = Path("docs/import-reports/dates.md")
PENDING_NOTE = " applies_from: değişiklik tüzüğünün uygulama tarihi kontrol edilecek."

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
DATE = r"(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})"
ANNEX_HEAD_RE = re.compile(r"^\s*ANNEX (II|III|IV|V|VI)\s*$")
REF_CELL_RE = re.compile(r"^(?:►\s*[MC]\d+\s*)?(\d+[a-z]?)\s*◄?$")
INLINE_AS_FROM_RE = re.compile(r"\b[Aa]s from " + DATE)


def to_iso(d, mo, y, plus=0):
    return (date(int(y), MONTHS[mo], int(d)) + timedelta(days=plus)).isoformat()


def footnote_dates(text):
    """Dipnot metninden (placing, availability) cikarir; tarih yoksa None."""
    t = re.sub(r"\s+", " ", text)
    placing = availability = None
    # "From X ... shall not be placed ... From Y ... shall not be made available"
    for m in re.finditer(r"From " + DATE + r"(.*?)(?=From \d|$)", t):
        d, mo, y, rest = m.groups()
        iso = to_iso(d, mo, y)
        if re.search(r"placed and made available", rest):
            placing = placing or iso
            availability = availability or iso
        elif re.search(r"not be placed|shall be placed", rest):
            placing = placing or iso
        elif re.search(r"made available", rest):
            availability = availability or iso
    # "may be placed on the Union market until X and (...) made available ... until Y"
    m = re.search(r"placed on the Union market until " + DATE, t)
    if m:
        placing = placing or to_iso(*m.groups(), plus=1)
    m = re.search(r"made available on the Union market until " + DATE, t)
    if m:
        availability = availability or to_iso(*m.groups(), plus=1)
    if placing or availability:
        return placing, availability
    return None


def consolidated_footnotes():
    """{(annex, ref): [(dipnot_no, metin), ...]} -- konsolide tablolarda satira bagli dipnotlar."""
    soup = BeautifulSoup(Path(CONSOLIDATED_HTML).read_text(encoding="utf-8"), "lxml")
    notes = {}
    for a in soup.find_all("a", id=re.compile(r"^E\d+$")):
        p = a.find_parent(["p", "dd", "div", "td"])
        if p is not None:
            notes[a["id"]] = (a.get_text(" ", strip=True).strip("() "), p.get_text(" ", strip=True))
    out = {}
    annex = None
    for el in soup.find_all(["p", "tr"]):
        if el.name == "p" and el.find_parent("table") is None:
            m = ANNEX_HEAD_RE.match(el.get_text(" ", strip=True))
            if m:
                annex = m.group(1)
            continue
        if el.name != "tr" or annex is None:
            continue
        tds = el.find_all(["td", "th"])
        if not tds:
            continue
        m = REF_CELL_RE.match(re.sub(r"[\s\xa0]+", " ", tds[0].get_text(" ", strip=True)).strip())
        if m and len(tds) > 1:
            current = (annex, m.group(1))
            out.setdefault(current, [])
        elif not out:
            continue
        else:
            current = list(out)[-1]
        for a in el.find_all("a", href=re.compile(r"^#E\d+$")):
            fid = a["href"][1:]
            if fid in notes and notes[fid] not in out[current]:
                out[current].append(notes[fid])
    return out


def patch_text(text, rule):
    """Dosyanin bicimini koruyarak yalniz dates alanlarini ve bekleyen notu degistirir."""
    def fix_dates(m):
        block = m.group(0)
        for field, value in rule["dates"].items():
            if value is not None:
                block = re.sub(rf'("{field}"\s*:\s*)null', lambda mm: f'{mm.group(1)}"{value}"', block)
        return block

    new = re.sub(r'"dates"\s*:\s*\{[^{}]*\}', fix_dates, text, count=1)
    old_notes = json.loads(text).get("notes", "")
    if old_notes != rule.get("notes", ""):
        new = new.replace(json.dumps(old_notes, ensure_ascii=False)[1:-1],
                          json.dumps(rule["notes"], ensure_ascii=False)[1:-1], 1)
    if json.loads(new) != rule:
        raise SystemExit(f"HATA: {rule['rule_id']} yerinde guncellenemedi")
    return new


def marker_of(introduced_by):
    m = re.search(r"\((M\d+)\)", introduced_by) or re.fullmatch(r"\s*(M\d+)\s*", introduced_by)
    return m.group(1) if m else None


def main():
    table = {t["marker"]: t for t in json.loads(TABLE.read_text(encoding="utf-8"))}
    per_entry = {}
    for t in table.values():
        for p in t["per_entry"]:
            for e in p["entries"]:
                per_entry[(t["marker"], e)] = p
    footnotes = consolidated_footnotes()

    stats = {"filled": 0, "unchanged": 0, "footnote": 0, "per_entry": 0, "blocked": 0}
    conflicts, missing, inline = [], [], []
    guard = Guard("enrich_dates.py")  # korunan dosya: null tarih doldurma engellenir ve raporlanir
    by_marker = {}
    for path in sorted(RULES.glob("EU-*.json")):
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        if rule["source"]["introduced_by"].startswith("Regulation (EC) No 1223/2009"):
            continue
        marker = marker_of(rule["source"]["introduced_by"])
        key = f"{rule['annex']}-{rule['entry']}"
        by_marker.setdefault(marker, 0)
        by_marker[marker] += 1
        if marker not in table:
            missing.append((rule["rule_id"], rule["source"]["introduced_by"]))
            continue
        t = table[marker]
        want = {
            "applies_from": t["applies_from"],
            "placing_prohibited_from": t["placing_prohibited_from"],
            "availability_prohibited_from": t["availability_prohibited_from"],
        }
        basis = [marker]
        pe = per_entry.get((marker, key))
        if pe:
            want["applies_from"] = pe["applies_from"]
            basis.append("maddeye özgü hüküm")
            stats["per_entry"] += 1
        fn_used = []
        for no, ftext in footnotes.get((rule["annex"], rule["entry"]), []):
            fd = footnote_dates(ftext)
            if fd:
                want["placing_prohibited_from"] = fd[0] or want["placing_prohibited_from"]
                want["availability_prohibited_from"] = fd[1] or want["availability_prohibited_from"]
                fn_used.append(no)
        if fn_used:
            basis.append("dipnot " + ", ".join(f"({n})" for n in fn_used))
            stats["footnote"] += 1
        raw = " ".join(str(v) for v in (rule.get("raw_columns") or {}).values())
        if INLINE_AS_FROM_RE.search(raw):
            inline.append((rule["rule_id"], sorted({to_iso(*m.groups()) for m in INLINE_AS_FROM_RE.finditer(raw)})))

        dates, changed = rule["dates"], False
        for field, value in want.items():
            if value is None:
                continue
            if dates.get(field) is None:
                dates[field] = value
                changed = True
            elif dates[field] != value:
                conflicts.append((rule["rule_id"], field, dates[field], value))
        if changed and PENDING_NOTE in rule.get("notes", ""):
            rule["notes"] = rule["notes"].replace(
                PENDING_NOTE, f" Tarihler: {'; '.join(basis)} (sources/eu_amendment_dates.json).")
        if changed and guard.write(path, json.loads(text), rule, patch_text(text, rule)):
            stats["filled"] += 1
        elif changed:
            stats["blocked"] += 1  # korunan dosya: yazma engellendi (rapor: protected-additions.md)
        else:
            stats["unchanged"] += 1

    still_null, with_transition = [], 0
    for path in sorted(RULES.glob("EU-*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if r["dates"]["applies_from"] is None:
            still_null.append(r["rule_id"])
        if r["dates"]["placing_prohibited_from"] or r["dates"]["availability_prohibited_from"]:
            with_transition += 1

    lines = [
        "# Tarih zenginleştirme raporu (AB ve TR)",
        "",
        "## AB kuralları",
        "",
        f"Üreten: `scripts/enrich_dates.py`. Tablo: `sources/eu_amendment_dates.json` ({len(table)} tüzük).",
        "",
        f"- Değişiklik tüzüğüne bağlı AB kuralı: {stats['filled'] + stats['unchanged']}",
        f"- Geçiş tarihi (placing/availability) dolu olan: {with_transition}",
        f"- Maddeye özgü tüzük hükmü uygulanan: {stats['per_entry']}",
        f"- Satır dipnotundan geçiş tarihi alınan: {stats['footnote']}",
        f"- applies_from hâlâ boş: {len(still_null)}",
        "",
        "## Tüzük başına kural sayısı",
        "",
        "| İşaret | Tüzük | Kural | applies_from | placing | availability |",
        "|---|---|---|---|---|---|",
    ]
    for m in sorted(by_marker, key=lambda x: int(x[1:]) if x else 0):
        t = table.get(m, {})
        lines.append(f"| {m} | {t.get('title', '?')} | {by_marker[m]} | {t.get('applies_from')} | "
                     f"{t.get('placing_prohibited_from') or '—'} | {t.get('availability_prohibited_from') or '—'} |")
    lines += ["", "## Çakışmalar (dosyadaki değer korunmuştur)", ""]
    lines += [f"- {r}: {f} dosyada {old}, tablo/dipnot {new}" for r, f, old, new in conflicts] or ["Yok."]
    lines += ["", "## Tabloda bulunamayan işaretler", ""]
    lines += [f"- {r}: {ib}" for r, ib in missing] or ["Yok."]
    lines += ["", "## applies_from hâlâ boş", ""]
    lines += [f"- {r}" for r in still_null] or ["Yok."]
    lines += ["", "## Satır içinde 'As from' tarihi olan kurallar (elle kontrol)", "",
              "Bu tarihler sütun metninin içinde (ör. 'As from 3 September 2017: 0,5 %'); dates alanına aktarılmadı.", ""]
    lines += [f"- {r}: {', '.join(d)}" for r, d in inline] or ["Yok."]
    tr_lines = enrich_tr(guard)
    REPORT.write_text("\n".join(lines + tr_lines) + "\n", encoding="utf-8")
    guard.finish()
    print(f"guncellenen {stats['filled']}, degismeyen {stats['unchanged']}, cakisma {len(conflicts)}, "
          f"bos applies_from {len(still_null)} -> {REPORT}")


# ---------------- TR ----------------

TR_DOCX = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
TR_RULES = Path("rules/tr")
TR_MONTHS = {m: i for i, m in enumerate(
    "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split(), 1)}
TR_DATE = r"(\d{1,2}) (Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık) (\d{4})"
TR_HEAD_RE = re.compile(r"^EK[\s-]*(I|II|III|IV|V|VI|VII|VIII|IX)(?:/[AB])?$", re.I)


def tr_iso(d, mo, y, plus=0):
    return (date(int(y), TR_MONTHS[mo], int(d)) + timedelta(days=plus)).isoformat()


def tr_footnote_dates(text):
    """TR dipnotu: 'X tarihinden itibaren ... piyasaya arz edilemez / piyasada bulundurulamaz'."""
    t = re.sub(r"\s+", " ", text)
    placing = availability = None
    for m in re.finditer(TR_DATE + r" tarihinden itibaren(.*?)(?=\d{1,2} \w+ \d{4} tarihinden itibaren|$)", t):
        d, mo, y, rest = m.groups()
        if "piyasaya arz" in rest:
            placing = placing or tr_iso(d, mo, y)
        if "piyasada bulundur" in rest:
            availability = availability or tr_iso(d, mo, y)
    for m in re.finditer(TR_DATE + r" tarihine kadar(.*?)(?=\d{1,2} \w+ \d{4}|$)", t):
        d, mo, y, rest = m.groups()
        if "piyasaya arz" in rest:
            placing = placing or tr_iso(d, mo, y, plus=1)
        if "piyasada bulundur" in rest:
            availability = availability or tr_iso(d, mo, y, plus=1)
    return (placing, availability) if (placing or availability) else None


def tr_footnotes():
    """{(ek, no): metin} -- Word'de ek tablolarindan sonra gelen, tarih iceren dipnot paragraflari."""
    import docx
    from docx.text.paragraph import Paragraph
    document = docx.Document(str(TR_DOCX))
    annex, out = None, {}
    for el in document.element.body.iterchildren():
        if not el.tag.endswith("}p"):
            continue
        t = paragraph_text(Paragraph(el, document)).strip()
        m = TR_HEAD_RE.match(t)
        if m:
            annex = m.group(1).upper()
            continue
        m = re.match(r"^\((\d+)\)\s*(.*)", t)
        if m and annex and tr_footnote_dates(t):
            out[(annex, m.group(1))] = t
    return out


def enrich_tr(guard):
    notes = tr_footnotes()
    filled, conflicts, used = [], [], {}
    for path in sorted(TR_RULES.glob("TR-*.json")):
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        haystack = " ".join([rule["substance"]["name"], rule["source"]["verbatim"]]
                            + [str(v) for v in (rule.get("raw_columns") or {}).values()])
        refs = [n for (a, n) in notes if a == rule["annex"] and re.search(rf"\(\s*{n}\s*\)", haystack)]
        if not refs:
            continue
        want = {"placing_prohibited_from": None, "availability_prohibited_from": None}
        for n in refs:
            p, a = tr_footnote_dates(notes[(rule["annex"], n)])
            want["placing_prohibited_from"] = want["placing_prohibited_from"] or p
            want["availability_prohibited_from"] = want["availability_prohibited_from"] or a
            used.setdefault((rule["annex"], n), []).append(rule["rule_id"])
        changed = False
        for field, value in want.items():
            if value is None:
                continue
            if rule["dates"].get(field) is None:
                rule["dates"][field] = value
                changed = True
            elif rule["dates"][field] != value:
                conflicts.append((rule["rule_id"], field, rule["dates"][field], value))
        if changed and guard.write(path, json.loads(text), rule, patch_text(text, rule)):
            filled.append(rule["rule_id"])
    lines = ["", "# TR kuralları: geçiş tarihleri (Word dipnotları)", "",
             "TR'de applies_from içe aktarıcıda üretilir (asıl metin 2023-11-08; RG 32480 satırları 2024-03-05, "
             "RG 05.03.2024/32480 Madde 6: 'yayımı tarihinde yürürlüğe girer'). Burada yalnız satıra bağlı "
             "dipnotlardaki piyasaya arz / piyasada bulundurma tarihleri doldurulur.", "",
             f"- Satır dipnotunda geçiş tarihi olan TR kuralı: {sum(len(v) for v in used.values())}", "", "| Ek | Dipnot | Tarihler | Kural sayısı |", "|---|---|---|---|"]
    for (a, n), rules in sorted(used.items(), key=lambda x: (x[0][0], int(x[0][1]))):
        p, av = tr_footnote_dates(notes[(a, n)])
        lines.append(f"| {a} | ({n}) | arz {p or '—'}, bulundurma {av or '—'} | {len(rules)} |")
    lines += ["", "## Çakışmalar (dosyadaki değer korunmuştur)", ""]
    lines += [f"- {r}: {f} dosyada {old}, dipnot {new}" for r, f, old, new in conflicts] or ["Yok."]
    print(f"TR: guncellenen {len(filled)}, cakisma {len(conflicts)}")
    return lines


if __name__ == "__main__":
    main()
