"""Vaka (formülasyon) girdi modeli — şablon v1.1'in üç bloğu.

Boş hücre = bilinmiyor = None (sıfır DEĞİL).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class UrunBilgisi:
    urun_kodu: str | None
    urun_adi: str | None
    yetki_alani: str | None            # TR | AB | Her ikisi (ham)
    urun_kategorisi: str | None
    durulanan: bool | None
    uygulama_bolgesi: str | None
    hedef_yas_grubu: str | None
    urun_formu: str | None
    degerlendirme_tarihi: date | None
    piyasaya_arz_durumu: str | None
    ilk_piyasaya_arz_tarihi: date | None
    kimyasal_reaksiyon: bool | None
    sablon_surumu: str | None
    ham: dict = field(default_factory=dict)


@dataclass
class IcerikSatiri:
    """Blok 3: ham madde içindeki bir INCI bileşeni."""
    satir_no: int
    ham_madde_kodu: str
    inci: str | None
    cas: list[str]
    ec: str | None
    b_min: Decimal | None              # Ham madde icindeki yuzde (%)
    b_max: Decimal | None              # ... - MAX (%)
    kaynak_tipi: str | None            # kasitli_bilesen | parfum_aroma_karisimi | dogal_kompleks_madde | safsizlik_kalinti
    satir_tipi: str | None             # bilesim | alerjen_beyani
    nano: bool | None
    aciklama: str | None
    ham_cas: str | None = None


@dataclass
class HamMadde:
    """Blok 2: formüldeki bir ham madde."""
    satir_no: int
    faz: str | None
    kod: str
    ticari_ad: str | None
    tedarikci: str | None
    h: Decimal | None                  # Formuldeki yuzde (%) — aralıkta alt değer
    qs: bool                           # 'q.s.' ile verilmiş
    beyan_edilen_islev: str | None
    dogal_kompleks: bool | None
    bilesim_durumu: str | None         # tam | kismi | beyan_edilmemis
    aciklama: str | None
    icerikler: list[IcerikSatiri] = field(default_factory=list)
    h_ust: Decimal | None = None       # yalnız birden çok q.s. varken: [h, h_ust] aralığı

    @property
    def h_alt(self) -> Decimal | None:
        return self.h

    @property
    def h_ust_deger(self) -> Decimal | None:
        return self.h_ust if self.h_ust is not None else self.h


@dataclass
class Formulasyon:
    urun: UrunBilgisi
    ham_maddeler: list[HamMadde]
    okuma_uyarilari: list[str] = field(default_factory=list)
    qs_belirsiz: list[str] = field(default_factory=list)   # birden çok q.s. -> aralıklı H
    sahipsiz_icerikler: list[IcerikSatiri] = field(default_factory=list)  # blok 2'de karşılığı yok
    kaynak_dosya: str | None = None

    def ham_madde(self, kod: str) -> HamMadde | None:
        for hm in self.ham_maddeler:
            if hm.kod == kod:
                return hm
        return None
