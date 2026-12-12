"""Sızıntı testi: motor paketi test kümesi indeksini OKUMAZ; vaka dosyalarındaki
açıklama/karar satırları da motora taşınmaz."""
import builtins
import io
import json
import pathlib
import re

import openpyxl
import pytest

from kozmetik.yollar import KOK, VAKALAR

MOTOR_PAKETLERI = ["motor", "girdi", "dsl", "kurallar", "aciklama", "web"]
KAYNAK = KOK / "src" / "kozmetik"


def test_motor_kodunda_indeks_ve_degerlendirme_yok():
    for paket in MOTOR_PAKETLERI:
        for p in (KAYNAK / paket).rglob("*.py"):
            metin = p.read_text(encoding="utf-8")
            assert "00_INDEKS" not in metin and "INDEKS_DOSYASI" not in metin, p
            assert not re.search(r"^\s*(from|import)\s+kozmetik\.degerlendirme", metin, re.M), p
    for p in (KAYNAK / "yollar.py", KAYNAK / "surum.py"):
        assert "INDEKS" not in p.read_text(encoding="utf-8")


@pytest.mark.skipif(not (VAKALAR / "GF-042.xlsx").exists(), reason="test kümesi yok")
def test_motor_calisirken_indeks_acilmaz(monkeypatch):
    acilan = []
    gercek_open = builtins.open
    gercek_wb = openpyxl.load_workbook
    gercek_rb = pathlib.Path.read_bytes

    def kontrol(yol):
        if "INDEKS" in str(yol).upper() or "KATEGORI_GEREKCE" in str(yol).upper():
            acilan.append(str(yol))
            raise AssertionError(f"motor indeks dosyasını açmaya çalıştı: {yol}")

    monkeypatch.setattr(builtins, "open", lambda f, *a, **k: (kontrol(f), gercek_open(f, *a, **k))[1])
    monkeypatch.setattr(openpyxl, "load_workbook", lambda f, *a, **k: (kontrol(f), gercek_wb(f, *a, **k))[1])
    monkeypatch.setattr(pathlib.Path, "read_bytes", lambda self: (kontrol(self), gercek_rb(self))[1])
    from kozmetik.girdi import excel_okuyucu
    monkeypatch.setattr(excel_okuyucu.openpyxl, "load_workbook",
                        lambda f, *a, **k: (kontrol(f), gercek_wb(f, *a, **k))[1])
    from kozmetik.motor.karar import dosya_degerlendir
    for kod in ("GF-042", "GF-197", "GF-002"):
        p = dosya_degerlendir(VAKALAR / f"{kod}.xlsx")
        assert p["karar"] in ("uygun", "uygun_degil", "uzman_incelemesi_gerekli")
    assert acilan == []


@pytest.mark.skipif(not (VAKALAR / "GF-197.xlsx").exists(), reason="test kümesi yok")
def test_vaka_dosyasindaki_karar_satirlari_motora_tasinmaz():
    """Vaka dosyalarındaki açıklama satırları 2026-12-12'de temizlendi (KARARLAR K-39); yine de
    okuyucu böyle satırları okumaz, karar paketinde içerikleri geçmez."""
    from kozmetik.girdi.excel_okuyucu import oku
    from kozmetik.motor.karar import dosya_degerlendir
    for kod in ("GF-002", "GF-197"):
        f = oku(VAKALAR / f"{kod}.xlsx")
        kodlar = {s.ham_madde_kodu for hm in f.ham_maddeler for s in hm.icerikler} | \
                 {s.ham_madde_kodu for s in f.sahipsiz_icerikler}
        assert not any(k.endswith(":") for k in kodlar)
        assert not f.okuma_uyarilari or not any("KATEGORI" in u or "KARAR" in u for u in f.okuma_uyarilari)
        metin = json.dumps(dosya_degerlendir(VAKALAR / f"{kod}.xlsx"), ensure_ascii=False).upper()
        for yasak in ("BEKLENEN KARAR", "TEST KATEGORISI", "SENTETIK", "KAYNAK:"):
            assert yasak not in metin, (kod, yasak)


@pytest.mark.skipif(not (VAKALAR / "GF-197.xlsx").exists(), reason="test kümesi yok")
def test_vaka_dosyalarinda_cevap_satiri_kalmadi():
    """Sızıntı temizliğinin (K-39) geri gelmemesi: zip içindeki hiçbir XML'de bu dizeler yok."""
    import zipfile
    aranan = ("TEST KATEGORISI", "BEKLENEN KARAR", "KAYNAK:", "NOT:")
    kalan = []
    for p in sorted(VAKALAR.glob("*.xlsx")):
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith((".xml", ".rels")):
                    metin = z.read(n).decode("utf-8", "replace")
                    kalan += [(p.name, n, d) for d in aranan if d in metin]
    assert kalan == []
