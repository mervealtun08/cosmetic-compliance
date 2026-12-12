"""Kural kütüphanesi ve test kümesi salt okunurdur: raporlama/motor çalıştıktan sonra dosyalar değişmez,
kaynak kodda rules/ altına yazan bir çağrı yoktur."""
import hashlib
import re

from kozmetik.yollar import KOK, KURALLAR


def _ozet(klasor):
    h = hashlib.sha256()
    for p in sorted(klasor.rglob("*")):
        if p.is_file():
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()


def test_kaynak_kodda_kurallara_yazma_yok():
    yazma = re.compile(r"(write_text|write_bytes|open\([^)]*['\"][wa]b?['\"])")
    for p in (KOK / "src" / "kozmetik").rglob("*.py"):
        for satir in p.read_text(encoding="utf-8").splitlines():
            if yazma.search(satir):
                assert "KURALLAR" not in satir and "rules" not in satir and "vakalar" not in satir.lower(), (p, satir)


def test_raporlama_kurallari_degistirmez(tmp_path):
    from kozmetik.kurallar import envanter, esleme, kapsam
    from kozmetik.kurallar.kutuphane import varsayilan
    once = _ozet(KURALLAR)
    k = varsayilan()
    envanter.raporla(k, tmp_path)
    kapsam.raporla(k, tmp_path)
    esleme.raporla(["ANNEX-V-29", "CARRYOVER-GLDA"], k, tmp_path)
    assert _ozet(KURALLAR) == once
    assert (tmp_path / "kural_envanteri.md").exists() and (tmp_path / "kural_eslemesi.csv").exists()
