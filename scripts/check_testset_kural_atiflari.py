"""Test kümesi indeksindeki ANNEX-X-N atıflarını kural kütüphanesiyle karşılaştırır.

Her atıf için rules/eu/EU-X-N.json (yoksa rules/tr/TR-X-N.json) kaydının madde adları
(substance.name parçaları + INCI) indeksteki madde adıyla karşılaştırılır.

Madde adının kaynağı:
  1. Atıftan hemen sonra gelen parantez: "ANNEX-VI-21 (Ethylhexyl Dimethyl PABA <= 8.0%)".
  2. Parantez yoksa ya da parantez başka bir atfı anlatıyorsa: aynı satırın "Vaka Tanimi"
     ve "Beklenen Karar Gerekcesi" metinleri. Bu yolla eşleşenler raporda ayrıca listelenir.

Kullanım:
    python scripts/check_testset_kural_atiflari.py [--indeks YOL] [--ayrinti]
Çıkış kodu: eşleşmeyen atıf varsa 1.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import openpyxl

KOK = Path(__file__).resolve().parents[1]
INDEKS = KOK / "veri" / "test_kumesi" / "00_INDEKS_v4.0.xlsx"
SAYFALAR = ("Cekirdek_100", "Ek_Kume_100")
SUTUN_ATIF = "Ilgili Mevzuat / Kural ID"
SUTUN_TANIM = "Vaka Tanimi (yalnizca indekste)"
SUTUN_GEREKCE = "Beklenen Karar Gerekcesi"

# REACH-ANNEX-... gibi kozmetik tüzüğü dışı atıflar alınmaz; "EU-ANNEX-VI-34" alınır.
ATIF_RE = re.compile(r"(?<![A-Z])(?<!REACH-)(?:EU-)?ANNEX-(II|III|IV|V|VI)-(\d+[a-z]?)\b(\s*\(([^()]*)\))?")

# Kısaltma ve yaygın adlar: kural kaydındaki adın indekste kısaltılmış yazımı.
# Her satır gerçek bir eş anlamdır; eşleşmeyi zorlamak için eklenmiş ad yoktur.
KISALTMA = {
    "titanium dioxide": ["tio2", "ci 77891"],
    "zinc oxide": ["zno"],
    "2 6 di tert butyl 4 methylphenol": ["bht"],
    "butylated hydroxytoluene": ["bht"],
    "hydroxyisohexyl 3 cyclohexene carboxaldehyde": ["hicc", "lyral"],
    "4 hydroxybenzoic acid": ["paraben"],
    "methylparaben": ["paraben"],
    "sodium fluoride": ["fluoride"],
    "diethylamino hydroxybenzoyl hexyl benzoate": ["haa299"],
    "trimethylbenzoyl diphenylphosphine oxide": ["tpo"],
    "4 methylbenzylidene camphor": ["4 mbc"],
}
DUSUK = {"acid", "acids", "salts", "salt", "esters", "ester", "sodium", "potassium", "calcium",
         "and", "its", "their", "with", "other", "products", "product", "inci", "usan", "ban",
         "hydroxy", "methyl", "ethyl", "chloride", "oxide", "nano", "form", "allowed", "prohibited"}


TR_HARF = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def norm(s: str) -> str:
    s = s.translate(TR_HARF).lower().replace("′", "'").replace("’", "'")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def kural_oku(ek: str, sira: str) -> list[dict]:
    """AB ve TR karşılıkları (hangisi varsa)."""
    out = []
    for yol in (KOK / "rules" / "eu" / f"EU-{ek}-{sira}.json", KOK / "rules" / "tr" / f"TR-{ek}-{sira}.json"):
        if yol.exists():
            out.append(json.loads(yol.read_text(encoding="utf-8")))
    return out


def adlar(kayitlar: list[dict]) -> list[str]:
    out: set[str] = set()
    for kayit in kayitlar:
        m = kayit.get("substance") or {}
        ad = m.get("name") or ""
        parcalar = re.split(r"\s*(?:/|;|,(?=\s*[A-Za-z])|\[INCI:|INCI:|\]|\(\s*\d+\))\s*", ad)
        out |= {norm(p) for p in parcalar if p and len(norm(p)) >= 3}
        out |= {norm(k) for k in re.findall(r"\(([A-Za-z][A-Za-z0-9-]{1,11})\)", ad)}  # (HICC) gibi
        out |= {norm(i) for i in (m.get("inci") or []) if i}
        out.add(norm(ad))
    for a in list(out):
        out |= set(KISALTMA.get(a, []))
    return sorted(o for o in out if o)


def kimlikler(kayitlar: list[dict]) -> tuple[set[str], set[str]]:
    cas, inci = set(), set()
    for kayit in kayitlar:
        m = kayit.get("substance") or {}
        cas |= {c.strip() for c in (m.get("cas") or []) if c and re.match(r"^\d+-\d+-\d$", c.strip())}
        inci |= {norm(i) for i in (m.get("inci") or []) if i}
    return cas, inci


_FORMUL: dict[str, tuple[set[str], set[str]]] = {}


def formul(vaka: str) -> tuple[set[str], set[str]]:
    """Vaka dosyasındaki CAS ve INCI kümeleri (blok 3)."""
    if vaka not in _FORMUL:
        sys.path.insert(0, str(KOK / "src"))
        from kozmetik.girdi.excel_okuyucu import oku
        f = oku(KOK / "veri" / "test_kumesi" / "vakalar" / f"{vaka}.xlsx")
        satirlar = [s for hm in f.ham_maddeler for s in hm.icerikler] + list(f.sahipsiz_icerikler)
        cas = {c.strip() for s in satirlar for c in (s.cas or []) if c and re.match(r"^\d+-\d+-\d$", c.strip())}
        _FORMUL[vaka] = (cas, {norm(s.inci) for s in satirlar if s.inci})
    return _FORMUL[vaka]


def eslesir(aday: list[str], metin: str) -> str | None:
    """Eşleşen ad (ya da ad sözcüğü) döner; eşleşme yoksa None."""
    m = f" {norm(metin)} "
    for a in aday:
        if len(a) >= 3 and f" {a} " in m:
            return a
    for a in aday:  # ayırt edici sözcük düzeyi (ör. "quaternium", "camphor")
        for w in a.split():
            if len(w) >= 6 and w not in DUSUK and not w.isdigit() and f" {w} " in m:
                return w
    return None


def kural_metninde(kayitlar: list[dict], parantez: str) -> str | None:
    """Parantezin ilk ayırt edici sözcüğü (madde adı) kuralın sütun metninde geçiyor mu?"""
    metin = " " + " ".join(norm(" ".join(str(v) for v in (k.get("raw_columns") or {}).values()))
                           for k in kayitlar) + " "
    for w in norm(parantez).split():
        if len(w) >= 6 and w not in DUSUK and not w.isdigit():
            kok = w[:-1] if w.endswith("s") else w
            return w if re.search(rf" {re.escape(kok)}s? ", metin) else None
    return None


def kontrol(indeks: Path) -> dict:
    wb = openpyxl.load_workbook(indeks, data_only=True, read_only=True)
    sonuc = {"atif": 0, "parantezli": 0, "parantezden": 0, "formulden": [], "kural_metninden": [],
             "vaka_metninden": [], "eslesmeyen": [], "kural_yok": []}
    for ad in SAYFALAR:
        satirlar = list(wb[ad].iter_rows(values_only=True))
        hi = next(i for i, r in enumerate(satirlar) if r and SUTUN_ATIF in r)
        H = list(satirlar[hi])
        ia, it, ig = H.index(SUTUN_ATIF), H.index(SUTUN_TANIM), H.index(SUTUN_GEREKCE)
        for no, r in enumerate(satirlar[hi + 1:], start=hi + 2):
            if not r or not r[0] or not str(r[0]).startswith("GF-"):
                continue
            hucre = str(r[ia] or "")
            vaka_metni = f"{r[it] or ''} {r[ig] or ''}"
            for m in ATIF_RE.finditer(hucre):
                ek, sira, parantez = m.group(1), m.group(2), m.group(4)
                sonuc["atif"] += 1
                kayitlar = kural_oku(ek, sira)
                yer = {"sayfa": ad, "satir": no, "vaka": r[0], "atif": f"ANNEX-{ek}-{sira}", "parantez": parantez}
                if not kayitlar:
                    sonuc["kural_yok"].append(yer)
                    continue
                aday = adlar(kayitlar)
                yer["kural_adi"] = (kayitlar[0].get("substance") or {}).get("name")
                sonuc["parantezli"] += bool(parantez)
                # 1) parantezdeki madde adı
                if parantez and eslesir(aday, parantez):
                    sonuc["parantezden"] += 1
                    continue
                # 2) kuralın CAS/INCI'si ya da adı vakanın kendi formülünde
                kcas, kinci = kimlikler(kayitlar)
                fcas, finci = formul(str(r[0]))
                ortak = sorted((kcas & fcas) | (kinci & finci) | (set(aday) & finci))
                if ortak:
                    sonuc["formulden"].append({**yer, "eslesen": ortak[0]})
                    continue
                # 2b) parantez kuralın koşul metnindeki maddeyi anlatıyor (ör. III-60 "Nitrosamines")
                if parantez:
                    e = kural_metninde(kayitlar, parantez)
                    if e:
                        sonuc["kural_metninden"].append({**yer, "eslesen": e})
                        continue
                # 3) vaka tanımı / gerekçe metni
                e = eslesir(aday, vaka_metni)
                if e:
                    sonuc["vaka_metninden"].append({**yer, "eslesen": e})
                else:
                    sonuc["eslesmeyen"].append({**yer, "vaka_tanimi": r[it]})
    wb.close()
    return sonuc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--indeks", type=Path, default=INDEKS)
    ap.add_argument("--ayrinti", action="store_true")
    a = ap.parse_args()
    s = kontrol(a.indeks)
    print(f"ANNEX-X-N atfı: {s['atif']} (parantezli {s['parantezli']}) | parantezdeki adla eşleşen: "
          f"{s['parantezden']} | vaka formülüyle: {len(s['formulden'])} | kuralın koşul metniyle: "
          f"{len(s['kural_metninden'])} | vaka metniyle: {len(s['vaka_metninden'])} | kuralı bulunamayan: "
          f"{len(s['kural_yok'])} | EŞLEŞMEYEN: {len(s['eslesmeyen'])}")
    for tur in ("formulden", "kural_metninden", "vaka_metninden"):
        for x in s[tur]:
            if x["parantez"] or a.ayrinti:
                print(f"  {tur}: {x['vaka']} {x['atif']} <- {x['eslesen']!r} | parantez: {x['parantez']!r}")
    for x in s["kural_yok"]:
        print("  KURAL YOK:", x)
    for x in s["eslesmeyen"]:
        print(f"  EŞLEŞMEYEN: {x['sayfa']}!T{x['satir']} {x['vaka']} {x['atif']} | indeks: "
              f"{x['parantez'] or x['vaka_tanimi']!r} | kural: {x['kural_adi']!r}")
    return 1 if (s["eslesmeyen"] or s["kural_yok"]) else 0


if __name__ == "__main__":
    sys.exit(main())
