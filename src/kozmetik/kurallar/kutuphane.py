"""Kural kütüphanesi (salt okunur).

`rules/eu` -> yetki alanı AB, `rules/tr` -> TR. İki kütüphane BİRLEŞTİRİLMEZ;
her yetki alanı kendi dizinleriyle tutulur, karşılaştırmayı motor yapar.

Bu modülde dosyaya yazan hiçbir kod yoktur (tests/motor/test_salt_okunur.py).
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from kozmetik.dsl.loader import dosya_yukle
from kozmetik.dsl.models import KuralKaydi
from kozmetik.girdi.normalize import cas_normalize, ec_normalize, inci_anahtari, metin_anahtari
from kozmetik.yollar import KURALLAR, TANIMLAR

KLASOR_YETKI = {"eu": "AB", "tr": "TR"}
ASIT_ADI_RE = re.compile(r"(?:^|(?<=\s))([a-z][a-z'-]*?)(ic|ous)\s+acid\b")


def anyon_kokleri(adlar: list[str]) -> set[str]:
    """'Salicylic acid' -> {'salicylate'}, 'Sorbic acid' -> {'sorbate'}, 'Nitrous acid' -> {'nitrite'}.
    Yalnız covers_salts=true kayıtlarda, açıkça listelenmemiş tuzları kurala bağlamak için."""
    out = set()
    for ad in adlar:
        for kok, ek in ASIT_ADI_RE.findall(metin_anahtari(ad)):
            out.add(kok + ("ate" if ek == "ic" else "ite"))
    return out
INCI_ICINDE_RE = re.compile(r"\[\s*INCI\s*:\s*([^\]]+)\]", re.I)
DIPNOT_RE = re.compile(r"\(\s*\d{1,3}\s*\)")


@dataclass
class YetkiKutuphanesi:
    yetki_alani: str
    kurallar: dict[str, KuralKaydi] = field(default_factory=dict)
    cas_dizini: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    ec_dizini: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    inci_dizini: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    ci_dizini: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    ek_sira_dizini: dict[tuple[str, str], str] = field(default_factory=dict)
    anyon_dizini: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))  # covers_salts=true

    def ekle(self, k: KuralKaydi) -> None:
        if k.kural_id in self.kurallar:
            raise ValueError(f"Yinelenen kural kimliği: {k.kural_id}")
        self.kurallar[k.kural_id] = k
        self.ek_sira_dizini[(k.kaynak.ek, k.kaynak.sira)] = k.kural_id
        if k.bilesen.renk_indeksi:
            for ci in str(k.bilesen.renk_indeksi).replace(",", " ").replace("/", " ").split():
                if ci.strip().isdigit():
                    self.ci_dizini[ci.strip().lstrip("0")].append(k.kural_id)
        for c in k.bilesen.cas:
            n = cas_normalize(c)
            if n:
                self.cas_dizini[n].append(k.kural_id)
        for e in k.bilesen.ec:
            n = ec_normalize(e)
            if n:
                self.ec_dizini[n].append(k.kural_id)
        if k.kapsam.tuzlari_kapsar is True:
            for anyon in anyon_kokleri(list(k.bilesen.inci) + [k.bilesen.ad]):
                if k.kural_id not in self.anyon_dizini[anyon]:
                    self.anyon_dizini[anyon].append(k.kural_id)
        adlar = list(k.bilesen.inci)
        # INCI yoksa kimyasal ad da eşleştirme anahtarı olabilir (Ek II kayıtlarının çoğu).
        # Ad içine gömülü "[INCI: X]" ayıklanır; "( 12)" dipnot işaretleri atılır.
        if k.bilesen.ad:
            adlar += [x.strip() for x in INCI_ICINDE_RE.findall(k.bilesen.ad)]
            if not k.bilesen.grup_mu:
                temiz = DIPNOT_RE.sub("", INCI_ICINDE_RE.sub("", k.bilesen.ad))
                temiz = re.sub(r"\[\s*\]", "", temiz).strip(" ;,")
                adlar.append(temiz)
        for a in adlar:
            n = inci_anahtari(a)
            if n and k.kural_id not in self.inci_dizini[n]:
                self.inci_dizini[n].append(k.kural_id)

    def ek_sira(self, ek: str, sira: str) -> KuralKaydi | None:
        rid = self.ek_sira_dizini.get((ek, sira))
        return self.kurallar.get(rid) if rid else None


@dataclass
class Kutuphane:
    yetki: dict[str, YetkiKutuphanesi]
    hiyerarsi: dict[str, list[str]]
    urun_formlari: dict
    yukleme_hatalari: list[str]
    dis_mevzuat: list = field(default_factory=list)   # definitions/kapsam_disi_mevzuat.json (kural değil)

    def __getitem__(self, yetki_alani: str) -> YetkiKutuphanesi:
        return self.yetki[yetki_alani]

    def tum_kurallar(self):
        for y in self.yetki.values():
            yield from y.kurallar.values()

    def kural(self, kural_id: str) -> KuralKaydi | None:
        for y in self.yetki.values():
            if kural_id in y.kurallar:
                return y.kurallar[kural_id]
        return None

    def ust_tipler(self, tip: str) -> list[str]:
        """Tipin hiyerarşideki bütün üst tipleri (geçişli)."""
        sonuc: list[str] = []
        yigin = [tip]
        while yigin:
            t = yigin.pop()
            for u in self.hiyerarsi.get(t, []):
                if u not in sonuc:
                    sonuc.append(u)
                    yigin.append(u)
        return sonuc

    def alt_tipler(self, tip: str) -> list[str]:
        return [t for t in self.hiyerarsi if tip in self.ust_tipler(t)]


def _json(yol: Path) -> dict:
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def yukle(kurallar_klasoru: Path = KURALLAR, tanimlar_klasoru: Path = TANIMLAR) -> Kutuphane:
    yetkiler: dict[str, YetkiKutuphanesi] = {}
    hatalar: list[str] = []
    for klasor, yetki in KLASOR_YETKI.items():
        yk = YetkiKutuphanesi(yetki)
        for p in sorted((kurallar_klasoru / klasor).glob("*.json")):
            try:
                k = dosya_yukle(p)
            except Exception as e:  # bozuk dosya motoru durdurmaz, raporlanır
                hatalar.append(f"{p.name}: {e}")
                continue
            if k.yetki_alani != yetki:
                hatalar.append(f"{p.name}: klasör {yetki} ama kayıt {k.yetki_alani}")
            yk.ekle(k)
        yetkiler[yetki] = yk
    hiyerarsi = {}
    hp = tanimlar_klasoru / "product_type_hierarchy.json"
    if hp.exists():
        hiyerarsi = _json(hp).get("parents", {})
    fp = tanimlar_klasoru / "product_forms.json"
    formlar = _json(fp) if fp.exists() else {}
    dp = tanimlar_klasoru / "kapsam_disi_mevzuat.json"
    dis = _json(dp).get("entries", []) if dp.exists() else []
    return Kutuphane(yetkiler, hiyerarsi, formlar, hatalar, dis)


@lru_cache(maxsize=1)
def varsayilan() -> Kutuphane:
    return yukle()
