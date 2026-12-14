"""00_INDEKS_v4.0.xlsx: üç vakanın kural kimliği ve gerekçesi düzeltilir (2026-12-14).

İndeksteki gerekçe, formüldeki üründen başka bir ürünü anlatıyordu (KARARLAR K-41).
Beklenen kararlar değişmez (üçü de "uygun"). Yalnız Cekirdek_100 sayfasının T ("Ilgili
Mevzuat / Kural ID") ve U ("Beklenen Karar Gerekcesi") hücreleri değişir. Dosya openpyxl
ile yeniden kaydedilmez; yalnız sayfa XML'indeki hedef hücre metinleri değişir.

    python scripts/indeks_gerekce_duzelt.py
"""
from __future__ import annotations

import hashlib
import io
import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indeks_kural_atfi_duzelt import INDEKS, SAYFA, TK, sayfa_yolu  # noqa: E402

YEDEK = TK / "indeks_yedek_2026-12-14" / INDEKS.name

# hücre -> (vaka, eski metnin başı [denetim için], yeni metin)
DUZELTME = {
    "T43": ("GF-072", "ANNEX-V-32 / ANNEX-V-60 / ANNEX-III-54", "NO-RESTRICTED-SUBSTANCE"),
    "U43": ("GF-072", "Sensiva SC80 (%1,00) icindeki",
            "Caprylhydroxamic Acid, Caprylyl Glycol ve Propanediol Ek II-VI'nin hicbirinde listelenmemistir; "
            "bu maddeler icin konsantrasyon siniri bulunmamaktadir. Eski gerekcedeki \"Ek V/III sinirlarinin "
            "altindadir\" ifadesi hatalidir."),
    "T70": ("GF-124", "ANNEX-V-1 / ANNEX-V-4", "ANNEX-V-34 / ANNEX-V-50"),
    "U70": ("GF-124", "Durulanan dus jelinde koruyucu",
            "Benzyl Alcohol %0,40 (Ek V sira 34, azami %1,0) ve Chlorphenesin %0,30 (Ek V sira 50, azami %0,3) "
            "sinirlar icindedir; klorfenesin tam sinir degerindedir ve azami deger dahil oldugu icin uygundur."),
    "T76": ("GF-142", "ANNEX-V-1 / ANNEX-V-4", "ANNEX-V-29"),
    "U76": ("GF-142", "Durulanmayan/durulanan yuz temizleme",
            "Phenoxyethanol %0,90 (Ek V sira 29, azami %1,0) sinir icindedir."),
}
CELL_RE = re.compile(r'<c r="([TU](?:43|70|76))"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
A_RE = re.compile(r'<c r="A(43|70|76)"[^>]*>(.*?)</c>', re.S)


def _metin(govde: str) -> str:
    return "".join(re.findall(r"<t[^>]*>(.*?)</t>", govde or "", re.S)).replace("&lt;", "<").replace(
        "&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")


def main() -> int:
    if YEDEK.exists():
        raise SystemExit(f"yedek zaten var; düzeltme daha önce yapılmış olabilir: {YEDEK}")
    with zipfile.ZipFile(INDEKS) as z:
        uyeler = [(i, z.read(i.filename)) for i in z.infolist()]
        hedef = sayfa_yolu(z, SAYFA)
    xml = next(v for i, v in uyeler if i.filename == hedef).decode("utf-8")

    # denetim: satırlar doğru vakalara mı ait, eski metinler beklenen mi?
    vaka = {f"{r}": _metin(g) for r, g in A_RE.findall(xml)}
    for h, (k, eski, _) in DUZELTME.items():
        if vaka.get(h[1:]) != k:
            raise SystemExit(f"{h}: satır {k} değil ({vaka.get(h[1:])}); yazılmadı")
    gorulen = {}

    def hucre(m: re.Match) -> str:
        h, attr = m.group(1), m.group(2)
        k, eski, yeni = DUZELTME[h]
        mevcut = _metin(m.group(3))
        if not mevcut.startswith(eski):
            raise SystemExit(f"{h} ({k}): beklenen eski metin yok: {mevcut[:80]!r}; yazılmadı")
        gorulen[h] = (mevcut, yeni)
        attr = re.sub(r'\s*t="[^"]*"', "", attr)
        return f'<c r="{h}"{attr} t="inlineStr"><is><t>{escape(yeni)}</t></is></c>'

    yeni_xml = CELL_RE.sub(hucre, xml)
    if set(gorulen) != set(DUZELTME):
        raise SystemExit(f"eksik hücre: {set(DUZELTME) - set(gorulen)}; yazılmadı")

    YEDEK.parent.mkdir(parents=True)
    shutil.copy2(INDEKS, YEDEK)
    assert hashlib.sha256(INDEKS.read_bytes()).digest() == hashlib.sha256(YEDEK.read_bytes()).digest()
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for info, veri in uyeler:
            if info.filename == hedef:
                veri = yeni_xml.encode("utf-8")
            z.writestr(info, veri, compress_type=info.compress_type)
    INDEKS.write_bytes(tampon.getvalue())
    for h, (eski, yeni) in gorulen.items():
        print(f"{SAYFA}!{h} {DUZELTME[h][0]}:\n   eski: {eski[:110]}\n   yeni: {yeni[:110]}")
    print(f"yedek: {YEDEK.relative_to(TK.parents[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
