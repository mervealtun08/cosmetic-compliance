"""Kaynak metin hücreleri için ortak temizlik yardımcıları."""
import re

# EUR-Lex konsolide metnindeki değişiklik işaretleri (▼B, ▼M49, ▼C1) ve
# silinmiş metin yer tutucusu (—————). İşaretler değişiklik tüzüğünü belirlemek için
# satır düzeyinde ayrıca okunur; hücre içeriğinde kalmamalıdır.
AMENDMENT_MARKER_RE = re.compile(r"\s*▼\s*(?:B|M\d+|C\d+|A\d+)\b\s*")
DELETED_PLACEHOLDER_RE = re.compile(r"\s*—{3,}\s*")


# INCI listesindeki baglac/ayrac artigi: kaynak "HC Red No 10 + HC Red No 11" (EU-III-250), "Phenyl Mercuric Acetate,"
# (V-17, ayri paragraf). "+" ve "," iki maddeyi birlestiren baglactir, ad parcasi degildir. Ad ICINDEKI "(+)" ya da
# "2,4-" dokunulmaz: yalniz bastaki/sondaki, bosluk ya da metin siniriyla ayrilan isaretler.
INCI_JOINER_RE = re.compile(r"\s+\+\s+")


def split_inci_joiners(text: str) -> list[str]:
    """'A + B' -> ['A', 'B']; 'A +' / ', A' / 'A,' -> ['A']."""
    out = []
    for part in INCI_JOINER_RE.split(text or ""):
        part = re.sub(r"^[\s+,;]+|[\s+,;]+$", "", part)
        if part:
            out.append(part)
    return out


def strip_markers(text: str) -> str:
    if not text:
        return text
    out = AMENDMENT_MARKER_RE.sub(" ", text)
    out = DELETED_PLACEHOLDER_RE.sub(" ", out)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"(\s*\|\s*:?\s*)+$", "", out)   # sonda kalan boş "| :" parçaları
    out = re.sub(r"\s+:", ":", out)
    return out.strip(" |")
