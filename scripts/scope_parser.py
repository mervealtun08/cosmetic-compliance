"""
AB ve TR kozmetik mevzuatı tablolarındaki ürün tipi / uygulama bölgesi (f veya g)
ve diğer koşullar (h veya i) sütunlarından tutarlı `scope` sözlüğü üretir.

Temel kural:
- Ürün tipi sütunu doluysa ancak ifade kapalı sözlükte eşleşmiyorsa ASLA ["all"] atanmaz;
  ["unmapped_scope"] atanır ve kural ELLE KONTROL listesine düşürülür.
"""
import re

NEGATIVE_PATTERNS = [
    (
        re.compile(
            r"(not to be used in applications that may lead to exposure of the end-user[’']?s lungs by inhalation"
            r"|inhalation|solunum yoluyla|akciğerlere maruziyet|aerosol|spray|sprey)",
            re.I,
        ),
        "inhalation_exposure_products",
    ),
    (
        re.compile(r"(mucous membrane|mukoz membran)", re.I),
        "mucous_membrane_products",
    ),
    (
        re.compile(
            r"(not to be used in|do not use in|kullanılmaz|hariç|dışında)[^.;]*\b(eye|eyes|göz)\b",
            re.I,
        ),
        "eye_products",
    ),
    (
        re.compile(
            r"(not to be used in|do not use in|kullanılmaz|hariç|dışında)[^.;]*\b(lip|lips|dudak)\b",
            re.I,
        ),
        "lip_products",
    ),
    (
        re.compile(
            r"(not to be used in|do not use in|kullanılmaz|hariç|dışında)[^.;]*\b(oral|mouth|ağız)\b",
            re.I,
        ),
        "oral_products",
    ),
    (
        re.compile(
            r"(not to be used in|do not use in|kullanılmaz|hariç|dışında)[^.;]*\b(nail|nails|tırnak)\b",
            re.I,
        ),
        "nail_products",
    ),
    (
        re.compile(r"(children under 3|3 yaş altı|3 yaşın altındaki)", re.I),
        "children_under_3_products",
    ),
]

POSITIVE_PATTERNS = [
    (re.compile(r"\b(hair and eyelash dye|saç ve kirpik boya)\b", re.I), "hair_dye_products"),
    (re.compile(r"\b(eyelash|kirpik)\b", re.I), "eyelash_dye_products"),
    (re.compile(r"\b(hair dye|hair dyes|saç boya|saç boyası)\b", re.I), "hair_dye_products"),
    (re.compile(r"\b(lip|lips|dudak)\b", re.I), "lip_products"),
    (re.compile(r"\b(eye|eyes|göz)\b", re.I), "eye_products"),
    (re.compile(r"\b(oral|mouth|tooth|toothpaste|mouthwash|ağız|diş)\b", re.I), "oral_products"),
    (re.compile(r"\b(nail|nails|tırnak)\b", re.I), "nail_products"),
    (re.compile(r"\b(rinse[- ]off|durulanan)\b", re.I), "rinse_off_products"),
    (re.compile(r"\b(leave[- ]on|durulanmayan)\b", re.I), "leave_on_products"),
    (re.compile(r"\b(sunscreen|sun protection|güneş koruyucu|güneşten koruyucu)\b", re.I), "sunscreen_products"),
    (re.compile(r"\b(face|facial|yüz)\b", re.I), "face_products"),
    (re.compile(r"\b(hand|hands|el)\b", re.I), "hand_products"),
    (re.compile(r"\b(foot|feet|ayak)\b", re.I), "foot_products"),
    (re.compile(r"\b(body|vücut)\b", re.I), "body_products"),
    (re.compile(r"\b(hair|saç)\b", re.I), "hair_products"),
]

NEGATION_STRIP_RE = re.compile(
    r"(not to be used in[^.;]*|do not use in[^.;]*|mucous membrane[^.;]*|"
    r"mukoz membran[^.;]*|kullanılmaz[^.;]*|hariç[^.;]*|dışında[^.;]*)",
    re.I,
)


def parse_scope(product_col: str, other_col: str = "", is_annex_ii: bool = False) -> tuple[dict, list[str]]:
    """
    product_col (Ek III/V/VI'da f, Ek IV'te g, Ek II'de madde adı) ve other_col (h/i)
    metinlerinden tutarlı bir `scope` sözlüğü ve uyarı bayrakları üretir.
    """
    flags: list[str] = []
    p_clean = (product_col or "").strip()
    o_clean = (other_col or "").strip()

    if not p_clean and not o_clean:
        return {"product_types": ["all"]}, flags

    combined = f"{p_clean} {o_clean}".strip()

    excluded: list[str] = []
    for rx, tag in NEGATIVE_PATTERNS:
        if rx.search(combined) and tag not in excluded:
            excluded.append(tag)

    # Olumsuz ifadeleri çıkardıktan sonra pozitif ürün kategorisi ara
    pos_source = NEGATION_STRIP_RE.sub(" ", combined)
    included: list[str] = []
    for rx, tag in POSITIVE_PATTERNS:
        if rx.search(pos_source) and tag not in included and tag not in excluded:
            included.append(tag)

    # Saç ve kirpik boyası birlikte geçiyorsa ikisini de ekle
    if re.search(r"(hair and eyelash|saç ve kirpik)", pos_source, re.I):
        for tag in ("hair_dye_products", "eyelash_dye_products"):
            if tag not in included and tag not in excluded:
                included.append(tag)

    scope: dict = {}
    if included:
        scope["product_types"] = included
    elif p_clean and not is_annex_ii:
        # Ürün tipi sütunu (f/g) dolu ama kalıp tanınmadıysa ASLA 'all' yazma!
        scope["product_types"] = ["unmapped_scope"]
        flags.append(f"urun tipi eslestirilemedi ('all' atanmadi): '{p_clean[:60]}'")
    else:
        scope["product_types"] = ["all"]

    if excluded:
        scope["excluded_product_types"] = excluded

    return scope, flags