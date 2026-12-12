"""Yerelden bağımsız metin normalizasyonu.

Türkçe i/ı tuzağı: str.upper() / str.lower() Türkçe yerelde beklenmedik sonuç
verebilir ve 'İ' (U+0130) lower() ile 'i̇' (i + birleşik nokta) olur. Bu yüzden
INCI adları DAİMA şu sırayla katlanır:
  1. Türkçe özel harfleri ASCII karşılığına eşle (İ->I, ı->i, ş->s, ğ->g ...)
  2. Unicode NFKD + birleşik işaretleri at (ASCII katlama)
  3. casefold()  (locale'e bakmaz)
  4. tire/parantez/boşluk normalizasyonu
Sonuç küçük harfli ASCII anahtardır; görüntü için ayrıca upper() uygulanabilir
(ASCII olduğundan güvenli).
"""
from __future__ import annotations

import re
import unicodedata

_TR_ESLEME = str.maketrans({
    "İ": "I", "I": "I", "ı": "i", "i": "i",
    "Ş": "S", "ş": "s", "Ğ": "G", "ğ": "g",
    "Ç": "C", "ç": "c", "Ö": "O", "ö": "o", "Ü": "U", "ü": "u",
})
_TIRE = re.compile(r"[‐-―−\-]+")
_PARANTEZ_ICI_BOSLUK = re.compile(r"\(\s*(.*?)\s*\)")
_BOSLUK = re.compile(r"\s+")


def ascii_katla(metin: str) -> str:
    # tireler ASCII katlamadan ÖNCE '-' yapılır (yoksa '–' encode('ascii','ignore') ile kaybolur)
    s = _TIRE.sub("-", str(metin)).translate(_TR_ESLEME)
    s = s.replace("′", "'").replace("’", "'").replace("‘", "'")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return s.encode("ascii", "ignore").decode("ascii")


def metin_anahtari(metin: str | None) -> str:
    """Genel amaçlı karşılaştırma anahtarı (kategori, alan adları, evet/hayır)."""
    if metin is None:
        return ""
    s = ascii_katla(metin).casefold()
    s = _BOSLUK.sub(" ", s).strip()
    return s


def inci_anahtari(inci: str | None) -> str:
    """INCI eşleştirme anahtarı. 'Simmondsia  Chinensis (Jojoba)  Seed Oil' -> 'simmondsia chinensis (jojoba) seed oil'."""
    if not inci:
        return ""
    s = ascii_katla(inci).casefold()
    s = _TIRE.sub("-", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = re.sub(r"[\[{]", "(", s)
    s = re.sub(r"[\]}]", ")", s)
    s = _PARANTEZ_ICI_BOSLUK.sub(lambda m: "(" + m.group(1) + ")", s)
    s = re.sub(r"\s*\(\s*", " (", s)
    s = re.sub(r"\s*\)\s*", ") ", s)
    s = re.sub(r"[‘’′`´]", "'", s)
    s = _BOSLUK.sub(" ", s).strip(" .;,")
    return s


def inci_gosterim(inci: str | None) -> str:
    return inci_anahtari(inci).upper()


CAS_RE = re.compile(r"^(\d{2,7})-(\d{2})-(\d)$")
EC_RE = re.compile(r"^(\d{3})-(\d{3})-(\d)$")
BOS_DEGERLER = {"", "-", "--", "n/a", "na", "yok", "none", "nan", "?"}


def cas_normalize(cas: str | None) -> str | None:
    if cas is None:
        return None
    s = ascii_katla(str(cas)).strip()
    if s.casefold() in BOS_DEGERLER:
        return None
    s = re.sub(r"\s+", "", s)
    s = _TIRE.sub("-", s)
    return s


def cas_gecerli(cas: str) -> bool:
    """CAS kontrol hanesi doğrulaması."""
    m = CAS_RE.match(cas or "")
    if not m:
        return False
    rakamlar = (m.group(1) + m.group(2))[::-1]
    toplam = sum((i + 1) * int(d) for i, d in enumerate(rakamlar))
    return toplam % 10 == int(m.group(3))


def ec_normalize(ec: str | None) -> str | None:
    if ec is None:
        return None
    s = ascii_katla(str(ec)).strip()
    if s.casefold() in BOS_DEGERLER:
        return None
    s = re.sub(r"\s+", "", _TIRE.sub("-", s))
    return s


def cas_listesi(metin: str | None) -> list[str]:
    """'65-85-0 / 532-32-1' gibi çoklu CAS hücrelerini böler."""
    if metin is None:
        return []
    parcalar = re.split(r"[;,/|\s]+(?:and\s+)?", ascii_katla(str(metin)).strip())
    out = []
    for p in parcalar:
        n = cas_normalize(p)
        if n and n not in out:
            out.append(n)
    return out


def evet_hayir(deger) -> bool | None:
    k = metin_anahtari(deger if deger is None else str(deger))
    if k in ("evet", "e", "yes", "y", "true", "1", "var"):
        return True
    if k in ("hayir", "h", "no", "n", "false", "0", "yok"):
        return False
    return None
