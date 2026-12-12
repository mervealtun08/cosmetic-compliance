"""Tablo 3 metrikleri (M1–M8), başvuru formundaki tanımlarla birebir.

* Pozitif sınıf = aykırı (`uygun_degil`).
  TP: gerçekte aykırı ve "uygun değil" denen; FP: gerçekte uygun ama "uygun değil"
  denen; FN: gerçekte aykırı ama "uygun" sınıflanan; TN: gerçekte uygun ve "uygun" denen.
* M1–M4 yalnız KESİN karar verilen ve referans kararı güvenli (uygun / uygun_degil)
  olan vakalarda hesaplanır; motorun çekimser kaldıkları (uzman) ayrıca sayılır.
* M8 = kesin karar / TOPLAM vaka ("uzman incelemesi gerekli" paydaya dâhil).
* Payda sıfırsa metrik `None` (tanımsız) raporlanır — hedefe uydurmak için doldurulmaz.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from kozmetik.degerlendirme.istatistik import wilson

KARARLAR = ("uygun", "uygun_degil", "uzman_incelemesi_gerekli")
KESIN = ("uygun", "uygun_degil")
HEDEFLER = {"M1": ("<=", 0.05), "M2": (">=", 0.95), "M3": (">=", 0.95), "M4": (">=", 0.95),
            "M5": (">=", 1.00), "M6": (">=", 0.90), "M7": (">=", 0.95), "M8": (">=", 0.85)}


@dataclass(frozen=True)
class Satir:
    vaka: str
    beklenen: str
    tahmin: str


def _oran(pay: int, payda: int) -> float | None:
    return None if payda == 0 else pay / payda


def karisiklik(satirlar: list[Satir]) -> dict[tuple[str, str], int]:
    c = Counter((s.beklenen, s.tahmin) for s in satirlar)
    return {(b, t): c.get((b, t), 0) for b in KARARLAR for t in KARARLAR}


def siniflandirma(satirlar: list[Satir]) -> dict:
    tp = sum(1 for s in satirlar if s.beklenen == "uygun_degil" and s.tahmin == "uygun_degil")
    fp = sum(1 for s in satirlar if s.beklenen == "uygun" and s.tahmin == "uygun_degil")
    fn = sum(1 for s in satirlar if s.beklenen == "uygun_degil" and s.tahmin == "uygun")
    tn = sum(1 for s in satirlar if s.beklenen == "uygun" and s.tahmin == "uygun")
    guvenli = [s for s in satirlar if s.beklenen in KESIN]
    cekimser = sum(1 for s in guvenli if s.tahmin == "uzman_incelemesi_gerekli")
    p = _oran(tp, tp + fp)
    r = _oran(tp, tp + fn)
    f1 = None if (p is None or r is None or (p + r) == 0) else 2 * p * r / (p + r)
    kesin = sum(1 for s in satirlar if s.tahmin in KESIN)
    beklenen_uzman = [s for s in satirlar if s.beklenen == "uzman_incelemesi_gerekli"]
    return {
        "n_toplam": len(satirlar),
        "n_referansi_guvenli": len(guvenli),
        "n_m1_m4_degerlendirilen": tp + fp + fn + tn,
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "cekimser_referansi_guvenli": cekimser,
        "referans_uzman_iken_kesin_karar": sum(1 for s in beklenen_uzman if s.tahmin in KESIN),
        "referans_uzman_iken_uzman": sum(1 for s in beklenen_uzman if s.tahmin == "uzman_incelemesi_gerekli"),
        "M1_FNR": _oran(fn, tp + fn),
        "M1_GA95": wilson(fn, tp + fn),
        "M2_kesinlik": p,
        "M2_GA95": wilson(tp, tp + fp),
        "M3_duyarlilik": r,
        "M3_GA95": wilson(tp, tp + fn),
        "M4_F1": f1,
        "M8_kapsama": _oran(kesin, len(satirlar)),
        "M8_GA95": wilson(kesin, len(satirlar)),
        "kesin_karar_dogrulugu": _oran(tp + tn, tp + fp + fn + tn),
    }


def hedef_durumu(ad: str, deger: float | None) -> str:
    if deger is None:
        return "tanımsız"
    yon, h = HEDEFLER[ad]
    ok = deger <= h if yon == "<=" else deger >= h
    return "karşılandı" if ok else "karşılanmadı"
