"""Test kümesi indeksi okuyucusu (beklenen kararlar).

Bu modül motorun ERİŞEMEDİĞİ tek yerdir; yalnız kosu.py, motor kararları
üretildikten sonra çağırır.
"""
from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl

from kozmetik.girdi.normalize import metin_anahtari
from kozmetik.yollar import KOK

TEST_KUMESI = KOK / "veri" / "test_kumesi"
INDEKS_DOSYASI = TEST_KUMESI / "00_INDEKS_v4.0.xlsx"
MANIFEST = TEST_KUMESI / "MANIFEST_SHA256.csv"
SAYFALAR = ("Cekirdek_100", "Ek_Kume_100")


@dataclass(frozen=True)
class Beklenen:
    vaka_kodu: str
    kategori: str
    kume: str             # cekirdek | ek
    bolum: str            # gelistirme | bagimsiz_test | ek_kume
    koken: str            # gercek | sentetik
    yetki_alani: str | None
    beklenen_karar: str
    kural_kimligi: str    # 'Ilgili Mevzuat / Kural ID' ham metni
    altin_standart: bool


KARAR_ESLEME = {
    "uygun": "uygun", "uygun degil": "uygun_degil", "uygun_degil": "uygun_degil",
    "uzman incelemesi gerekli": "uzman_incelemesi_gerekli", "uzman_incelemesi_gerekli": "uzman_incelemesi_gerekli",
    "uzman incelemesi": "uzman_incelemesi_gerekli",
}


def _bolum(metin: str) -> str:
    k = metin_anahtari(metin)
    if k.startswith("gelistirme"):
        return "gelistirme"
    if k.startswith("bagimsiz"):
        return "bagimsiz_test"
    return "ek_kume"


def oku(yol: Path = INDEKS_DOSYASI) -> dict[str, Beklenen]:
    wb = openpyxl.load_workbook(yol, data_only=True, read_only=True)
    out: dict[str, Beklenen] = {}
    for sayfa in SAYFALAR:
        ws = wb[sayfa]
        satirlar = list(ws.iter_rows(values_only=True))
        bas = next(i for i, r in enumerate(satirlar) if r and r[0] == "Vaka Kodu")
        basliklar = [metin_anahtari(str(h)) if h else "" for h in satirlar[bas]]

        def sutun(ad: str) -> int:
            return basliklar.index(ad)

        for r in satirlar[bas + 1:]:
            if not r or not r[0]:
                continue
            karar_ham = metin_anahtari(str(r[sutun("beklenen karar")]))
            karar = KARAR_ESLEME.get(karar_ham)
            if karar is None:
                raise ValueError(f"{r[0]}: tanınmayan beklenen karar {karar_ham!r}")
            out[str(r[0])] = Beklenen(
                vaka_kodu=str(r[0]),
                kategori=str(r[sutun("kategori kodu")]),
                kume="cekirdek" if sayfa == "Cekirdek_100" else "ek",
                bolum=_bolum(str(r[sutun("veri seti bolumu")])),
                koken="gercek" if metin_anahtari(str(r[sutun("koken")])).startswith("gercek") else "sentetik",
                yetki_alani=r[sutun("yetki alani")],
                beklenen_karar=karar,
                kural_kimligi=str(r[sutun("ilgili mevzuat / kural id")] or ""),
                altin_standart=metin_anahtari(str(r[sutun("kesin altin standart mi?")])) == "evet",
            )
    wb.close()
    return out


KURAL_KIMLIK_RE = re.compile(r"(?<![\w/])([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+(?:/\d+)?[a-z]?)(?![\w])")


def kural_kimlikleri(metin: str) -> list[str]:
    """'ANNEX-V-1 (Benzoic acid ...) / REG-2024/996' -> ['ANNEX-V-1', 'REG-2024/996']."""
    out: list[str] = []
    for p in KURAL_KIMLIK_RE.findall(metin or ""):
        if p.startswith("HM-"):
            continue  # ham madde kodu, kural kimliği değil
        if p not in out:
            out.append(p)
    return out


def test_kural_kimlikleri(yol: Path = INDEKS_DOSYASI) -> list[str]:
    """Vaka satırlarındaki 'Ilgili Mevzuat / Kural ID' metinlerinden + Kural_Envanteri sayfasından kimlikler."""
    out: set[str] = set()
    for b in oku(yol).values():
        out.update(kural_kimlikleri(b.kural_kimligi))
    wb = openpyxl.load_workbook(yol, data_only=True, read_only=True)
    if "Kural_Envanteri" in wb.sheetnames:
        for r in wb["Kural_Envanteri"].iter_rows(min_row=5, values_only=True):
            if r and r[0]:
                out.update(kural_kimlikleri(str(r[0])))
    wb.close()
    return sorted(out)


def butunluk_dogrula(manifest: Path = MANIFEST) -> list[str]:
    """MANIFEST_SHA256.csv ile test kümesi bütünlüğü. Boş liste = tamam."""
    hatalar: list[str] = []
    with open(manifest, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            p = TEST_KUMESI / r["dosya"]
            if not p.exists():
                hatalar.append(f"eksik: {r['dosya']}")
                continue
            b = p.read_bytes()
            if len(b) != int(r["boyut_bayt"]) or hashlib.sha256(b).hexdigest() != r["sha256"].strip().lower():
                hatalar.append(f"özet uyuşmuyor: {r['dosya']}")
    return hatalar
