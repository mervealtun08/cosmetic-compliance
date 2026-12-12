"""Test kümesi kural kimlikleri ↔ kural kütüphanesi eşlemesi (görev §2.3b).

Test kümesi notasyonu (ANNEX-V-29, CARRYOVER-GLDA, INPUT-VALIDATION-SUM-100 ...) DSL
kural_id'si değildir. Bu modül kimlik listesini PARAMETRE olarak alır; indeksi
kendisi okumaz (indeks yalnız kozmetik.degerlendirme'de okunur).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from kozmetik.kurallar.kutuphane import Kutuphane
from kozmetik.yollar import KAYNAKLAR, RAPOR

ANNEX_RE = re.compile(r"^ANNEX-(VI|IV|V|III|II)(?:-(\d+[a-z]?))?$", re.I)
REG_RE = re.compile(r"^REG-(\d{4})/(\d+)$")

MOTOR_KURALLARI = [
    (re.compile(r"^CARRYOVER"), "Carry-over: aynı INCI'nin birden çok ham maddeden toplamı (motor/hesaplama.py)"),
    (re.compile(r"^INPUT-QS"), "q.s. tamamlaması ve birden çok q.s. belirsizliği (girdi/excel_okuyucu.py, girdi/dogrulama.py)"),
    (re.compile(r"^INPUT-SUM|^INPUT-VALIDATION-SUM"), "Formül toplamı %100 denetimi (girdi/dogrulama.py)"),
    (re.compile(r"^INPUT-VALIDATION-RAW-MATERIAL-SUM"), "Ham madde bileşim toplamı denetimi (girdi/dogrulama.py)"),
    (re.compile(r"^INPUT-VALIDATION-MISSING"), "Eksik INCI / üst veri denetimi (girdi/dogrulama.py)"),
    (re.compile(r"^INPUT-VALIDATION-INVALID-INCI"), "Geçersiz/jenerik INCI: girdi_belirsiz (motor/eslestirme.py)"),
    (re.compile(r"^INPUT-CATEGORY-CONFLICT"), "Kategori–durulama/bölge çelişkisi (girdi/dogrulama.py)"),
    (re.compile(r"^INPUT-DUPLICATE-INCI"), "Sahte carry-over: aynı HM'de tekrarlanan INCI (motor/hesaplama.py)"),
    (re.compile(r"^INPUT-NANO"), "Nano bilgisi boş + nano kaydı var → uzman (motor/karar.py::_nano_suz)"),
    (re.compile(r"^UNCERTAINTY"), "B_max belirsizlik aralığı C_min/C_max (motor/hesaplama.py::sinir_karsilastir)"),
    (re.compile(r"^ANHYDROUS"), "Susuz formül / bileşim hesabı (motor/hesaplama.py)"),
    (re.compile(r"^NO-RESTRICTED-SUBSTANCE"), "Kısıtlı madde yok → uygun (motor/karar.py)"),
    (re.compile(r"^MADDE-17"), "Madde 17 çapraz yükümlülük (motor/cakisma.py)"),
    (re.compile(r"^MADDE-20"), "Madde 20 safsızlık (motor/karar.py::_ek_ii)"),
    (re.compile(r"^MADDE-22"), "Madde 22(1)(f) alerjen (motor/karar.py)"),
    (re.compile(r"^BABY-3Y"), "3 yaş altı yasakları: conditions/requirements + ürün profili (motor/kosul.py)"),
    (re.compile(r"^AEROSOL-SPRAY"), "Sprey/aerosol kip ve solunum yasakları (motor/kosul.py)"),
    (re.compile(r"^(LEAVE-ON-)?EYE-AREA"), "Göz çevresi ürün tipi eşlemesi (motor/kosul.py)"),
    (re.compile(r"^MUCOSAL"), "Mukoza ürün tipi eşlemesi (motor/kosul.py)"),
    (re.compile(r"^NCS-ALLERGEN"), "Doğal kompleks madde alerjen beyanı (motor/karar.py::_alerjen_verisi)"),
    (re.compile(r"^JURISDICTION-DATE"), "Yetki alanına göre yürürlük tarihi: AB/TR ayrı kayıt + dates.* (motor/kosul.py)"),
    (re.compile(r"MADDE-6$"), "TR Yönetmeliği Madde 6 AB–TR sapması: iki yetki alanı ayrı değerlendirilir (motor/karar.py)"),
]
DIS_KAYNAK = [
    (re.compile(r"^REACH"), "REACH Ek XVII kısıtlaması: kozmetik kural kütüphanesinin kapsamı dışında"),
    (re.compile(r"^TITCK"), "TİTCK kılavuzu: kural kaydı değil (alerjen kayıtları Ek III'te)"),
]


def _degisiklik_kurallari(kutuphane: Kutuphane, yil: str, no: str) -> list[str]:
    hedef = f"{no}/{yil}"
    hedef2 = f"{yil}/{no}"
    out = []
    for k in kutuphane.tum_kurallar():
        g = k.kaynak.getiren_degisiklik or ""
        if hedef in g or hedef2 in g:
            out.append(k.kural_id)
    return sorted(out)


def esle(test_kimlikleri: list[str], kutuphane: Kutuphane) -> list[dict]:
    degisiklikler = {}
    p = KAYNAKLAR / "eu_amendments.json"
    if p.exists():
        for d in json.loads(p.read_text(encoding="utf-8")):
            degisiklikler[d.get("celex")] = d.get("title")
    satirlar = []
    for tid in sorted(set(test_kimlikleri)):
        yetkiler = ("AB", "TR")
        norm = tid
        if norm.startswith("TR-KOZMETIK-YON-"):
            norm, yetkiler = norm[len("TR-KOZMETIK-YON-"):], ("TR",)
        elif norm.startswith("EU-"):
            norm, yetkiler = norm[3:], ("AB",)
        norm = re.sub(r"^EK-", "ANNEX-", norm)
        m = ANNEX_RE.match(norm)
        if m:
            ek, sira = m.group(1).upper(), m.group(2)
            if sira:
                bulunan = [kutuphane[y].ek_sira(ek, sira) for y in yetkiler]
                idler = [k.kural_id for k in bulunan if k]
                if len(idler) == 2:
                    tur, ack = "birebir", "AB ve TR kütüphanesinde birer kayıt (yetki alanı başına birebir)"
                elif len(idler) == 1 and len(yetkiler) == 1:
                    tur, ack = "birebir", f"{yetkiler[0]} kütüphanesinde kayıt"
                elif len(idler) == 1:
                    tur, ack = "birebir", f"yalnız bir yetki alanında kayıt var ({idler[0]})"
                else:
                    tur, ack = "eslenemedi", f"Ek {ek} sıra {sira} kütüphanede yok"
            else:
                idler = []
                n = sum(1 for k in kutuphane.tum_kurallar() if k.ek == ek)
                tur, ack = "coklu", f"sıra numarası yok: Ek {ek}'nin tamamı ({n} kayıt); vakadaki maddeye göre motor seçer"
            satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": ";".join(idler), "eslesme_turu": tur,
                             "aciklama": ack})
            continue
        m = REG_RE.match(norm)
        if m:
            idler = _degisiklik_kurallari(kutuphane, m.group(1), m.group(2))
            celex = f"3{m.group(1)}R{int(m.group(2)):04d}"
            if idler:
                satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": ";".join(idler),
                                 "eslesme_turu": "coklu" if len(idler) > 1 else "birebir",
                                 "aciklama": f"değişiklik tüzüğü ({degisiklikler.get(celex, celex)}); "
                                             f"`source.introduced_by` ile getirdiği kayıtlar"})
            else:
                satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": "", "eslesme_turu": "eslenemedi",
                                 "aciklama": f"değişiklik tüzüğü; kütüphanede bu tüzükle gelen kayıt bulunamadı "
                                             f"({'sources/eu_amendments.json içinde var' if celex in degisiklikler else 'sources/ içinde yok'})"})
            continue
        for rx, ack in MOTOR_KURALLARI:
            if rx.search(norm):
                satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": "", "eslesme_turu": "motor_kurali",
                                 "aciklama": ack})
                break
        else:
            for rx, ack in DIS_KAYNAK:
                if rx.search(tid):
                    satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": "", "eslesme_turu": "eslenemedi",
                                     "aciklama": ack})
                    break
            else:
                satirlar.append({"test_kural_id": tid, "kutuphane_kural_id": "", "eslesme_turu": "eslenemedi",
                                 "aciklama": "tanınmayan kimlik; mevzuat kaydı da motor kuralı da değil"})
    return satirlar


def raporla(test_kimlikleri: list[str], kutuphane: Kutuphane, rapor: Path = RAPOR) -> list[dict]:
    satirlar = esle(test_kimlikleri, kutuphane)
    rapor.mkdir(parents=True, exist_ok=True)
    with open(rapor / "kural_eslemesi.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["test_kural_id", "kutuphane_kural_id", "eslesme_turu", "aciklama"])
        w.writeheader()
        w.writerows(satirlar)
    return satirlar
