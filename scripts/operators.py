"""
Sayisal kosullarda esitsizlik yonu (H4, sema v1.0): requirements[].operator kaynak parcasindan (source_text) cikarilir.

Ilke: yon TAHMIN EDILMEZ. Tip adi (max_..., ph_min ...) bir kategoridir, yon kaynak metindeki ifadeden okunur.
Hicbir kalip tanimazsa ya da metinde birbiriyle celisen yonler varsa None doner; cagiran kaydi needs_review yapar.

Kalip sirasi onemlidir: once bilesik/olumsuz ifadeler ("not more than", "must not exceed", "en az", "en fazla")
eslenir ve metinden silinir; sonra yalin ifadeler ("more than", "'den az", "'den fazla").

Cok degerli metin (birimli birden cok sayi, or. V-12a "0,14 % ... 0,8 % ... does not exceed 0,14 %"): her yon ifadesi
kendi sayisina BAGLANIR ve deger yalniz kendine bagli ifadeden yon alir. Ingilizce ifadeler ve semboller ileriye
("does not exceed 0,14 %"), Turkce ek/fiil bicimleri geriye ("% 0,14'u gecmeyecek", "10 mmol/L'den az") baglanir.
Boylece 0,8 degeri 0,14'un cumlesindeki "does not exceed"i odunc almaz.
"""
import re

F, B = "forward", "backward"  # yon ifadesi hangi sayiya baglanir: sonraki / onceki

NUMBER_WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twelve"]

# (kalip, operator, baglanma yonu). Eslesen parca metinden silinir ki daha kisa kalip ayrica eslesmesin.
PATTERNS = [
    # --- aralik ---
    (r"\bbetween\s+\S+\s+and\b", "between", F),
    (r"\bile\s+\S+\s+arasında", "between", B),
    # --- bilesik / olumsuz (once) ---
    (r"\bnot\s+more\s+than\b", "<=", F),
    (r"\bnot\s+less\s+than\b", ">=", F),
    (r"\b(?:must|shall|should|does|do|may)\s+not\s+exceed\b|\bnot\s+exceeding\b", "<=", F),
    (r"eşit\s+(?:ve|veya)\s+(?:daha\s+)?fazla", ">=", B),
    (r"\ben\s+fazla\b", "<=", F),
    (r"\ben\s+az\b", ">=", F),
    (r"\b(?:geçmemeli|aşmamalı|geçmeyecek|aşmayacak|geçemez|aşamaz)\w*", "<=", B),
    (r"[’']\s*[ıiuü]\s+geçen\b|[’']\s*[yn]?[ıiuü]\s+aşan\b", ">", B),
    # --- semboller ---
    (r"≤|<=|=<", "<=", F),
    (r"≥|>=|=>", ">=", F),
    (r"<", "<", F),
    (r">", ">", F),
    # --- yalin ---
    # "under/below" yalniz ardindan sayi gelirse ("children under 3", "under three years");
    # "permitted under this Annex" karsilastirma degildir
    (rf"\bless\s+than\b|\b(?:below|under)\s+(?=\d|(?:{'|'.join(NUMBER_WORDS)})\b)", "<", F),
    (r"\bmore\s+than\b|\bgreater\s+than\b|\bexceeds?\b|\bexceeding\b|\babove\b", ">", F),
    (r"\bat\s+least\b|\bminimum\b|\bmin\.", ">=", F),
    (r"\bmaximum\b|\bmax\.|\bup\s+to\b|\bmaksimum\b|\bazami\b", "<=", F),
    (r"\basgari\b", ">=", F),
    (r"[’']\s*[dt][ae]n\s+(?:az|düşük)\b", "<", B),
    (r"[’']\s*[dt][ae]n\s+fazla\b", ">", B),
    (r"\byaş\w*\s+alt\w*|\balt[ıi]ndaki\b", "<", B),
]
_COMPILED = [(re.compile(p, re.I), op, d) for p, op, d in PATTERNS]

# Karsilastirma olmayan ama karsilastirma kelimesi iceren nicelik adlari: once silinir.
# "the maximum theoretical concentration of releasable formaldehyde ... is ≥ 0,1 %" (Ek II): "maximum" olculen
# niceligin adidir (salinabilir formaldehitin teorik en yuksek miktari), yon "≥"dir.
NOT_COMPARATOR_RE = re.compile(r"\bmaximum\s+theoretical\b|\bmaksimum\s+teorik\b", re.I)

# Aralik bicimi "pH 4,5 – 9,5" / "pH 4.5 to 9.5": yalniz value_max varsa (iki sinir) between sayilir
RANGE_RE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:–|-|—|to)\s*\d+(?:[.,]\d+)?", re.I)

# Birimli sayi: "0,14 %", "% 0, 14", "10 mmol", "50 μg/kg", "1 ppm". Kimyasal addaki sayilar (1,3-butadiene) birimsizdir.
UNIT = r"(?:%|ppm|ppb|mg|μg|µg|mmol\w*|g/)"
UNIT_NUMBER_RE = re.compile(rf"%\s*(?P<a>\d+(?:\s?[.,]\s?\d+)?)|(?P<b>\d+(?:\s?[.,]\s?\d+)?)\s*{UNIT}", re.I)


def _num(s: str) -> float:
    return float(re.sub(r"\s+", "", s).replace(",", "."))


def unit_numbers(text: str) -> list[tuple[int, int, float]]:
    """Metindeki birimli sayilar: (baslangic, bitis, deger)."""
    out = []
    for m in UNIT_NUMBER_RE.finditer(text or ""):
        g = "a" if m.group("a") else "b"
        out.append((m.start(g), m.end(g), _num(m.group(g))))
    return out


def operator_matches(text: str) -> list[tuple[str, str, str, int, int]]:
    """Metinde taninan (ifade, operator, baglanma yonu, baslangic, bitis), kalip sirasiyla. Konumlar orijinal metinde."""
    rest = NOT_COMPARATOR_RE.sub(lambda m: " " * len(m.group(0)), text or "")
    out = []
    for rx, op, d in _COMPILED:
        for m in rx.finditer(rest):
            out.append((m.group(0), op, d, m.start(), m.end()))
        rest = rx.sub(lambda m: " " * len(m.group(0)), rest)  # ayni uzunlukta sil: konumlar korunur
    return out


# Siralama: "shall not exceed 0,2 % in rinse-off and 0,15 % in leave-on" -> fiil iki ogeyi de yonetir (EU-V-7)
COORDINATION_RE = re.compile(r"\s*%?\s*(?:in|for)\s+[\w\s-]{1,40}?\s+(?:and|or)\s+%?\s*", re.I)


def _bound_ops(text: str, value: float) -> set[str]:
    """Cok degerli metin: yalniz `value`'ya bagli yon ifadelerinin operatorleri."""
    nums = unit_numbers(text)
    ops = set()
    for _, op, d, s, e in operator_matches(text):
        if d == F:
            i = next((k for k, n in enumerate(nums) if n[0] >= e), None)
            targets = [] if i is None else [nums[i]]
            while i is not None and i + 1 < len(nums) and COORDINATION_RE.fullmatch(text[nums[i][1]:nums[i + 1][0]]):
                i += 1
                targets.append(nums[i])
        else:
            targets = [n for n in reversed(nums) if n[1] <= s][:1]
        if any(abs(t[2] - value) < 1e-9 for t in targets):
            ops.add(op)
    return ops


def comparison_operator(text: str, has_range: bool = False, value: float | None = None) -> str | None:
    """
    source_text -> "<", "<=", ">", ">=", "between" ya da None (taninmadi / celiskili).
    has_range: requirement'ta value_max var (iki sinirli kosul).
    value: requirement'in degeri; metinde birden cok birimli deger varsa yon yalniz bu degere bagli ifadeden alinir.
    """
    text = text or ""
    if has_range:
        ops = {m[1] for m in operator_matches(text)}
        if ops <= {"between"} and (ops or RANGE_RE.search(text)):
            return "between"
        return None  # iki sinirli kosul ama metin aralik demiyor: elle
    ops = direction_ops(text, value)
    if len(ops) == 1 and "between" not in ops:  # tek sinirli kosulda "between" tek basina anlamsiz
        return ops.pop()
    return None


def direction_ops(text: str, value: float | None = None) -> set[str]:
    """
    Tek sinirli kosul icin metindeki (cok degerli metinde: yalniz `value`'ya bagli) yon ifadelerinin operatorleri.
    Bos kume = metinde yon ifadesi YOK (sutun basligi gibi baska bir kaynak gerekir); birden cok = CELISKI (elle).
    """
    text = text or ""
    distinct = {n[2] for n in unit_numbers(text)}
    if value is not None and len(distinct) > 1:
        return _bound_ops(text, value)
    return {m[1] for m in operator_matches(text)}
