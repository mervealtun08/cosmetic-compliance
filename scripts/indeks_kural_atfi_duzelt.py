"""00_INDEKS_v4.0.xlsx: beş yanlış kural numarasını düzeltir (2026-12-12, yalnız belge hatası).

Yalnız Cekirdek_100 sayfasının "Ilgili Mevzuat / Kural ID" (T) sütunu değişir.
Ek_Kume_100'deki üç ANNEX-VI-8 atfı (GF-085, GF-114, GF-138) Butyl Methoxydibenzoylmethane
vakalarıdır ve doğrudur (AB Ek VI sıra 8 = avobenzon); bu yüzden değiştirilmez.

Değiştirme TEK GEÇİŞTE ve eşzamanlıdır: her eşleşme sözlükten bir kez çevrilir, çevrilen
değer yeniden aranmaz (1727->1730 ve 1730->1731 zincirlenmez).

Dosya openpyxl ile yeniden kaydedilmez; yalnız sayfa XML'indeki hedef hücre metinleri değişir.

    python scripts/indeks_kural_atfi_duzelt.py
"""
from __future__ import annotations

import hashlib
import io
import re
import shutil
import sys
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
TK = KOK / "veri" / "test_kumesi"
INDEKS = TK / "00_INDEKS_v4.0.xlsx"
YEDEK = TK / "indeks_yedek_2026-12-12" / INDEKS.name

DUZELTME = {
    "ANNEX-VI-8": "ANNEX-VI-21",      # Ethylhexyl Dimethyl PABA
    "ANNEX-III-378": "ANNEX-III-375",  # Kojic Acid
    "ANNEX-II-1727": "ANNEX-II-1730",  # 4-Methylbenzylidene Camphor
    "ANNEX-II-1730": "ANNEX-II-1731",  # Trimethylbenzoyl Diphenylphosphine Oxide
    "ANNEX-II-1595": "ANNEX-II-1386",  # Quaternium-15
}
DESEN = re.compile(r"ANNEX-(?:VI-8|III-378|II-1727|II-1730|II-1595)(?![0-9a-z])")
SAYFA = "Cekirdek_100"
SUTUN = "T"
BEKLENEN_HUCRE = {"T9", "T21", "T23", "T27", "T38", "T92"}
CELL_RE = re.compile(r'(<c r="(T\d+)"[^>]*>)(.*?)(</c>)', re.S)


def sayfa_yolu(z: zipfile.ZipFile, ad: str) -> str:
    wbx = z.read("xl/workbook.xml").decode()
    rels = z.read("xl/_rels/workbook.xml.rels").decode()
    rid = re.search(rf'<sheet[^>]*name="{ad}"[^>]*r:id="([^"]+)"', wbx).group(1)
    hedef = re.search(rf'<Relationship[^>]*Id="{rid}"[^>]*Target="([^"]+)"', rels) or \
        re.search(rf'<Relationship[^>]*Target="([^"]+)"[^>]*Id="{rid}"', rels)
    t = hedef.group(1).lstrip("/")
    return t if t.startswith("xl/") else "xl/" + t


def main() -> int:
    if YEDEK.exists():
        raise SystemExit(f"yedek zaten var; düzeltme daha önce yapılmış olabilir: {YEDEK}")
    YEDEK.parent.mkdir(parents=True)
    shutil.copy2(INDEKS, YEDEK)
    assert hashlib.sha256(INDEKS.read_bytes()).digest() == hashlib.sha256(YEDEK.read_bytes()).digest()

    with zipfile.ZipFile(INDEKS) as z:
        uyeler = [(i, z.read(i.filename)) for i in z.infolist()]
        hedef = sayfa_yolu(z, SAYFA)
    degisen = []

    def hucre(m: re.Match) -> str:
        govde = m.group(3)
        yeni = DESEN.sub(lambda x: DUZELTME[x.group(0)], govde)  # tek geçiş, eşzamanlı
        if yeni != govde:
            degisen.append((m.group(2), govde, yeni))
        return m.group(1) + yeni + m.group(4)

    yeni_uyeler = []
    for info, veri in uyeler:
        if info.filename == hedef:
            veri = CELL_RE.sub(hucre, veri.decode("utf-8")).encode("utf-8")
        yeni_uyeler.append((info, veri))
    if {d[0] for d in degisen} != BEKLENEN_HUCRE:
        shutil.rmtree(YEDEK.parent)
        raise SystemExit(f"beklenmeyen hücre kümesi, dosya yazılmadı: {[d[0] for d in degisen]}")
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for info, veri in yeni_uyeler:
            z.writestr(info, veri, compress_type=info.compress_type)
    INDEKS.write_bytes(tampon.getvalue())
    for h, eski, yeni in degisen:
        e = re.sub(r"<[^>]+>", "", eski).replace("&lt;", "<")
        y = re.sub(r"<[^>]+>", "", yeni).replace("&lt;", "<")
        print(f"{SAYFA}!{h}: {e[:70]}\n{' ' * (len(SAYFA) + len(h) + 3)}-> {y[:70]}")
    print(f"yedek: {YEDEK.relative_to(KOK)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
