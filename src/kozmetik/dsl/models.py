"""Kanonik iç model. Motor JSON'un ham biçimiyle değil, bu modelle çalışır.

Kural: JSON'da olmayan alan None kalır (varsayılan atanmaz). JSON'un orijinal
hali `ham_kayit` içinde saklanır.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

YETKI_ALANLARI = ("TR", "AB")
KISIT_TIPLERI = ("azami_konsantrasyon", "yasak", "kosullu_izin", "etiket_yukumlulugu", "saflik_kriteri")
DOGRULAMA_DURUMLARI = ("taslak", "otomatik_dogrulandi", "uzman_onayli", "bilinmiyor")


@dataclass
class Kaynak:
    mevzuat: str                 # "AB 1223/2009" | "TR Kozmetik Ürünler Yönetmeliği"
    ek: str                      # "V"
    sira: str                    # "29"
    metin_surumu: str | None     # "CELEX 02009R1223-20260518"
    alinti: str | None           # source.verbatim
    konum: str | None            # "Annex V, reference number 29"
    dosya: str | None
    getiren_degisiklik: str | None = None


@dataclass
class Bilesen:
    ad: str
    inci: list[str]
    cas: list[str]
    ec: list[str]
    grup_id: str | None          # aynı grup toplamına giren kayıtlar (related_entries) için
    grup_mu: bool | None         # substance.is_group
    nano_form: bool              # substance.form == "nano"
    renk_indeksi: str | None
    elle_eslesme: bool           # substance.matching == "manual_review"


@dataclass
class AltLimit:
    """Ürün tipine göre alt kırılımlı azami değer (limits[] öğesi)."""
    uygulanir: list[str]          # applies_to (+ applies_to_all_of ise hepsi birlikte)
    hepsi_birlikte: bool          # applies_to_all_of
    haric_tipler: list[str]       # except_product_types
    limit_degeri: Decimal | None
    limit_birimi: str             # yuzde
    hesaplama_bazi: str           # dogrudan | asit_esdegeri | element_esdegeri | retinol_esdegeri
    esdeger_hedef: str | None     # equivalent_to ("F", "free base" ...)
    urun_formu: str | None        # spray | non_spray | aerosol | non_aerosol
    alt_bent: str | None          # subpart
    urun_metni: str | None
    kaynak_metin: str | None
    karsilastirma: str = "kucuk_esit"
    sinirsiz: bool = False        # v2.1 no_maximum: bent izinli, sayısal üst sınır yok


@dataclass
class Kapsam:
    urun_kategorisi: list[str]
    haric_urun_tipleri: list[str]
    urun_formu: str | None
    tip_formlari: dict[str, str] | None
    uygulama_bolgesi: list[str]
    durulanan: bool | None
    hedef_yas_grubu: list[str]
    beyan_edilen_islev: list[str]
    nano: bool | None             # scope.nanomaterial_covered
    nano_dayanak: str | None
    tuzlari_kapsar: bool | None = None   # scope.covers_salts (yoksa None)


@dataclass
class YasakKosulu:
    alan: str      # urun_tipi | yas | urun_formu | solunum | uygulama_bolgesi
    deger: Any
    kaynak_metin: str | None
    alt_bentler: list[str] | None = None
    istisna_tipler: list[str] | None = None
    madde_kapsami: list[str] | None = None  # yalnız bu INCI'lere uygulanır (conditions[])


@dataclass
class Gecis:
    arz_son: str | None                     # placing_prohibited_from
    piyasada_bulundurma_son: str | None     # availability_prohibited_from


@dataclass
class Yururluk:
    baslangic: str | None
    bitis: str | None
    gecis: Gecis


@dataclass
class Etiket:
    zorunlu_mu: bool
    esik_durulanmayan: Decimal | None
    esik_durulanan: Decimal | None
    metin: str | None
    grup_adi: str | None
    alt_bentler: list[str] | None = None
    esik: Decimal | None = None             # label_warning.above_percent
    urun_tipleri: list[str] | None = None


@dataclass
class Gereklilik:
    """requirements[] öğesi; motorun nasıl ele alacağı tipine göre seçilir."""
    tip: str
    ham: dict[str, Any]


@dataclass
class KuralKaydi:
    kural_id: str
    yetki_alani: str
    kaynak: Kaynak
    bilesen: Bilesen
    kisit_tip: str
    limit_degeri: Decimal | None        # tek alt sınır varsa o; birden çoksa None (limitler'e bak)
    limit_birimi: str | None
    hesaplama_bazi: str | None
    karsilastirma: str
    limitler: list[AltLimit]
    kapsam: Kapsam
    yasak_kosullari: list[YasakKosulu]
    yururluk: Yururluk
    etiketler: list[Etiket]
    gereklilikler: list[Gereklilik]
    capraz_atif: list[str]
    dogrulama_durumu: str               # verification.status: taslak | otomatik_dogrulandi | uzman_onayli | bilinmiyor
    guvenilmezlik_nedenleri: list[str]
    sema_gecerli: bool
    ham_kayit: dict[str, Any] = field(repr=False)

    @property
    def guvenilir(self) -> bool:
        return not self.guvenilmezlik_nedenleri

    @property
    def ek(self) -> str:
        return self.kaynak.ek

    @property
    def sira(self) -> str:
        return self.kaynak.sira

    def atif_metni(self) -> str:
        return f"{self.yetki_alani} Ek {self.kaynak.ek} s.{self.kaynak.sira}"
