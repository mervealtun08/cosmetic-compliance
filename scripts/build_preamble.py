"""
Ek II-VI on aciklamalarini (AB "Preamble to Annexes II to VI", Ek IV ve Ek V preamble;
TR "Ekler Icin Aciklamalar", Ek IV "Giris", Ek V aciklamalari) kaynaktan birebir cikarir ve
definitions/preamble.json dosyasina yazar.

Icerik:
- definitions: urun sinifi tanimlari (durulanan, durulanmayan, sac urunu ...) ve semadaki product_type karsiligi
- general_rules: nano kapsam disi kurali, Ek IV tuz/lak kurali, Ek V tuz/ester tanimlari,
  Ek V formaldehit salan madde etiket kurali (gecis tarihleriyle)

Metinler kaynaktan okunur; beklenen bir metin bulunamazsa betik HATA ile durur (elle yazim yok).
Calistirma:  py scripts/build_preamble.py
"""
import json
import re
import sys
import warnings
from pathlib import Path

import docx
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

EU_HTML = Path("sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html")
TR_DOCX = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
OUT = Path("definitions/preamble.json")

# tanim anahtari -> (AB terimi, TR terimi, semadaki product_type / baglam)
TERMS = [
    ("rinse_off", "Rinse-off product", "Durulanan ürün", "rinse_off_products"),
    ("leave_on", "Leave-on product", "Durulanmayan ürün", "leave_on_products"),
    ("hair", "Hair product", "Saç ürünü", "hair_products"),
    ("skin", "Skin product", "Cilt bakım ürünü", None),
    ("lip", "Lip product", "Dudak ürünü", "lip_products"),
    ("face", "Face product", "Yüz ürünü", "face_products"),
    ("nail", "Nail product", "Tırnak ürünü", "nail_products"),
    ("oral", "Oral product", "Ağız bakım ürünü", "oral_products"),
    ("mucous", "Product applied on mucous membranes", "Mukoz membranlara uygulanan ürün", "mucous_membrane_products"),
    ("eye", "Eye product", "Göz ürünü", "eye_products"),
    ("professional_use", "Professional use", "Profesyonel kullanım", None),
]


def fail(msg):
    sys.exit(f"HATA: {msg}")


def eu_text():
    t = BeautifulSoup(EU_HTML.read_text(encoding="utf-8"), "lxml").get_text(" ")
    return re.sub(r"\s+", " ", t.replace("\xa0", " "))


def tr_paragraphs():
    d = docx.Document(str(TR_DOCX))
    return [re.sub(r"\s+", " ", p.text).strip() for p in d.paragraphs if p.text.strip()]


def slice_between(text, start, end):
    i = text.rfind(start)
    if i < 0:
        fail(f"AB metninde bulunamadi: {start!r}")
    j = text.find(end, i)
    if j < 0:
        fail(f"AB metninde bulunamadi: {end!r}")
    return text[i:j]


def main():
    eu = eu_text()
    pre = slice_between(eu, "Preamble to Annexes II to VI (1)", "ANNEX II LIST OF SUBSTANCES PROHIBITED")
    trp = tr_paragraphs()
    tr_all = " ".join(trp)

    definitions = []
    for key, en, tr, ptype in TERMS:
        m = re.search(rf"‘{re.escape(en)}’ means (.+?)(?:;|\. \(2\))", pre)
        if not m:
            fail(f"AB tanimi bulunamadi: {en}")
        mt = re.search(rf"{re.escape(tr)}: (.+?\.)(?= [A-ZÇĞİÖŞÜ][^:]{{2,60}}:|$)", tr_all)
        if not mt:
            fail(f"TR tanimi bulunamadi: {tr}")
        definitions.append({
            "key": key, "product_type": ptype,
            "EU": {"term": en, "text": f"‘{en}’ means {m.group(1).strip()}"},
            "TR": {"term": tr, "text": f"{tr}: {mt.group(1).strip()}"},
        })

    nano_eu = re.search(r"\(3\) (Substances listed in Annexes III to VI do not cover nanomaterials, except where specifically mentioned\.)", pre)
    nano_tr = re.search(r"(Spesifik olarak belirtildiği durumlar hariç olmak üzere, Ek III’den Ek VI’ya kadar olan eklerde listelenen maddeler nanomateryalleri kapsamaz\.)", tr_all)
    iv_eu = re.search(r"ANNEX IV LIST OF COLORANTS ALLOWED IN COSMETIC PRODUCTS Preamble (Without prejudice to other provisions in this Regulation, a colorant shall include its salts and lakes and when a colorant is expressed as a specific salt, its other salts and lakes shall also be included\.)", eu)
    iv_tr = re.search(r"(Kozmetik Yönetmeliği hükümleri saklı kalmak koşuluyla, bir boyar madde tuzlarını ve lakelerini de içerir[^.]*\.)", tr_all)
    v_salts_eu = re.search(r"(‘Salts’ is taken to mean: [^—]+?\.) — (‘Esters’ is taken to mean: [^.]+\.)", eu)
    v_salts_tr = re.search(r"(\"Tuzlar\" şu anlama gelir: [^\"]+?\.) (\"Esterler\" şu anlama gelir: [^.]+\.)", tr_all)
    fa_eu = re.search(r"(All finished products containing substances which are listed in this Annex and which release formaldehyde shall be labelled .+? until 31 July 2026\.)", eu)
    fa_tr = re.search(r"(Bu Ek'teki formaldehit salan maddeleri içeren tüm bitmiş ürünler.+?31 Temmuz 2026 tarihinden itibaren piyasada bulundurulamaz\.)", tr_all)
    for name, m in [("nano AB", nano_eu), ("nano TR", nano_tr), ("Ek IV AB", iv_eu), ("Ek IV TR", iv_tr),
                    ("Ek V tuz AB", v_salts_eu), ("Ek V tuz TR", v_salts_tr),
                    ("formaldehit AB", fa_eu), ("formaldehit TR", fa_tr)]:
        if not m:
            fail(f"genel kural metni bulunamadi: {name}")

    general_rules = [
        {"key": "nano_not_covered", "annexes": ["III", "IV", "V", "VI"],
         "effect": "Ek III-VI girisleri, nano formu acikca belirtilmedikce maddenin nano formunu kapsamaz "
                   "(substance.form = 'nano' olmayan giris nanomateryale izin vermez).",
         "EU": nano_eu.group(1), "TR": nano_tr.group(1)},
        {"key": "colorant_salts_and_lakes", "annexes": ["IV"],
         "effect": "Ek IV girisi renklendiricinin tuzlarini ve laklarini da kapsar.",
         "EU": iv_eu.group(1), "TR": iv_tr.group(1)},
        {"key": "preservative_salts_esters", "annexes": ["V"],
         "effect": "Ek V'te 'tuzlari' ve 'esterleri' ifadeleri bu kapali listelere gore yorumlanir.",
         "salts": {"cations": ["sodium", "potassium", "calcium", "magnesium", "ammonium", "ethanolamines"],
                   "anions": ["chloride", "bromide", "sulphate", "acetate"]},
         "esters": ["methyl", "ethyl", "propyl", "isopropyl", "butyl", "isobutyl", "phenyl"],
         "EU": f"{v_salts_eu.group(1)} {v_salts_eu.group(2)}", "TR": f"{v_salts_tr.group(1)} {v_salts_tr.group(2)}"},
        {"key": "formaldehyde_releaser_label", "annexes": ["V"],
         "effect": "Ek V'teki formaldehit salan maddeleri iceren bitmis urunde salinan toplam formaldehit "
                   "%0,001'i (10 ppm) asarsa etiket uyarisi zorunludur.",
         "requirement": {"type": "label_warning_if_released_formaldehyde_exceeds", "above_percent": 0.001,
                         "warning_text": {"EU": "releases formaldehyde", "TR": "formaldehit içerir"}},
         "dates": {
             "EU": {"placing_prohibited_from": "2024-08-01", "availability_prohibited_from": "2026-08-01",
                    "basis": "'may be placed ... until 31 July 2024 and be made available ... until 31 July 2026' -> ertesi gun"},
             "TR": {"placing_prohibited_from": "2024-07-31", "availability_prohibited_from": "2026-07-31",
                    "basis": "'31 Temmuz 2024 tarihinden itibaren ... piyasaya arz edilemez'"},
         },
         "EU": fa_eu.group(1), "TR": fa_tr.group(1)},
    ]

    out = {
        "description": "Ek II-VI on aciklamalari: urun sinifi tanimlari ve tum girislere uygulanan genel kurallar. "
                       "scripts/build_preamble.py tarafindan kaynaktan birebir uretilir.",
        "sources": {"EU": f"{EU_HTML.name} (Preamble to Annexes II to VI; Annex IV, V preamble)",
                    "TR": f"{TR_DOCX.name} (Ekler İçin Açıklamalar; Ek IV Giriş; Ek V açıklamaları)"},
        "definitions": definitions,
        "general_rules": general_rules,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(definitions)} tanim, {len(general_rules)} genel kural -> {OUT}")


if __name__ == "__main__":
    main()
