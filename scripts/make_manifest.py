"""
sources/raw klasöründeki kaynak dosyaların listesini (manifest) üretir.
Her dosya için: ad, SHA-256 parmak izi, boyut, kayıt tarihi ve açıklama.
Çalıştırma: proje klasöründeyken  py scripts/make_manifest.py
"""
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

RAW = Path("sources/raw")
OUT = Path("sources/manifest.json")

META = {
    "eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html": {
        "jurisdiction": "EU",
        "title": "Regulation (EC) No 1223/2009 - konsolide metin (HTML)",
        "identifier": "CELEX 02009R1223-20260518",
        "version_date": "2026-05-18",
        "source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02009R1223-20260518",
        "role": "primary",
        "text_layer": True,
        "note": "PDF ile aynı sürüm. Ek III-VI tabloları bu dosyadan ayrıştırılır.",
    },
    "eu_1223-2009_konsolide_CELEX-02009R1223-20260518.pdf": {
        "jurisdiction": "EU",
        "title": "Regulation (EC) No 1223/2009 - konsolide metin",
        "identifier": "CELEX 02009R1223-20260518",
        "version_date": "2026-05-18",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2009/1223/oj",
        "role": "primary",
        "text_layer": True,
        "note": "AB ana kaynak. Konsolide metin belgesel niteliktedir; baglayici olan OJ yayinlaridir.",
    },
    "eu_2023-1545_alerjen-tuzugu.pdf": {
        "jurisdiction": "EU",
        "title": "Commission Regulation (EU) 2023/1545 - alerjen etiketleme",
        "identifier": "CELEX 32023R1545",
        "version_date": "2023-07-26",
        "source_url": "https://eur-lex.europa.eu/eli/reg/2023/1545/oj",
        "role": "supporting",
        "text_layer": True,
        "note": "Alerjen satirlari ve gecis tarihleri icin yardimci kaynak.",
    },
    "tr_yonetmelik_konsolide_madde-metni_mevzuat-gov-tr.pdf": {
        "jurisdiction": "TR",
        "title": "Kozmetik Urunler Yonetmeligi - konsolide madde metni",
        "identifier": "RG 08.05.2023 / 32184 mukerrer + RG 05.03.2024 / 32480",
        "version_date": "2024-03-05",
        "source_url": "https://mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.40405.pdf",
        "role": "primary",
        "text_layer": True,
        "note": "TR madde metni ana kaynak (madde 1-40).",
    },
    "tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx": {
        "jurisdiction": "TR",
        "title": "Kozmetik Urunler Yonetmeligi - konsolide ekler (Ek I-IX)",
        "identifier": "RG 08.05.2023 / 32184 mukerrer + RG 05.03.2024 / 32480",
        "version_date": "2024-03-05",
        "source_url": "https://mevzuat.gov.tr",
        "role": "primary",
        "text_layer": True,
        "note": "TR ekler ana kaynak; ayristirma bu dosyadan yapilacak. 2024 degisiklikleri satir bazinda isaretli.",
    },
    "tr_resmi-gazete_20230508-32184m_tam-sayi.pdf": {
        "jurisdiction": "TR",
        "title": "Resmi Gazete 08.05.2023 sayi 32184 (mukerrer) - tam sayi",
        "identifier": "RG 32184 mukerrer",
        "version_date": "2023-05-08",
        "source_url": "https://www.resmigazete.gov.tr",
        "role": "verification",
        "text_layer": "kismen (s.1-14 metin, ekler taranmis)",
        "note": "Hukuken asil metin. Supheli satirlarda dogrulama icin.",
    },
    "tr_resmi-gazete_20230508-32184m_ekler-tarama.pdf": {
        "jurisdiction": "TR",
        "title": "Resmi Gazete 08.05.2023 sayi 32184 (mukerrer) - yalniz ekler",
        "identifier": "RG 32184 mukerrer",
        "version_date": "2023-05-08",
        "source_url": "https://www.resmigazete.gov.tr",
        "role": "verification",
        "text_layer": False,
        "note": "Taranmis goruntu. Tam sayinin icinde de var; arsiv amacli.",
    },
    "tr_resmi-gazete_20240305-32480_ekler-tarama.pdf": {
        "jurisdiction": "TR",
        "title": "Resmi Gazete 05.03.2024 sayi 32480 - degisiklik ekleri",
        "identifier": "RG 32480",
        "version_date": "2024-03-05",
        "source_url": "https://www.resmigazete.gov.tr",
        "role": "verification",
        "text_layer": False,
        "note": "Taranmis goruntu. 2024 degisikliginin asil metni.",
    },
    "tr_titck_alerjen-kilavuzu_KUD-KLVZ-57_2026-06-11.pdf": {
        "jurisdiction": "TR",
        "title": "TITCK Parfum Alerjenlerinin Etiketlenmesine Iliskin Kilavuz",
        "identifier": "KUD-KLVZ-57",
        "version_date": "2026-06-11",
        "source_url": "https://www.titck.gov.tr",
        "role": "guidance",
        "text_layer": True,
        "note": "Yorum ve uygulama rehberi; kural kaynagi degil.",
    },
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not RAW.exists():
        sys.exit(f"HATA: {RAW} klasoru bulunamadi. Betigi proje klasorunden calistirin.")

    entries = []
    found = set()
    for p in sorted(RAW.iterdir()):
        if not p.is_file() or p.name.startswith("."):
            continue
        found.add(p.name)
        info = META.get(p.name)
        if info is None:
            print(f"UYARI: '{p.name}' icin aciklama yok (adi yanlis olabilir).")
            info = {}
        entries.append({
            "file": p.name,
            "sha256": sha256(p),
            "bytes": p.stat().st_size,
            "recorded_on": date.today().isoformat(),
            **info,
        })

    for name in META:
        if name not in found:
            print(f"UYARI: '{name}' klasorde yok (adi farkli olabilir).")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(entries)} dosya kaydedildi -> {OUT}")


if __name__ == "__main__":
    main()