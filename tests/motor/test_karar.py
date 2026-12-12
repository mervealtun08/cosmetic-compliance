"""Aşama 3: karar birleştirme, güvenilirlik kapısı, yasaklar, işlev bağımlı ek seçimi."""
from datetime import date

import pytest

from kozmetik.motor.karar import degerlendir
from tests.motor.yardimci import formul, ham, hm, kurallar, kutuphane, onayli_kopya, su, taslak_kopya, toplam_su, urun

PE = ("PHENOXYETHANOL", "122-99-6", 100)


@pytest.fixture(scope="module")
def K():
    return kutuphane()


def _f(u, *hms):
    return formul(u, toplam_su(*hms), *hms)


def test_tam_sinir_otomatik_dogrulanmis_kural_uygun(K):
    assert K["AB"].kurallar["EU-V-29"].dogrulama_durumu == "otomatik_dogrulandi"
    p = degerlendir(_f(urun(), hm("HM-01", 1.0, PE, islev="Koruyucu")), K)
    assert ham(p, "EU-V-29") == "uygun"                       # C == sınır -> uygun (<=)
    assert p["karar"] == "uygun"                              # otomatik_dogrulandi kapıdan geçer


def test_taslak_kural_kesin_uygun_veremez(K):
    Kt = taslak_kopya(K, "EU-V-29", "TR-V-29")
    p = degerlendir(_f(urun(), hm("HM-01", 1.0, PE, islev="Koruyucu")), Kt)
    assert ham(p, "EU-V-29") == "uygun"
    assert p["karar"] == "uzman_incelemesi_gerekli"           # taslak kural kesin 'uygun' veremez
    assert any(c["tur"] == "kural_dogrulanmamis" for c in p["cakismalar"])


def test_gercek_taslak_kayit_kapidan_gecmez(K):
    k = K["AB"].kurallar["EU-V-56"]                           # kisit_tipi ölçütünde takılıyor (basis yok)
    assert k.dogrulama_durumu == "taslak" and not k.guvenilir
    assert any("kisit_tipi" in n for n in k.guvenilmezlik_nedenleri)


def test_onayli_kural_kesin_uygun_uretir(K):
    Ko = onayli_kopya(K, "EU-V-29", "TR-V-29")
    p = degerlendir(_f(urun(), hm("HM-01", 1.0, PE, islev="Koruyucu")), Ko)
    assert p["karar"] == "uygun"


def test_sinir_ustu_taslak_kuralla_da_uygun_degil(K):
    p = degerlendir(_f(urun(), hm("HM-01", 1.2, PE, islev="Koruyucu")), K)
    assert p["karar"] == "uygun_degil" and {"EU-V-29", "TR-V-29"} <= kurallar(p)


def test_tuz_asit_donusumu_tam_sinir(K):
    sorbat = ("POTASSIUM SORBATE", "24634-61-5", 100)
    u = urun(urun_kategorisi="Sampuan", durulanan=True, uygulama_bolgesi="Sac", urun_formu="Sivi")
    p = degerlendir(_f(u, hm("HM-01", 0.8039, sorbat, islev="Koruyucu")), K, kapi="dogrulama_haric")
    t = next(t for t in p["tetiklenen_kurallar"] if t["kural_id"] == "EU-V-4")
    assert abs(t["C_max"] - 0.6) < 0.0001 and t["sinir"] == 0.6
    assert t["ham_sonuc"] == "uygun" and p["yetki_alani_sonuclari"]["AB"] == "uygun"
    p2 = degerlendir(_f(u, hm("HM-01", 0.90, sorbat, islev="Koruyucu")), K)
    assert p2["karar"] == "uygun_degil"                         # 0.9 × 0.746437 = 0.672 > 0.6


def test_carry_over_toplam_sinir_ustu(K):
    p = degerlendir(_f(urun(), hm("HM-01", 0.6, PE, islev="Koruyucu"),
                       hm("HM-02", 1.2, ("PHENOXYETHANOL", "122-99-6", 50), ("ETHYLHEXYLGLYCERIN", "70445-33-9", 50),
                          islev="Koruyucu")), K)
    t = next(t for t in p["tetiklenen_kurallar"] if t["kural_id"] == "EU-V-29")
    assert t["C_max"] == 1.2 and p["karar"] == "uygun_degil"     # 0.6 + 0.6 > 1.0 (tek tek sınır altı)


def test_sahte_carry_over_uzman(K):
    p = degerlendir(_f(urun(), hm("HM-01", 1.0, ("PHENOXYETHANOL", "122-99-6", 50), ("PHENOXYETHANOL", "122-99-6", 50),
                                  islev="Koruyucu")), K, kapi="kapali")
    assert p["karar"] == "uzman_incelemesi_gerekli"
    assert any("sahte carry-over" in c["aciklama"] for c in p["cakismalar"])


def test_negatif_kontrol(K):
    p = degerlendir(_f(urun(), hm("HM-01", 5, ("GLYCERIN", "56-81-5", 100), islev="Nemlendirici"),
                       hm("HM-02", 3, ("GLYCERYL STEARATE", "31566-31-1", 100), islev="Emulgator")), K)
    assert p["karar"] == "uygun"
    assert p["tetiklenen_kurallar"] == [] and p["uyarilar"] == [] and p["etiket_yukumlulukleri"] == []
    gl = next(m for m in p["maddeler"] if m["inci"] == "GLYCERIN")
    assert gl["eslesme"]["AB"]["kurallar"] == []                 # GLYCERYL STEARATE ile karışmadı


def test_yas_grubu_yasagi(K):
    u = urun(urun_kategorisi="Vucut losyonu", uygulama_bolgesi="Vucut", hedef_yas_grubu="3 yas alti", urun_formu="Losyon")
    p = degerlendir(_f(u, hm("HM-01", 0.4, ("SALICYLIC ACID", "69-72-7", 100), islev="Koruyucu")), K)
    assert p["karar"] == "uygun_degil"
    t = next(t for t in p["tetiklenen_kurallar"] if t["kural_id"] == "EU-V-3")
    assert t["kategori"] == "mutlak_yasak" and "3 yaş" in t["gerekce"]


def test_aerosol_yasagi(K):
    u = urun(urun_kategorisi="Deodorant", uygulama_bolgesi="Koltuk alti", urun_formu="Aerosol")
    p = degerlendir(_f(u, hm("HM-01", 0.3, ("CHLOROBUTANOL", "57-15-8", 100), islev="Koruyucu")), K)
    assert p["karar"] == "uygun_degil" and "EU-V-11" in kurallar(p)


def _ek_ii_ornegi(K):
    for k in K["AB"].kurallar.values():
        if (k.ek == "II" and len(k.bilesen.cas) == 1 and k.kapsam.urun_kategorisi == ["all"] and not k.gereklilikler
                and not k.yururluk.gecis.arz_son and not k.bilesen.grup_mu and K["TR"].ek_sira("II", k.sira)
                and len(K["AB"].cas_dizini.get(k.bilesen.cas[0], [])) == 1):
            k.bilesen.inci = k.bilesen.inci or [k.bilesen.ad]
            return k
    raise AssertionError("örnek Ek II kaydı bulunamadı")


def test_ek_ii_yasakli_madde(K):
    k = _ek_ii_ornegi(K)
    p = degerlendir(_f(urun(), hm("HM-01", 0.01, (k.bilesen.inci[0], k.bilesen.cas[0], 100), islev="Diger")), K)
    assert p["karar"] == "uygun_degil" and k.kural_id in kurallar(p)


def test_madde_20_safsizlik_uzman(K):
    k = _ek_ii_ornegi(K)
    p = degerlendir(_f(urun(), hm("HM-01", 5, ("GLYCERIN", "56-81-5", 99.999),
                                  (k.bilesen.inci[0], k.bilesen.cas[0], 0.001, None, "safsizlik_kalinti"),
                                  islev="Nemlendirici")), K)
    t = next(t for t in p["tetiklenen_kurallar"] if t["kural_id"] == k.kural_id)
    assert t["sonuc"] == "uzman_incelemesi_gerekli" and t["kategori"] == "madde_20"
    assert p["karar"] == "uzman_incelemesi_gerekli"


def test_islev_bagimli_ek_secimi_triklokarban(K):
    u = urun(urun_kategorisi="Dus jeli", durulanan=True, uygulama_bolgesi="Vucut", urun_formu="Jel")
    tcc = ("TRICLOCARBAN", "101-20-2", 100)
    koruyucu_disi = degerlendir(_f(u, hm("HM-01", 1.0, tcc, islev="Aktif bilesen")), K, kapi="dogrulama_haric")
    assert "EU-III-100" in kurallar(koruyucu_disi) and "EU-V-23" not in kurallar(koruyucu_disi)
    assert ham(koruyucu_disi, "EU-III-100") == "uygun"           # %1,0 <= %1,5 (Ek III s.100)
    koruyucu = degerlendir(_f(u, hm("HM-01", 1.0, tcc, islev="Koruyucu")), K)
    assert "EU-V-23" in kurallar(koruyucu) and koruyucu["karar"] == "uygun_degil"   # %1,0 > %0,2 (Ek V s.23)


def test_her_ikisi_iki_sonuc(K):
    p = degerlendir(_f(urun(yetki_alani="Her ikisi"), hm("HM-01", 0.5, PE, islev="Koruyucu")), K)
    assert set(p["yetki_alani_sonuclari"]) == {"TR", "AB"}
    p = degerlendir(_f(urun(yetki_alani="TR"), hm("HM-01", 0.5, PE, islev="Koruyucu")), K)
    assert set(p["yetki_alani_sonuclari"]) == {"TR"}


def test_gecis_donemi_ek_ii(K):
    # EU-II-1730: arz yasağı 2025-05-01, piyasada bulundurma 2026-05-01
    k = K["AB"].kurallar["EU-II-1730"]
    inci = "4-METHYLBENZYLIDENE CAMPHOR"
    f_once = _f(urun(yetki_alani="AB", degerlendirme_tarihi=date(2025, 3, 1)),
                hm("HM-01", 2, (inci, k.bilesen.cas[0] if k.bilesen.cas else "36861-47-9", 100), islev="UV filtresi"))
    f_sonra = _f(urun(yetki_alani="AB", degerlendirme_tarihi=date(2025, 6, 1)),
                 hm("HM-01", 2, (inci, k.bilesen.cas[0] if k.bilesen.cas else "36861-47-9", 100), islev="UV filtresi"))
    assert "EU-II-1730" not in kurallar(degerlendir(f_once, K))
    assert degerlendir(f_sonra, K)["karar"] == "uygun_degil"


def test_uc_karar_disinda_cikti_yok(K):
    for h in (0.3, 1.0, 1.5):
        assert degerlendir(_f(urun(), hm("HM-01", h, PE, islev="Koruyucu")), K)["karar"] in (
            "uygun", "uygun_degil", "uzman_incelemesi_gerekli")


def test_formul_toplami_hatali_uzman(K):
    f = formul(urun(), su(90), hm("HM-01", 7, ("GLYCERIN", "56-81-5", 100), islev="Nemlendirici"))
    p = degerlendir(f, K)
    assert p["karar"] == "uzman_incelemesi_gerekli"
    assert any("INPUT-VALIDATION-SUM-100" in x for x in p["eksik_veriler"])
