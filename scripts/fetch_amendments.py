"""
AB 1223/2009'u degistiren tuzuklerin (M1..Mn) resmi metinlerini Publications Office
(EUR-Lex veri deposu) uzerinden indirir, sources/raw/amendments/ altina kaydeder ve
sources/manifest.json'a sha256 ile ekler.

Liste konsolide HTML'deki "Amended by" tablosundan okunur (M isareti, tuzuk no, OJ ref, yayim tarihi).
Yalnizca kural dosyalarinda introduced_by olarak gecen M isaretleri indirilir.

Calistirma:  py scripts/fetch_amendments.py
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
import warnings
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

CONSOLIDATED = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html")
OUT_DIR = Path("sources/raw/amendments")
MANIFEST = Path("sources/manifest.json")
LIST_OUT = Path("sources/eu_amendments.json")
CELLAR = "http://publications.europa.eu/resource/celex/{celex}"

ROW_RE = re.compile(
    r"►?(M\d+)\s+((?:COMMISSION\s+)?REGULATION\s+\(E[UC]\)\s+(?:No\s+)?(\d+)/(\d+)[^►]*?)"
    r"\s+of\s+(\d{1,2}\s+\w+\s+\d{4})\s+L\s+(\d+)\s+(\d+)\s+(\d{1,2})\.(\d{1,2})\.(\d{4})",
    re.S)


def amendment_list():
    text = BeautifulSoup(CONSOLIDATED.read_text(encoding="utf-8"), "lxml").get_text(" ")
    text = re.sub(r"\s+", " ", text.replace("\xa0", " "))
    start = text.find("Amended by")
    end = text.find("Corrected by", start)
    block = text[start:end if end > 0 else start + 20000]
    out = {}
    for m in ROW_RE.finditer(block):
        marker, title, a, b, adopted, oj_no, oj_page, d, mo, y = m.groups()
        # Eski numara bicimi "No 344/2013" (numara/yil), yeni bicim "2019/831" (yil/numara)
        if len(a) == 4 and int(a) >= 2015:
            year, num = a, b
        else:
            num, year = a, b
        celex = f"3{year}R{int(num):04d}"
        out.setdefault(marker, {
            "marker": marker,
            "celex": celex,
            "title": re.sub(r"\s+", " ", title).strip(),
            "adopted": adopted,
            "oj": f"OJ L {oj_no}, {int(d)}.{int(mo)}.{y}, p. {oj_page}",
            "published": f"{y}-{int(mo):02d}-{int(d):02d}",
        })
    return out


def used_markers():
    used = set()
    for f in Path("rules/eu").glob("*.json"):
        ib = json.loads(f.read_text(encoding="utf-8"))["source"]["introduced_by"]
        m = re.search(r"\b(M\d+)\b", ib)
        if m:
            used.add(m.group(1))
    return used


def download(celex):
    req = urllib.request.Request(CELLAR.format(celex=celex), headers={
        "Accept": "application/xhtml+xml, text/html",
        "Accept-Language": "eng",
        "User-Agent": "cosmetic-compliance-research/0.1",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.geturl()


def main():
    amendments = amendment_list()
    used = used_markers()
    missing = sorted(used - amendments.keys(), key=lambda m: int(m[1:]))
    if missing:
        sys.exit(f"HATA: Amended by listesinde bulunamayan isaretler: {missing}")
    LIST_OUT.write_text(json.dumps(
        [amendments[m] for m in sorted(amendments, key=lambda m: int(m[1:]))],
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    known = {e["file"]: e for e in manifest}
    for marker in sorted(used, key=lambda m: int(m[1:])):
        a = amendments[marker]
        name = f"amendments/{a['celex']}.html"
        path = OUT_DIR / f"{a['celex']}.html"
        if not path.exists():
            data, url = download(a["celex"])
            text = data[:3000].decode("utf-8", "ignore")
            if "EN" not in text and "Official Journal" not in data.decode("utf-8", "ignore")[:20000]:
                sys.exit(f"HATA: {a['celex']} Ingilizce metin gibi gorunmuyor")
            path.write_bytes(data)
            time.sleep(1)
            print(f"indirildi: {marker} {a['celex']} ({len(data)} bayt)")
        data = path.read_bytes()
        entry = {
            "file": name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "recorded_on": known.get(name, {}).get("recorded_on", date.today().isoformat()),
            "jurisdiction": "EU",
            "title": a["title"],
            "identifier": f"CELEX {a['celex']} ({marker})",
            "version_date": a["published"],
            "source_url": f"https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:{a['celex']}",
            "role": "supporting",
            "text_layer": True,
            "note": f"{a['oj']}. Uygulama/gecis tarihleri icin (sources/eu_amendment_dates.json).",
        }
        if name in known:
            known[name].update(entry)
        else:
            manifest.append(entry)
            known[name] = entry
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(used)} tuzuk hazir; manifest {len(manifest)} kayit.")


if __name__ == "__main__":
    main()
