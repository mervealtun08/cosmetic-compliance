"""Test kümesi kimlik eşlemesi, kapsam raporu ve metrik tanımları."""
import pytest

from kozmetik.degerlendirme.indeks import kural_kimlikleri
from kozmetik.degerlendirme.istatistik import mcnemar, wilson
from kozmetik.degerlendirme.metrikler import Satir, hedef_durumu, siniflandirma
from kozmetik.kurallar.esleme import esle
from tests.motor.yardimci import kutuphane


@pytest.fixture(scope="module")
def K():
    return kutuphane()


def test_kimlik_ayiklama():
    assert kural_kimlikleri("ANNEX-V-1 (Benzoic acid oral <= 1.7%) / ANNEX-V-4 / REG-2024/996 HM-05") == \
        ["ANNEX-V-1", "ANNEX-V-4", "REG-2024/996"]


def test_esleme_turleri(K):
    s = {r["test_kural_id"]: r for r in esle(["ANNEX-V-29", "ANNEX-V", "CARRYOVER-GLDA", "INPUT-VALIDATION-SUM-100",
                                              "REACH-ANNEX-XVII-70", "ANNEX-VI-27a", "EK-II-1577"], K)}
    assert s["ANNEX-V-29"]["eslesme_turu"] == "birebir" and s["ANNEX-V-29"]["kutuphane_kural_id"] == "EU-V-29;TR-V-29"
    assert s["ANNEX-V"]["eslesme_turu"] == "coklu"
    assert s["CARRYOVER-GLDA"]["eslesme_turu"] == "motor_kurali"
    assert s["INPUT-VALIDATION-SUM-100"]["eslesme_turu"] == "motor_kurali"
    assert s["REACH-ANNEX-XVII-70"]["eslesme_turu"] == "eslenemedi"
    assert s["ANNEX-VI-27a"]["eslesme_turu"] == "birebir"


def test_metrik_tanimlari():
    satirlar = [Satir("1", "uygun_degil", "uygun_degil"), Satir("2", "uygun_degil", "uygun"),
                Satir("3", "uygun", "uygun_degil"), Satir("4", "uygun", "uygun"),
                Satir("5", "uygun", "uzman_incelemesi_gerekli"), Satir("6", "uzman_incelemesi_gerekli", "uygun")]
    m = siniflandirma(satirlar)
    assert (m["TP"], m["FN"], m["FP"], m["TN"]) == (1, 1, 1, 1)
    assert m["M1_FNR"] == 0.5 and m["M2_kesinlik"] == 0.5 and m["M3_duyarlilik"] == 0.5 and m["M4_F1"] == 0.5
    assert m["M8_kapsama"] == 5 / 6                    # uzman kararı paydada
    assert m["cekimser_referansi_guvenli"] == 1


def test_payda_sifirsa_tanimsiz():
    m = siniflandirma([Satir("1", "uygun", "uzman_incelemesi_gerekli")])
    assert m["M1_FNR"] is None and m["M2_kesinlik"] is None and hedef_durumu("M1", None) == "tanımsız"


def test_istatistik():
    lo, hi = wilson(95, 100)
    assert lo < 0.95 < hi
    assert wilson(0, 0) is None
    assert mcnemar(0, 0)["p"] is None
    assert mcnemar(10, 0)["p"] < 0.01
