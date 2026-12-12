"""Aşama 1 — Ham madde / INCI -> kural eşleştirme.

Öncelik: CAS -> EC -> normalize INCI adı (+ renk indeksi) -> eşanlamlı sözlüğü.
* Yollar birbiriyle ÇELİŞİRSE (iki yol da sonuç verip kesişmiyorsa) eşleşme
  belirsizdir -> uzman incelemesi; çelişki karar paketine yazılır.
* Bir yol boş, diğeri doluysa (ör. kuralda CAS yok) dolu yolun sonucu alınır.
* Jenerik/belirsiz adlar (PLANT EXTRACT ...) eşleştirilmez: girdi_belirsiz.
* Bulanık eşleme YALNIZ aday önerisidir (web arayüzü), otomatik kabul edilmez.

Eşanlamlı sözlüğü test.py (İP3 v1.2) SYNONYM_TO_CANONICAL tablosundan devralındı.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

from kozmetik.girdi.normalize import cas_gecerli, cas_normalize, ec_normalize, inci_anahtari

# test.py'den devralınan eşanlamlılar (anahtar -> (kanonik INCI, CI no, CAS))
ESANLAM: dict[str, tuple[str, str | None, str | None]] = {
    "titanium dioxide": ("TITANIUM DIOXIDE", "77891", "13463-67-7"),
    "ci 77891": ("TITANIUM DIOXIDE", "77891", "13463-67-7"),
    "77891": ("TITANIUM DIOXIDE", "77891", "13463-67-7"),
    "zinc oxide": ("ZINC OXIDE", "77947", "1314-13-2"),
    "ci 77947": ("ZINC OXIDE", "77947", "1314-13-2"),
    "iron oxide": ("IRON OXIDES", "77491 77492 77499", None),
    "iron oxides": ("IRON OXIDES", "77491 77492 77499", None),
    "ci 77491": ("IRON OXIDES (CI 77491)", "77491", "1309-37-1"),
    "ci 77492": ("IRON OXIDES (CI 77492)", "77492", "51274-00-1"),
    "ci 77499": ("IRON OXIDES (CI 77499)", "77499", "1317-61-9"),
    "p-hydroxyanisol": ("P-HYDROXYANISOLE", None, "150-76-5"),
    "p-hydroxyanisole": ("P-HYDROXYANISOLE", None, "150-76-5"),
    "hydroquinone methylether": ("P-HYDROXYANISOLE", None, "150-76-5"),
    "mequinol": ("P-HYDROXYANISOLE", None, "150-76-5"),
    "water": ("AQUA", None, "7732-18-5"),
    "aqua (water)": ("AQUA", None, "7732-18-5"),
    "aqua/water": ("AQUA", None, "7732-18-5"),
    "fragrance": ("PARFUM", None, None),
    "parfum (fragrance)": ("PARFUM", None, None),
}

CI_RE = re.compile(r"\bci\s*(\d{5})\b")

JENERIK = {
    "plant extract", "plant extracts", "herbal extract", "botanical extract", "natural extract",
    "fruit extract", "flower extract", "leaf extract", "extract", "essential oil", "essential oils",
    "plant oil", "vegetable oil", "natural oil", "botanical blend", "herbal blend", "active complex",
    "preservative", "preservatives", "fragrance blend", "colorant", "colourant", "dye", "pigment",
    "uv filter", "emollient", "surfactant", "thickener",
}
JENERIK_RE = re.compile(r"^(plant|herbal|botanical|natural|fruit|flower|leaf|seed|root)s?\s+(extract|oil|water|blend|complex)s?$")
BELIRSIZ_KELIME_RE = re.compile(r"\b(unspecified|unknown|not disclosed|undisclosed|proprietary|confidential|"
                                r"etc|various|bilinmiyor|belirtilmemis|gizli)\b")


def kanonik_kimlik(inci: str | None, cas: list[str] | None = None) -> tuple[str | None, str]:
    """Hesaplama toplaması için madde kimliği (carry-over anahtarı) ve gösterim adı."""
    a = inci_anahtari(inci)
    if a in ESANLAM:
        kan = ESANLAM[a][0]
        return "inci:" + inci_anahtari(kan), kan
    m = CI_RE.search(a)
    if m and f"ci {m.group(1)}" in ESANLAM:
        kan = ESANLAM[f"ci {m.group(1)}"][0]
        return "inci:" + inci_anahtari(kan), kan
    if a:
        return "inci:" + a, a.upper()
    cas = [c for c in (cas or []) if c]
    if cas:
        return "cas:" + cas[0], f"CAS {cas[0]}"
    return None, ""


def jenerik_mi(inci: str | None) -> bool:
    a = inci_anahtari(inci)
    return a in JENERIK or bool(JENERIK_RE.match(a)) or bool(BELIRSIZ_KELIME_RE.search(a))


@dataclass
class EslesmeSonucu:
    anahtar: str
    inci: str
    kural_idleri: list[str]
    yol: str                       # cas | ec | inci | esanlam | ci | yok | belirsiz
    yollar: dict[str, list[str]]   # her yolun bulduğu kurallar (izlenebilirlik)
    celiski: str | None = None
    girdi_belirsiz: str | None = None
    gecersiz_cas: list[str] = field(default_factory=list)


def eslestir(anahtar: str, inci: str, cas: list[str], ec: list[str], yk) -> EslesmeSonucu:
    """Tek bir maddeyi tek bir yetki alanı kütüphanesiyle eşleştirir."""
    yollar: dict[str, list[str]] = {}
    gecersiz = [c for c in cas if c and not cas_gecerli(c)]

    if jenerik_mi(inci):
        return EslesmeSonucu(anahtar, inci, [], "belirsiz", {}, None,
                             f"'{inci}' jenerik/belirsiz bir ad; INCI eşleştirmesi yapılmadı", gecersiz)

    def ekle(yol: str, idler: list[str]) -> None:
        if idler:
            yollar.setdefault(yol, [])
            for i in idler:
                if i not in yollar[yol]:
                    yollar[yol].append(i)

    for c in cas:
        n = cas_normalize(c)
        if n and n not in gecersiz:
            ekle("cas", yk.cas_dizini.get(n, []))
    for e in ec:
        n = ec_normalize(e)
        if n:
            ekle("ec", yk.ec_dizini.get(n, []))
    a = inci_anahtari(inci)
    ekle("inci", yk.inci_dizini.get(a, []))
    for m in CI_RE.finditer(a):
        ekle("ci", yk.ci_dizini.get(m.group(1).lstrip("0"), []))
    es = ESANLAM.get(a)
    if es:
        kan, ci, es_cas = es
        ekle("esanlam", yk.inci_dizini.get(inci_anahtari(kan), []))
        for c in (ci or "").split():
            ekle("esanlam", yk.ci_dizini.get(c, []))
        if es_cas and not cas:
            ekle("esanlam", yk.cas_dizini.get(es_cas, []))

    # tuz yolu: hiçbir doğrudan yol bulamadıysa ve ad '<katyon> <anyon>' ise, covers_salts=true kurala bağla
    if not any(yollar.values()):
        ekle("tuz", tuz_eslesmesi(a, yk))
    sira = ["cas", "ec", "inci", "ci", "esanlam", "tuz"]
    dolu = [y for y in sira if yollar.get(y)]
    if not dolu:
        return EslesmeSonucu(anahtar, inci, [], "yok", yollar, None, None, gecersiz)

    # çelişki: kimlik yolları (cas/ec) ile ad yolları (inci/ci/esanlam) hiç kesişmiyorsa
    kimlik = set(yollar.get("cas", [])) | set(yollar.get("ec", []))
    ad = set(yollar.get("inci", [])) | set(yollar.get("ci", [])) | set(yollar.get("esanlam", []))
    celiski = None
    if kimlik and ad and not (kimlik & ad):
        celiski = (f"CAS/EC ile eşleşen kurallar {sorted(kimlik)} ile INCI adıyla eşleşen kurallar "
                   f"{sorted(ad)} örtüşmüyor")
    birlesik: list[str] = []
    for y in sira:
        for i in yollar.get(y, []):
            if i not in birlesik:
                birlesik.append(i)
    return EslesmeSonucu(anahtar, inci, birlesik, dolu[0], yollar, celiski, None, gecersiz)


KATYONLAR = {"sodium", "potassium", "calcium", "magnesium", "zinc", "ammonium", "lithium", "aluminum",
             "aluminium", "copper", "silver", "strontium", "barium", "iron", "mea", "tea", "dea", "mipa",
             "disodium", "dipotassium", "trisodium", "tea-", "mea-"}


def tuz_eslesmesi(a: str, yk) -> list[str]:
    """'zinc salicylate' / 'tea-salicylate' -> covers_salts=true olan 'salicylic acid' kurallarına."""
    parcalar = a.replace("-", " ").split()
    if len(parcalar) < 2:
        return []
    anyon = parcalar[-1]
    katyon = parcalar[:-1]
    if anyon not in yk.anyon_dizini or not all(k in KATYONLAR for k in katyon):
        return []
    return list(yk.anyon_dizini[anyon])


def aday_oner(inci: str, yk, n: int = 3, esik: float = 0.88) -> list[str]:
    """Bulanık aday ÖNERİSİ (yalnız arayüz için; motor kararında kullanılmaz)."""
    a = inci_anahtari(inci)
    if not a:
        return []
    return difflib.get_close_matches(a, list(yk.inci_dizini.keys()), n=n, cutoff=esik)
