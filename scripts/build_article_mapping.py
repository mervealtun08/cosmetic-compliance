"""AB Tüzük 1223/2009 madde numaraları ↔ TR Kozmetik Ürünler Yönetmeliği madde numaraları (kapanış turu G4.3).

Her satırın iki metni de kaynak dosyadan BİREBİR çıkarılır (yalnız boşluk/satır sonu tek boşluğa indirgenir; PDF ve
HTML satır kırılması metnin parçası değildir):
  AB: sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html
  TR: sources/raw/tr_yonetmelik_konsolide_madde-metni_mevzuat-gov-tr.pdf
Bir metin kaynakta bulunamazsa betik DURUR (eşleme yazılmaz). Konu ve madde numarası kaynaktaki başlıkla teyit edilir:
emin olunmayan eşleme yazılmaz.

Kullanım: py scripts/build_article_mapping.py  -> definitions/article_mapping.json
"""
from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
EU_SRC = KOK / "sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html"
TR_SRC = KOK / "sources/raw/tr_yonetmelik_konsolide_madde-metni_mevzuat-gov-tr.pdf"
OUT = KOK / "definitions/article_mapping.json"


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def eu_text() -> str:
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    t = BeautifulSoup(EU_SRC.read_text(encoding="utf-8"), "lxml").get_text("\n")
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t)


def tr_text() -> str:
    import pdfplumber
    with pdfplumber.open(str(TR_SRC)) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


def eu_article(t: str, no: int) -> tuple[str, str]:
    """(başlık, gövde) — 'Article N' satırından 'Article N+1' satırına kadar."""
    m = re.search(rf"\nArticle {no}\n(.*?)\n(.*?)\nArticle {no + 1}\n", t, re.S)
    if not m:
        sys.exit(f"AB Article {no} kaynakta bulunamadı")
    return m.group(1).strip(), m.group(2)


def tr_article(t: str, no: int) -> str:
    m = re.search(rf"MADDE {no}\s*[–-]\s*(.*?)(?=MADDE {no + 1}\s*[–-])", t, re.S)
    if not m:
        sys.exit(f"TR Madde {no} kaynakta bulunamadı")
    return m.group(1)


def point(body: str, letter: str, nxt: str, tr: bool = False) -> str:
    """Bir fıkradaki bendin metni (AB '(g) ...', TR 'g) ...'), sonraki bende kadar."""
    lab = rf"\({letter}\)" if not tr else rf"(?<![\w(]){letter}\)"
    nlab = rf"\({nxt}\)" if not tr else rf"(?<![\w(]){nxt}\)"
    m = re.search(rf"{lab}\s*(.*?)\s*(?={nlab})", body, re.S)
    if not m:
        sys.exit(f"bent ({letter}) bulunamadı")
    return _ws(m.group(1))


def chapeau_eu(body: str) -> str:
    m = re.search(r"1\.\s*(.*?)\s*\(a\)", body, re.S)
    return _ws(m.group(1))


def chapeau_tr(body: str) -> str:
    m = re.search(r"\(1\)\s*(.*?)\s*(?<![\w(])a\)", body, re.S)
    return _ws(m.group(1))


def main() -> int:
    eu, tr = eu_text(), tr_text()
    rows = []

    # 1) Ek II önceliği: Article 14(1)(a) <-> Madde 17(1)(a)
    title, body = eu_article(eu, 14)
    assert title == "Restrictions for substances listed in the Annexes", title
    a14 = chapeau_eu(body) + " (a) " + point(body, "a", "b")
    b17 = tr_article(tr, 17)
    t17 = chapeau_tr(b17) + " a) " + point(b17, "a", "b", tr=True)
    rows.append({"topic": "Ek II önceliği (yasaklı maddeler)",
                 "eu": {"article": "Article 14(1)(a)", "heading": title, "text": a14},
                 "tr": {"article": "Madde 17(1)(a)", "text": t17}})

    # 2) Alerjen beyanı (parfum/aroma + Ek III 'Other' sütunu): Article 19(1)(g) <-> Madde 22(1)(g).
    #    TR bileşen listesi hükmünü 22(1)'in birden çok bendine bölmüştür (f: liste ve tanım, g: parfüm/aroma ve Ek III
    #    'diğer' sütunu, ğ: sıralama, h: nano, ı: boyar maddeler). TR 22(1)(g)'nin TAMAMI, AB 19(1)(g)'nin 'Perfume and
    #    aromatic compositions ...' paragrafının karşılığıdır; eşleme bu paragraf düzeyinde yazılır.
    title, body = eu_article(eu, 19)
    assert title == "Labelling", title
    g = body[body.find("(g)"):]
    m = re.search(r"\n(Perfume and aromatic compositions.*?in addition to the terms parfum or aroma\.)\n", g, re.S)
    if not m:
        sys.exit("AB Article 19(1)(g) parfum/aroma paragrafı bulunamadı")
    a19g = _ws(m.group(1))
    b22 = tr_article(tr, 22)
    t22g = point(b22, "g", "ğ", tr=True)
    if not t22g.startswith("Parfümler, aromatik bileşikler"):
        sys.exit("TR Madde 22(1)(g) beklenen paragraf değil")
    rows.append({"topic": "Alerjen beyanı (parfüm/aroma ve Ek III 'diğer' sütununa göre belirtilecek maddeler)",
                 "eu": {"article": "Article 19(1)(g)", "heading": title, "part": "paragraph 'Perfume and aromatic "
                        "compositions ...' of point (g)", "text": a19g},
                 "tr": {"article": "Madde 22(1)(g)", "part": "bendin tamamı", "text": t22g},
                 "note": "AB 19(1)(g) bileşen listesinin tamamını düzenler; TR bu hükmü 22(1)(f), (g), (ğ), (h), (ı) "
                         "bentlerine bölmüştür. Eşleme yalnız alerjen beyanı paragrafı içindir (AB 19(1)(g) <-> TR "
                         "22(1)(g) tam karşılık değildir)."})

    # 3) Yasaklı maddenin kasıtlı olmayan varlığı (kalıntı): Article 17 <-> Madde 20.
    #    Görevde "Article 20 <-> Madde 23" yazıyordu; kaynakta Article 20 "Product claims", Madde 23 ürün iddialarıdır.
    #    Kalıntı hükmü AB'de Article 17 ("Traces of prohibited substances"), TR'de Madde 20'dir.
    title, body = eu_article(eu, 17)
    assert title == "Traces of prohibited substances", title
    a17 = _ws(re.split(r"\nCHAPTER ", body)[0])
    b20 = tr_article(tr, 20)
    t20 = _ws(re.sub(r"^\(1\)\s*", "", re.split(r"\n[A-ZÇĞİÖŞÜ]+ BÖLÜM\n", b20)[0]))
    rows.append({"topic": "Yasaklı maddenin kasıtlı olmayan varlığı (kalıntı)",
                 "eu": {"article": "Article 17", "heading": title, "text": a17},
                 "tr": {"article": "Madde 20", "text": t20},
                 "note": "Görev metnindeki 'Article 20 <-> Madde 23' bu konu için yanlış: kaynakta Article 20 'Product "
                         "claims', Madde 23 ürün iddialarıdır. Kalıntı hükmü Article 17 <-> Madde 20 (iki kaynakta da "
                         "başlık/metin teyit edildi)."})

    doc = {"description": "AB Tüzük (AT) No 1223/2009 madde numaraları ile TR Kozmetik Ürünler Yönetmeliği madde "
                          "numaralarının eşlemesi. Her metin kaynaktan birebir (yalnız boşluk normalleştirildi) "
                          "scripts/build_article_mapping.py ile çıkarılır; emin olunmayan eşleme yazılmaz. "
                          "validate_rules.py varlığını ve şeklini denetler.",
           "sources": {"EU": EU_SRC.name, "TR": TR_SRC.name},
           "mappings": rows}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in rows:
        print(r["eu"]["article"], "<->", r["tr"]["article"], "|", r["eu"]["text"][:70], "|", r["tr"]["text"][:70])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
