"""Altın değer testleri (regresyon koruması).

Değerlendirme paketini KULLANMAZ. Her vaka sentetiktir; beklenen karar ve tetiklenen
kural kimlikleri kural kayıtlarına bakılarak ELLE hesaplanmıştır (hesap yorumda).
Kapı modu her satırda açıkça yazılıdır: 'tam' görevin zorunlu davranışı,
'dogrulama_haric' motor mantığını taslak durumundan bağımsız sınar.
"""
from datetime import date

import pytest

from kozmetik.motor.karar import degerlendir
from tests.motor.yardimci import formul, hm, kurallar, kutuphane, toplam_su, urun

PE = ("PHENOXYETHANOL", "122-99-6", 100)
SORBAT = ("POTASSIUM SORBATE", "24634-61-5", 100)
SAMPUAN = dict(urun_kategorisi="Sampuan", durulanan=True, uygulama_bolgesi="Sac", urun_formu="Sivi")
DUS = dict(urun_kategorisi="Dus jeli", durulanan=True, uygulama_bolgesi="Vucut", urun_formu="Jel")
GUNES_YUZ = dict(urun_kategorisi="Gunes urunu", uygulama_bolgesi="Yuz", urun_formu="Losyon")


def V(u, *hms):
    return formul(u, toplam_su(*hms), *hms)


ALTIN = [
    # (ad, formül, kapı, beklenen karar, kural kimlikleri (AB) altkümesi)
    ("G01 fenoksietanol %0,95 < %1 (Ek V s.29, otomatik_dogrulandi) -> uygun",
     V(urun(), hm("HM-01", 0.95, PE, islev="Koruyucu")), "tam", "uygun", {"EU-V-29"}),
    ("G02 fenoksietanol %1,2 > %1 -> uygun değil",
     V(urun(), hm("HM-01", 1.2, PE, islev="Koruyucu")), "tam", "uygun_degil", {"EU-V-29"}),
    ("G03 fenoksietanol tam sınır %1,0 -> uygun (mantık)",
     V(urun(), hm("HM-01", 1.0, PE, islev="Koruyucu")), "dogrulama_haric", "uygun", {"EU-V-29"}),
    ("G04 potasyum sorbat %0,8039 × 0,746437 = %0,6000 (Ek V s.4 %0,6 asit) -> uygun",
     V(urun(**SAMPUAN), hm("HM-01", 0.8039, SORBAT, islev="Koruyucu")), "dogrulama_haric", "uygun", {"EU-V-4"}),
    ("G05 potasyum sorbat %0,90 -> %0,672 asit > %0,6 -> uygun değil",
     V(urun(**SAMPUAN), hm("HM-01", 0.90, SORBAT, islev="Koruyucu")), "tam", "uygun_degil", {"EU-V-4"}),
    ("G06 carry-over 0,6 + 2×30/100=0,6 -> %1,2 > %1",
     V(urun(), hm("HM-01", 0.6, PE, islev="Koruyucu"),
       hm("HM-02", 2, ("PHENOXYETHANOL", "122-99-6", 30), ("AQUA", "7732-18-5", 70), islev="Koruyucu")),
     "tam", "uygun_degil", {"EU-V-29"}),
    ("G07 sahte carry-over (aynı HM'de iki satır) -> uzman",
     V(urun(), hm("HM-01", 1, ("PHENOXYETHANOL", "122-99-6", 50), ("PHENOXYETHANOL", "122-99-6", 50),
                  islev="Koruyucu")), "dogrulama_haric", "uzman_incelemesi_gerekli", {"EU-V-29"}),
    ("G08 negatif kontrol: gliserin + gliseril stearat -> uygun, kural yok",
     V(urun(), hm("HM-01", 5, ("GLYCERIN", "56-81-5", 100), islev="Nemlendirici"),
       hm("HM-02", 3, ("GLYCERYL STEARATE", "31566-31-1", 100), islev="Emulgator")), "tam", "uygun", set()),
    ("G09 salisilik asit %0,4 koruyucu, 3 yaş altı (Ek V s.3) -> uygun değil",
     V(urun(urun_kategorisi="Vucut losyonu", uygulama_bolgesi="Vucut", hedef_yas_grubu="3 yas alti",
            urun_formu="Losyon"), hm("HM-01", 0.4, ("SALICYLIC ACID", "69-72-7", 100), islev="Koruyucu")),
     "tam", "uygun_degil", {"EU-V-3"}),
    ("G10 klorobutanol aerosol deodorant (Ek V s.11 sprey olmayan) -> uygun değil",
     V(urun(urun_kategorisi="Deodorant", uygulama_bolgesi="Koltuk alti", urun_formu="Aerosol"),
       hm("HM-01", 0.3, ("CHLOROBUTANOL", "57-15-8", 100), islev="Koruyucu")), "tam", "uygun_degil", {"EU-V-11"}),
    ("G11 glutaral pompalı sprey (Ek V s.48 sprey olmayan) -> uygun değil",
     V(urun(urun_kategorisi="Vucut losyonu", uygulama_bolgesi="Vucut", urun_formu="Sprey (pompali)"),
       hm("HM-01", 0.05, ("GLUTARAL", "111-30-8", 100), islev="Koruyucu")), "tam", "uygun_degil", {"EU-V-48"}),
    ("G12 triklokarban %1,0 koruyucu dışı duş jeli (Ek III s.100 %1,5) -> uygun (mantık)",
     V(urun(**DUS), hm("HM-01", 1.0, ("TRICLOCARBAN", "101-20-2", 100), islev="Aktif bilesen")),
     "dogrulama_haric", "uygun", {"EU-III-100"}),
    ("G13 triklokarban %1,0 koruyucu (Ek V s.23 %0,2) -> uygun değil",
     V(urun(**DUS), hm("HM-01", 1.0, ("TRICLOCARBAN", "101-20-2", 100), islev="Koruyucu")),
     "tam", "uygun_degil", {"EU-V-23"}),
    ("G14 benzofenon-3 %6 yüz güneş ürünü (Ek VI s.4 yüz %6, tam sınır) -> ham uygun; ama EU-VI-4'te serbest "
     "metin koşul var (structuring.other_conditions=none), taslak hariç bile kapı geçilmez -> uzman",
     V(urun(yetki_alani="AB", **GUNES_YUZ), hm("HM-01", 6, ("BENZOPHENONE-3", "131-57-7", 100), islev="UV filtresi")),
     "dogrulama_haric", "uzman_incelemesi_gerekli", {"EU-VI-4"}),
    ("G15 benzofenon-3 %3 vücut güneş ürünü (Ek VI s.4 vücut %2,2) -> uygun değil",
     V(urun(yetki_alani="AB", urun_kategorisi="Gunes urunu", uygulama_bolgesi="Vucut", urun_formu="Losyon"),
       hm("HM-01", 3, ("BENZOPHENONE-3", "131-57-7", 100), islev="UV filtresi")), "tam", "uygun_degil", {"EU-VI-4"}),
    ("G16 4-MBC 2025-06-01 (Ek II s.1730, arz yasağı 2025-05-01) -> uygun değil",
     V(urun(yetki_alani="AB", degerlendirme_tarihi=date(2025, 6, 1)),
       hm("HM-01", 2, ("4-METHYLBENZYLIDENE CAMPHOR", "36861-47-9", 100), islev="UV filtresi")),
     "tam", "uygun_degil", {"EU-II-1730"}),
    ("G17 kimyasal reaksiyon beyanı + kısıtsız formül -> uzman",
     V(urun(kimyasal_reaksiyon=True), hm("HM-01", 5, ("GLYCERIN", "56-81-5", 100), islev="Nemlendirici")),
     "tam", "uzman_incelemesi_gerekli", set()),
]


@pytest.fixture(scope="module")
def K():
    return kutuphane()


@pytest.mark.parametrize("ad,f,kapi,beklenen,kural_idleri", ALTIN, ids=[a[0][:3] for a in ALTIN])
def test_altin(K, ad, f, kapi, beklenen, kural_idleri):
    p = degerlendir(f, K, kapi=kapi)
    assert p["karar"] == beklenen, (ad, p["karar_gerekcesi"])
    assert kural_idleri <= kurallar(p, "AB"), (ad, kurallar(p, "AB"))
    if not kural_idleri:
        assert kurallar(p, "AB") == set()
