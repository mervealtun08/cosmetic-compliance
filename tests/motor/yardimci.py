"""Testler için sentetik formülasyon kurucu ve kütüphane yardımcıları."""
from __future__ import annotations

import copy
import dataclasses
from datetime import date
from decimal import Decimal

from kozmetik.dsl.ayristir import ondalik
from kozmetik.girdi.modeller import Formulasyon, HamMadde, IcerikSatiri, UrunBilgisi
from kozmetik.kurallar.kutuphane import Kutuphane, varsayilan


def urun(**kw) -> UrunBilgisi:
    v = dict(urun_kodu="T-001", urun_adi="Test urunu", yetki_alani="Her ikisi", urun_kategorisi="Yuz bakim kremi",
             durulanan=False, uygulama_bolgesi="Yuz", hedef_yas_grubu="Genel", urun_formu="Krem",
             degerlendirme_tarihi=date(2026, 12, 10), piyasaya_arz_durumu="Henuz arz edilmedi (gelistirme)",
             ilk_piyasaya_arz_tarihi=None, kimyasal_reaksiyon=False, sablon_surumu="1.1")
    v.update(kw)
    return UrunBilgisi(**v)


def hm(kod, h, *icerik, islev="Diger", durum="tam", ticari="Ticari", tedarikci="Tedarikci X"):
    """icerik: (inci, cas, b, [bmax], [kaynak], [satir], [nano])"""
    satirlar = []
    for i, s in enumerate(icerik):
        s = list(s) + [None] * (7 - len(s))
        inci, cas, b, bmax, kaynak, satir, nano = s
        satirlar.append(IcerikSatiri(
            satir_no=100 + i, ham_madde_kodu=kod, inci=inci, cas=[cas] if cas else [], ec=None,
            b_min=ondalik(b), b_max=ondalik(bmax), kaynak_tipi=kaynak or "kasitli_bilesen",
            satir_tipi=satir or "bilesim", nano=False if nano is None else nano, aciklama=None))
    return HamMadde(satir_no=1, faz="A", kod=kod, ticari_ad=ticari, tedarikci=tedarikci,
                    h=None if h is None else ondalik(h), qs=False, beyan_edilen_islev=islev,
                    dogal_kompleks=False, bilesim_durumu=durum, aciklama=None, icerikler=satirlar)


def su(h) -> HamMadde:
    return hm("HM-SU", h, ("AQUA", "7732-18-5", 100), islev="Cozucu", ticari="Deionised Water")


def formul(u: UrunBilgisi, *hms: HamMadde) -> Formulasyon:
    return Formulasyon(urun=u, ham_maddeler=list(hms))


def toplam_su(*hms: HamMadde) -> HamMadde:
    return su(Decimal(100) - sum((h.h for h in hms), Decimal(0)))


def onayli_kopya(kutuphane: Kutuphane, *kural_idleri: str) -> Kutuphane:
    """Verilen kuralları 'uzman_onayli' kabul eden sığ kütüphane kopyası (dizinler paylaşılır)."""
    yeni = copy.copy(kutuphane)
    yeni.yetki = dict(kutuphane.yetki)
    for kid in kural_idleri:
        y = "AB" if kid.startswith("EU-") else "TR"
        yk = copy.copy(yeni.yetki[y])
        yk.kurallar = dict(yk.kurallar)
        k = yk.kurallar[kid]
        yk.kurallar[kid] = dataclasses.replace(k, dogrulama_durumu="uzman_onayli", guvenilmezlik_nedenleri=[])
        yeni.yetki[y] = yk
    return yeni


def taslak_kopya(kutuphane: Kutuphane, *kural_idleri: str) -> Kutuphane:
    """Verilen kuralları verification.status = taslak kabul eden sığ kütüphane kopyası."""
    yeni = copy.copy(kutuphane)
    yeni.yetki = dict(kutuphane.yetki)
    for kid in kural_idleri:
        y = "AB" if kid.startswith("EU-") else "TR"
        yk = copy.copy(yeni.yetki[y])
        yk.kurallar = dict(yk.kurallar)
        k = yk.kurallar[kid]
        yk.kurallar[kid] = dataclasses.replace(k, dogrulama_durumu="taslak",
                                               guvenilmezlik_nedenleri=["doğrulama durumu: taslak (test)"])
        yeni.yetki[y] = yk
    return yeni


def kurallar(paket: dict, yetki: str | None = None) -> set[str]:
    return {t["kural_id"] for t in paket["tetiklenen_kurallar"] if yetki is None or t["yetki_alani"] == yetki}


def ham(paket: dict, kural_id: str) -> str:
    return next(t["ham_sonuc"] for t in paket["tetiklenen_kurallar"] if t["kural_id"] == kural_id)


K = None


def kutuphane() -> Kutuphane:
    return varsayilan()
