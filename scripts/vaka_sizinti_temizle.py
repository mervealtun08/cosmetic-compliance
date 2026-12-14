"""Vaka dosyalarındaki cevap sızıntısı satırlarını temizler (2026-12-12).

İlk hücresi "KAYNAK:", "NOT:", "TEST KATEGORISI:" veya "BEKLENEN KARAR:" ile BAŞLAYAN
satırların bütün hücreleri boşaltılır; satır silinmez.

Dosyalar openpyxl ile yeniden KAYDEDİLMEZ. Yalnız ilgili sayfa XML'inde hedef hücreler,
openpyxl'in boş biçimli hücre için yazdığı biçime (<c r=".." s=".." t="n"></c>) çevrilir.
Stil numarası korunur. Zip içindeki diğer bütün üyeler bayt bayt aynı kalır.

Adımlar (sırayla):
    python scripts/vaka_sizinti_temizle.py yedek
    python scripts/vaka_sizinti_temizle.py temizle
    python scripts/vaka_sizinti_temizle.py kanit      # zip taraması + hücre/blok karşılaştırması
    python scripts/vaka_sizinti_temizle.py manifest
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path

import openpyxl

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
TK = KOK / "veri" / "test_kumesi"
VAK = TK / "vakalar"
YEDEK = TK / "vakalar_yedek_2026-12-12"
MANIFEST = TK / "MANIFEST_SHA256.csv"
ESKI_MANIFEST = YEDEK / "_MANIFEST_SHA256_temizlik_oncesi.csv"
OZET = KOK / "rapor" / "vaka_sizinti_temizlik_ozeti.json"

ONEKLER = ("KAYNAK:", "NOT:", "TEST KATEGORISI:", "BEKLENEN KARAR:")
ARANAN = ("TEST KATEGORISI", "BEKLENEN KARAR", "KAYNAK:", "NOT:")
BLOKLAR = ("1 - URUN BILGILERI", "2 - FORMUL", "3 - HAM MADDE ICERIKLERI")

ROW_RE = re.compile(r'<row r="(\d+)"[^>]*?(?:/>|>(.*?)</row>)', re.S)
CELL_RE = re.compile(r'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
ATTR_RE = re.compile(r'(\w+)="([^"]*)"')
T_RE = re.compile(r"<t[^>]*>(.*?)</t>", re.S)


def _xml_metin(govde: str) -> str:
    return "".join(T_RE.findall(govde)).replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&")


def _sayfa_temizle(xml: str) -> tuple[str, list[dict]]:
    """Hedef satırlardaki dolu hücreleri boş biçimli hücreye çevirir."""
    temizlenen: list[dict] = []

    def satir(m: re.Match) -> str:
        govde = m.group(2) or ""
        hucreler = list(CELL_RE.finditer(govde))
        ilk = next((c for c in hucreler if c.group(1) == "A"), None)
        if ilk is None:
            return m.group(0)
        attr = dict(ATTR_RE.findall(ilk.group(3)))
        if attr.get("t") == "s":
            raise SystemExit("paylaşılan dize (t=s) beklenmiyordu; betik bu durumu desteklemiyor")
        metin = _xml_metin(ilk.group(4) or "").strip()
        if not metin.startswith(ONEKLER):
            return m.group(0)
        bosaltilan = []

        def hucre(c: re.Match) -> str:
            if not (c.group(4) or "").strip():
                return c.group(0)
            a = dict(ATTR_RE.findall(c.group(3)))
            if a.get("t") == "s":
                raise SystemExit("paylaşılan dize (t=s) beklenmiyordu")
            bosaltilan.append(f"{c.group(1)}{c.group(2)}")
            s = f' s="{a["s"]}"' if "s" in a else ""
            return f'<c r="{c.group(1)}{c.group(2)}"{s} t="n"></c>'

        yeni = CELL_RE.sub(hucre, govde)
        temizlenen.append({"satir": int(m.group(1)), "onek": next(o for o in ONEKLER if metin.startswith(o)),
                           "hucreler": bosaltilan})
        return m.group(0).replace(govde, yeni, 1)

    return ROW_RE.sub(satir, xml), temizlenen


def _sayfa_adlari(z: zipfile.ZipFile) -> dict[str, str]:
    wbx = z.read("xl/workbook.xml").decode("utf-8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    hedef = {i: t for i, t in re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', rels)}
    hedef.update({i: t for t, i in re.findall(r'<Relationship[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', rels)})
    out = {}
    for ad, rid in re.findall(r'<sheet[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wbx):
        t = hedef[rid].lstrip("/")
        out["xl/" + t if not t.startswith("xl/") else t] = ad
    return out


def dosya_temizle(p: Path) -> list[dict]:
    with zipfile.ZipFile(p) as z:
        uyeler = [(i, z.read(i.filename)) for i in z.infolist()]
        adlar = _sayfa_adlari(z)
    if any(i.filename == "xl/sharedStrings.xml" for i, _ in uyeler):
        raise SystemExit(f"{p.name}: sharedStrings.xml var; betik bu durumu desteklemiyor")
    kayit: list[dict] = []
    yeni_uyeler = []
    for info, veri in uyeler:
        if info.filename in adlar:
            xml, t = _sayfa_temizle(veri.decode("utf-8"))
            for x in t:
                x["sayfa"] = adlar[info.filename]
            kayit += t
            veri = xml.encode("utf-8")
        yeni_uyeler.append((info, veri))
    if not kayit:
        return []
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for info, veri in yeni_uyeler:
            z.writestr(info, veri, compress_type=info.compress_type)
    p.write_bytes(tampon.getvalue())
    return kayit


# ----------------------------------------------------------------------------- adımlar
def yedek() -> None:
    if YEDEK.exists():
        raise SystemExit(f"yedek zaten var, üzerine yazılmaz: {YEDEK}")
    shutil.copytree(VAK, YEDEK)
    shutil.copy2(MANIFEST, ESKI_MANIFEST)
    for p in VAK.glob("*.xlsx"):
        assert hashlib.sha256(p.read_bytes()).digest() == hashlib.sha256((YEDEK / p.name).read_bytes()).digest()
    print(f"yedek: {YEDEK.relative_to(KOK)} ({len(list(YEDEK.glob('*.xlsx')))} dosya, bayt bayt doğrulandı)")


def temizle() -> None:
    if not YEDEK.exists():
        raise SystemExit("önce yedek alın")
    ozet = {}
    for p in sorted(VAK.glob("*.xlsx")):
        if hashlib.sha256(p.read_bytes()).digest() != hashlib.sha256((YEDEK / p.name).read_bytes()).digest():
            raise SystemExit(f"{p.name} yedekten farklı; temizlik zaten yapılmış olabilir, durduruldu")
        k = dosya_temizle(p)
        if k:
            ozet[p.stem] = k
    satir = sum(len(v) for v in ozet.values())
    hucre = sum(len(x["hucreler"]) for v in ozet.values() for x in v)
    onek = {o: sum(1 for v in ozet.values() for x in v if x["onek"] == o) for o in ONEKLER}
    OZET.write_text(json.dumps({"dosya_sayisi": len(ozet), "satir_sayisi": satir, "hucre_sayisi": hucre,
                                "onek_bazinda_satir": onek, "dosyalar": ozet}, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(f"temizlenen: {len(ozet)} dosya, {satir} satır, {hucre} hücre; önek bazında {onek}")


def _bloklar(ws) -> dict:
    """Blok başlığı satırı ve altındaki dolu satır sayısı (ham) + okuyucunun okuduğu kayıt sayısı."""
    bas = {}
    for row in ws.iter_rows():
        v = row[0].value
        if isinstance(v, str):
            for b in BLOKLAR:
                if v.strip().upper().startswith(b) and b not in bas:
                    bas[b] = row[0].row
    sirali = sorted(bas.items(), key=lambda x: x[1])
    out = {}
    for i, (b, r) in enumerate(sirali):
        son = sirali[i + 1][1] if i + 1 < len(sirali) else ws.max_row + 1
        dolu = sum(1 for rr in range(r + 1, son) if any(c.value not in (None, "") for c in ws[rr]))
        out[b] = {"satir": r, "dolu_satir": dolu}
    return out


def kanit() -> None:
    from kozmetik.girdi.excel_okuyucu import oku

    ozet = json.loads(OZET.read_text(encoding="utf-8"))
    hedef = {(k, x["sayfa"], x["satir"]) for k, v in ozet["dosyalar"].items() for x in v}

    # 3) zip taraması
    kalan = []
    for p in sorted(VAK.glob("*.xlsx")):
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith((".xml", ".rels")):
                    t = z.read(n).decode("utf-8", "replace")
                    for d in ARANAN:
                        if d in t:
                            kalan.append((p.name, n, d, t.count(d)))
    # zip üyeleri: sayfa xml'leri dışında bayt bayt aynı mı?
    uye_fark = []
    for p in sorted(VAK.glob("*.xlsx")):
        with zipfile.ZipFile(p) as a, zipfile.ZipFile(YEDEK / p.name) as b:
            if a.namelist() != b.namelist():
                uye_fark.append((p.name, "üye listesi"))
                continue
            adlar = _sayfa_adlari(a)
            for n in a.namelist():
                if a.read(n) != b.read(n) and not (n in adlar and p.stem in ozet["dosyalar"]):
                    uye_fark.append((p.name, n))

    # hücre karşılaştırması + bloklar + okuyucu
    hucre_fark, blok_fark, okuyucu_fark, acilmayan = [], [], [], []
    hedef_dolu = 0
    for p in sorted(VAK.glob("*.xlsx")):
        try:
            yeni = openpyxl.load_workbook(p)
        except Exception as e:  # noqa: BLE001
            acilmayan.append((p.name, str(e)))
            continue
        eski = openpyxl.load_workbook(YEDEK / p.name)
        if yeni.sheetnames != eski.sheetnames:
            hucre_fark.append((p.name, "sayfa adları"))
        for ad in eski.sheetnames:
            we, wy = eski[ad], yeni[ad]
            if (we.max_row, we.max_column) != (wy.max_row, wy.max_column) or \
                    set(map(str, we.merged_cells.ranges)) != set(map(str, wy.merged_cells.ranges)):
                hucre_fark.append((p.name, ad, "boyut/birleşik"))
            for r in range(1, we.max_row + 1):
                hedef_satir = (p.stem, ad, r) in hedef
                for c in range(1, we.max_column + 1):
                    ce, cy = we.cell(r, c), wy.cell(r, c)
                    if ce.style_id != cy.style_id:
                        hucre_fark.append((p.name, ad, ce.coordinate, "stil"))
                    if hedef_satir:
                        if cy.value is not None:
                            hedef_dolu += 1
                    elif ce.value != cy.value:
                        hucre_fark.append((p.name, ad, ce.coordinate, ce.value, cy.value))
        if _bloklar(eski["Formulasyon"]) != _bloklar(yeni["Formulasyon"]):
            be, by = _bloklar(eski["Formulasyon"]), _bloklar(yeni["Formulasyon"])
            beklenen_fark = len([1 for h in hedef if h[0] == p.stem and h[1] == "Formulasyon"])
            b3 = BLOKLAR[2]
            yalniz_b3 = all(be[b] == by[b] for b in BLOKLAR[:2]) and be[b3]["satir"] == by[b3]["satir"] and \
                be[b3]["dolu_satir"] - by[b3]["dolu_satir"] == beklenen_fark
            if not yalniz_b3:
                blok_fark.append((p.name, be, by))
        fe, fy = asdict(oku(YEDEK / p.name)), asdict(oku(p))
        fe.pop("kaynak_dosya", None), fy.pop("kaynak_dosya", None)
        if fe != fy:
            okuyucu_fark.append(p.name)

    # blok özet tablosu (temizlik sonrası)
    blok_ozet = {b: 0 for b in BLOKLAR}
    for p in sorted(VAK.glob("*.xlsx")):
        bb = _bloklar(openpyxl.load_workbook(p, read_only=False)["Formulasyon"])
        for b in BLOKLAR:
            blok_ozet[b] += b in bb

    sonuc = {
        "zip_taramasi_kalan": len(kalan), "zip_kalan_ornek": kalan[:20],
        "sayfa_xml_disi_uye_farki": uye_fark,
        "hedef_disi_hucre_farki": len(hucre_fark), "hucre_fark_ornek": [list(map(str, x)) for x in hucre_fark[:20]],
        "hedef_satirlarda_kalan_dolu_hucre": hedef_dolu,
        "acilamayan_dosya": acilmayan,
        "blok_basligi_bulunan_dosya": blok_ozet,
        "blok_farki_beklenmeyen": [x[0] for x in blok_fark],
        "okuyucu_cikti_farki": okuyucu_fark,
    }
    yol = KOK / "rapor" / "vaka_sizinti_kanit.json"
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    gecti = not (kalan or uye_fark or hucre_fark or hedef_dolu or acilmayan or blok_fark or okuyucu_fark)
    print(json.dumps({k: v for k, v in sonuc.items() if not k.endswith("ornek")}, ensure_ascii=False, indent=1))
    print("KANIT:", "GEÇTİ" if gecti else "KALDI — DUR")
    if not gecti:
        raise SystemExit(1)


def manifest() -> None:
    with open(MANIFEST, encoding="utf-8-sig", newline="") as f:
        eski = list(csv.DictReader(f))
    adlar = [r["dosya"] for r in eski]
    disk = sorted(str(p.relative_to(TK)).replace("\\", "/") for p in TK.rglob("*")
                  if p.is_file() and p.name != MANIFEST.name and not any("_yedek_" in q.name for q in p.parents)
                  and "__pycache__" not in p.parts)
    if sorted(adlar) != disk:
        raise SystemExit(f"manifest dosya listesi diskle uyuşmuyor: fazla {set(disk) - set(adlar)}, "
                         f"eksik {set(adlar) - set(disk)}")
    satirlar, degisen = ["dosya,boyut_bayt,sha256"], []
    eski_sha = {r["dosya"]: r["sha256"] for r in eski}
    for ad in adlar:
        b = (TK / ad).read_bytes()
        h = hashlib.sha256(b).hexdigest()
        satirlar.append(f"{ad},{len(b)},{h}")
        if h != eski_sha[ad]:
            degisen.append(ad)
    MANIFEST.write_bytes(("\r\n".join(satirlar) + "\r\n").encode("ascii"))
    from kozmetik.degerlendirme.indeks import butunluk_dogrula
    hatalar = butunluk_dogrula()
    print(f"manifest: {len(adlar)} dosya, değişen özet {len(degisen)} "
          f"(vakalar {sum(a.startswith('vakalar/') for a in degisen)}, diğer "
          f"{[a for a in degisen if not a.startswith('vakalar/')]}); bütünlük: {'tamam' if not hatalar else hatalar}")


if __name__ == "__main__":
    {"yedek": yedek, "temizle": temizle, "kanit": kanit, "manifest": manifest}[sys.argv[1]]()
