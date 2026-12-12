"""Düzeltme turu: verification alanı, covers_salts, tuz yolu."""
import json

import pytest

from kozmetik.kurallar.statu import kayitlari_oku, statu_hesapla
from kozmetik.kurallar.tuzlar import covers_salts
from kozmetik.motor.eslestirme import eslestir
from kozmetik.yollar import KURALLAR
from tests.motor.yardimci import kutuphane


@pytest.fixture(scope="module")
def kayitlar():
    return {rid: d for rid, (_, d) in kayitlari_oku(KURALLAR).items()}


def test_her_kayitta_verification_tutarli(kayitlar):
    for rid, d in kayitlar.items():
        v = d["verification"]
        assert v["status"] in ("taslak", "otomatik_dogrulandi"), rid       # uzman_onayli bu turda verilmedi
        assert v["by"] is None, rid                                         # hiçbir isim yazılmadı
        assert (v["status"] == "taslak") == bool(v["failed_checks"]), rid
        if v["status"] == "otomatik_dogrulandi":
            assert sorted(v["checks"]) == sorted(["sema", "kaynak", "kisit_tipi", "kapsam", "ab_tr_tutarlilik"])


def test_kayitli_statu_olcutlerle_ayni(kayitlar):
    """Kütüphanedeki statüler ölçütlerden yeniden hesaplanınca aynı çıkar (elle oynanmamış)."""
    yeniden = statu_hesapla(kayitlar, "2026-12-11")
    farkli = [rid for rid, d in kayitlar.items()
              if {k: v for k, v in d["verification"].items() if k != "date"}
              != {k: v for k, v in yeniden[rid].items() if k != "date"}]
    assert farkli == []


def test_motor_kapisi_verification_okur():
    K = kutuphane()
    for k in K.tum_kurallar():
        st = (k.ham_kayit.get("verification") or {}).get("status")
        assert k.dogrulama_durumu == st
        assert k.guvenilir == (st in ("otomatik_dogrulandi", "uzman_onayli"))


@pytest.mark.parametrize("ad,beklenen", [
    ("Salicylic acid and its salts", True),
    ("Hexa-2,4-dienoic acid and its salts", True),
    ("Salisilik asit ve tuzları", True),
    ("Benzoic acid and its sodium salt", False),
    ("Formik asit ve onun sodyum tuzu", False),
    ("Trichloroacetic acid", False),
    ("6-Methoxy-2,3-Pyridinediamine and its HCl salt, when used as a substance in hair dye products", False),
    ("Pentachlorophenol and its alkali salts", None),
    ("Oxalic acid, its esters and alkaline salts", None),
])
def test_covers_salts_baslik_metninden(ad, beklenen):
    assert covers_salts(ad)[0] is beklenen


def test_covers_salts_null_kayit_taslak(kayitlar):
    d = kayitlar["EU-II-1012"]
    assert d["scope"]["covers_salts"] is None and d["verification"]["status"] == "taslak"
    assert any("covers_salts" in f for f in d["verification"]["failed_checks"])


def test_tuz_yolu():
    K = kutuphane()
    e = eslestir("x", "ZINC SALICYLATE", [], [], K["AB"])
    assert e.yol == "tuz" and e.kural_idleri == ["EU-V-3"]
    assert eslestir("x", "MAGNESIUM SORBATE", [], [], K["AB"]).kural_idleri == ["EU-V-4"]
    # covers_salts=false kural (V-1 'Benzoic acid and its sodium salt') listelenmemiş tuzu yakalamaz
    assert "EU-V-1" not in eslestir("x", "MAGNESIUM BENZOATE", [], [], K["AB"]).kural_idleri
    # katyon olmayan önek: eşleşme yok
    assert eslestir("x", "POLYSTYRENE SULFONATE", [], [], K["AB"]).kural_idleri == []


# ---------------------------------------------------------------- Adım 3
from kozmetik.motor.karar import degerlendir  # noqa: E402
from tests.motor.yardimci import formul, hm, toplam_su, urun  # noqa: E402


def test_kapsam_disi_mevzuat_d5_uzmana_duser():
    K = kutuphane()
    d5 = hm("HM-01", 15, ("CYCLOPENTASILOXANE", "541-02-6", 100), islev="Cozucu")
    p = degerlendir(formul(urun(yetki_alani="AB", urun_kategorisi="Serum"), toplam_su(d5), d5), K)
    assert p["kapsam_disi"] is True and p["karar"] == "uzman_incelemesi_gerekli"
    assert any(c["tur"] == "kapsam_disi_mevzuat" and c["engelleyici"] for c in p["cakismalar"])
    # TR için kayıt yok: kapsam dışı işareti yalnız AB'de
    p = degerlendir(formul(urun(yetki_alani="TR", urun_kategorisi="Serum"), toplam_su(d5), d5), K)
    assert p["kapsam_disi"] is False


def test_naoh_ph_ayarlayici_izinsiz_sayilmaz():
    """III-15a (d) 'Other uses as pH adjuster': duş jelinde NaOH kapsam dışı kullanım DEĞİL; pH bilinmediğinden uzman."""
    K = kutuphane()
    naoh = hm("HM-01", 0.2, ("SODIUM HYDROXIDE", "1310-73-2", 100), islev="pH ayarlayici")
    u = urun(urun_kategorisi="Dus jeli", durulanan=True, uygulama_bolgesi="Vucut", urun_formu="Jel")
    p = degerlendir(formul(u, toplam_su(naoh), naoh), K)
    t = [t for t in p["tetiklenen_kurallar"] if t["kural_id"] in ("EU-III-15a", "TR-III-15a")]
    assert t and all(x["sonuc"] != "uygun_degil" for x in t)
    assert p["karar"] == "uzman_incelemesi_gerekli"
    assert any("pH" in x["gerekce"] for x in t)
