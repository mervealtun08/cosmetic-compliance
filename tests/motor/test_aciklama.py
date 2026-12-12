"""İP4: açıklama kararı değiştiremez, atıf doğrulama, anonimleştirme, çevrimdışı yedek."""
import dataclasses

import pytest

from kozmetik.aciklama import Aciklama
from kozmetik.aciklama.anonimlestir import anonimlestir, sizinti_var_mi
from kozmetik.aciklama.atif_dogrulama import dogrula
from kozmetik.aciklama.llm import aciklama_uret
from kozmetik.aciklama.sablon import uret
from kozmetik.motor.karar import degerlendir
from tests.motor.yardimci import formul, hm, kutuphane, toplam_su, urun


@pytest.fixture(scope="module")
def K():
    return kutuphane()


@pytest.fixture(scope="module")
def ornek(K):
    pe = hm("HM-01", 0.95, ("PHENOXYETHANOL", "122-99-6", 100), islev="Koruyucu", ticari="GizliTicariAd 9000",
            tedarikci="Gizli Tedarikci AS")
    f = formul(urun(urun_kodu="SIR-42", urun_adi="Gizli Krem"), toplam_su(pe), pe)
    return f, degerlendir(f, K)


def test_aciklama_tipinde_karar_alani_yok():
    alanlar = {f.name for f in dataclasses.fields(Aciklama)}
    assert "karar" not in alanlar


def test_sablon_atiflari_dogrulanir(K, ornek):
    _, p = ornek
    a = uret(p)
    at = dogrula(a.metin, K, p)
    assert at and all(x.durum == "dogrulandi" for x in at)
    assert "Ek V s.29" in a.metin


@pytest.mark.parametrize("bozuk,neden", [
    ("PHENOXYETHANOL için AB Ek V s.29; hesaplanan konsantrasyon %0,95, azami sınır %2 (sınır dahil).", "değer"),
    ("PHENOXYETHANOL için AB Ek IV s.29; hesaplanan konsantrasyon %0,95, azami sınır %1.", "ek"),
    ("PHENOXYETHANOL için AB Ek V s.31; hesaplanan konsantrasyon %0,95, azami sınır %1.", "sıra"),
    ("AB Ek V s.9999 uyarınca uygundur.", "olmayan kayıt"),
    ("Madde 99 gereği etiketlenmelidir.", "madde"),
])
def test_hatali_atif_yakalanir(K, ornek, bozuk, neden):
    _, p = ornek
    at = dogrula(bozuk, K, p)
    assert at and any(x.durum == "dogrulanamadi" for x in at), neden


def test_dogru_atif_bicim_cesitlemeleri_kabul(K, ornek):
    _, p = ornek
    for metin in ("PHENOXYETHANOL: Annex V No 29, 0,95 % <= 1 %.", "PHENOXYETHANOL için Ek V sıra 29 sınırı %1."):
        at = dogrula(metin, K, p)
        assert at and all(x.durum == "dogrulandi" for x in at), metin


def test_anonimlestirme(ornek):
    f, p = ornek
    yuk = anonimlestir(p, f)
    assert sizinti_var_mi(yuk, f) == []
    assert "SIR-42" not in repr(yuk) and yuk["vaka"].startswith("VAKA-")
    assert yuk["tetiklenen_kurallar"][0]["inci"] == "PHENOXYETHANOL"


def test_llm_yoksa_sablona_duser(K, ornek):
    f, p = ornek
    a = aciklama_uret(p, K, f, ayar={"saglayici": "ollama", "url": "http://127.0.0.1:9", "model": "x",
                                     "anahtar": "", "zaman_asimi": 1})
    assert a.kaynak == "sablon" and any("çevrimdışı" in n for n in a.notlar)


def test_llm_uydurmasi_reddedilir_ve_karar_degismez(K, ornek, monkeypatch):
    f, p = ornek
    from kozmetik.aciklama import llm
    monkeypatch.setattr(llm, "llm_cagir", lambda *a, **k: "Ürün AB Ek V s.29 uyarınca %5 sınırına göre UYGUNDUR.")
    karar_once = p["karar"]
    a = llm.aciklama_uret(p, K, f, ayar={"saglayici": "ollama", "url": "x", "model": "m", "anahtar": "",
                                         "zaman_asimi": 1})
    assert a.kaynak == "sablon"            # tek atıf doğrulanamadı -> şablona düşüldü
    assert p["karar"] == karar_once        # açıklama katmanı paketi değiştirmez
