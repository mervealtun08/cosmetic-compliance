"""Alerjen etiket yükümlülüğü: eşik altı/üstü, Madde 22(1)(f), gruplanmış alerjen toplamı."""
import pytest

from kozmetik.motor.karar import degerlendir
from tests.motor.yardimci import formul, hm, kutuphane, toplam_su, urun


@pytest.fixture(scope="module")
def K():
    return kutuphane()


def _parfum(b_linalool, h=1.0, kaynak="parfum_aroma_karisimi"):
    return hm("HM-P", h, ("PARFUM", None, 100, None, kaynak),
              ("LINALOOL", "78-70-6", b_linalool, None, kaynak, "alerjen_beyani"), islev="Parfum / aroma")


def _etiket(p, inci):
    return [e for e in p["etiket_yukumlulukleri"] if e["yetki_alani"] == "AB" and inci in e["inci"]]


def test_esik_ustu_durulanmayan(K):
    p = degerlendir(formul(urun(), toplam_su(_parfum(0.2)), _parfum(0.2)), K)     # 1 × 0.2/100 = 0.002 > 0.001
    assert _etiket(p, "LINALOOL")


def test_esik_alti_durulanmayan(K):
    p = degerlendir(formul(urun(), toplam_su(_parfum(0.05)), _parfum(0.05)), K)   # 0.0005 < 0.001
    assert not _etiket(p, "LINALOOL")


def test_durulanan_esik_daha_yuksek(K):
    u = urun(urun_kategorisi="Dus jeli", durulanan=True, uygulama_bolgesi="Vucut", urun_formu="Jel")
    p = degerlendir(formul(u, toplam_su(_parfum(0.5)), _parfum(0.5)), K)          # 0.005 < 0.01
    assert not _etiket(p, "LINALOOL")
    p = degerlendir(formul(u, toplam_su(_parfum(1.5)), _parfum(1.5)), K)          # 0.015 > 0.01
    assert _etiket(p, "LINALOOL")


def test_madde_22_1_f_dogrudan_eklenen(K):
    lin = hm("HM-L", 0.0002, ("LINALOOL", "78-70-6", 100), islev="Parfum / aroma")   # 0.0002 < 0.001 ama kasıtlı
    p = degerlendir(formul(urun(), toplam_su(lin), lin), K)
    e = _etiket(p, "LINALOOL")
    assert e and "22(1)(f)" in e[0]["gerekce"]


def test_gruplanmis_alerjen_toplami(K):
    # Ek III s.157 'Rose Ketones' grubu (kütüphanede tek kayıt, birden çok INCI, declared_as = grup adı)
    k = K["AB"].kurallar["EU-III-157"]
    ad = next(e.grup_adi for e in k.etiketler if e.grup_adi)
    # her biri 0.0006 (< 0.001), toplam 0.0012 (> 0.001)
    karisim = hm("HM-P", 1.0, ("PARFUM", None, 100, None, "parfum_aroma_karisimi"),
                 (k.bilesen.inci[0], None, 0.06, None, "parfum_aroma_karisimi", "alerjen_beyani"),
                 ("Rose ketone 4 (Damascenone)", None, 0.06, None, "parfum_aroma_karisimi", "alerjen_beyani"),
                 islev="Parfum / aroma")
    p = degerlendir(formul(urun(), toplam_su(karisim), karisim), K)
    grup = [e for e in p["etiket_yukumlulukleri"] if e["yetki_alani"] == "AB" and e["grup_adi"] == ad]
    assert grup and abs(grup[0]["C"] - 0.0012) < 1e-9


def test_alerjen_karar_degistirmez(K):
    p = degerlendir(formul(urun(), toplam_su(_parfum(0.2)), _parfum(0.2)), K)
    assert p["karar"] == "uygun"
