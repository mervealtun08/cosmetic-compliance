"""
AB konsolide metnindeki degisiklik (►M) ve duzeltme (►C) listelerini okur.

Konsolide HTML'deki ▼ isaretleri bir satirin hangi tuzukle geldigini gosterir:
- ▼B  : asil metin (1223/2009)
- ▼Mn : n. degisiklik tuzugu ("Amended by" listesi)
- ▼Cn : n. duzeltme (corrigendum); "Corrected by" listesinde hangi tuzugu duzelttigi yazar.
  Duzeltilen satirin tarihi, duzeltilen tuzugun tarihidir.

Kullanim:
    index = load_index(soup_text)
    introduced_by("M38", index)  -> "Commission Regulation (EU) 2020/1683 (M38)"
    introduced_by("C8", index)   -> "Commission Regulation (EU) 2020/1683 (M38), düzeltme C8 (OJ L 397, 26.11.2020, p. 30)"
"""
import re

BASE = "Regulation (EC) No 1223/2009 (B, asıl metin)"

AMENDED_RE = re.compile(
    r"►?(M\d+)\s+((?:COMMISSION\s+)?REGULATION\s+\(E[UC]\)\s+(?:No\s+)?\d+/\d+)", re.I)
CORRECTED_RE = re.compile(
    r"►?(C\d+)\s+Corrigendum,\s+(OJ\s+L\s+\d+,\s+[\d.]+,\s+p\.\s*\d+)\s+\(\(?(?:EU\)\s*)?(?:No\s+)?(\d+/\d+)")


def _title(raw):
    t = re.sub(r"\s+", " ", raw).strip().title()
    return t.replace("(Eu)", "(EU)").replace("(Ec)", "(EC)")


def load_index(text):
    """Konsolide metnin duz metninden {isaret: bilgi} sozlugu kurar."""
    text = re.sub(r"\s+", " ", text.replace("\xa0", " "))
    start = text.find("Amended by")
    corr = text.find("Corrected by", start)
    end = text.find("▼B", corr if corr > 0 else start)
    amended = text[start:corr if corr > 0 else end]
    corrected = text[corr:end] if corr > 0 else ""

    index, by_number = {}, {}
    for m in AMENDED_RE.finditer(amended):
        marker, title = m.group(1).upper(), _title(m.group(2))
        if marker in index:
            continue
        index[marker] = {"marker": marker, "title": title, "corrects": None}
        num = re.search(r"(\d+/\d+)$", title).group(1)
        by_number[num] = marker
    for m in CORRECTED_RE.finditer(corrected):
        marker, oj, num = m.group(1).upper(), m.group(2), m.group(3)
        # Kaynakta numara bazen iki kez yazilmis: "(EU) 2024/8582024/858" -> en uzun onek eslesmesi
        candidates = [k for k in by_number if num.startswith(k)]
        target = by_number[max(candidates, key=len)] if candidates else None
        if num == "1223/2009":
            target = "B"
        index[marker] = {"marker": marker, "title": f"Corrigendum {oj}", "oj": oj, "corrects": target}
    return index


def base_marker(marker, index):
    """C isaretini duzelttigi M (veya B) isaretine cevirir."""
    info = index.get(marker)
    if info and info.get("corrects"):
        return info["corrects"]
    return marker


def introduced_by(marker, index):
    if marker == "B":
        return BASE
    info = index.get(marker)
    if info is None:
        return f"bilinmeyen değişiklik ({marker})"
    if marker.startswith("C"):
        target = info.get("corrects")
        if target == "B":
            return f"{BASE}, düzeltme {marker} ({info['oj']})"
        if target in index:
            return f"{index[target]['title']} ({target}), düzeltme {marker} ({info['oj']})"
        return f"düzeltme {marker} ({info['oj']})"
    return f"{info['title']} ({marker})"


CONSOLIDATED_HTML = "sources/raw/eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html"
_DEFAULT = None


def default_index():
    """Konsolide HTML'den indeksi bir kez okur (onbellekli)."""
    global _DEFAULT
    if _DEFAULT is None:
        import warnings
        from pathlib import Path
        from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
        warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
        html = Path(CONSOLIDATED_HTML).read_text(encoding="utf-8")
        _DEFAULT = load_index(BeautifulSoup(html, "lxml").get_text(" "))
    return _DEFAULT
