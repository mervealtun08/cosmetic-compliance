"""covers_salts çıkarımı — YALNIZ kayıt başlık metninden (substance.name), tahmin yok.

Hedef küme: başlığı bir asit formu ("acid", "asit/asidi") ya da tuz ifadesi ("salt", "tuz")
içeren kayıtlar. Değer:
  true   başlık maddenin TÜM tuzlarını kapsadığını açıkça söylüyor:
         EN "and its salts", "and their salts", "its salts", "salts thereof", "and salts",
            "salts of <madde>"
         TR "ve tuzları", "ve tuzlar", "tuzları ve", "<madde> tuzları"
  false  başlık asit/tuz geçiyor ama genel tuz ifadesi yok: yalnız asidin kendisi ya da
         belirli tuzlar sayılmış ("Benzoic acid and its sodium salt", "Benzoik asit ve sodyum tuzu")
  null   tuz sözcüğü var ama yukarıdaki kalıplarla çözülemiyor -> kayıt taslak kalır
Kayıtta zaten covers_salts varsa (dipnot kaynaklı, v1.3) DOKUNULMAZ.
"""
from __future__ import annotations

import re

ASIT_RE = re.compile(r"\bacids?\b|\basit\b|\basidi\b|\basitler", re.I)
TUZ_RE = re.compile(r"\bsalts?\b|\btuz", re.I)
GENEL_TRUE = [
    re.compile(r"\b(?:and|or|&)\s+(?:its|their)\s+salts\b", re.I),
    re.compile(r"\bits\s+salts\b|\btheir\s+salts\b", re.I),
    re.compile(r"\bsalts\s+thereof\b", re.I),
    re.compile(r"\band\s+salts\b", re.I),
    re.compile(r"\bsalts\s+of\b", re.I),
    re.compile(r"\bisomers\s*,\s*salts\b", re.I),
    re.compile(r"\bve\s+tuzlar[ıi]?\b", re.I),
    re.compile(r"\btuzlar[ıi]\s+ve\b", re.I),
    re.compile(r"\btuzlar[ıi](?:\s*[,;)(]|\s*$)", re.I),
    # kaydın kendisi bir katyonun tuzlarını adlandırıyor: "...ammonium) salts, e. g. X bromide"
    re.compile(r"\bsalts\s*,\s*(?:e\.\s*g\.|örn)", re.I),
    re.compile(r"\btuzları\s*,\s*(?:örn|ör\.)", re.I),
]
BELIRLI_TUZ = [
    re.compile(r"\b(?:its|their|onun)\s+(?:[A-Za-zçğıöşü-]+\s*,\s*)*[A-Za-zçğıöşü-]+\s+(?:and|ve)\s+[A-Za-zçğıöşü-]+"
               r"\s+(?:salts|tuzları)\b", re.I),
    re.compile(r"\b(?:its|their)\s+(?:sodium|potassium|calcium|magnesium|zinc|ammonium|barium|strontium|"
               r"aluminium|aluminum|silver|copper|lithium)\s+salts?\b", re.I),
    re.compile(r"\b(?:sodium|potassium|calcium|magnesium|zinc|ammonium|barium|strontium|aluminium|aluminum|"
               r"silver|copper|lithium|MEA|TEA|DEA|HCl|hydrochloride|dihydrochloride|sulfate|sulphate|"
               r"acetate|phosphate)[\s-]+salts?\b", re.I),
    re.compile(r"\b(?:its|their)\s+(?:HCl|hydrochloride|dihydrochloride|sulfate|sulphate|acetate|phosphate)"
               r"\s+salts?\b", re.I),
    re.compile(r"\b(?:sodyum|potasyum|kalsiyum|magnezyum|çinko|cinko|amonyum|baryum|stronsiyum|alüminyum|"
               r"aluminyum|gümüş|bakır|lityum|HCl|hidroklorür|sülfat|asetat|fosfat)\s+tuz(?:u|ları|lari)\b", re.I),
]


def hedefte_mi(ad: str) -> bool:
    return bool(ASIT_RE.search(ad or "") or TUZ_RE.search(ad or ""))


ALT_KUME_RE = re.compile(r"\b(?:alkali(?:ne)?(?:\s+metal)?|normal|insoluble|alkalin|alkali\s+metal)\b[^,;]{0,25}\bsalts\b|"
                         r"\balkali\b[^,;]{0,15}tuzlar", re.I)
SINIF_RE = re.compile(r"^\s*[A-Za-zÇĞİÖŞÜçğıöşü][\w\s-]{0,30}?\bsalts\b(?!\s+of)", re.I)
TEKIL_TUZ_RE = re.compile(r"\bsalt\b|\btuzu\b", re.I)


def covers_salts(ad: str) -> tuple[bool | None, str]:
    """(değer, gerekçe). Yalnız hedef kümedeki kayıtlar için çağrılır."""
    ad = ad or ""
    if not ad.strip():
        return None, "başlık metni yok"
    alt = ALT_KUME_RE.search(ad)
    if alt:
        return None, f"başlık yalnız bir tuz alt kümesini anıyor: '{alt.group(0).strip()}'"
    for rx in GENEL_TRUE:
        m = rx.search(ad)
        if m:
            return True, f"başlıkta genel tuz ifadesi: '{m.group(0).strip()}'"
    if not TUZ_RE.search(ad):
        return False, "başlıkta tuz ifadesi yok (yalnız asit formu)"
    kalan = ad
    for rx in BELIRLI_TUZ:
        kalan = rx.sub(" ", kalan)
    kalan = TEKIL_TUZ_RE.sub(" ", kalan)            # tekil 'salt' / 'tuzu' = belirli bir tuz formu
    if not TUZ_RE.search(kalan):
        return False, "başlıkta yalnız belirli tuz(lar) sayılmış"
    m = SINIF_RE.search(kalan)
    if m:
        return True, f"başlık bir tuz sınıfını adlandırıyor: '{m.group(0).strip()}'"
    return None, "tuz ifadesi genel/özel olarak çözülemedi"
