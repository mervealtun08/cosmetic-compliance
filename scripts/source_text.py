"""Kaynak metin hücreleri için ortak temizlik yardımcıları."""
import re

# EUR-Lex konsolide metnindeki değişiklik işaretleri (▼B, ▼M49, ▼C1) ve
# silinmiş metin yer tutucusu (—————). İşaretler değişiklik tüzüğünü belirlemek için
# satır düzeyinde ayrıca okunur; hücre içeriğinde kalmamalıdır.
AMENDMENT_MARKER_RE = re.compile(r"\s*▼\s*(?:B|M\d+|C\d+|A\d+)\b\s*")
DELETED_PLACEHOLDER_RE = re.compile(r"\s*—{3,}\s*")


def strip_markers(text: str) -> str:
    if not text:
        return text
    out = AMENDMENT_MARKER_RE.sub(" ", text)
    out = DELETED_PLACEHOLDER_RE.sub(" ", out)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"(\s*\|\s*:?\s*)+$", "", out)   # sonda kalan boş "| :" parçaları
    out = re.sub(r"\s+:", ":", out)
    return out.strip(" |")
