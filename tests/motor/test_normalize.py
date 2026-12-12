"""Türkçe i/ı normalizasyonu ve INCI/CAS normalizasyonu."""
import locale

from kozmetik.girdi.normalize import ascii_katla, cas_gecerli, cas_listesi, inci_anahtari, metin_anahtari
from kozmetik.motor.eslestirme import jenerik_mi


def test_turkce_i_tuzagi():
    # 'İ'.lower() Python'da 'i̇' (i + birleşik nokta) üretir; anahtar bundan etkilenmemeli
    assert "İ".lower() != "i"
    assert inci_anahtari("GLİSERİN") == inci_anahtari("GLISERIN") == "gliserin"
    assert inci_anahtari("ISOPROPYL ALCOHOL") == inci_anahtari("İSOPROPYL ALCOHOL") == inci_anahtari("isopropyl alcohol")
    assert inci_anahtari("PHENOXYETHANOL") == inci_anahtari("phenoxyethanol")
    assert inci_anahtari("lınalool") == inci_anahtari("LINALOOL")   # noktasız ı
    assert metin_anahtari("Yüz bakım kremi") == metin_anahtari("Yuz bakim kremi")


def test_turkce_yerelde_de_ayni(monkeypatch):
    try:
        locale.setlocale(locale.LC_ALL, "tr_TR.UTF-8")
    except locale.Error:
        try:
            locale.setlocale(locale.LC_ALL, "Turkish_Turkey.1254")
        except locale.Error:
            pass
    try:
        assert inci_anahtari("TITANIUM DIOXIDE") == "titanium dioxide"
        assert inci_anahtari("Sodıum Benzoate") == "sodium benzoate"
    finally:
        locale.setlocale(locale.LC_ALL, "C")


def test_tire_parantez_bosluk():
    assert inci_anahtari("Simmondsia  Chinensis ( Jojoba )  Seed Oil") == "simmondsia chinensis (jojoba) seed oil"
    assert inci_anahtari("MEA–salicylate") == inci_anahtari("MEA-salicylate") == "mea-salicylate"
    assert ascii_katla("Çğüşöı") == "Cgusoi"


def test_cas():
    assert cas_gecerli("122-99-6") and cas_gecerli("7732-18-5")
    assert not cas_gecerli("122-99-5")
    assert cas_listesi("65-85-0 / 532-32-1") == ["65-85-0", "532-32-1"]
    assert cas_listesi("-") == []


def test_jenerik_adlar():
    assert jenerik_mi("PLANT EXTRACT") and jenerik_mi("Preservative unspecified") and jenerik_mi("herbal extracts")
    assert not jenerik_mi("CHAMOMILLA RECUTITA FLOWER EXTRACT")
    assert not jenerik_mi("GLYCERIN")
