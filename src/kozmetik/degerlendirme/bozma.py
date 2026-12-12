"""M6 / M7 — atıf doğrulayıcının ölçümü.

M6 (doğru atıf oranı): DOĞRU atıflar (şablon açıklamalarındaki atıflar ve bunların
    biçim çeşitlemeleri: "Annex V No 29", "Ek V sıra 29", "1,0 %"...) doğrulayıcı
    tarafından kabul ediliyor mu?
M7 (hatalı atıf tespit oranı): kontrollü bozma üreteci DOĞRU açıklamayı bozar —
    sınır değerini değiştirir, ek numarasını değiştirir, sıra numarasını değiştirir,
    madde numarasını değiştirir, kural kaydının sınır değerini kopyada değiştirip
    açıklamayı o bozuk kayıttan üretir — doğrulayıcı (gerçek kütüphaneye karşı) yakalıyor mu?

Rastgelelik sabit tohumla (TOHUM) üretilir.
"""
from __future__ import annotations

import copy
import random
import re
from dataclasses import dataclass

from kozmetik.aciklama.atif_dogrulama import EK_RE, YUZDE_RE, dogrula
from kozmetik.aciklama.sablon import kural_cumlesi

TOHUM = 20261210
EKLER = ["II", "III", "IV", "V", "VI"]


@dataclass
class Ornek:
    vaka: str
    tur: str
    metin: str
    hatali: bool


def _bicim_cesitle(cumle: str, rnd: random.Random) -> str:
    """Anlamı koruyan biçim değişiklikleri (doğru atıf kalmalı)."""
    def ek_cevir(m):
        y = m.group("y")
        ek, sira = m.group("ek"), m.group("sira")
        secenek = [f"Annex {ek} No {sira}", f"Ek {ek} sıra {sira}", f"Ek {ek}, s.{sira}", f"Annex {ek} entry {sira}"]
        return (f"{y} " if y else "") + rnd.choice(secenek)
    s = EK_RE.sub(lambda m: ek_cevir(m) if m.group("sira") else m.group(0), cumle, count=1)
    s = YUZDE_RE.sub(lambda m: f"{(m.group(1) or m.group(2))} %" if rnd.random() < 0.5 else m.group(0), s)
    return s


def _boz_deger(cumle: str, rnd: random.Random) -> str | None:
    m = list(YUZDE_RE.finditer(cumle))
    if not m:
        return None
    hedef = rnd.choice(m)
    ham = (hedef.group(1) or hedef.group(2)).replace(",", ".")
    try:
        d = float(ham)
    except ValueError:
        return None
    yeni = d * rnd.choice([1.5, 2.0, 0.5, 3.0]) + rnd.choice([0.1, 0.25, 1.0])
    yeni_s = f"{yeni:.3f}".rstrip("0").rstrip(".").replace(".", ",")
    return cumle[:hedef.start()] + f"%{yeni_s}" + cumle[hedef.end():]


def _boz_ek(cumle: str, rnd: random.Random) -> str | None:
    m = EK_RE.search(cumle)
    if not m or not m.group("sira"):
        return None
    yeni = rnd.choice([e for e in EKLER if e != m.group("ek").upper()])
    return cumle[:m.start("ek")] + yeni + cumle[m.end("ek"):]


def _boz_sira(cumle: str, rnd: random.Random) -> str | None:
    m = EK_RE.search(cumle)
    if not m or not m.group("sira"):
        return None
    eski = int(re.match(r"\d+", m.group("sira")).group(0))
    yeni = eski + rnd.choice([3, 7, 11, 40, 101])
    return cumle[:m.start("sira")] + str(yeni) + cumle[m.end("sira"):]


def _kural_bozuk_cumle(t: dict, kutuphane, rnd: random.Random) -> str | None:
    """Kural kaydının sınırını kopyada değiştir, açıklamayı bozuk kayıttan üret."""
    if t.get("sinir") is None:
        return None
    bozuk = copy.deepcopy(t)
    bozuk["sinir"] = round(t["sinir"] * rnd.choice([1.5, 2.0, 0.5]) + 0.1, 4)
    bozuk["C_min"] = bozuk["C_max"] = round((t.get("C_max") or 0) * 1.3 + 0.05, 4)
    return kural_cumlesi(bozuk)


def ornekler_uret(paketler: dict[str, dict], kutuphane, tohum: int = TOHUM) -> list[Ornek]:
    rnd = random.Random(tohum)
    out: list[Ornek] = []
    for vaka in sorted(paketler):
        p = paketler[vaka]
        gorulen = set()
        for t in p.get("tetiklenen_kurallar", []):
            anahtar = (t.get("yetki_alani"), t["kural_id"], t.get("inci"))
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            dogru = kural_cumlesi(t)
            out.append(Ornek(vaka, "dogru", dogru, False))
            out.append(Ornek(vaka, "dogru_bicim_cesitlemesi", _bicim_cesitle(dogru, rnd), False))
            for tur, fn in (("deger_bozma", _boz_deger), ("ek_bozma", _boz_ek), ("sira_bozma", _boz_sira)):
                b = fn(dogru, rnd)
                if b and b != dogru:
                    out.append(Ornek(vaka, tur, b, True))
            b = _kural_bozuk_cumle(t, kutuphane, rnd)
            if b:
                out.append(Ornek(vaka, "kural_degeri_bozma", b, True))
        for e in p.get("etiket_yukumlulukleri", [])[:2]:
            if "Madde 22" in (e.get("gerekce") or ""):
                out.append(Ornek(vaka, "madde_bozma", e["gerekce"].replace("Madde 22", "Madde 41"), True))
    return out


def olc(paketler: dict[str, dict], kutuphane, tohum: int = TOHUM) -> dict:
    ornekler = ornekler_uret(paketler, kutuphane, tohum)
    sonuc: dict[str, dict] = {}
    kabul_dogru = toplam_dogru = yakalanan = toplam_hatali = 0
    for o in ornekler:
        atiflar = dogrula(o.metin, kutuphane, paketler[o.vaka])
        reddedildi = any(a.durum == "dogrulanamadi" for a in atiflar) or not atiflar
        s = sonuc.setdefault(o.tur, {"n": 0, "kabul": 0, "red": 0})
        s["n"] += 1
        s["red" if reddedildi else "kabul"] += 1
        if o.hatali:
            toplam_hatali += 1
            yakalanan += int(reddedildi)
        else:
            toplam_dogru += 1
            kabul_dogru += int(not reddedildi)
    return {
        "tohum": tohum,
        "M6_dogru_atif_orani": None if toplam_dogru == 0 else kabul_dogru / toplam_dogru,
        "M6_pay_payda": [kabul_dogru, toplam_dogru],
        "M7_hatali_atif_tespit_orani": None if toplam_hatali == 0 else yakalanan / toplam_hatali,
        "M7_pay_payda": [yakalanan, toplam_hatali],
        "tur_bazinda": sonuc,
        "ornekler_ilk_10": [o.__dict__ for o in ornekler[:10]],
    }
