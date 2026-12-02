"""
sources/eu_amendment_dates.json tablosunu uretir.

Her degisiklik tuzugu (M isareti) icin:
- entry_into_force : yayim tarihinden hesaplanir ("twentieth day following ... publication" = yayim + 20 gun)
- applies_from     : "It shall apply from X" varsa X, yoksa entry_into_force
- placing_prohibited_from / availability_prohibited_from : tuzuk duzeyindeki gecis hukmu
  ("From X ... shall not be placed / made available", "until X" -> X+1)
- per_entry        : tuzugun Ek'indeki belirli noktalara farkli tarih veren hukumler (elle eslendi)
- verbatim         : tuzugun yururluk/gecis maddelerinin birebir metni (HAS ADOPTED ... Done at arasi)

Tuzuk duzeyindeki tarihler ve per_entry eslemeleri metin tek tek okunarak girildi (2026-11-25);
burada yalnizca verbatim ve yururluk tarihi otomatik uretilir. Madde bazindaki dipnot tarihleri
(konsolide metindeki "From ... shall not be placed" dipnotlari) enrich_dates.py tarafindan okunur.

Calistirma:  py scripts/build_amendment_dates.py
"""
import json
import re
import warnings
from datetime import date, timedelta
from pathlib import Path

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

AMENDMENTS = Path("sources/eu_amendments.json")
RAW = Path("sources/raw/amendments")
OUT = Path("sources/eu_amendment_dates.json")

# Tuzuk duzeyi hukumler (metinden okunarak girildi).
# eif_days: yururluk icin yayimdan sonraki gun sayisi (varsayilan 20; M4'te "day following" = 1)
ARTICLE_LEVEL = {
    "M1": {"applies_from": "2013-07-11"},
    "M2": {"applies_from": "2014-04-01"},
    "M3": {"applies_from": "2013-09-01"},
    "M4": {"eif_days": 1, "applies_from": "2013-07-11"},
    "M5": {"placing": "2014-10-30", "availability": "2015-07-30"},
    "M7": {"applies_from": "2015-07-16", "placing": "2015-07-16", "availability": "2016-04-16"},
    "M8": {"applies_from": "2015-04-16", "placing": "2015-04-16", "availability": "2015-10-16"},
    "M9": {"applies_from": "2015-08-10"},
    "M10": {"placing": "2016-02-18", "availability": "2016-02-18"},
    "M11": {"placing": "2017-03-25", "availability": "2017-03-25"},
    "M22": {"placing": "2018-01-27", "availability": "2018-04-27"},
    "M23": {"placing": "2019-08-23", "availability": "2021-08-23",
            "notes": "Gecis hukmu yalniz bu tuzukle yasaklanan maddeler (Ek II) icin."},
    "M24": {"placing": "2018-02-24", "availability": "2018-05-24"},
    "M25": {"placing": "2018-09-25", "availability": "2018-12-25"},
    "M27": {"placing": "2019-05-01", "availability": "2019-08-01"},
    "M30": {"placing": "2019-11-22", "availability": "2020-02-22",
            "notes": "Gecis hukmu sac boyasi (kas boyasi dahil) ve kirpik boyasi urunleri icin."},
    "M31": {"placing": "2019-11-27", "availability": "2020-02-27"},
    "M36": {"applies_from": "2020-05-01",
            "notes": "Madde 1 (Ek I degisiklikleri) 2020-05-01'den; Madde 2 duzeltmeleri yururlukten; "
                     "Ek II'nin (1)(a) ve (2)(b) noktalari 2019-06-11'den uygulanir."},
    "M40": {"applies_from": "2021-10-01",
            "notes": "Madde 1, Ek'in (1), (2)(b), (3) ve (4) noktalari icin 2021-10-01'den; (2)(a) yururlukten."},
    "M42": {"applies_from": "2022-03-01"},
    "M46": {"applies_from": "2022-12-17",
            "notes": "Madde 1 (Ek I) 2022-12-17'den; Madde 2 duzeltmeleri (Ek II) yururlukten."},
    "M48": {"applies_from": "2023-12-01"},
    "M52": {"applies_from": "2025-09-01"},
    "M53": {"applies_from": "2026-05-01"},
}

# Ek'in belirli noktalarina farkli tarih veren hukumler -> kural (annex, entry) eslemesi
PER_ENTRY = {
    "M4": [
        {"entries": ["III-9a"] + [f"III-{n}" for n in range(265, 286)], "applies_from": "2014-07-01",
         "basis": "Madde 2: Ek'in 2. ve 10. noktalari 1 Temmuz 2014'ten uygulanir."},
    ],
    "M9": [
        {"entries": [f"III-{n}" for n in range(288, 297)], "applies_from": "2016-08-10",
         "basis": "Madde 2: Ek'in 2. noktasi (288-296) 10 Agustos 2016'dan uygulanir."},
    ],
    "M36": [
        {"entries": ["II-395", "III-51"], "applies_from": "2019-06-11",
         "basis": "Madde 3: Ek II'nin (1)(a) ve (2)(b) noktalari 11 Haziran 2019'dan uygulanir."},
        {"entries": ["II-1396", "II-1507", "III-9"] + [f"II-{n}" for n in range(1624, 1642)],
         "applies_from": "eif",
         "basis": "Madde 2 duzeltmeleri (Ek II); ayri uygulama tarihi yok, yururluk tarihi."},
    ],
    "M40": [
        {"entries": ["III-98"], "applies_from": "eif",
         "basis": "Madde 3: 1 Ekim 2021 tarihi (2)(a) noktasini kapsamaz; yururluk tarihi."},
    ],
    "M31": [
        {"entries": ["V-32"], "applies_from": "2019-11-27",
         "basis": "Madde 4: Madde 2 (Ek V giris 32) 27 Kasim 2019'dan uygulanir."},
    ],
    "M46": [
        {"entries": ["V-51"], "applies_from": "eif",
         "basis": "Madde 2 duzeltmesi (Ek II'nin 2. noktasi: Ek V giris 51); Madde 3'teki 17 Aralik 2022 tarihi yalniz Madde 1 icin."},
    ],
}

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}


def operative_text(path):
    t = BeautifulSoup(path.read_text(encoding="utf-8"), "lxml").get_text(" ", strip=True)
    t = re.sub(r"[\s\xa0�]+", " ", t)
    i = t.find("HAS ADOPTED THIS REGULATION")
    j = t.find("Done at", i)
    return t[i + len("HAS ADOPTED THIS REGULATION:"):j].strip() if i >= 0 else ""


def main():
    amendments = json.loads(AMENDMENTS.read_text(encoding="utf-8"))
    out = []
    for a in amendments:
        path = RAW / f"{a['celex']}.html"
        if not path.exists():
            continue
        m = a["marker"]
        art = ARTICLE_LEVEL.get(m, {})
        pub = date.fromisoformat(a["published"])
        verbatim = operative_text(path)
        days = art.get("eif_days", 20)
        if days == 20 and "twentieth day following" not in verbatim:
            raise SystemExit(f"HATA: {m} yururluk hukmu beklenen kalipta degil")
        eif = (pub + timedelta(days=days)).isoformat()
        per_entry = []
        for p in PER_ENTRY.get(m, []):
            if "entries" not in p:
                continue
            per_entry.append({**p, "applies_from": eif if p["applies_from"] == "eif" else p["applies_from"]})
        out.append({
            "marker": m,
            "celex": a["celex"],
            "title": a["title"],
            "oj": a["oj"],
            "published": a["published"],
            "entry_into_force": eif,
            "applies_from": art.get("applies_from", eif),
            "placing_prohibited_from": art.get("placing"),
            "availability_prohibited_from": art.get("availability"),
            "per_entry": per_entry,
            "verbatim": verbatim,
            "notes": art.get("notes", ""),
            "source_file": f"sources/raw/amendments/{a['celex']}.html",
        })
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(out)} tuzuk yazildi -> {OUT}")


if __name__ == "__main__":
    main()
