"""Metin değerlerini dönüşümlü (kayıpsız) ayrıştırma.

"% 1,0 (asit olarak)" -> (Decimal("1.0"), "yuzde", "asit_esdegeri").
Ayrıştırılamayan metin None döner; çağıran ham metni saklar ve kuralı
güvenilmez sayar (sessizce atılmaz).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

SAYI_RE = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)")
BIRIM_RE = {
    "ppm": re.compile(r"\bppm\b|mg\s*/\s*kg", re.I),
    "ppb": re.compile(r"\bppb\b|μg\s*/\s*kg|µg\s*/\s*kg|ug\s*/\s*kg", re.I),
    "yuzde": re.compile(r"%"),
}
ASIT_RE = re.compile(r"\b(acid|asit)\b|asit olarak|as acid", re.I)
ESDEGER_RE = re.compile(r"\bolarak\b|\bexpressed as\b|\bcalculated as\b|\bas\b", re.I)


@dataclass(frozen=True)
class AyrisikDeger:
    deger: Decimal
    birim: str            # yuzde | ppm | ppb
    hesaplama_bazi: str   # dogrudan | asit_esdegeri | element_esdegeri
    ham_metin: str


def ondalik(deger) -> Decimal | None:
    """Sayı ya da '1,0' / '1.0' / '% 1,0' metnini Decimal'e çevirir. Float ara adımı yok."""
    if deger is None:
        return None
    if isinstance(deger, bool):
        return None
    if isinstance(deger, Decimal):
        return deger
    if isinstance(deger, int):
        return Decimal(deger)
    if isinstance(deger, float):
        # repr en kısa gösterimi verir: 0.1 -> "0.1" (ikili gürültü taşınmaz)
        return Decimal(repr(deger))
    s = str(deger).strip().replace("%", "").replace(" ", " ").strip()
    if not s:
        return None
    # binlik ayırıcı + ondalık virgül: "1.234,5" -> "1234.5"
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def deger_ayristir(metin: str | None) -> AyrisikDeger | None:
    """Tek bir sınır metnini ayrıştırır. Birden çok sayı varsa (belirsiz) None."""
    if not metin:
        return None
    sayilar = SAYI_RE.findall(metin)
    if len(sayilar) != 1:
        return None
    d = ondalik(sayilar[0])
    if d is None:
        return None
    birim = None
    for ad, rx in BIRIM_RE.items():
        if rx.search(metin):
            birim = ad
            break
    if birim is None:
        return None
    if ASIT_RE.search(metin):
        baz = "asit_esdegeri"
    elif ESDEGER_RE.search(metin):
        baz = "element_esdegeri"
    else:
        baz = "dogrudan"
    return AyrisikDeger(d, birim, baz, metin)
