"""Girdi doğrulama (motor davranış kuralı; kütüphaneden gelmez).

'engel' seviyesindeki her bulgu kararı en fazla uzman_incelemesi_gerekli yapar:
veri yetersizken kesin karar vermek, yanlış karar vermekten kötüdür.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from kozmetik.girdi.modeller import Formulasyon
from kozmetik.girdi.normalize import cas_gecerli, metin_anahtari

TOPLAM_TOLERANS = Decimal("0.01")
BILESIM_TOLERANS = Decimal("0.05")

GECERLI_BILESIM = {"tam", "kismi", "beyan_edilmemis"}
GECERLI_KAYNAK = {"kasitli_bilesen", "parfum_aroma_karisimi", "dogal_kompleks_madde", "safsizlik_kalinti"}
GECERLI_SATIR = {"bilesim", "alerjen_beyani"}
GECERLI_YETKI = {"tr", "ab", "her ikisi"}
# Birden çok q.s. varken miktar belirsizliği karara engel OLMAYAN işlevler (su, pH ayarı)
QS_ZARARSIZ_ISLEVLER = {"cozucu", "ph ayarlayici"}


def _s(d: Decimal) -> str:
    return format(d.normalize(), "f")

# kategori -> beklenen 'Durulanan urun mu?' (None: ikisi de olabilir)
KATEGORI_DURULAMA = {
    "sampuan": True, "dus jeli": True, "sabun / sabun bari": True,
    "yuz bakim kremi": False, "vucut losyonu": False, "serum": False, "gunes urunu": False,
    "makyaj urunu": False, "dudak urunu": False, "deodorant": False, "parfum": False,
    "goz cevresi urunu": False,
}
# kategori -> izinli uygulama bölgeleri (boş küme: kontrol yok)
KATEGORI_BOLGE = {
    "dudak urunu": {"dudak"},
    "tirnak urunu": {"tirnak"},
    "agiz bakim urunu": {"agiz mukozasi", "dis"},
    "dis beyazlatici": {"dis", "agiz mukozasi"},
    "goz cevresi urunu": {"goz cevresi", "kirpik"},
    "sampuan": {"sac"},
    "sac kremi": {"sac"},
    "sac boyasi": {"sac", "kirpik"},
    "deodorant": {"koltuk alti", "vucut"},
}


@dataclass(frozen=True)
class GirdiBulgusu:
    kod: str
    seviye: str      # engel | uyari
    mesaj: str


def dogrula(f: Formulasyon) -> list[GirdiBulgusu]:
    b: list[GirdiBulgusu] = []
    u = f.urun

    for msj in f.okuma_uyarilari:
        b.append(GirdiBulgusu("INPUT-OKUMA", "engel", msj))

    zorunlu = {
        "Urun kodu": u.urun_kodu, "Yetki alani": u.yetki_alani, "Urun kategorisi": u.urun_kategorisi,
        "Durulanan urun mu?": u.durulanan, "Uygulama bolgesi": u.uygulama_bolgesi,
        "Hedef yas grubu": u.hedef_yas_grubu, "Urun formu": u.urun_formu,
        "Degerlendirme tarihi": u.degerlendirme_tarihi, "Piyasaya arz durumu": u.piyasaya_arz_durumu,
        "Kimyasal reaksiyon var mi?": u.kimyasal_reaksiyon,
    }
    eksik = [ad for ad, v in zorunlu.items() if v is None]
    if eksik:
        b.append(GirdiBulgusu("INPUT-VALIDATION-MISSING-METADATA", "engel",
                              "Zorunlu ürün bilgisi boş: " + ", ".join(eksik)))
    if u.yetki_alani and metin_anahtari(u.yetki_alani) not in GECERLI_YETKI:
        b.append(GirdiBulgusu("INPUT-YETKI", "engel", f"Geçersiz yetki alanı: {u.yetki_alani!r}"))
    if u.kimyasal_reaksiyon:
        b.append(GirdiBulgusu("INPUT-KIMYASAL-REAKSIYON", "engel",
                              "Üretimde kimyasal reaksiyon beyan edilmiş; bitmiş ürün bileşimi girdiden farklıdır"))
    if metin_anahtari(u.piyasaya_arz_durumu).startswith("piyasaya arz edildi") and u.ilk_piyasaya_arz_tarihi is None:
        b.append(GirdiBulgusu("INPUT-ARZ-TARIHI", "uyari", "Piyasaya arz edildi ama ilk arz tarihi boş"))

    kat = metin_anahtari(u.urun_kategorisi)
    if kat in KATEGORI_DURULAMA and u.durulanan is not None and KATEGORI_DURULAMA[kat] != u.durulanan:
        b.append(GirdiBulgusu("INPUT-CATEGORY-CONFLICT", "engel",
                              f"Kategori '{u.urun_kategorisi}' ile 'Durulanan urun mu?' = "
                              f"{'Evet' if u.durulanan else 'Hayir'} çelişiyor"))
    bolge = metin_anahtari(u.uygulama_bolgesi)
    if kat in KATEGORI_BOLGE and bolge and bolge not in KATEGORI_BOLGE[kat]:
        b.append(GirdiBulgusu("INPUT-CATEGORY-CONFLICT", "engel",
                              f"Kategori '{u.urun_kategorisi}' ile uygulama bölgesi '{u.uygulama_bolgesi}' çelişiyor"))

    # --- Formül ---
    if not f.ham_maddeler:
        b.append(GirdiBulgusu("INPUT-VALIDATION-MISSING-INCI", "engel", "Formülde ham madde yok"))
    toplam = sum((hm.h for hm in f.ham_maddeler if hm.h is not None), Decimal(0))
    if any(hm.h is None for hm in f.ham_maddeler):
        b.append(GirdiBulgusu("INPUT-H-BOS", "engel", "Formül yüzdesi boş ham madde var: " +
                              ", ".join(hm.kod for hm in f.ham_maddeler if hm.h is None)))
    elif f.qs_belirsiz:
        kalan = Decimal(100) - toplam
        b.append(GirdiBulgusu("INPUT-QS", "uyari",
                              "Birden çok q.s. ham maddesi: " + ", ".join(f.qs_belirsiz) +
                              f"; her biri [0, %{_s(kalan)}] aralığında (en kötü durum) hesaplandı"))
        for hm in f.ham_maddeler:
            if not hm.qs:
                continue
            islev = metin_anahtari(hm.beyan_edilen_islev)
            # Pay kalıyorsa içerik [0, kalan] aralığında hesaplanır ve sınırı kesen olursa motor zaten
            # uzman incelemesi üretir. Pay hiç kalmıyorsa [0, 0] aralığı yanıltıcıdır -> engel.
            if kalan <= TOPLAM_TOLERANS and islev not in QS_ZARARSIZ_ISLEVLER:
                b.append(GirdiBulgusu("INPUT-QS", "engel",
                                      f"{hm.kod} ({hm.ticari_ad or '-'}) '{hm.beyan_edilen_islev}' işleviyle q.s. "
                                      f"verildi ama formülde pay kalmıyor (q.s. dışı toplam %{_s(toplam)}); "
                                      f"miktarı bilinmiyor"))
        if toplam > 100 + TOPLAM_TOLERANS:
            b.append(GirdiBulgusu("INPUT-VALIDATION-SUM-100", "engel",
                                  f"q.s. dışındaki yüzdeler toplamı %100'ü aşıyor: %{_s(toplam)}"))
    elif f.ham_maddeler and abs(toplam - 100) > TOPLAM_TOLERANS:
        b.append(GirdiBulgusu("INPUT-VALIDATION-SUM-100", "engel",
                              f"Formül yüzdeleri toplamı %100 değil: %{_s(toplam)}"))
    for hm in f.ham_maddeler:
        if hm.h is not None and hm.h < 0:
            b.append(GirdiBulgusu("INPUT-NEGATIF", "engel", f"{hm.kod}: negatif formül yüzdesi"))
        durum = hm.bilesim_durumu
        if durum not in GECERLI_BILESIM:
            b.append(GirdiBulgusu("INPUT-ENUM", "engel", f"{hm.kod}: geçersiz bileşim durumu {durum!r}"))
        if not hm.icerikler:
            b.append(GirdiBulgusu("INPUT-VALIDATION-MISSING-INCI", "engel",
                                  f"{hm.kod} ({hm.ticari_ad or '-'}): blok 3'te INCI bileşeni yok"))
            continue
        bilesim = [s for s in hm.icerikler if s.satir_tipi == "bilesim"]
        for s in hm.icerikler:
            if not s.inci:
                b.append(GirdiBulgusu("INPUT-VALIDATION-MISSING-INCI", "engel",
                                      f"{hm.kod} satır {s.satir_no}: INCI adı boş"))
            if s.kaynak_tipi not in GECERLI_KAYNAK:
                b.append(GirdiBulgusu("INPUT-ENUM", "engel",
                                      f"{hm.kod} satır {s.satir_no}: geçersiz kaynak tipi {s.kaynak_tipi!r}"))
            if s.satir_tipi not in GECERLI_SATIR:
                b.append(GirdiBulgusu("INPUT-ENUM", "engel",
                                      f"{hm.kod} satır {s.satir_no}: geçersiz satır tipi {s.satir_tipi!r}"))
            for c in s.cas:
                if not cas_gecerli(c):
                    b.append(GirdiBulgusu("INPUT-VALIDATION-INVALID-CAS", "engel",
                                          f"{hm.kod} satır {s.satir_no}: CAS numarası geçersiz ({c})"))
            if s.b_min is not None and s.b_max is not None and s.b_max < s.b_min:
                b.append(GirdiBulgusu("INPUT-ARALIK", "engel",
                                      f"{hm.kod} satır {s.satir_no}: MAX yüzde, yüzdeden küçük"))
            for v in (s.b_min, s.b_max):
                if v is not None and (v < 0 or v > 100):
                    b.append(GirdiBulgusu("INPUT-ARALIK", "engel",
                                          f"{hm.kod} satır {s.satir_no}: ham madde içi yüzde 0–100 dışında"))
        if durum == "tam" and bilesim:
            alt = sum((s.b_min if s.b_min is not None else Decimal(0)) for s in bilesim)
            ust = sum((s.b_max if s.b_max is not None else (s.b_min if s.b_min is not None else Decimal(100)))
                      for s in bilesim)
            if alt > 100 + BILESIM_TOLERANS or ust < 100 - BILESIM_TOLERANS:
                b.append(GirdiBulgusu("INPUT-VALIDATION-RAW-MATERIAL-SUM", "engel",
                                      f"{hm.kod}: 'tam' bileşim toplamı %100 değil "
                                      f"(alt %{_s(alt)}, üst %{_s(ust)})"))
    return b
