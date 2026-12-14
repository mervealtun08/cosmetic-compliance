"""Kapanış turu (2026-12-14): kütüphanedeki yeni yapıların motor karşılıkları.

G1.1 Ek II adındaki kullanım amacı ve istisnalar; G1.2 sayısal sınırı olmayan bent (no_maximum);
G2.1/G2.2 kısmen eşlenmiş kapsam; G4.3 yetki alanına göre madde atıfları.
"""
import pytest

from kozmetik.motor.karar import degerlendir
from tests.motor.yardimci import formul, hm, kutuphane, toplam_su, urun


@pytest.fixture(scope="module")
def K():
    return kutuphane()


def _f(u, *hms):
    return formul(u, toplam_su(*hms), *hms)


def _t(p, kid):
    return [t for t in p["tetiklenen_kurallar"] if t["kural_id"] == kid]


DIETIL_MALEAT = ("DIETHYL MALEATE", "141-05-9", 100)


def test_koku_amacli_yasak_koku_disi_islevde_uygulanmaz(K):
    # EU-II-426 "Diethyl maleate, when used as a fragrance ingredient": kasıtlı bileşen, işlevi koku değil
    p = degerlendir(_f(urun(), hm("HM-01", 0.1, DIETIL_MALEAT, islev="Cozucu")), K)
    assert not _t(p, "EU-II-426")
    assert any("EU-II-426" in u and "uygulanmadı" in u for u in p["uyarilar"])


def test_koku_amacli_yasak_parfum_islevinde_uygulanir(K):
    p = degerlendir(_f(urun(), hm("HM-01", 0.1, DIETIL_MALEAT, islev="Parfum / aroma")), K)
    assert [t["sonuc"] for t in _t(p, "EU-II-426")] == ["uygun_degil"]
    p2 = degerlendir(_f(urun(), hm("HM-01", 0.1, DIETIL_MALEAT + (None, "parfum_aroma_karisimi"))), K)
    assert [t["sonuc"] for t in _t(p2, "EU-II-426")] == ["uygun_degil"]


def test_koku_amacli_yasak_islev_belirsizse_uzman(K):
    p = degerlendir(_f(urun(), hm("HM-01", 0.1, DIETIL_MALEAT, islev="Diger")), K)
    assert [t["sonuc"] for t in _t(p, "EU-II-426")] == ["uzman_incelemesi_gerekli"]


def test_ek_ii_istisnasi_baska_ek_girisiyle_eslesince_uygulanmaz(K):
    # EU-II-1339 hidrokinon "with the exception of entry 14 in Annex III": madde III-14 ile de eşleşiyor
    u = urun(urun_kategorisi="Tirnak urunu", uygulama_bolgesi="Tirnak", urun_formu="Sivi")
    p = degerlendir(_f(u, hm("HM-01", 0.01, ("HYDROQUINONE", "123-31-9", 100), islev="Diger")), K)
    assert not _t(p, "EU-II-1339")
    assert _t(p, "EU-III-14")
    assert any("EU-II-1339" in x and "EU-III-14" in x for x in p["uyarilar"])


def test_sayisal_siniri_olmayan_bent_izinsiz_sayilmaz(K):
    # EU-III-166 trans-2-hexenal: f "(a) Oral products (b) Other products", g yalnız "(b) 0,002 %".
    # Diş macununda (a) bendi: sınır yok; (b) %0,002 UYGULANMAZ (eskiden other_products oral ürünü de kapsıyordu)
    u = urun(urun_kategorisi="Agiz bakim urunu", durulanan=True, uygulama_bolgesi="Dis", urun_formu="Macun")
    p = degerlendir(_f(u, hm("HM-01", 0.01, ("TRANS-2-HEXENAL", "6728-26-3", 100), islev="Parfum / aroma")), K)
    t = _t(p, "EU-III-166")
    assert t and t[0]["ham_sonuc"] == "uygun" and t[0]["sinir"] is None


def test_naoh_ph_ayarlayici_kremde_izinsiz_sayilmaz(K):
    # GF-077 türü: III-15a (d) "Other uses as pH adjuster" kök nedeninden (no_maximum + pH koşulu)
    naoh = ("SODIUM HYDROXIDE", "1310-73-2", 100)
    p = degerlendir(_f(urun(), hm("HM-01", 0.2, naoh, islev="pH ayarlayici")), K)
    sonuclar = {t["sonuc"] for t in _t(p, "EU-III-15a") + _t(p, "TR-III-15a")}
    assert "uygun_degil" not in sonuclar and sonuclar


def test_kismen_eslenmis_kapsam_disi_urun_icin_belirsiz(K):
    # EU-III-12: "(b) Skin products" eşlenemedi -> kapsam [..., unmapped_scope]; yüz kremi eşlenen tiplere girmiyor
    # ama eşlenmemiş bent onu kapsıyor olabilir: "kapsam dışı / izinli değil" DENMEZ
    p = degerlendir(_f(urun(), hm("HM-01", 1.0, ("HYDROGEN PEROXIDE", "7722-84-1", 100), islev="Diger")), K)
    t = _t(p, "EU-III-12")
    assert t and all(x["sonuc"] != "uygun_degil" for x in t)


def test_madde_atiflari_yetki_alanina_gore(K):
    # Ek II maddesi yalnız safsızlık: AB Article 17, TR Madde 20 (definitions/article_mapping.json)
    k = K["AB"].kurallar["EU-II-248"]
    p = degerlendir(_f(urun(), hm("HM-01", 5, ("GLYCERIN", "56-81-5", 99.999),
                                  ("POTASSIUM NITRITE", k.bilesen.cas[0], 0.001, None, "safsizlik_kalinti"),
                                  islev="Nemlendirici")), K)
    ab = [t["gerekce"] for t in p["tetiklenen_kurallar"] if t["yetki_alani"] == "AB" and t["kategori"] == "madde_20"]
    tr = [t["gerekce"] for t in p["tetiklenen_kurallar"] if t["yetki_alani"] == "TR" and t["kategori"] == "madde_20"]
    assert ab and all("Article 17" in g for g in ab)
    assert tr and all("Madde 20" in g for g in tr)
