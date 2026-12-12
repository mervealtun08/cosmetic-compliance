"""Birim testleri: yüzde/ppm/ppb dönüşümleri ve sınır değer karşılaştırması (formda açıkça isteniyor)."""
from decimal import Decimal as D

import pytest

from kozmetik.dsl.ayristir import deger_ayristir, ondalik
from kozmetik.motor.hesaplama import birim_cevir, sinir_karsilastir
from kozmetik.motor.molar import katsayi


@pytest.mark.parametrize("deger,kaynak,hedef,beklenen", [
    (D("1"), "yuzde", "ppm", D("10000")),
    (D("0.0001"), "yuzde", "ppm", D("1")),
    (D("1"), "ppm", "yuzde", D("0.0001")),
    (D("1"), "yuzde", "ppb", D("10000000")),
    (D("50"), "ppb", "ppm", D("0.05")),
    (D("0.001"), "yuzde", "ppm", D("10")),
])
def test_birim_donusumleri(deger, kaynak, hedef, beklenen):
    assert birim_cevir(deger, kaynak, hedef) == beklenen


def test_birim_gidis_donus_kayipsiz():
    for v in (D("0.6"), D("0.0007"), D("12.345678")):
        assert birim_cevir(birim_cevir(v, "yuzde", "ppb"), "ppb", "yuzde") == v


def test_bilinmeyen_birim():
    with pytest.raises(ValueError):
        birim_cevir(D(1), "yuzde", "mg")


def test_tam_sinir_uygundur():
    # azami değer DAHİL: '<' yazılırsa bu test kırılır
    assert sinir_karsilastir(D("1.0"), D("1.0"), D("1.0")) == "uygun"
    assert sinir_karsilastir(D("0.5"), D("0.5"), D("0.50")) == "uygun"


def test_sinir_ustu_ve_belirsizlik():
    assert sinir_karsilastir(D("1.0000001"), D("1.0000001"), D("1.0")) == "uygun_degil"
    assert sinir_karsilastir(D("0.8"), D("1.2"), D("1.0")) == "uzman_incelemesi_gerekli"
    assert sinir_karsilastir(D("0"), D("0.99"), D("1.0")) == "uygun"


def test_float_gurultusu_yok():
    # 0.1 + 0.2 float'ta 0.30000000000000004; Decimal girdiyle tam 0.3
    assert ondalik(0.1) + ondalik(0.2) == D("0.3")
    assert sinir_karsilastir(ondalik(0.1) + ondalik(0.2), ondalik(0.1) + ondalik(0.2), D("0.3")) == "uygun"


@pytest.mark.parametrize("metin,beklenen", [("1,0", D("1.0")), ("1.0", D("1.0")), ("% 1,0", D("1.0")),
                                            ("1.234,5", D("1234.5")), ("  0,0075 ", D("0.0075")), ("", None),
                                            ("q.s.", None)])
def test_ondalik_ayirici(metin, beklenen):
    assert ondalik(metin) == beklenen


def test_metin_ayristirma_donusumlu():
    a = deger_ayristir("% 1,0 (asit olarak)")
    assert a.deger == D("1.0") and a.birim == "yuzde" and a.hesaplama_bazi == "asit_esdegeri"
    b = deger_ayristir("50 μg/kg")
    assert b.birim == "ppb" and b.deger == D("50")
    assert deger_ayristir("2,5 % ya da 1,7 %") is None   # belirsiz -> sessizce seçme


def test_potasyum_sorbat_katsayisi():
    k, _ = katsayi("POTASSIUM SORBATE", "asit_esdegeri")
    assert k == D("112.128") / D("150.218")             # ≈ 0,746436 (görev metnindeki 0,746437 yuvarlanmış)
    assert abs(k - D("0.746437")) < D("0.000002")
    assert katsayi("Sorbic acid", "asit_esdegeri")[0] == 1
    assert katsayi("BILINMEYEN TUZ", "asit_esdegeri")[0] is None
