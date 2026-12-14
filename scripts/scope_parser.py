"""
AB ve TR kozmetik mevzuatı tablolarındaki ürün tipi / uygulama bölgesi (f veya g)
ve diğer koşullar (h veya i) sütunlarından tutarlı `scope` sözlüğü üretir.

v0.3 ilkeleri:
- Ürün tipi sütunu doluysa ancak ifade kapalı sözlükte eşleşmiyorsa ASLA ["all"] atanmaz;
  ["unmapped_scope"] atanır ve kural ELLE KONTROL listesine düşürülür.
- Olumlu (izinli) kapsam YALNIZCA ürün tipi sütunundan (f/g) çıkarılır. Diğer koşullar
  sütunu (h/i) yalnızca dışlama (kullanılmamalıdır / not to be used in) üretir.
- İngilizcede dışlanan ürün anahtar kelimeden SONRA gelir
  ("with the exception of X", "except X", "other than X", "excluding X", "not to be used in X").
- Türkçede dışlanan ürün anahtar kelimeden ÖNCE gelir
  ("X hariç", "X dışında", "X'te kullanılmamalıdır").
- "All cosmetic products / Tüm kozmetik ürünler" ve yalnızca dışlama içeren sütunlar
  ["all"] + excluded_product_types olarak yazılır.
- Çok bölümlü kapsamda "Other products / Diğer ürünler" varsa birleşik kapsam her şeyi
  içerir ama alt bölümler ayrı yapılandırılmadığı için ["unmapped_scope"] atanır.
- Ek II'de kapsam yalnızca "when used (as a substance) in X" / "X ... kullanıldığında"
  bağlamından çıkarılır; madde adındaki diğer istisnalar ürün dışlaması değildir.

v0.8 (şema v0.8): saç boyası ifadesinin hemen önündeki niteleyici alt tipi belirler:
"non-oxidative / okside edici olmayan / oksidatif olmayan" -> non_oxidative_hair_dye_products,
"oxidative / okside edici / oksidatif" -> oxidative_hair_dye_products; niteleyici yoksa hair_dye_products.

v0.9 (şema v0.9): sözlükte alt tipi olan ürün adları alt tipe eşlenir (toothpaste, shampoo, hair_lotion), üst tipe
genişletilmez. f'teki "non-spray" ancak sütun spreye hiçbir yerde izin vermiyorsa sprey dışlaması üretir.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

import product_forms as PF

HIERARCHY_PATH = Path(__file__).resolve().parent.parent / "definitions" / "product_type_hierarchy.json"


@lru_cache(maxsize=1)
def _parents() -> dict[str, list[str]]:
    return json.loads(HIERARCHY_PATH.read_text(encoding="utf-8"))["parents"]


def _covers(tag: str, included: list[str]) -> bool:
    """tag izinli listede ya da izinli bir alt tipinin ust tipi mi? (oxidative_hair_dye_products -> hair_dye_products)"""
    return tag in included or any(tag in _parents().get(t, []) for t in included)

# ---------------------------------------------------------------------------
# Ürün kategorisi kalıpları (saç/kirpik boyası genel saçtan önce aranır)
# ---------------------------------------------------------------------------
HAIR_DYE_RE = re.compile(
    r"(hair[- ]and[- ]eyelash[- ]dye\w*|hair dye\w*|hair colou?r\w*|"
    r"saç ve kirpik boya\w*|saç boya\w*|saç boyama\w*)",
    re.I,
)
# v0.8 (sema v0.8): Ek III f sutunu okside edici / okside edici olmayan saç boyalarini ayirir.
# Niteleyici saç boyasi ifadesinin HEMEN onunde olmali; HAIR_DYE_RE'den ONCE eslenir ve metinden silinir.
# "okside edici olmayan" once aranir (yoksa "okside edici" onun icinde eslesirdi); (?<![\w-]) "non-oxidative"
# ve satir sonu birlestirilmis "nonoxidative" icindeki "oxidative"i dislar.
_HAIR_DYE_CORE = r"(?:hair dye\w*|hair colou?r\w*|saç boya\w*|saç boyama\w*)"
QUALIFIED_HAIR_DYE_PATTERNS = [
    (re.compile(rf"\b(?:non[- ]?oxidative|okside edici olmayan|oksidatif olmayan)\s+{_HAIR_DYE_CORE}", re.I),
     "non_oxidative_hair_dye_products"),
    (re.compile(rf"(?<![\w-])(?:oxidative|okside edici|oksidatif)\s+{_HAIR_DYE_CORE}", re.I),
     "oxidative_hair_dye_products"),
]
# "Hair dye substance in oxidative hair dye products" / "... saç boyalarında kullanılan saç boya maddeleri":
# maddenin rolu, ayri bir urun tipi degil. Yalniz nitelikli bir saç boyasi bulunduysa silinir (yoksa genel tip kalir).
HAIR_DYE_SUBSTANCE_RE = re.compile(r"\b(?:hair dye substances?|saç boya madde\w*)", re.I)
EYELASH_DYE_RE = re.compile(r"(eyelash dye\w*|colou?ring (?:the )?eyelashes|kirpik\w* boya\w*|hair[- ]and[- ]eyelash|saç ve kirpik)", re.I)

# Ozel urun tipleri (2026-11-25, sozluk v0.4): genel kaliplardan ONCE eslenir ve metinden silinir
# ("agiz gargarasi" ayrica oral_products sayilmaz). "El sabunu" bilerek hand_products kalir.
SPECIFIC_PATTERNS = [
    # v2.1 (kapanis turu G2.1): kaynakta kendi adiyla sayilan urunler ust tipe genisletilmez (fail-closed).
    # "Hair waving or straightening products" / "Saç dalgalandırıcı veya düzleştirici ürünler" -> iki ayri tip.
    (re.compile(r"\b(depilator\w*|tüy dökücü\w*|depilatuvar\w*)", re.I), "depilatory_products"),
    (re.compile(r"\b(callosity softener\w*(?:\s*/\s*remover\w*)?|nasır yumuşatıcı\w*(?:\s*/\s*aşındırıcı\w*)?)", re.I),
     "callus_softener_products"),
    (re.compile(r"\b(eyelash waving|kirpik perma\w*)", re.I), "eyelash_waving_products"),
    (re.compile(r"\b(hair[- ]waving|saç dalgalandırıcı\w*)", re.I), "hair_waving_products"),
    (re.compile(r"\b(hair straighten\w*|straightening products?|(?:saç )?düzleştirici\w*)", re.I),
     "hair_straightening_products"),
    (re.compile(r"\b(mouthwash\w*|mouth ?rinse\w*|ağız çalkalama\w*(?: su\w*)?|ağız gargara\w*|gargara\w*)", re.I), "mouthwash"),
    # v0.9: şampuan alt tipi zaten durulanan üründür; önündeki "rinse-off / durulanan" ayrıca rinse_off_products
    # üretmez (V-32 (d) "Rinse-off shampoo" -> yalnız shampoo). Kepek önleyici şampuan genel şampuandan ÖNCE.
    (re.compile(r"\b(?:rinse[- ]?off\s+|durulanan\s+)?(anti-?dandruff shampoo\w*|kepek önleyici şampuan\w*|"
                r"kepeğe karşı şampuan\w*)", re.I), "antidandruff_shampoo"),
    (re.compile(r"\b(?:rinse[- ]?off\s+|durulanan\s+)?(shampoo\w*|şampuan\w*)", re.I), "shampoo"),
    (re.compile(r"\b(tooth ?pastes?|diş macun\w*)", re.I), "toothpaste"),  # AB III-12: "tooth paste"
    (re.compile(r"\b(hair lotions?|saç losyon\w*)", re.I), "hair_lotion"),
    # v1.5: sozlukte alt tipi olan adlar ust tipe genisletilmez (bath_shower_products zaten vardi, kullanilmiyordu)
    (re.compile(r"\b(shower gels?(?:\s*/\s*bath products?)?|bath products?(?:\s*/\s*shower gels?)?|"
                r"duş jel\w*|banyo ürün\w*)", re.I), "bath_shower_products"),
    (re.compile(r"\b(face creams?|yüz krem\w*)", re.I), "face_cream"),
    (re.compile(r"(?<!hand )(?<!el )\b(soaps?|sabun\w*)\b", re.I), "soap"),
    (re.compile(r"\b(fine fragrance\w*|saf koku\w*)", re.I), "fine_fragrance"),
    (re.compile(r"\b(eau de toilette|tuvalet su\w*)", re.I), "eau_de_toilette"),
    (re.compile(r"\b(fragrance cream\w*|koku krem\w*|kokulu krem\w*|parfüm krem\w*|parfümlü krem\w*)", re.I), "fragrance_cream"),
    (re.compile(r"\b(self[- ]tann\w*|otobronz\w*|kendi kendine bronzlaş\w*)", re.I), "self_tanning_products"),
    (re.compile(r"\b(body lotions?|vücut losyon\w*)", re.I), "body_lotion"),
    (re.compile(r"\b(body creams?|vücut krem\w*)", re.I), "body_cream"),  # v0.6 (EU/TR-V-56 (b))
]

CATEGORY_PATTERNS = [
    (re.compile(r"\b(lips?|lipsticks?|lip salves?|dudak\w*|ruj\w*)\b", re.I), "lip_products"),
    (re.compile(r"\b(eyes?|eyelash\w*|eye shadows?|mascaras?|eyeliners?|göz\w*|kirpik\w*|rimel\w*)\b", re.I), "eye_products"),
    # re.I altında Türkçe "ı" ile "i" eşleşir ("dışında" ~ "diş"); bu yüzden "diş" yalnızca ürün bağlamında
    (re.compile(r"\b(oral|mouth\w*|tooth\w*|teeth|dental|ağız\w*|diş macun\w*|diş beyazlat\w*|dişler\w*|diş ürün\w*)\b", re.I), "oral_products"),
    (re.compile(r"\b(nails?|tırnak\w*)\b", re.I), "nail_products"),
    (re.compile(r"\b(rinse[- ]off|durulanan|durulanabilen)\b", re.I), "rinse_off_products"),
    (re.compile(r"\b(leave[- ]on|durulanmayan)\b", re.I), "leave_on_products"),
    (re.compile(r"\b(sunscreen\w*|sun protection|güneş\w* koruyucu\w*|güneş\w* koruma\w*)\b", re.I), "sunscreen_products"),
    (re.compile(r"\b(deodorants?|anti-?perspirants?|deodorant\w*|terlemeyi önleyici\w*|ter önleyici\w*)\b", re.I), "deodorants_antiperspirants"),
    (re.compile(r"\b(face|facial|yüz)\b", re.I), "face_products"),
    # "el" Türkçede "el yapımı" gibi ifadelerde de geçer; yalnızca ürün bağlamında eşleştir
    # v1.7: siralanmis listede "yüz, el ve dudak ürünleri" (TR-VI-4 (a)) -> el; "El ve ayak tırnaklarının" degil
    (re.compile(r"\b(hands?|el ürün\w*|el sabun\w*|el krem\w*|el yıkama\w*|eller\w*|"
                r"el(?=\s*(?:,|\s+ve\b|\s+veya\b)\s*[^\s,]+\s+ürün))\b", re.I), "hand_products"),
    (re.compile(r"\b(foot|feet|ayak(?! tırnak)\w*)\b", re.I), "foot_products"),
    (re.compile(r"\b(body|vücut\w*)\b", re.I), "body_products"),
    (re.compile(r"\b(hair|saç\w*)\b", re.I), "hair_products"),
]

CHILDREN_RE = re.compile(
    r"(children under (3|three)|children below (3|three)|3 yaş(ın)? alt\w*|üç yaş(ın)? alt\w*)", re.I
)
INHALATION_RE = re.compile(r"(inhalation|lungs|solunum|akciğer\w*|aerosol\w*|spray\w*|sprey\w*)", re.I)
EXPOSURE_RE = re.compile(r"inhalation|lungs|solunum|akciğer\w*", re.I)  # v1.7: maruziyet yolu (bicim degil)
MUCOUS_RE = re.compile(r"(mucu?ous membranes?|mukoz membran\w*)", re.I)

# "children under 3 ... toothpaste" gibi nitelikli dışlamalar tüm kategoriyi dışlamaz
QUALIFIED_CHILD_RE = re.compile(r"(children (?:under|below) \w+|\w+ yaş(?:ın)? alt\w*|nappy area|bez bölge\w*)", re.I)
ITEM_SPLIT_RE = re.compile(r",| and | ve | veya | or ", re.I)

ALL_RE = re.compile(r"(all cosmetic products|all products|tüm kozmetik ürünler|bütün kozmetik ürünler)", re.I)
OTHER_RE = re.compile(
    r"\b(other (cosmetic |non-spray cosmetic )?products|diğer (kozmetik )?ürünler|sprey olmayan diğer"
    # kapanis turu G1.2: islev bendi "Other uses as pH adjuster" / "Diğer pH ayarlayıcısı olarak kullanımlar" /
    # "Other uses (e.g. pH adjuster, processing aid)": urun tipi kisiti olmayan "diger" bent (III-15a/b/c (d)/(c))
    r"|other uses|diğer (?:[\wçğıöşü]+ ){0,3}?kullanımlar)\b", re.I
)
INCLUDING_SPRAY_RE = re.compile(r"(including[^.;|]*spray|sprey\w*[^.;|]*dahil)", re.I)
NON_SPRAY_RE = re.compile(r"(non[- ]spray|sprey olmayan)", re.I)
# v0.9: f sütununda spreye İZİN veren ifade ("spray and non-spray", "(spray/aerosol)", "The following spray products",
# "Aerosol antiperspirants"). Olumsuz biçimler (non-spray, not in form of spray, sprey (formunda) olmayan) önce silinir.
NEG_SPRAY_RE = re.compile(r"non[- ]?(?:spray|aerosol)\w*|not in (?:the )?form of (?:an? )?(?:spray|aerosol)\w*|"
                          r"(?:sprey|aerosol)\w*(?:\s+formunda)?\s+olmayan", re.I)
POS_SPRAY_RE = re.compile(r"\b(?:spray|aerosol|sprey)\w*", re.I)


def _spray_permitted(product_residue: str) -> bool:
    """Ürün tipi sütununun (dışlamalar çıkarılmış) olumlu kısmı spreye açıkça izin veriyor mu?"""
    return bool(POS_SPRAY_RE.search(NEG_SPRAY_RE.sub(" ", product_residue)))

# ---------------------------------------------------------------------------
# Dışlama kalıpları
# ---------------------------------------------------------------------------
# İngilizce: anahtar kelimeden SONRA gelen ifade dışlanır
EN_EXCL_RE = re.compile(
    r"(with the exception of|except for\b|except\b|other than\b|excluding\b|"
    r"not to be used (?:in|on|for)\b|do not use (?:in|on|for)\b|no use in\b|shall not be used (?:in|on|for)\b)\s*",
    re.I,
)
# "except for normal content in the natural essences" ürün dışlaması değildir
EN_NOT_PRODUCT_EXCL_RE = re.compile(r"^(normal content|the normal content|natural)", re.I)

# Türkçe: anahtar kelimeden ÖNCE gelen ifade dışlanır
TR_EXCL_RE = re.compile(
    r"(hariç|haricinde|dışında\w*|kullanılma-?malıdır|kullanılmamalı|kullanılmaz|kullanmayınız)",
    re.I,
)

# Bölüm sınırları: noktalama, boru, parantez ve (a)/(b) işaretleri
# Parantez yalnızca anahtar kelime parantez içindeyse sınır sayılır (bkz. _exclusion_spans)
BOUNDARY_RE = re.compile(r"[.;:|]|\(\s*[a-z]\s*\)|\b[a-z]\)|—")
PAREN_BOUNDARY_RE = re.compile(r"[.;:|()]|\b[a-z]\)|—")

# Ek II: "when used (as a substance) in X" / "X ... kullanıldığında"
# PDF metninde alt simge sayıları araya girebilir ("when 32 used"); virgülden sonra
# "including ... eyelash dye products" gibi devamlar da bağlama dahildir
EN_WHEN_USED_RE = re.compile(r"when\s+(?:\d+\s+)*used\s+(?:as a substance\s+)?(?:in|as)\s+([^.;]*)", re.I)
TR_WHEN_USED_RE = re.compile(r"([^.;,]*?)\s*kullanıldığında", re.I)


def _categories(text: str) -> list[str]:
    """Metindeki ürün kategorilerini sözlük sırasıyla döndürür."""
    found: list[str] = []
    # Satır sonu tiresi ("Durulanma- yan", "Deo-dorants") için birleştirilmiş biçimi de ekle
    joined = re.sub(r"(\w)-\s*(\w)", r"\1\2", text)
    rest = text if joined == text else f"{text} | {joined}"
    # Nitelikli saç boyasi (okside edici / olmayan): metindeki siraya gore eklenir. Eslesme ayni uzunlukta
    # boslukla silinir ki konumlar karsilastirilabilir kalsin ve genel HAIR_DYE_RE tekrar eslesmesin.
    hits = []
    for rx, tag in QUALIFIED_HAIR_DYE_PATTERNS:
        m = rx.search(rest)
        if m:
            hits.append((m.start(), tag))
            rest = rx.sub(lambda x: " " * len(x.group(0)), rest)
    if hits:
        found += [tag for _, tag in sorted(hits)]
        rest = HAIR_DYE_SUBSTANCE_RE.sub(" ", rest)
    if HAIR_DYE_RE.search(rest):
        found.append("hair_dye_products")
        # Saç boyası ifadesini sil ki genel "saç/hair" ayrıca eşleşmesin
        rest = HAIR_DYE_RE.sub(" ", rest)
    if EYELASH_DYE_RE.search(rest) or EYELASH_DYE_RE.search(text):
        if "eyelash_dye_products" not in found:
            found.append("eyelash_dye_products")
        # Kirpik boyası ifadesini sil ki ayrıca "göz ürünü" sayılmasın
        rest = EYELASH_DYE_RE.sub(" ", rest)
    for rx, tag in SPECIFIC_PATTERNS:
        if rx.search(rest):
            if tag not in found:
                found.append(tag)
            rest = rx.sub(" ", rest)
    for rx, tag in CATEGORY_PATTERNS:
        if rx.search(rest) and tag not in found:
            found.append(tag)
    return found


def _special_excl_tags(span: str) -> list[str]:
    tags: list[str] = []
    # v1.7: inhalation_exposure_products YALNIZ maruziyet yolu ifadesinden (lungs / inhalation / solunum / akciger).
    # "aerosol dispensers (sprays)" bir BICIM yasagidir -> scope.product_form (product_forms.py), maruziyet degil.
    if EXPOSURE_RE.search(span):
        tags.append("inhalation_exposure_products")
    if MUCOUS_RE.search(span):
        tags.append("mucous_membrane_products")
    if CHILDREN_RE.search(span):
        tags.append("children_under_3_products")
    return tags


def _inside_parens(text: str, pos: int) -> bool:
    """pos konumu açık bir parantezin içinde mi? ((a)/(b) işaretleri dengeli olduğu için etkilemez)"""
    return text.count("(", 0, pos) > text.count(")", 0, pos)


def _segment_after(text: str, start: int) -> int:
    rx = PAREN_BOUNDARY_RE if _inside_parens(text, start) else BOUNDARY_RE
    m = rx.search(text, start)
    return m.start() if m else len(text)


def _segment_before(text: str, end: int) -> int:
    rx = PAREN_BOUNDARY_RE if _inside_parens(text, end) else BOUNDARY_RE
    last = 0
    for m in rx.finditer(text, 0, end):
        last = m.end()
    return last


def _exclusion_spans(text: str) -> list[tuple[int, int]]:
    """Dışlanan ifadelerin (başlangıç, bitiş) aralıklarını döndürür."""
    spans: list[tuple[int, int]] = []
    for m in EN_EXCL_RE.finditer(text):
        end = _segment_after(text, m.end())
        if EN_NOT_PRODUCT_EXCL_RE.match(text[m.end():end].strip()):
            continue
        spans.append((m.start(), end))
    for m in TR_EXCL_RE.finditer(text):
        start = _segment_before(text, m.start())
        spans.append((start, m.end()))
    return spans


def _split(text: str) -> tuple[str, list[str]]:
    """Metni dışlanan parçalar ve geri kalan (olumlu) metin olarak ayırır."""
    spans = sorted(_exclusion_spans(text))
    excluded_parts = [text[a:b] for a, b in spans]
    residue, pos = [], 0
    for a, b in spans:
        if a > pos:
            residue.append(text[pos:a])
        pos = max(pos, b)
    residue.append(text[pos:])
    return " ".join(residue), excluded_parts


def _excluded_tags(parts: list[str]) -> list[str]:
    tags: list[str] = []
    for part in parts:
        # Nitelik yalnızca bulunduğu alt öğeyi etkiler:
        # "products for children under 3, in oral products and ... on the lips"
        cats: list[str] = []
        for item in ITEM_SPLIT_RE.split(part):
            if not QUALIFIED_CHILD_RE.search(item):
                cats += _categories(item)
        for t in _special_excl_tags(part) + cats:
            if t not in tags:
                tags.append(t)
    return tags


def _is_only_filler(residue: str) -> bool:
    """Olumlu metinde ürün kategorisi dışında anlamlı bir şey kalmadı mı?"""
    cleaned = ALL_RE.sub(" ", residue)
    cleaned = re.sub(r"\b[a-z]\)|[\W\d_]+", " ", cleaned, flags=re.I)
    return cleaned.strip() == ""


def _parse_annex_ii(name: str) -> tuple[dict, list[str]]:
    text = name or ""
    contexts = [m.group(1) for m in EN_WHEN_USED_RE.finditer(text)]
    contexts += [m.group(1) for m in TR_WHEN_USED_RE.finditer(text)]
    included: list[str] = []
    for ctx in contexts:
        for t in _categories(ctx):
            if t not in included:
                included.append(t)
    if included:
        return {"product_types": included}, []
    return {"product_types": ["all"]}, []


def _excl_parts_for_all_subparts(product_col: str, excl_parts: list[str]) -> list[str]:
    """Urun tipi sutunu alt bentliyse yalniz etiketsiz bas kisimdaki dislamalari tutar."""
    from subparts import split_subparts
    segs = split_subparts(product_col)
    if not any(labels for labels, _ in segs):
        return excl_parts
    _, head_parts = _split(" ".join(seg for labels, seg in segs if not labels))
    return head_parts


def _segments_for_all_subparts(product_col: str, other_col: str) -> str:
    """
    Diger kosullar sutunundan yalniz TUM urun alt bentlerine uygulanan parcalari dondurur.
    Ornek (III-44): f "(a) Sac urunleri (b) Tirnak urunleri", h "(a) Aerosol ... kullanilmamalidir (b) pH < 4"
    -> aerosol yasagi yalniz (a) icin; genel kapsamdan sprey dislanmaz (alt bent kosulu requirements'ta tutulur).
    """
    from subparts import split_subparts  # gec import: enrich_conditions -> scope_parser dongusunu onler
    f_labels = {lab for labels, _ in split_subparts(product_col) for lab in labels}
    if not f_labels or not other_col:
        return other_col
    kept = [seg for labels, seg in split_subparts(other_col) if not labels or f_labels <= set(labels)]
    return " ".join(kept)


def parse_scope(product_col: str, other_col: str = "", is_annex_ii: bool = False) -> tuple[dict, list[str]]:
    """
    product_col (Ek III/V/VI'da f, Ek IV'te g, Ek II'de madde adı) ve other_col (h/i)
    metinlerinden tutarlı bir `scope` sözlüğü ve uyarı bayrakları üretir.
    """
    if is_annex_ii:
        return _parse_annex_ii(product_col)

    flags: list[str] = []
    p_clean = (product_col or "").strip()
    o_clean = (other_col or "").strip()

    if not p_clean and not o_clean:
        return {"product_types": ["all"]}, flags

    o_clean = _segments_for_all_subparts(p_clean, o_clean)
    p_residue, p_excl_parts = _split(p_clean)
    # Urun tipi sutununda alt bende ozgu dislama ("(b) Other products except body lotion") genel kapsama yazilmaz
    p_excl_parts = _excl_parts_for_all_subparts(p_clean, p_excl_parts)
    _, o_excl_parts = _split(o_clean)

    included = _categories(PF.strip_forms(p_residue))
    excluded = _excluded_tags(p_excl_parts + o_excl_parts)

    # v1.7: f'teki "non-spray" artik genel inhalasyon dislamasi URETMEZ (v0.9'daki ihtiyatli cikarim kaldirildi);
    # kip baglandigi yere yazilir: kural (scope.product_form), tek tip (product_type_forms), alt bent (limits).
    rule_form = _rule_level_form(p_excl_parts + o_excl_parts)
    if rule_form and _spray_permitted(p_residue):
        # Kural geneline bicim yasagi ama f bir bende spreye acikca izin veriyor: yasak o bentlere ait olmali
        flags.append(f"kural duzeyi kip ({rule_form}) f'te spreye izin veren bentle celisiyor; yazilmadi (elle kontrol)")
        rule_form = None

    # Bir bölümde sprey dışlanıp başka bölümde "sprey dahil" deniyorsa genel dışlama yapılmaz
    if "inhalation_exposure_products" in excluded and INCLUDING_SPRAY_RE.search(p_clean):
        excluded.remove("inhalation_exposure_products")
        flags.append("kismi sprey kosulu: bir bolumde sprey haric, digerinde dahil (elle kontrol)")

    # Bir kategori hem olumlu hem dışlanmışsa (farklı alt bölümler) genel dışlama yapılmaz.
    # v0.8: alt tipi olumluysa üst tip de sayılır (III-297: "(a) Oxidative hair dye ... (c) Rinse-off products
    # other than hair dye products" -> hair_dye_products genel kapsamdan dışlanmaz; (c) dışlaması limits'te).
    both = [t for t in excluded if _covers(t, included)]
    if both:
        excluded = [t for t in excluded if t not in both]
        flags.append(f"kategori hem izinli hem haric alt bolumlerde: {', '.join(both)} (elle kontrol)")

    has_other = bool(OTHER_RE.search(p_residue))
    has_all = bool(ALL_RE.search(p_residue))
    # v1.7: kipten arindirilmis bent yalniz "products/urunler" ise (VI-10 "(a) Propellant spray products") urun
    # tipi kisiti yoktur; "Other products" ile birlikte tum urunler
    # Kip ifadesi GERCEKTEN bulunmali: "Other products except body lotion, ..." (III-98 (b)) kip tasimaz -> unmapped kalir
    form_only = has_other and not included and PF.FORM_WORDS_RE.search(p_residue) and re.fullmatch(
        r"[\s\W\d_]*", re.sub(r"\b[a-z]\)|\b(?:the following|products?|ürün\w*)\b", " ",
                              OTHER_RE.sub(" ", PF.strip_forms(p_residue)), flags=re.I))

    # Kapanis turu G1.2 (i): alt bentli f'te HER bent ayri denetlenir. Eskiden bir bent hicbir urun tipine
    # eslesmese de baska bentler eslestigi icin SESSIZCE atlaniyordu (III-15a "(c) pH adjuster for depilatories",
    # "(d) Other uses as pH adjuster"). Eslesmeyen bent kapsami genisletmez (fail-closed): kapsama unmapped_scope
    # eklenir; bendin kendisi limits[]'te unmapped_scope ile durur (enrich_conditions).
    unmapped_bents = _unmapped_bents(p_clean)
    if unmapped_bents and included and not has_other and not has_all:
        flags.append("alt bent urun tipine eslestirilemedi: " + "; ".join(unmapped_bents)[:200])

    scope: dict = {}
    if not p_clean or has_all:
        scope["product_types"] = ["all"]
    elif has_other:
        # "(a) X (b) Diger urunler": bentler birlikte tum urunleri kapsar; bende ozgu sinirlar limits'te.
        # v2.1 (G2.1): X eslesmese de (III-59 "(a) Powdery products intended ... children under 3") "diger" bendi
        # X disindaki her urunu kapsadigi icin birlesim TUM urunlerdir (K-35'in elle duzeltmesi zincire alindi).
        scope["product_types"] = ["all"]
    elif included and unmapped_bents:
        scope["product_types"] = included + ["unmapped_scope"]
    elif included:
        scope["product_types"] = included
    elif re.fullmatch(r"\s*(?:rust inhibitor|anti-?corrosive agent|korozyon önleyici|pas önleyici|pas giderici)\s*",
                      p_residue, re.I):
        # Urun tipi degil kullanim amaci (EU-III-17 "Rust inhibitor"): tum urunler; amac requirements'ta
        scope["product_types"] = ["all"]
    elif excluded and _is_only_filler(p_residue):
        # Ürün tipi sütunu yalnızca dışlama içeriyor: "Not to be used in eye products"
        scope["product_types"] = ["all"]
    else:
        scope["product_types"] = ["unmapped_scope"]
        flags.append(f"urun tipi eslestirilemedi ('all' atanmadi): '{p_clean[:60]}'")

    if excluded:
        scope["excluded_product_types"] = excluded
    if rule_form:
        scope["product_form"] = rule_form
    # Kural duzeyindeki kipi tekrar eden tip girdisi yazilmaz (VI-3: tek tip, kip zaten scope.product_form'da)
    type_forms = {t: f for t, f in _product_type_forms(p_clean, scope).items() if f != rule_form}
    if type_forms:
        scope["product_type_forms"] = type_forms

    return scope, flags


MODALITY_TYPES = {"rinse_off_products", "leave_on_products"}
FUNCTION_ONLY_RE = re.compile(r"^\s*(?:rust inhibitor|anti-?corrosive agent|korozyon önleyici|pas önleyici|pas giderici)"
                              r"\s*$", re.I)


def _unmapped_bents(p_clean: str) -> list[str]:
    """G1.2: f'in etiketli bentlerinden hicbir urun tipine / 'diger' / 'tum urunler' / islev kalibina eslesmeyenler."""
    from subparts import split_subparts
    segs = [(labels, seg) for labels, seg in split_subparts(p_clean) if labels]
    if len(segs) < 2:
        return []
    out = []
    for labels, seg in segs:
        residue, _ = _split(seg)
        if _categories(PF.strip_forms(residue)) or OTHER_RE.search(residue) or ALL_RE.search(residue) \
                or FUNCTION_ONLY_RE.match(residue) or _is_only_filler(PF.strip_forms(residue)):
            continue
        out.append(f"({','.join(labels)}) {seg.strip()}")
    return out


def _rule_level_form(excl_parts):
    """
    Kural geneline ait BICIM yasagi -> tumleyen kip. Disleme parcasi kalemlere bolunur; urun tipi icermeyen ve kip
    ifadesi tasiyan kalem bicim yasagidir: "Not to be used in aerosol dispensers (sprays)" -> non_spray,
    "with the exception of propellent spray products" -> non_aerosol, "..., and spray products" -> non_spray.
    Maruziyet yolu ifadesi (lungs / inhalation) bicim degildir (inhalation_exposure_products).
    """
    found = []
    for part in excl_parts:
        if EXPOSURE_RE.search(part):
            continue
        for item in ITEM_SPLIT_RE.split(part):
            f = PF.ban_form(item)
            if f and not _categories(PF.strip_forms(item)):
                found.append(PF.complement(f))
    if not found:
        return None
    # birden cok bicim yasagi: en kisitlayici (non_spray, non_aerosol'u da kapsar)
    return "non_spray" if "non_spray" in found else found[0]


def _product_type_forms(p_clean, scope):
    """
    scope.product_type_forms: kip YALNIZ tek bir tipe bagliysa ve kuralda o urunu kapsayabilecek BASKA kalem yoksa.
    Olcut: kapsam all / unmapped / diger urunler degil; kapsamda kip tipi (durulanan/durulanmayan) yok; tip tek bir
    kalemde geciyor; kapsamdaki hicbir tip onun ust tipi degil. Aksi halde kip yalniz limits[]'te durur.
    """
    from subparts import split_subparts
    pts = scope.get("product_types", [])
    if not pts or {"all", "unmapped_scope"} & set(pts) or MODALITY_TYPES & set(pts) or OTHER_RE.search(p_clean):
        return {}
    items, cands = [], {}
    for _, seg in split_subparts(p_clean) or [([], p_clean)]:
        parts = seg.split(";") if ";" in seg else [seg]
        items += [set(_categories(PF.strip_forms(_split(x)[0]))) for x in parts]
        for tags, f in PF.item_bindings(seg, _split, lambda t: _categories(t)):
            if tags is None:
                tags = _categories(PF.strip_forms(_split(seg)[0]))
                if len(tags) != 1:
                    continue
            for t in tags:
                cands[t] = f
    out = {}
    for t, f in cands.items():
        if t in pts and sum(t in it for it in items) == 1 and not any(t in _parents().get(x, []) or
                                                                       x in _parents().get(t, []) for x in pts if x != t):
            out[t] = f
    return out
