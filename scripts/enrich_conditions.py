"""
Ek III-VI kosul sutunlarini (raw_columns) yapilandirir (ice aktarmadan SONRA, idempotent).

  f product_type_body_parts + g max_concentration -> limits[] (alt bent, urun tipi, %)
  h other                                          -> requirements[] (tipli kosullar) + oksidatif sac boyasi sinirlari
  i label_warnings                                 -> requirements[type=label_warning] (alt bent bazinda yasal metin)

Her kurala structuring alani yazilir: hangi sutunun tam / kismi yapilandirildigi ve ayristirilamayan
parcalar (unparsed). Motor 'partial' gordugunde ilgili kosulu elle kontrole birakmalidir.

Ilkeler:
- Yalniz taninan kaliplar yapilandirilir; tanimayan her parca unparsed'a yazilir (tahmin yok).
- Ice aktaricinin ya da elle girilmis limits (source_text'siz) dokunulmaz.
- Betik once kendi onceki ciktisini (source_text'li limits, requirements, structuring) siler, sonra yeniden uretir.
- Elle bicimlendirilmis (kanonik olmayan) dosyalara yazilmaz; raporda listelenir.
- v1.0: value'lu her requirement'a esitsizlik yonu (operator) kaynak parcasindan yazilir (scripts/operators.py);
  yon taninmazsa needs_review (varsayilan yok).
- v1.2: TUM kurallarin (Ek II dahil) scope'una nanomaterial_covered / nanomaterial_basis yazilir
  (scripts/nanomaterial.py, preamble.json nano_not_covered hukmu).

Calistirma:  py scripts/enrich_conditions.py
Rapor:       docs/import-reports/conditions.md
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import footnotes as FN
import product_forms as PF
from nanomaterial import insert_scope_keys, set_nano_scope
from operators import comparison_operator, direction_ops
from rule_protection import Guard, diff_paths, protection_reason
from scope_parser import parse_scope
from subparts import (LABEL_RE, ROMAN_NESTED_RE, split_subparts,  # noqa: F401
                      subpart_map, protect_refs, restore_refs, base_label)

REPORT = Path("docs/import-reports/conditions.md")
FOOTNOTES = None  # main() doldurur: footnotes.FootnoteIndex (testlerde None -> dipnot uygulanmaz)

NUM = r"\d+(?:[.,]\d+)?"


# ---------------- sinir degeri ----------------

def to_float(s):
    return float(s.replace(",", "."))


PCT_RE = re.compile(rf"^(?:max(?:imum)?\.?\s*)?(?:%\s*({NUM})|({NUM})\s*%)")
# Kutle orani birimleri -> yuzde: 1 ppm = 1 mg/kg = %0,0001. Kaynak birim limits[].source_text'te kalir
# (EU/TR-III-194 g "100 mg/kg" -> max_percent 0.01; ayri unit alani sema turuna birakildi).
PPM_RE = re.compile(rf"^({NUM})\s*(?:ppm\b|mg\s*/\s*kg\b)", re.I)


def parse_value(seg):
    """
    Bir g parcasi -> (deger_yuzde, basis, equivalent_to, in_text, kalan) ya da None.
    Taninan kuyruk bicimleri: '(as X)', 'calculated as X', '(of X)', '(acid)', '(X olarak)', 'X olarak hesaplanmis',
    'in <urun>' (deger urune ozgu).
    """
    s = re.sub(r"^As from \d{1,2} \w+ \d{4}\s*[:,]\s*", "", seg.strip())  # tarih raporda ayrica listelenir
    pre_eq, group, conc = None, None, "ready_for_use_preparation"
    mpar = re.fullmatch(rf"\(\s*((?:%\s*{NUM}|{NUM}\s*%)[^()]*)\)", s)
    if mpar:  # EU-III-51 "(0,3 % as base)": deger parantez icinde
        s = mpar.group(1).strip()
    mmix = re.search(r"\s*\((?:after mixing for use|(?:uygulama|kullanım) için karıştır(?:ıl)?dıktan sonra)\)\s*$", s, re.I)
    if mmix:  # III-14 "0,02 % (after mixing for use)"
        s, conc = s[:mmix.start()], "after_mixing_for_use"
    alt = None
    malt = ALT_EXPR_RE.search(s)
    if malt:  # III-203 "0,68 % as free base (1,0 % as dihydrochloride)": ayni sinirin ikinci esasla ifadesi
        alt = (to_float(malt.group("v") or malt.group("v2") or malt.group("v3")),
               (malt.group("eq") or malt.group("eq2") or malt.group("eq3")).strip())
        s = s[:malt.start()].rstrip()
    mp = re.match(r"^(.+?) olarak(?: hesaplandığında)?\s*(?=%)", s, re.I)
    if mp:
        pre_eq, s = mp.group(1).strip(), s[mp.end():]
    mg = re.match(r"^Tek başına konsantrasyonları veya (.+?)\s*tek başına konsantrasyonlar\s*ı?\s*n?ın toplamı için\s*(?=%)",
                  s, re.I)
    if mg:  # TR-III-286: "Tek basina konsantrasyonlari veya A ve B'nin ... toplami icin % 2,5"
        group, s = re.sub(r"[’']?n[iıuü]n$", "", mg.group(1).strip()), s[mg.end():]
    m = PCT_RE.match(s)
    ppm = None
    if not m:
        m2 = PPM_RE.match(s)
        if not m2:
            return None
        ppm = to_float(m2.group(1))
        val, rest = ppm / 10000.0, s[m2.end():]
    else:
        val, rest = to_float(m.group(1) or m.group(2)), s[m.end():]
    rest = re.sub(r"^\(\s*\d{1,2}\s*\)\s*", "", rest.strip())  # dipnot atfi "( 13 )"
    # ilk cumleden sonrasi ayri parca (or. "When mixed with ... must not exceed 0,15 %")
    tail = ""
    sm = re.search(r"(?:^|(?<=[\w)%]))\.\s+(?=[A-ZÇĞİÖŞÜ])", rest)
    if sm:
        rest, tail = rest[:sm.start()].strip(), rest[sm.end():].strip()
    rest = rest.rstrip(" .;,")
    if re.fullmatch(r"\(\s*(?:as|calculated as)\s+[^()]+", rest, re.I):
        rest += ")"  # EU-V-7: EUR-Lex metninde kapanmayan "(as phenol"
    basis, eq, in_text = "as_is", None, None
    mtr = re.match(r"^\((?P<a>.+)\)\s*[’']\w+\s+(?P<r>\d+\s*:\s*\d+ oranında karışımı?)\)?$", rest)
    if mtr:  # TR-V-39: "(5-kloro-... ve 2-metil...-on)'un 3:1 oranında karışımı)"
        basis, eq, rest = "as_equivalent", f"{mtr.group('a').strip()} ({mtr.group('r').strip()})", ""
    if rest.startswith("("):
        # Dengeli parantez: yalniz TEK bir aciklama parantezi kabul edilir; arkasinda metin kalirsa
        # (or. "20 % (as X) 5,4 % (as Y)") iki deger vardir -> ayristirilamadi.
        depth, close = 0, -1
        for k, ch in enumerate(rest):
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0:
                close = k
                break
        after = rest[close + 1:].strip(" .;,")
        if close < 0:
            return None
        if after:
            if not re.match(r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]", after):  # ikinci bir deger ya da taninmayan kuyruk
                return None
            tail = (after + (" " + tail if tail else "")).strip()  # noktasiz baslayan yeni cumle
            rest = rest[:close + 1]
    if rest:
        pats = [
            (r"^\((?:as\s+)?acid\)$|^\(asit(?: olarak)?\)$", "acid"),
            (r"^\(\s*(?:as|calculated as|expressed as|of)\s+(.+)\)$", "eq"),
            (r"^(?:calculated |expressed )?as\s+(.+)$", "eq"),
            (r"^\(\s*(.+?)\s+olarak(?: hesaplanmış| hesaplanmıştır| hesaplandığında)?\s*\)$", "eq"),
            (r"^\(\s*(.+?)\s+cinsinden\s*\)$", "eq"),                    # TR-III-15c "(kalsiyum hidroksit cinsinden)"
            (r"^(.+?)\s+olarak(?: hesaplanmış(?:tır)?)?$", "eq"),                # TR-III-203 "% 0,68 serbest baz olarak"
            (r"^in\s+(.+)$", "in"),
            # TR-III-96/97: urun adi degerden SONRA, bulunma ekiyle ("%1,0 saf kokularda")
            (r"^((?:saf koku|tuvalet su|kokulu krem|diğer ürün)\w*(?:\s*\(eau de toilette\))?)$", "in"),
            (r"^\(\s*[^()]+?-\s*([A-Z][a-z]?)\s*\)$", "eq"),          # TR-V-16 "(Civa- Hg)"
            (r"^\(\s*(.+?oranında karışımı?)\s*\)$", "eq"),             # "(3:1 oranında karışım)", TR-III-263 "...’ın 1:1 oranında karışımı)"
            (r"^for the individual concentrations or the sum of the individual concentrations of (.+)$", "indsum"),
        ]
        for pat, kind in pats:
            mm = re.match(pat, rest, re.I)
            if mm:
                if kind == "acid":
                    basis = "as_acid"
                elif kind == "eq":
                    basis, eq = "as_equivalent", mm.group(1).strip()
                elif kind == "indsum":
                    group = mm.group(1).strip()
                else:
                    in_text = mm.group(1).strip()
                rest = ""
                break
    if pre_eq and basis == "as_is":
        basis, eq = "as_equivalent", pre_eq
    if rest and re.search(r"\d", rest):
        return None
    if rest:  # rakamsiz ama taninmayan kuyruk -> sinir guvenilir degil
        return None
    return val, basis, eq, in_text, tail, group, conc, alt


# "(1,0 % as dihydrochloride)" / "(% 1,0 dihidroklorür olarak)" / "(dihidroklorür olarak % 1,0)" / "(tetrahidroklorür tuzu olarak % 1,8)"
ALT_EXPR_RE = re.compile(
    rf"\s*\(\s*(?:(?P<v>{NUM})\s*%\s*as\s+(?P<eq>[^()%]+?)|%\s*(?P<v2>{NUM})\s+(?P<eq2>[^()%]+?)\s+olarak"
    rf"|(?P<eq3>[^()%]+?)\s+olarak\s*%\s*(?P<v3>{NUM}))\s*\)\s*\.?\s*$", re.I)


def alt_limit(lim, alt):
    """Ayni sinirin ikinci esasla ifadesi -> ayni alt bent/urun icin ikinci sinir."""
    a = dict(lim)
    a["max_percent"], a["basis"], a["equivalent_to"] = alt[0], "as_equivalent", alt[1]
    return a


MODALITY_TYPES = ("rinse_off_products", "leave_on_products")
AREA_TYPES = ("hair_products", "face_products", "body_products", "hand_products", "foot_products", "lip_products",
              "eye_products", "nail_products")
OTHER_PRODUCTS_RE = re.compile(r"(?:all )?other (?:cosmetic )?products|diğer (?:tüm )?(?:kozmetik )?ürünler(?:de)?", re.I)
COORD_RE = re.compile(r"\band\b|\bve\b|\bor\b|\bveya\b|,|/|;", re.I)


def product_types_for(text):
    """
    Alt bent metni -> applies_to listesi. Ogeler urun tipi ya da kesisim icin ("intersection", [tip, tip]) ikilisidir.
      'Face and hand products'  -> [face_products, hand_products]               (birlesim: iki ayri sinir, EU-III-375)
      'Rinse-off hair products' -> [("intersection", [rinse_off, hair])]        (kesisim: tek sinir, III-286)
      'Rinse-off skin and hair products' -> [unmapped_scope]                    (kip bagli birlesim: ifade edilemez)
    """
    t = (text or "").strip()
    if t in VERIFIED_TEXT_TARGETS:
        return [VERIFIED_TEXT_TARGETS[t]]
    # EU-V-58 / V-1: f hucresine deger karismis ("Other products: (b) 0,4 %") -> urun metni yalniz iki noktadan once
    t = re.sub(rf"\s*:\s*(?:\([a-z]\)\s*)?(?:%\s*{NUM}|{NUM}\s*%).*$", "", t)
    # v1.7: kip ifadeleri tip eslemesinden once silinir (kip limits[].product_form'a ayrica yazilir):
    # "Leave-on hair products (spray/aerosol)" -> kesisim, "Other non-spray cosmetic products" -> other_products
    t = re.sub(r"\(\s*\)", " ", PF.strip_forms(t))
    t = re.sub(r"\s*,?\s*(?:excluding|with the exception of|except)\s+products\b", "", t, flags=re.I).strip(" ,")
    if re.fullmatch(r"(?:the following\s+)?(?:products?|ürün\w*)", t, re.I):
        return ["all"]  # VI-10 (a) "Propellant spray products": urun tipi kisiti yok, yalniz kip
    if OTHER_PRODUCTS_RE.fullmatch(t):
        return ["other_products"]
    exc = except_limit_target(t)
    if exc:
        return [exc]
    import scope_parser as SP
    if SP.OTHER_RE.search(t):
        # "Other products except body lotion, eye shadow, ..." (III-98 (b)): diger + birebir eslesmeyen istisna ->
        # ifade edilemez. scope_parser'in "diger bent varsa kapsam tumu" kurali KURAL kapsamidir, bent hedefi degil.
        return ["unmapped_scope"]
    scope, _ = parse_scope(t, "")
    pts = scope.get("product_types", [])
    if scope.get("excluded_product_types") or not pts:
        return ["all"] if pts == ["all"] else ["unmapped_scope"]
    if "unmapped_scope" in pts:
        return ["unmapped_scope"]
    mods = [p for p in pts if p in MODALITY_TYPES]
    areas = [p for p in pts if p in AREA_TYPES]
    if mods and areas:
        # Durulanan/durulanmayan nitelemesi alan tipini daraltir: siralama degil KESISIM (TR-III-286).
        if len(mods) == 1 and len(areas) == 1 and len(pts) == 2 and not COORD_RE.search(t):
            return [("intersection", [mods[0], areas[0]])]
        return ["unmapped_scope"]  # "Rinse-off skin and hair products": kip birden cok alana bagli -> elle
    if len(pts) == 2 and not COORD_RE.search(t) and sum(p in AREA_TYPES for p in pts) == 1 \
            and not any(p in MODALITY_TYPES for p in pts):
        # v2.1 (G2.1, K-35 zincire): ozel urun + bolge niteleyicisi KESISIMDIR: "Self-tanning products for the face" /
        # "Otobronzan yüz ürünleri" -> yuz icin otobronzan (EU/TR-III-99 (c))
        return [("intersection", [p for p in pts if p not in AREA_TYPES] + [p for p in pts if p in AREA_TYPES])]
    if len(pts) > 1 and not COORD_RE.search(t):
        # Bagliacsiz coklu tip (or. TR-V-25 (a) noktalama olmadan siralanmis urunler): siniri hangi tipe ait belirsiz
        return ["unmapped_scope"]
    return pts


# "X, except Y" / "Y hariç X": Y'nin HER kalemi bir tiple BIREBIR eslesmeli. Genis eslemeye (eye shadow -> eye_products,
# roll-on deodorant -> deodorants) izin verilmez: dislama genislerse sinir o urunlere hic uygulanmaz (yanlis bilgi).
EXACT_EXCEPT = (
    (r"oral(?: care)? products|ağız (?:bakım )?ürünleri", "oral_products"),
    (r"hair dye products|saç boyası ürünleri|saç boyama ürünleri", "hair_dye_products"),
    (r"body lotions?|vücut losyon(?:u|ları)", "body_lotion"),
    (r"shower gels?/bath products|bath products/shower gels|banyo ürünleri/duş jelleri", "bath_shower_products"),
    (r"shampoos?|şampuan", "shampoo"),
    (r"lip products|dudak ürünleri", "lip_products"),
    # v2.1 (G2.1): TR-III-1a (c) "Diğer ürünler (banyo ürünleri ve saç dalgalandırıcı ürünler hariç)"
    (r"bath products|banyo ürünleri", "bath_shower_products"),
    (r"hair waving products|saç dalgalandırıcı ürünler", "hair_waving_products"),
)

# K-35 (2026-12-11, kullanici onayli) kapsam tablosu ZINCIRE alindi (kapanis turu G2.1): kaynak metin BIREBIR ise hedef.
# Eskiden scripts/kutuphane_yaz.py::KAPSAM_DUZELTME zincirin disinda yaziyordu; zincir yeniden calisinca kayboluyordu.
VERIFIED_TEXT_TARGETS = {
    "Skin and hair rinse-off products": ("except", "rinse_off_products", ["oral_products"]),
    "Rinse-off skin and hair products (except shower gel/bath products)":
        ("except", "rinse_off_products", ["oral_products", "bath_shower_products"]),
}
EXCEPT_EN_RE = re.compile(r"^(?P<base>[^()]+?),?\s*(?:\(\s*)?(?:except|excluding|other than)\s+(?P<exc>[^()]+?)\s*\)?$", re.I)
EXCEPT_TR_RE = re.compile(r"^(?P<exc>[^()]+?)\s+(?:hariç,?|dışındaki)\s+(?P<base>[^()]+)$"
                          r"|^(?P<base2>[^()]+?)\s*\((?P<exc2>[^()]+?)\s+hariç\s*\)$",
                          re.I)


def except_limit_target(text):
    """'Rinse-off products, except oral products' -> ('except', 'rinse_off_products', ['oral_products']) ya da None."""
    m = EXCEPT_EN_RE.match(text) or EXCEPT_TR_RE.match(text)
    if not m:
        return None
    base = (m.groupdict().get("base") or m.groupdict().get("base2") or "").strip()
    exc = (m.groupdict().get("exc") or m.groupdict().get("exc2") or "").strip()
    if OTHER_PRODUCTS_RE.fullmatch(base):
        b = "other_products"
    else:
        scope, _ = parse_scope(base, "")
        pts = scope.get("product_types", [])
        if scope.get("excluded_product_types") or len(pts) != 1 or pts[0] in ("all", "unmapped_scope"):
            return None
        b = pts[0]
    out = []
    for item in re.split(r"\s*,\s*|\s+(?:and|ve)\s+", exc):
        t = next((typ for rx, typ in EXACT_EXCEPT if re.fullmatch(rx, item.strip(), re.I)), None)
        if t is None or t == b:
            return None
        if t not in out:
            out.append(t)
    return ("except", b, out) if out else None


def limit_target(applies):
    """product_types_for ogesi -> limit alanlari."""
    if isinstance(applies, tuple) and applies[0] == "except":
        return {"applies_to": applies[1], "except_product_types": list(applies[2])}
    if isinstance(applies, tuple):
        # v1.6: kesisim YALNIZ applies_to_all_of ile (applies_to yazilmaz; "intersection" isareti sozlukten kalkti)
        return {"applies_to_all_of": list(applies[1])}
    return {"applies_to": applies}


def product_type_for(text):
    """Alt bent metni -> semadaki applies_to degeri."""
    t = (text or "").strip()
    if re.fullmatch(r"(?:all )?other (?:cosmetic )?products|diğer (?:tüm )?(?:kozmetik )?ürünler", t, re.I):
        return "other_products"
    scope, _ = parse_scope(t, "")
    pts = scope.get("product_types", [])
    if len(pts) == 1 and not scope.get("excluded_product_types"):
        return pts[0]
    if pts == ["all"]:
        return "all"
    return "unmapped_scope"


GROUP_RE = re.compile(
    rf"(?:When|If) (?:mixed|present|used) (?:with|together with) other (?:permitted )?(?P<group>[\w\s-]+? compounds)"
    rf"(?: (?:permitted|authorised) (?:under this Annex|by this Regulation))?,? (?:the )?(?:total|maximum) [\w\s]*?"
    rf"(?:concentration|content)(?: of \w+)? (?:must not exceed|shall not exceed|remains fixed at)\s*(?P<v>{NUM})\s*%"
    rf"|(?:Bu (?:ekte|Yönetmelikte) izin verilen (?:diğer|başka)|İzin verilen diğer) (?P<group_tr>[\w\s-]+?(?:bileşikleri|ürünleri))"
    rf"(?:yle| ile)? (?:karışım halinde kullanıldığında|karıştırıldığında|karıştırılırsa),? (?:toplam|maksimum) [\w\s-]+? "
    rf"(?:konsantrasyonu|içeriği)\s*%\s*(?P<v_tr>{NUM})\s*[‘’']?\s*\w*\s*(?:geçmemeli(?:dir)?|aşmamalıdır|sabit olmalıdır)", re.I)

# g sutununun tumune uygulanan esas cumlesi (III-2b): "The abovementioned percentages are calculated as X"
G_BASIS_RE = re.compile(
    r"\s*(?:The abovementioned percentages are calculated as (?P<en>[\w\s-]+?)"
    r"|Yukarıda belirtilen yüzdeler (?P<tr>[\wçğıöşü\s-]+?) olarak hesaplanmıştır)\s*\.?\s*$", re.I)
# g sutununda sinir degil kosul (III-60/61)
G_CONDITION_RE = re.compile(
    rf"^\s*(?:Maximum secondary amine content:?\s*(?P<v>{NUM})\s*%|Maksimum sekonder amin içeriği:?\s*%\s*(?P<v_tr>{NUM}))\s*$", re.I)
# V-12a: tekil toplam + 12/12a karisim toplami
V12A_EN = re.compile(
    rf"^(?P<v1>{NUM})\s*%\s*\(as acid\) for the sum of the individual concentrations\s+(?P<v2>{NUM})\s*%\s*\(as acid\) "
    rf"for mixtures of substances mentioned in entry (?P<e1>\w+) and (?P<e2>\w+), where the sum of the individual "
    rf"concentrations of (?P<who>.+?) does not exceed\s*(?P<v3>{NUM})\s*%\s*$", re.I)
V12A_TR = re.compile(
    r"^Tek başına konsantrasyonları toplamı için\s*%\s*(?P<v1>\d+,\s?\d+)\s*\(asit olarak\)\.\s*(?P<who>.+?)\s*tek tek "
    r"konsantrasyonları\s*nın toplamı\s*%\s*(?P<v3>\d+,\d+)\s*[’']?\w*\s*geçmeyecek şekilde,\s*(?P<e1>\w+) ve (?P<e2>\w+) "
    r"numaralı satırlarda belirtilen madde karışımları için\s*%\s*(?P<v2>\d+,\d+)\s*\(asit olarak\)\s*$", re.I)
# III-50: etiketsiz, her biri kendi esasli birden cok deger -> ayni urunde ESZAMANLI sinirlar
MULTI_BASIS_RE = re.compile(rf"(?:%\s*{NUM}|{NUM}\s*%)\s*\([^()]+\)")


def special_g(rule, g):
    """Ozel g kaliplari: (limits, reqs) ya da None."""
    pts = rule["scope"]["product_types"]
    one = pts[0] if len(pts) == 1 and pts[0] != "unmapped_scope" else None
    gs = g.strip()
    m = G_CONDITION_RE.match(gs)
    if m:
        return [], [{"type": "max_secondary_amine_content", "value": to_float(m.group("v") or m.group("v_tr")),
                     "unit": "%", "source_text": gs}]
    m = V12A_EN.match(gs) or V12A_TR.match(gs)
    if m and one:
        v1 = to_float(re.sub(r"\s", "", m.group("v1")))
        lim = {"applies_to": one, "max_percent": v1, "basis": "as_acid", "concentration_in": "ready_for_use_preparation",
               "source_text": gs}
        return [lim], [
            {"type": "group_total_max", "text": "sum of the individual concentrations of the substances of this entry",
             "value": v1, "unit": "%", "source_text": gs},
            {"type": "group_total_max", "text": "mixtures of substances of entries " + m.group("e1") + " and " + m.group("e2"),
             "value": to_float(m.group("v2")), "unit": "%",
             "related_entries": [f"{rule['annex']}-{m.group('e1')}", f"{rule['annex']}-{m.group('e2')}"],
             "condition": f"{m.group('who').strip()} <= {m.group('v3')} %", "source_text": gs}]
    chunks = MULTI_BASIS_RE.findall(gs)
    if one and len(chunks) >= 2 and not MULTI_BASIS_RE.sub("", gs).strip(" .;,"):
        pvs = [parse_value(c) for c in chunks]
        if all(pv and pv[1] == "as_equivalent" and not (pv[3] or pv[4] or pv[5]) for pv in pvs) \
                and len({pv[2] for pv in pvs}) == len(pvs):
            return [{"applies_to": one, "max_percent": pv[0], "basis": pv[1], "equivalent_to": pv[2],
                     "concentration_in": pv[6], "source_text": c.strip()} for pv, c in zip(pvs, chunks)], []
    return None


def build_limits(rule, raw):
    f, g = raw.get("product_type_body_parts", ""), raw.get("max_concentration", "")
    if not g:
        return [], [], []
    sp = special_g(rule, g)
    if sp is not None:
        return sp[0], [], sp[1]
    g_basis = None
    mb = G_BASIS_RE.search(g)
    if mb:  # III-2b: "Yukaridaki yuzdeler X olarak hesaplanmistir" -> tum degerlerin esasi
        g_basis, g = (mb.group("en") or mb.group("tr")).strip(), g[:mb.start()]
    paired = pair_lines(rule)
    if paired is not None:
        return paired, [], []
    fmap = subpart_map(f)
    unparsed, limits, reqs = [], [], []
    segments = []
    splits = split_subparts(g)
    for n, (labels, seg) in enumerate(splits):
        # TR-III-96: "%1,0 saf kokularda %0,4 tuvalet sularinda (eau de toilette) (c) %0,03 diger urunlerde" --
        # kaynakta (a)/(b) etiketleri yok; her deger kendi urunuyle. Sonraki etiket (c) ise parcalar (a), (b) olur.
        parts = re.findall(rf"(?:%\s*{NUM}|{NUM}\s*%)\s+(?:(?!%).)+", seg)
        if not labels and len(parts) >= 2 and "".join(parts).replace(" ", "") == seg.replace(" ", "") \
                and all((parse_value(p) or [None] * 4)[3] for p in parts):
            nxt = splits[n + 1][0] if n + 1 < len(splits) else []
            implied = nxt == [chr(97 + len(parts))]
            segments += [([chr(97 + i)] if implied else [], p.strip()) for i, p in enumerate(parts)]
        else:
            segments.append((labels, seg))
    for labels, seg in segments:
        pv = parse_value(seg)
        if pv is None:
            unparsed.append(f"g: {('(' + ','.join(labels) + ') ') if labels else ''}{seg}")
            continue
        val, basis, eq, in_text, tail, group, conc, alt = pv
        if g_basis and basis == "as_is":
            basis, eq = "as_equivalent", g_basis
        n_reqs = len(reqs)
        if group:
            reqs.append({"type": "group_total_max", **({"subparts": labels} if labels else {}),
                         "text": group, "value": val, "unit": "%", "source_text": seg.strip()})
        if tail:
            gm = GROUP_RE.search(tail)
            if gm:
                reqs.append({"type": "group_total_max", **({"subparts": labels} if labels else {}),
                             "text": re.sub(r"\s+", " ", gm.group("group") or gm.group("group_tr")).strip(),
                             "value": to_float(gm.group("v") or gm.group("v_tr")), "unit": "%", "source_text": gm.group(0).strip()})
                tail = (tail[:gm.start()] + tail[gm.end():]).strip(" .;,")
            if tail:
                unparsed.append(f"g: {tail}")
        targets = labels or ([k for k in fmap if k != "*"] or ["*"])
        if not labels and tail and re.search(r"\d", tail):
            # Etiketsiz g parcasinda ayristirilamayan ikinci bir deger var (or. "3,5 % ... 2,1 % ..."):
            # hangi degerin hangi urune ait oldugu belirsiz -> bu parcadan sinir ya da grup kosulu uretilmez
            del reqs[n_reqs:]
            unparsed[-1] = f"g: etiketsiz birden cok deger, yapilandirilmadi: {seg.strip()}"
            continue
        for lab in targets:
            ptext = in_text or fmap.get(lab) or fmap.get(base_label(lab)) or fmap.get("*") or ""
            if lab == "*" and not in_text:
                pts = rule["scope"]["product_types"]
                applies_list = pts if "unmapped_scope" not in pts else ["unmapped_scope"]
            else:
                applies_list = product_types_for(ptext)
            for applies in applies_list:  # D4: "Face and hand products" -> iki sinir
                lim = {**limit_target(applies), "max_percent": val, "basis": basis}
                if eq:
                    lim["equivalent_to"] = eq
                lim["concentration_in"] = conc
                if lab != "*":
                    lim["subpart"] = lab
                if ptext:
                    lim["product_text"] = ptext
                lim["source_text"] = seg.strip()
                limits.append(lim)
                if alt:
                    limits.append(alt_limit(lim, alt))
    return limits, unparsed, reqs


_GRIDS = {}

# ---------------- G1.2 (ii): kaynak satir yapisi -> bent etiketi -------------------------------------------------
LEAD_LABEL_RE = re.compile(r"^\s*(?:For\s*)?\(?\s*[a-z]\s*\)|^\s*\(\s*(?:i|ii|iii|iv|v)\s*\)", re.I)
SECTION_HEAD_RE = re.compile(r"^\s*(?:Conditions of use|Warnings|To be printed on the label|Kullanım koşulları|Uyarılar|"
                             r"Etikette belirtilecek|Aşağıdakiler etikette)", re.I)
ROW_COLUMNS = ((6, "max_concentration"), (7, "other"), (8, "label_warnings"))
ROMANS = ("i", "ii", "iii", "iv", "v")


def row_labeled_raw(rule):
    """
    Kapanis turu G1.2 (ii): AB konsolide HTML'de bir bendin degeri / kosulu / uyarisi ayri tablo SATIRINDA durur ve
    hucrenin kendisinde bent etiketi yoktur (EU-III-15a: f "(b) Hair straightener" iki satir; g "2 % ( 4 )" /
    "4,5 % ( 4 )", h "General use" / "Professional use"). Sutunlar birlestirilince satir bagi kaybolur ve deger hangi
    bende ait oldugu bilinmez hale gelir. Bu fonksiyon kaynak satirlarini okur ve etiketsiz hucreye AYNI SATIRIN f
    etiketini onekler; ayni bent birden cok satirda kendi (farkli) degerini tasiyorsa satir sirasi iki kademeli alt bent
    olur: "(b) (i) 2 % ( 4 ) (b) (ii) 4,5 % ( 4 )" (TR metni bu etiketleri acikca yazar: "(b) (i) % 2 (b) (ii) % 4,5").
    raw_columns DEGISMEZ (kaynak metin); yalniz ayristiriciya verilen metin etiketlenir. Butun satirlarda ayni olan
    hucre (rowspan) tum bentlere aittir, etiketlenmez. Yalniz AB Ek III/V/VI; degisiklik yoksa None.
    """
    if rule.get("annex") not in ("III", "V", "VI"):
        return None
    if rule.get("jurisdiction") == "TR":
        return _tr_row_labeled_raw(rule)
    if rule.get("jurisdiction") != "EU":
        return None
    rows = _source_rows(rule)
    if not rows or len(rows) < 2:
        return None
    flabs = []
    for r in rows:
        m = re.match(r"^\s*\(\s*([a-z])\s*\)", " ".join(r["parts"][5]))
        flabs.append(m.group(1) if m else None)
    if not any(flabs):
        return None
    out = {}
    raw = rule.get("raw_columns") or {}
    for col, key in ROW_COLUMNS:
        texts = [re.sub(r"\s+", " ", " ".join(r["parts"][col])).strip() for r in rows]
        own = [t for t in texts if t]
        if len(set(own)) <= 1:
            continue  # bos ya da tek (rowspan) hucre: tum bentlere ait
        unl = Counter(fl for fl, t in zip(flabs, texts)
                      if t and fl and not LEAD_LABEL_RE.match(t) and not SECTION_HEAD_RE.match(t))
        seq, parts, prev, added = Counter(), [], None, False
        for fl, t in zip(flabs, texts):
            if not t or t == prev:
                prev = t or prev
                continue
            prev = t
            if fl and ROMAN_LEAD_RE.match(t):
                t = f"({fl}) {t}"  # "(i) 8 % (ii) 11 %" satiri (a) bendinin alt-alt bentleri
            elif fl and not LEAD_LABEL_RE.match(t) and not SECTION_HEAD_RE.match(t):
                if unl[fl] > 1:
                    seq[fl] += 1
                    t = f"({fl}) ({ROMANS[seq[fl] - 1]}) {t}"
                else:
                    t = f"({fl}) {t}"
                added = True
            parts.append(t)
        new = " ".join(parts)
        if added and _norm_cmp(new) != _norm_cmp(raw.get(key, "")):
            out[key] = new
    return out or None


ROMAN_LEAD_RE = re.compile(r"^\s*\(\s*(?:i|ii|iii|iv|v)\s*\)")


def _norm_cmp(t):
    return re.sub(r"[\s|]+", "", t or "")


def _tr_row_labeled_raw(rule):
    """
    TR Word tablosu FIZIKSEL satirlara bolunmustur (bir uyari metni birkac satira yayilir), bu yuzden AB kurali
    korlemesine uygulanmaz. Iki dar kural:
      (1) cok satirli giris: bos f hucreli satir onceki etiketli satirin bendindedir. YALNIZ g ve h sutunu; bir bentte
          birden cok kendi hucresi varsa (i)/(ii) sirasi verilir AMA ancak g ile h'de o bendin hucre sayisi ayniysa
          (TR-III-15b: (a) g "% 2" / "% 4,5", h "Genel" / "Profesyonel"); tutarsizsa sutuna dokunulmaz.
      (2) tek satirli giris: f paragraflarinin hepsi etiketli, g paragraf sayisi f bent sayisina esit ve her g
          paragrafi tek basina bir deger ise paragraf sirasi = bent sirasi (TR-III-53).
    """
    rows = _source_rows(rule)
    if not rows:
        return None
    raw = rule.get("raw_columns") or {}
    out = {}
    if len(rows) == 1:
        fps = rows[0]["cells"][5]
        gps = rows[0]["cells"][6]
        labs = [re.match(r"^\s*\(\s*([a-z])\s*\)", p) for p in fps]
        if len(fps) >= 2 and all(labs) and len(gps) == len(fps) and all(
                not LEAD_LABEL_RE.match(g) and (parse_value(g) or [None] * 6)[4] in (None, "") and parse_value(g)
                for g in gps):
            new = " ".join(f"({m.group(1)}) {g}" for m, g in zip(labs, gps))
            if _norm_cmp(new) != _norm_cmp(raw.get("max_concentration", "")):
                out["max_concentration"] = new
        return out or None
    flabs, cur = [], None
    for r in rows:
        m = re.match(r"^\s*\(\s*([a-z])\s*\)", " ".join(r["cells"][5]))
        if m:
            cur = m.group(1)
        flabs.append(cur)
    if not any(flabs):
        return None
    cols = {}
    for col, key in ROW_COLUMNS[:2]:
        texts = [re.sub(r"\s+", " ", " ".join(r["cells"][col])).strip() for r in rows]
        cols[key] = texts
    counts = {key: Counter(fl for fl, t in zip(flabs, texts)
                           if t and fl and not LEAD_LABEL_RE.match(t) and not SECTION_HEAD_RE.match(t))
              for key, texts in cols.items()}
    # YALNIZ gercek ic ice bent: bir bentte g'de ve h'de AYNI sayida (>= 2) kendi hucresi var; aksi halde fiziksel
    # satir kaymasi (devam satiri) olabilir -> TR'de satir etiketlemesi hic yapilmaz
    g_c, h_c = counts["max_concentration"], counts["other"]
    nested = {fl for fl, n in g_c.items() if n > 1 and h_c.get(fl) == n}
    if not nested or any(n > 1 and fl not in nested for c in (g_c, h_c) for fl, n in c.items()):
        return None
    for key, texts in cols.items():
        own = [t for t in texts if t]
        if len(set(own)) <= 1:
            continue
        seq, parts = Counter(), []
        for fl, t in zip(flabs, texts):
            if not t:
                continue
            if fl and not LEAD_LABEL_RE.match(t) and not SECTION_HEAD_RE.match(t):
                if counts[key][fl] > 1:
                    seq[fl] += 1
                    t = f"({fl}) ({ROMANS[seq[fl] - 1]}) {t}"
                else:
                    t = f"({fl}) {t}"
            parts.append(t)
        new = " ".join(parts)
        if _norm_cmp(new) != _norm_cmp(raw.get(key, "")):
            out[key] = new
    return out or None


# ---------------- G1.2 (i): sayisal siniri olmayan bentler ------------------------------------------------------
# "pH adjuster for depilatories" / "Tüy dökücüler için pH ayarlayıcı": urun + islev; "Other uses as pH adjuster" /
# "Diğer pH ayarlayıcısı olarak kullanımlar": islev, urun kisiti yok (diger bent). "(e.g. ...)" ornektir, kisit degil.
PURPOSE_FOR_RE = re.compile(r"^(?P<purpose>pH adjuster) for (?P<prod>.+)$|^(?P<prod2>.+?) için (?P<purpose2>pH ayarlayıcı\w*)$",
                            re.I)
OTHER_USES_RE = re.compile(r"^(?:other uses|diğer (?:[\wçğıöşü]+ ){0,3}?kullanımlar)\b(?P<rest>.*)$", re.I)
USES_AS_RE = re.compile(r"\buses as (?P<p>pH adjuster)\b|(?P<p2>pH ayarlayıcı\w*) olarak kullanımlar", re.I)


def bent_targets(text):
    """Alt bent metni -> (applies listesi, kullanim amaci ya da None). Islev bentleri burada; gerisi product_types_for."""
    t = (text or "").strip()
    m = OTHER_USES_RE.match(t)
    if m:
        u = USES_AS_RE.search(t)
        purpose = (u.group("p") or u.group("p2")) if u else None
        # "(for rinse-off products only)" / "(sadece durulanabilen ürünler için)": diger ∩ urun tipi -> ifade edilemez
        if re.search(r"products|ürün", m.group("rest"), re.I):
            return ["unmapped_scope"], purpose
        return ["other_products"], purpose
    m = PURPOSE_FOR_RE.match(t)
    if m:
        return product_types_for(m.group("prod") or m.group("prod2")), m.group("purpose") or m.group("purpose2")
    return product_types_for(t), None


def no_max_limits(base, fmap, g_text, limits):
    """f'in etiketli bentlerinden g'de DEGERI OLMAYANLAR: limits[]'e no_maximum girdisi (bent hicbir yerde kaybolmaz;
    motor 'diger urunler'i hesaplarken ve 'hicbir sinir uymuyor' kuralinda bu bendi bilir). g'de etiketiyle anilan
    (ayristirilamamis olsa bile) bent ve etiketsiz g parcasi (tum bentlere) atlanir. Islev bendine permitted_use_purpose."""
    g_labels = set()
    unlabeled = False
    for labels, seg in split_subparts(g_text):
        if labels:
            g_labels |= {base_label(x) for x in labels}
        elif seg.strip():
            unlabeled = True
    if unlabeled:
        return [], []
    have = {base_label(l["subpart"]) for l in limits if l.get("subpart")}
    out, reqs = [], []
    for lab, ftxt in fmap.items():
        if lab == "*" or base_label(lab) in g_labels or base_label(lab) in have:
            continue
        applies_list, purpose = bent_targets(ftxt)
        for applies in applies_list:
            out.append({**limit_target(applies), "no_maximum": True, "subpart": lab, "product_text": ftxt,
                        "source_text": ftxt})
        if purpose:
            reqs.append({"type": "permitted_use_purpose", "subparts": [lab], "text": purpose, "source_text": ftxt})
    return out, reqs


def _source_rows(rule):
    """Kaynak satirlari (paragraf duzeyinde) -- D5 icin. AB: konsolide HTML, TR: Word."""
    from enrich_components import eu_grid, tr_grid
    j = rule["jurisdiction"]
    if j not in _GRIDS:
        _GRIDS[j] = eu_grid() if j == "EU" else tr_grid()
    return _GRIDS[j].get((rule["annex"], rule["entry"])) or []


def pair_lines(rule):
    """
    D5 (EU-III-102): f ve g etiketsiz ama kaynakta satir satir ("Fine fragrance" / "0,01 %" ...). Tek kaynak satiri,
    f ve g paragraf sayilari esit (>=2) ve her g paragrafi tek basina deger ise eslenir; aksi halde None.
    """
    raw = rule.get("raw_columns") or {}
    if any(lab for lab, _ in split_subparts(raw.get("max_concentration", ""))) or \
            any(lab for lab, _ in split_subparts(raw.get("product_type_body_parts", ""))):
        return None
    rows = _source_rows(rule)
    if not rows:
        return None
    fi, gi = (6, 7) if rule["annex"] == "IV" else (5, 6)
    key = "parts" if rule["jurisdiction"] == "EU" else "cells"

    def merged(paras):  # Word satir kaymasi: kucuk harfle baslayan paragraf oncekinin devamidir
        out = []
        for p in paras:
            if out and p[:1].islower():
                out[-1] += " " + p
            else:
                out.append(p)
        return out

    if len(rows) == 1:
        fp, gp = merged(rows[0][key][fi]), rows[0][key][gi]
    else:
        # EU-III-102: her urun/deger cifti ayri tablo satirinda
        if not all(len(r[key][gi]) == 1 for r in rows):
            return None
        fs = [" ".join(r[key][fi]) for r in rows]
        if all(fs) and len(set(fs)) == len(fs):
            fp = fs                                   # TR-III-102: satir basina urun (kaymali paragraflar birlesir)
        elif len(set(fs)) == 1:
            fp = merged(rows[0][key][fi])             # TR-V-1: urun hucresi dikey birlesik
        else:
            return None
        gp = [r[key][gi][0] for r in rows]
    if len(fp) < 2 or len(fp) != len(gp):
        return None
    limits = []
    for ftxt, gtxt in zip(fp, gp):
        pv = parse_value(gtxt)
        if pv is None or pv[4] or pv[5] or pv[3]:
            return None
        val, basis, eq = pv[0], pv[1], pv[2]
        for applies in product_types_for(ftxt):
            lim = {**limit_target(applies), "max_percent": val, "basis": basis}
            if eq:
                lim["equivalent_to"] = eq
            lim["concentration_in"] = pv[6]
            lim["product_text"] = ftxt
            lim["source_text"] = gtxt
            limits.append(lim)
    return limits


# ---------------- diger kosullar (h) ----------------

def _num(m, i=1):
    return to_float(m.group(i))


# (tip, desen, kurucu) -- desenler sira ile denenir; eslesen parca metinden cikarilir
H_PATTERNS = [
    ("after_mixing", re.compile(
        rf"(?:As from \d+ \w+ \d{{4}},?\s*)?after mixing under oxidative conditions the maximum concentration applied to "
        rf"(?:hair|eyelashes|hair or eyelashes)(?: or eyelashes)? must not exceed\s*(?P<v>{NUM})\s*%"
        rf"(?:\s*\((?:calculated |expressed )?as (?P<eq>[^)%]+)\)|\s+calculated as (?P<eq2>free base|[a-z]+)\b)?"
        rf"(?:\s*\(\s*(?P<alt_v>{NUM})\s*%\s*as\s+(?P<alt_eq>[^()%]+?)\s*\))?", re.I)),
    ("after_mixing", re.compile(
        rf"Oksidatif koşullar altında karıştırıl(?:dıktan sonra|dığında) (?:saça|kirpiklere)(?: veya kirpiklere)? uygulanan"
        rf"(?:,? (?P<pre>[\wçğıöşü ]+?) olarak hesaplanan)? maksimum konsantrasyon\s*%\s*(?P<v>{NUM})"
        rf"(?:\s*[‘’']?\s*\w*\s*aşmamalıdır)?\.?"
        rf"(?:\s*\(\s*(?P<alt_eq_tr>[^()%]+?)\s+olarak\s*%\s*(?P<alt_v_tr>{NUM})\s*\)"      # "(dihidroklorür olarak % 1,0)"
        rf"|\s*\(\s*(?P<post>[^()%]+?) olarak(?: hesapla(?:ndığında|nan|nmış))?\s*(?:\)|$))?", re.I)),
    ("atom_ratio_range", re.compile(
        rf"The ratio of the number of (?P<num>[\w()+ ]+?) atoms to that of (?P<den>[\w()+ ]+?) atoms must be between "
        rf"(?P<a>{NUM}) and (?P<b>{NUM})"
        rf"|(?P<num_tr>[\wçğıöşüÇĞİÖŞÜ()+ ]+?) atom sayılarının (?P<den_tr>[\wçğıöşü()+ ]+?) atom sayılarına oranı "
        rf"(?P<a_tr>{NUM}) ile (?P<b_tr>{NUM}) arasında olmalıdır", re.I)),
    # EU-V-7: iki maddenin (bu kuraldaki) birlikte kullanimi -> urun kipine gore grup toplami
    ("combined_by_modality", re.compile(
        rf"When (?P<who>.+?) are used together, the combined concentration \(as (?P<eq>[\w ]+)\) shall not exceed\s*"
        rf"(?P<v1>{NUM})\s*% in rinse-off and\s*(?P<v2>{NUM})\s*% in leave-on products", re.I)),
    ("nappy_area", re.compile(
        r"Not to be used in leave-on products designed for application on the nappy area of children under "
        rf"(?P<v>{NUM}|three) years(?: of age)?"
        r"|(?P<v_tr>\w+) yaşın altındaki çocukların bez bölgesine uygulanmak üzere tasarlanmış durulanmayan ürünlerde "
        r"kullanılma(?:malıdır|z)", re.I)),
    ("toothpaste_children", re.compile(
        rf"Not to be used in toothpaste intended for children under (?P<v>{NUM}|three) years(?: of age)?"
        rf"|(?P<v_tr>{NUM}) yaş(?:ın)? altı(?:ndaki)? çocuklara yönelik diş macunlarında kullanılma(?:malıdır|z)", re.I)),
    ("ingredient_list_declaration", re.compile(
        rf"The presence of the substance(?: or (?:the )?substances)? (?:shall|must) be indicated(?: as)?(?: [‘']([^’']+)[’'])? in the list of "
        rf"ingredients referred to in Article 19\s*\(1\)\s*,?\s*(?:point )?\(?g\)?,? when (?:its|the) concentration"
        rf"(?: of the substance or (?:the )?substances)? exceeds(?: of the substance or substances)?:?\s*[—-]?\s*({NUM})\s*% in leave-on products\s*[—-]?\s*({NUM})\s*% "
        rf"in rinse-off products\.?", re.I)),
    ("ingredient_list_declaration_tr", re.compile(
        rf"Konsantrasyonunun\s*[—-]?\s*durulanmayan ürünlerde\s*%\s*({NUM})\s*[—-]?\s*durulanan ürünlerde\s*%\s*({NUM})\s*"
        rf"oranlarını aşması durumunda,? bu maddenin(?: veya maddelerin)? varlığı,?.*?listesinde(?:\s*[‘']([^’']+)[’']\s*olarak)?\s*belirtilmiş olmalıdır\.?", re.I | re.S)),
    ("no_nitrosating_agents", re.compile(
        r"(?:Do not use|Not to be used) with nitrosating (?:agents|systems)"
        r"|Not to be used with secondary and/or tertiary amines or other substances forming nitrosamines"
        r"|Nitroza edici (?:madde/maddelerle|maddelerle|sistemlerle) kullanmayınız"
        r"|Nitrozlaştırıcı (?:ajanlarla|maddelerle|sistemlerle) kullanıl?ma(?:malıdır|yınız|z)"
        r"|Sekonder ve/veya tersiyer aminlerle ya da nitrozamin oluşturabilecek diğer maddelerle kullanılma(?:malıdır|z)", re.I)),
    ("nitrite_free_container", re.compile(r"Keep in nitrite[- ]?free containers|Nitrit içermeyen kaplarda sakla(?:yınız|nmalıdır)", re.I)),
    ("avoid_nitrosamine_formation", re.compile(r"Avoid formation of nitrosamines|Nitrözamin oluşumundan kaçınılmalıdır", re.I)),
    # sekonder amin, genel "Maximum X content" safsizlik kalibindan ONCE (EU-III-60/61/62)
    ("max_secondary_amine_content", re.compile(
        rf"Maximum secondary amine content:?\s*(?P<v>{NUM})\s*%(?P<raw>\s*\(applies to raw materials\))?"
        rf"|Maksimum sekonder amin içeriği:?\s*%\s*(?P<v_tr>{NUM})(?P<raw_tr>\s*\(ham madde için geçerlidir\))?", re.I)),
    ("max_impurity_named", re.compile(
        rf"Maximum concentration of (?P<what>[^:]+?):\s*(?P<v>{NUM})\s*(?P<u>ppm|%)"
        rf"|(?P<what2>[\w\-() ]+?) as an unavoidable trace impurity in [\w-]+ must not exceed\s*(?P<v2>{NUM})\s*(?P<u2>ppm|%)", re.I)),
    ("max_impurity_content", re.compile(
        rf"Maximum ([^:]+?) (?:concentration|content)(?: in the colouring agent)?:\s*({NUM})\s*(ppm|%)"
        rf"|Boya maddesindeki maksimum ([^:]+?) konsantrasyon(?:u)?:\s*({NUM})\s*(ppm)", re.I)),
    # EU-III-222 kaynakta "50 μg m/kg" (yazim hatasi) -> 'm' kabul edilir
    ("max_nitrosamine_content", re.compile(rf"Maximum nitrosamine content:?\s*({NUM})\s*μg\s*(?:m\s*)?/\s*kg|Maksimum nitr[oö]zamin içeriği:?\s*({NUM})\s*μg\s*/\s*kg", re.I)),
    ("max_peroxide_value", re.compile(rf"(?:The )?peroxide value(?: for each substance)? (?:shall be )?less than\s*({NUM})\s*mmoles?\s*/\s*L|Peroksit değeri\s*({NUM})\s*mmol\s*/+\s*L[’']den az", re.I)),
    ("max_free_allyl_alcohol_in_ester", re.compile(rf"Level of free allyl alcohol in the (?:ester|ether) shall be less than\s*({NUM})\s*%|Esterdeki serbest allil alkol düzeyi\s*%\s*({NUM})\s*[’']?den az olmalıdır", re.I)),
    ("ph_range", re.compile(rf"(?:ready for use |kullanıma hazır üründe )?pH(?: value)?\s*(?:from\s*)?({NUM})\s*(?:to|-|–)\s*({NUM})", re.I)),
    ("ph_max", re.compile(rf"pH(?: value)?\s*(<|≤|=<)\s*({NUM})", re.I)),
    ("free_from", re.compile(r"free from ([\w\s-]+?ions?)\b|([\wçğıöşü\s]+? iyonu) içermemeli(?:dir)?", re.I)),
    # v2.3 (kapanis turu G3.2): AB "Purity > 97 %" (EU-IV-126/126a) da esiktir; yon kaynak metinden (assign_operators)
    ("min_purity", re.compile(rf"(?:Minimum purity|Purity)\s*(?::|≥|>=|>)\s*({NUM})\s*%|Minimum saflık\s*:?\s*%\s*({NUM})", re.I)),
    # TR saflik esigi: "Saflık > % 97", "Saflık ≥ % 98", "Saflık ≥ 97 %", "Saflık ≥ 98.5 olmalı" (yuzde isareti yok).
    # Yazim bicimi normalize_purity ile tek bicime indirilir. "Saflık kriterleri: ... ≤ %0,2" esik degil, safsizlik
    # listesidir (max_impurity_content): kalip "Saflık"tan hemen sonra karsilastirma isareti ister.
    ("min_purity_tr", re.compile(rf"Saflık\s*(?:≥|>=|>)\s*(?:%\s*{NUM}|{NUM}\s*%|{NUM})", re.I)),
    ("max_impurity_generic", re.compile(
        rf"(?P<what>[\dA-Za-z][\w,'’\-\[\]\(\)/ ]{{2,90}}?)\s*(?:content(?: in the [\w/]+)?\s*)?(?P<op>≤|<=|<)\s*(?P<v>{NUM})\s*(?P<u>ppm|%)"
        rf"|(?P<what_tr>[A-Za-zÇĞİÖŞÜçğıöşü][\wçğıöşü/\(\) ]{{2,90}}?) (?:konsantrasyonu|miktarı|içeriği|seviyesi) "
        rf"(?:maksimum\s*%?\s*(?P<v_tr>{NUM})\s*(?P<u_tr>ppm|%)?|≤\s*%\s*(?P<v_tr2>{NUM}))(?:\s*olmalıdır)?"
        # TR-IV-51 "anilin ≤ %0,2 2-naftol ≤ %0,2 ...": birim degerden ONCE
        rf"|(?P<what_tr3>[\dA-Za-zçğıöşü][\w,'’\-\[\]\(\)/ çğıöşü]{{1,90}}?)\s*(?P<op_tr3>≤|<)\s*%\s*(?P<v_tr3>{NUM})"
        rf"(?:\s*\(a/a\))?(?:\s*olmalıdır)?", re.I)),
    ("ph_min", re.compile(rf"pH(?: value)?\s*(>|≥|=>)\s*({NUM})", re.I)),
    ("purity_criteria_reference", re.compile(
        r"Purity criteria as set out in Commission Directive [\d/]+/E?C?\s*\(E\s*\d+[a-z]?(?:-[a-z])?(?:,\s*E\s*\d+[a-z]?(?:-[a-z])?)*\)"
        r"|E\s*\d+[a-z]?(?:-[a-z])?\s*\(\*\)", re.I)),
    ("no_inhalation_exposure", re.compile(
        r"Not to be used in applications that may lead to exposure of the end[- ]user[’']s lungs by inhalation"
        r"|Solunum yoluyla nihai kullanıcının akciğerlerinin maruz kalmasına neden olabilecek uygulamalarda kullanılmamalıdır"
        r"|Nihai kullanıcının akciğerlerinin solunum yoluyla maruziyetine yol açabilecek uygulamalarda kullanılma(?:malıdır|z)", re.I)),
    ("no_aerosol_spray", re.compile(r"(?:Not to be used|No use) in aerosol dispensers \(sprays\)|Aerosol dağıtıcılarda \(spreylerde\) kullanılma(?:malıdır|z)", re.I)),
    ("not_for_children_under_age", re.compile(
        rf"Not to be used in (?:preparations|products) for children under (?P<v>{NUM}|three) years(?: of age)?"
        rf"(?:,? with the exception of (?:\([a-z]\)\s*)?[‘']?(?P<exc>[^’'.]+?)[’']?(?=\.|$)"
        rf"|,? except in (?P<exc2>[^.]+?)(?=\.|$)"
        rf"|(?P<more>(?:,? (?:and )?in [\w ]+? products)+))?"
        rf"|(?:[“\"]?(?P<exc_tr>[^”\".()]+?)[”\"]?\s*(?:\([a-z]\)\s*)?hariç(?: olmak üzere)?,?\s*)?"
        rf"(?P<v_tr>{NUM}) yaş(?:ın)? altı(?:ndaki)? çocuklara yönelik (?:ürünlerde|preparatlarda)"
        rf"(?P<more_tr>(?:,? [\wçğıöşü ]+? ürünlerinde)+)? kullanılma(?:malıdır|z)", re.I)),
    ("purpose_not_preservative", re.compile(r"For purposes other than inhibiting the development of micro-?organisms in the product|Üründe mikroorganizma gelişimini önlemek dışındaki amaçlarla kullanılmalıdır", re.I)),
    ("purpose_apparent_from_presentation", re.compile(r"Th(?:is|e) purpose has to be apparent from the presentation of the product|Bu amaç,? ürünün sunumundan açıkça anlaşılmalıdır", re.I)),
    ("professional_use_only", re.compile(r"(?:For )?professional use(?: only)?|(?:Sadece|Yalnızca) profesyonel kullanım(?: için(?:dir)?)?|Profesyonel kullanım", re.I)),
    ("general_use", re.compile(r"General use|Genel kullanım", re.I)),
]


# Dislamayi bir urun tipinden daha dar yapan nitelemeler (EU/TR-V-12a, V-56): yapilandirilmaz, elle kontrole kalir
NARROWING_RE = re.compile(r"nappy area|bez bölge|designed for application on|uygulanmak üzere tasarlanmış", re.I)

EXCL_RE = re.compile(
    r"(?:Not to be used|Do not use|No use|Shall not be used) (?:in|on|for) [^.;]+"
    r"|[^.;:]+? (?:ürünlerinde|ürünlerde|ürünlerin(?:de)?|kreminde|losyonunda)[^.;:]*? kullanılma(?:malıdır|z)"
    r"|(?:Aerosollerde|Spreylerde)(?: \(spreylerde\))? kullanılma(?:malıdır|z)", re.I)

AGE_WORDS = {"three": 3.0, "üç": 3.0, "six": 6.0, "altı": 6.0, "ten": 10.0, "on": 10.0}


def except_types(text):
    """Istisna metni -> urun tipleri ('bath products/shower gels and shampoo', 'Toothpaste', 'Diş Macunu')."""
    out = []
    for rx, t in ((r"toothpaste|diş macun", "toothpaste"), (r"bath|shower|banyo|duş", "bath_shower_products"),
                  (r"shampoo|şampuan", "shampoo")):
        if text and re.search(rx, text, re.I):
            out.append(t)
    return out


# Bilgi tasimayan artiklar: tireler, bos "As from <tarih>:" onekleri (tarih dates alaninda), liste numaralari,
# "Purity criteria:" basligi (kalemleri ayri ayri yapilandirilir)
NOISE_RE = re.compile(
    r"As from \d{1,2} \w+ \d{4}\s*[:,]?|(?:Purity criteria|Saflık kriter\w*)\s*:|(?<!\S)\d\.(?=\s|$)", re.I)

OXIDATIVE_RE = re.compile(r"oxidative|okside edici|oksidatif|eyelash|kirpik", re.I)
NON_OXIDATIVE_RE = re.compile(r"non-oxidative|okside edici olmayan|oksidatif olmayan", re.I)


EXPOSURE_WORDS_RE = re.compile(r"inhalation|lungs|solunum|akciğer", re.I)
EXPOSURE_QUALIFIED_RE = re.compile(r"(?:products?|ürün\w*)\s+(?:that|which)\s+may\s+lead\s+to\s+(?:the\s+)?exposure|"
                                   r"maruz kalmasına neden olabilecek\s+\w*\s*ürün", re.I)


PURITY_NORM_RE = re.compile(rf"(?P<op>≥|>=|>)\s*(?:%\s*(?P<v1>{NUM})|(?P<v2>{NUM})\s*%|(?P<v3>{NUM}))")


def normalize_purity(text):
    """
    TR saflik ifadesini tek bicime indirir -> (deger, operator).
    Yuzde isaretinin yeri ("% 97" / "97 %") ve ondalik ayraci ("98,5" / "98.5") fark etmez; isaret hic yoksa
    ("Saflık ≥ 98.5 olmalı", TR-VI-23a; AB karsiligi "Purity ≥ 98,5 %") deger yine yuzdedir.
    """
    m = PURITY_NORM_RE.search(text)
    op = {"≥": ">=", ">=": ">=", ">": ">"}[m.group("op")]
    return to_float(m.group("v1") or m.group("v2") or m.group("v3")), op


USE_START_RE = re.compile(r"(?:General|Professional) use|(?:Genel|Profesyonel) kullanım", re.I)


def nested_children(g):
    """g sutunundaki iki kademeli bentler: {'a': ['a(i)', 'a(ii)']} (sirasiyla)."""
    out = {}
    for labels, _ in split_subparts(g):
        for lab in labels:
            if "(" in lab:
                out.setdefault(base_label(lab), []).append(lab)
    return out


def use_split(splits, children):
    """
    TR-III-2a h: "(a) Genel kullanım ... pH 7 – 9,5 Profesyonel kullanım ... pH 7 – 9,5" -- h'de (i)/(ii) yazilmamis,
    g'de ise "(a) (i) % 8 (ii) % 11" var. (a) parcasi kullanim turu basliklarinda TAM OLARAK g'deki alt-alt bent sayisi
    kadar parcaya bolunuyorsa parcalar sirayla a(i), a(ii)'ye baglanir (AB metni "(a) (i) General use ... (ii)
    Professional use" ve TR i sutunu "(a) (ii), (d) Sadece profesyonel kullanım içindir" ayni sirayi verir).
    Sayi tutmazsa parca oldugu gibi kalir.
    """
    out = []
    for labels, seg in splits:
        kids = children.get(labels[0]) if len(labels) == 1 else None
        starts = [m.start() for m in USE_START_RE.finditer(seg)]
        if kids and len(kids) == len(starts) >= 2 and not seg[:starts[0]].strip():
            bounds = starts + [len(seg)]
            out += [([kid], seg[bounds[k]:bounds[k + 1]].strip()) for k, kid in enumerate(kids)]
        else:
            out.append((labels, seg))
    return out


def build_requirements_h(rule, h, fmap):
    """-> (requirements, limits, unparsed, form_consumed). form_consumed: h parcasi kural duzeyi kipte (scope.product_form)
    karsilandi ve ayrica kosul yazilmadi (v1.7; ayni yasak iki yerde tutulmaz)."""
    reqs, limits, unparsed, extra = [], [], [], []
    form_consumed = False
    rule_form = (rule.get("scope") or {}).get("product_form")
    f_labels = {k for k in fmap if k != "*"}
    g_children = nested_children((rule.get("raw_columns") or {}).get("max_concentration", ""))
    for labels, seg in use_split(split_subparts(h), g_children):
        if ROMAN_NESTED_RE.search(seg):  # (i)/(ii) ic ice bentler: kosulu hangi alt-alt bende ait belirsiz
            unparsed.append(f"h: {('(' + ','.join(labels) + ') ') if labels else ''}{seg.strip()}")
            continue
        # kuralin tum bentleri; "a(i)" ust bent "a"nin tamami DEGILDIR (kati karsilastirma: guvenli yon alt bent kosulu)
        covers_rule = not labels or (bool(f_labels) and f_labels <= set(labels))
        rest = seg
        for kind, pat in H_PATTERNS:
            while True:
                m = pat.search(rest)
                if not m:
                    break
                src = m.group(0).strip()
                rest = rest[:m.start()] + " " + rest[m.end():]
                if kind == "after_mixing":
                    src = src.rstrip(".")  # cumle sonu noktasi kaynak parcasina ait degil (onceki surumle ayni)
                    targets = labels or ([k for k in fmap if k != "*"] or ["*"])
                    if not labels and len(targets) > 1:
                        # Etiketsiz cumle: karistirma sonrasi sinir tanimi geregi yalniz oksidatif urun bendine uygulanir
                        ox = [k for k in targets if OXIDATIVE_RE.search(fmap.get(k, ""))
                              and not NON_OXIDATIVE_RE.search(fmap.get(k, ""))]
                        targets = ox or targets
                    gd = m.groupdict()
                    eq = next((gd[k] for k in ("eq", "eq2", "pre", "post") if gd.get(k)), None)
                    for lab in targets:
                        ptext = fmap.get(lab) or fmap.get(base_label(lab)) or fmap.get("*") or ""
                        lim = {"applies_to": product_type_for(ptext) if ptext else "hair_dye_products",
                               "max_percent": to_float(gd["v"]),
                               "basis": "as_equivalent" if eq else "as_is"}
                        if eq:
                            lim["equivalent_to"] = eq.strip()
                        lim["concentration_in"] = "after_mixing_oxidative"
                        if lab != "*":
                            lim["subpart"] = lab
                        if ptext:
                            lim["product_text"] = ptext
                        lim["source_text"] = src
                        limits.append(lim)
                        if gd.get("alt_v") or gd.get("alt_v_tr"):
                            limits.append(alt_limit(lim, (to_float(gd.get("alt_v") or gd["alt_v_tr"]),
                                                          (gd.get("alt_eq") or gd["alt_eq_tr"]).strip())))
                    continue
                if kind == "no_aerosol_spray" and covers_rule and rule_form in ("non_spray", "non_aerosol"):
                    form_consumed = True  # v1.7: kural geneline bicim yasagi scope.product_form'da; ikinci kayit yazilmaz
                    continue
                r = {"type": kind}
                if kind == "ingredient_list_declaration":
                    if m.group(1):
                        r["declared_as"] = m.group(1)
                    r["leave_on_above_percent"] = to_float(m.group(2))
                    r["rinse_off_above_percent"] = to_float(m.group(3))
                elif kind == "ingredient_list_declaration_tr":
                    r["type"] = "ingredient_list_declaration"
                    if m.group(3):
                        r["declared_as"] = m.group(3)
                    r["leave_on_above_percent"] = to_float(m.group(1))
                    r["rinse_off_above_percent"] = to_float(m.group(2))
                elif kind in ("max_nitrosamine_content", "max_peroxide_value", "max_free_allyl_alcohol_in_ester"):
                    r["value"] = to_float(m.group(1) or m.group(2))
                    r["unit"] = {"max_nitrosamine_content": "μg/kg",
                                 "max_peroxide_value": "mmol/L", "max_free_allyl_alcohol_in_ester": "%"}[kind]
                elif kind == "max_secondary_amine_content":
                    r["value"], r["unit"] = to_float(m.group("v") or m.group("v_tr")), "%"
                    if m.group("raw") or m.group("raw_tr"):
                        r["applies_to_raw_materials"] = True
                elif kind == "max_impurity_named":
                    r["type"] = "max_impurity_content"
                    r["text"] = re.sub(r"\s+", " ", m.group("what") or m.group("what2")).strip()
                    r["value"] = to_float(m.group("v") or m.group("v2"))
                    r["unit"] = m.group("u") or m.group("u2")
                elif kind == "atom_ratio_range":
                    r["numerator"] = (m.group("num") or m.group("num_tr")).strip()
                    r["denominator"] = (m.group("den") or m.group("den_tr")).strip()
                    r["value"] = to_float(m.group("a") or m.group("a_tr"))
                    r["value_max"] = to_float(m.group("b") or m.group("b_tr"))
                elif kind == "combined_by_modality":
                    txt = f"{m.group('who').strip()} combined (as {m.group('eq').strip()})"
                    extra.append({"type": "group_total_max", "text": txt, "value": to_float(m.group("v1")), "unit": "%",
                                  "product_types": ["rinse_off_products"], "source_text": src})
                    r.update({"type": "group_total_max", "text": txt, "value": to_float(m.group("v2")), "unit": "%",
                              "product_types": ["leave_on_products"]})
                elif kind in ("nappy_area", "toothpaste_children"):
                    v = (m.group("v") or m.group("v_tr")).lower()
                    r["type"] = "not_for_children_under_age"
                    r["value"] = AGE_WORDS.get(v) or to_float(v)
                    r["unit"] = "years"
                    if kind == "nappy_area":
                        r["product_types"], r["body_area"] = ["leave_on_products"], "nappy_area"
                    else:
                        r["product_types"] = ["toothpaste"]
                elif kind == "ph_range":
                    r["value"], r["value_max"] = to_float(m.group(1)), to_float(m.group(2))
                elif kind == "free_from":
                    r["text"] = re.sub(r"\s+", " ", (m.group(1) or m.group(2))).strip()
                elif kind == "min_purity":
                    r["value"] = to_float(m.group(1) or m.group(2))
                    r["unit"] = "%"
                elif kind == "min_purity_tr":
                    r["type"] = "min_purity"
                    r["value"] = normalize_purity(src)[0]  # operator: assign_operators (kaynak metinden, tek yer)
                    r["unit"] = "%"  # isaretsiz "≥ 98.5" de yuzde okunur (TR-VI-23a; DECISIONS)
                elif kind == "max_impurity_generic":
                    r["type"] = "max_impurity_content"
                    r["text"] = re.sub(r"\s+", " ", (m.group("what") or m.group("what_tr") or m.group("what_tr3"))).strip(" ,:-")
                    r["value"] = to_float(m.group("v") or m.group("v_tr") or m.group("v_tr2") or m.group("v_tr3"))
                    r["unit"] = m.group("u") or m.group("u_tr") or "%"
                    if (m.group("op") or m.group("op_tr3")) == "<":
                        r["inclusive"] = False
                elif kind == "max_impurity_content":
                    r["text"] = re.sub(r"\s+", " ", (m.group(1) or m.group(4))).strip()
                    r["value"] = to_float(m.group(2) or m.group(5))
                    r["unit"] = m.group(3) or m.group(6)
                elif kind in ("ph_max", "ph_min"):
                    r["value"] = to_float(m.group(2))
                    r["inclusive"] = m.group(1) not in ("<", ">")
                elif kind == "not_for_children_under_age":
                    v = (m.group("v") or m.group("v_tr")).lower()
                    r["value"] = AGE_WORDS.get(v) or to_float(v)
                    r["unit"] = "years"
                    exc = except_types(m.group("exc") or m.group("exc2") or m.group("exc_tr") or "")
                    if exc:
                        r["except_product_types"] = exc
                    more = m.group("more") or m.group("more_tr")
                    if more:  # EU-V-52 "..., in oral products and in eye and lip products": ayni cumlenin devami
                        more_txt = re.sub(r"^\s*,?\s*", "", more)
                        sc, _ = parse_scope("", ("Not to be used " + more_txt) if m.group("more") else (more_txt + " kullanılmamalıdır"))
                        tags = [t for t in sc.get("excluded_product_types", []) if t != "children_under_3_products"]
                        if tags:
                            extra.append({"type": "excluded_product_types", "product_types": tags,
                                          **({"subparts": labels} if labels else {}), "source_text": src})
                if labels:
                    r["subparts"] = labels
                r["source_text"] = src
                reqs.append(r)
                reqs.extend(extra)
                extra.clear()
        # Genel "... urunlerinde kullanilmamalidir" dislamalari: urun tipine cevrilebiliyorsa alt bendiyle yazilir
        for m in list(EXCL_RE.finditer(rest)):
            src = m.group(0).strip()
            if NARROWING_RE.search(src):
                continue  # "bebek bezi bolgesine uygulanan ..." gibi daraltici niteleme: urun tipine indirgenemez
            sc, _ = parse_scope("", src)
            tags = sc.get("excluded_product_types", [])
            # v1.7 BICIM yasagi: cumlenin tamami ("Not to be used in aerosols (sprays)") ya da listedeki bir kalem
            # (V-58 (b) "... lip products, oral products ..., and spray products"). Kural geneline aitse
            # scope.product_form tasiyor (iki yere yazilmaz, DECISIONS 76); alt bende aitse no_aerosol_spray.
            import scope_parser as SP
            form_items = [it for it in SP.ITEM_SPLIT_RE.split(src) if PF.ban_form(it)
                          and not EXPOSURE_WORDS_RE.search(it) and not SP._categories(PF.strip_forms(it))]
            if form_items:
                bf = PF.ban_form(form_items[0])
                if covers_rule and rule_form and not PF.compatible(rule_form, bf):
                    form_consumed = True  # scope.product_form karsiliyor
                else:
                    reqs.append({"type": "no_aerosol_spray", **({"subparts": labels} if labels else {}),
                                 "source_text": src})
                if not tags:
                    rest = rest.replace(m.group(0), " ", 1)
                    continue
            if not tags:
                continue
            if "children_under_3_products" in tags and len(tags) > 1 or                     "children_under_3_products" in tags and re.search(r"toothpaste|diş macun", src, re.I):
                # "cocuklara yonelik dis macunu" gibi: cocuk niteleyicisi baska bir urune bagli olabilir -> elle kontrol
                continue
            others = [t for t in tags if t != "inhalation_exposure_products"]
            if "inhalation_exposure_products" in tags and others and EXPOSURE_QUALIFIED_RE.search(src):
                # v1.7: "X products that may lead to exposure ... by inhalation" = X ∩ solunumla maruziyet (KESISIM);
                # birlesim (q) icindeki butun X'leri yasaklardi (EU-III-381 (q) sunscreen)
                r = {"type": "excluded_product_types", "product_types_all_of": others + ["inhalation_exposure_products"]}
            else:
                r = {"type": "excluded_product_types", "product_types": tags}
            if labels:
                r["subparts"] = labels
            r["source_text"] = src
            reqs.append(r)
            rest = rest.replace(m.group(0), " ", 1)
        left = re.sub(r"\(\s*\d{1,2}\s*\)", " ", rest)  # dipnot atfi "(15)" kosul degildir
        left = NOISE_RE.sub(" ", left)
        left = re.sub(r"[\s.,;:—–\-‘’'\"“”()]+", " ", left).strip()
        consumed = " ".join(q["source_text"] for q in reqs) + " " + " ".join(l["source_text"] for l in limits)
        if len(_squash(left)) >= 15 and _squash(left) in _squash(consumed):
            # TR-III-88: kaynak hucresinde ayni cumle iki kez yazilmis; artik, zaten yapilandirilan metnin parcasi
            left = ""
        if re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}|\d", left):
            unparsed.append(f"h: {('(' + ','.join(labels) + ') ') if labels else ''}{re.sub(r'\s+', ' ', rest).strip(' .;,')}")
    return dedupe(reqs), limits, unparsed, form_consumed


def _squash(s):
    return re.sub(r"[\W_]+", "", s or "").lower()


def dedupe(reqs):
    """Kaynakta yinelenen ayni cumleden dogan birebir ayni gereksinimler bir kez yazilir (TR-III-88)."""
    out, seen = [], set()
    for q in reqs:
        k = json.dumps(q, ensure_ascii=False, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(q)
    return out


# ---------------- etiket uyarilari (i) ----------------

# Florlu dis macunu: "Contains X." (kosulsuz) + diş macununda, toplam F %0,1-0,15 ise ve etikette cocuklar icin
# kontrendike denmemisse zorunlu cocuk uyarisi (III-26...56). Iki ayri hukum, iki ayri label_warning.
FLUORIDE_LABEL_RE = re.compile(
    rf"^(?P<contains>Contains [^.]+?)\.\s*For any toothpaste with compounds containing fluorine in a concentration of "
    rf"(?P<a>{NUM}) to (?P<b>{NUM})\s*% calculated as F unless it is already labelled as (?P<exempt>.+?) the following "
    rf"labelling is obligatory:\s*[‘']\s*(?P<text>.+?)\s*[’']\.?$"
    rf"|^(?P<contains_tr>.+? içerir)\.\s*F olarak hesaplandığında\s*%\s*(?P<a_tr>{NUM}) ile\s*%\s*(?P<b_tr>{NUM}) arasında "
    rf"flor içeren diş macunlarının (?P<exempt_tr>çocukların kullanımı için kontrendike olduğu) etikette belirtilmedikçe "
    rf"\((?:örn:?\s*)?(?P<eg_tr>[^()]+)\) aşağıdaki şekilde etiketleme yapılması zorunludur\.\s*[“\"]\s*(?P<text_tr>.+?)\s*[”\"]\.?$",
    re.I)
LABEL_CONDITIONS = (
    # V-12a: "For leave-on products designed for children under three years of age: 'Do not use on the nappy area'"
    ("designed_for_children", re.compile(
        rf"^For leave-on products designed for children under (?P<v>{NUM}|three) years of age:\s*[‘']\s*(?P<text>.+?)\s*[’']\.?$"
        rf"|^(?P<v_tr>\w+) yaşından küçük çocuklar için tasarlanmış durulanmayan ürünler için:\s*[“\"]\s*(?P<text_tr>.+?)\s*[”\"]\.?$",
        re.I)),
    # V-23/V-25: "For toothpaste containing X the following labelling is obligatory: '...'"
    ("toothpaste_only", re.compile(
        r"^For toothpaste containing .+? the following labelling is obligatory:\s*[‘']\s*(?P<text>.+?)\s*[’']\.?$", re.I)),
    # III-4: "Above 2 %: Contains ammonia" / "%2'nin uzerindeki konsantrasyonlar icin: Amonyak icerir."
    ("above_percent", re.compile(
        rf"^Above (?P<v>{NUM})\s*%\s*:\s*(?P<text>.+)$|^%\s*(?P<v_tr>{NUM})\s*[’']?\w* üzerindeki konsantrasyonlar için:\s*(?P<text_tr>.+)$",
        re.I)),
)
FOOTNOTE_MARK_RE = re.compile(r"\s+\(\s*\d{1,2}\s*\)(?=\s|$)")


def fluorine_members():
    return next(g["members"] for g in SUBSTANCE_GROUPS if g["id"] == "fluorine_compounds")


# i sutunundaki BOLUM BASLIKLARI (III-2a, III-2b): uyari metni degildir, uyariya yapistirilmaz; bolum siniridir --
# baslik onceki etiket grubunu kapatir, ardindaki etiketsiz metin kuralin tamamina aittir.
LABEL_HEADER_RE = re.compile(r"(?:Conditions of use|Warnings to be printed on the label|Warnings|Kullanım koşulları|"
                             r"Etikette belirtilecek uyarılar|Uyarılar)\s*:", re.I)


# Ek III sac boyasi uyarilari (v1.8): "To be printed on the label:" / "Aşağıdakiler etikette belirtilmelidir:" bolum
# basligidir, zorunlu metin degil. Ardindaki "The mixing ratio." / "Karışım oranı." ve tirnakli birebir metin AYRI
# label_warning'lerdir. "As from 3 March 2018, to be printed ..." tarihi requirements[].effective_from'a gider.
# TR-III-8 / 8a / 8b basligi noktayla yaziyor ("belirtilmelidir. Karışım oranı."): ayni baslik.
PRINT_HEADER_RE = re.compile(r"^(?:As from (?P<date>\d{1,2} \w+ \d{4}),\s*)?"
                             r"(?:To be printed on the label|Aşağıdakiler etikette belirtilmelidir)\s*[:.]\s*", re.I)
PRINT_HEADER_ANY_RE = re.compile(r"To be printed on the label|Aşağıdakiler etikette belirtilmelidir", re.I)
MIXING_RATIO_RE = re.compile(r"^(?:The mixing ratio|Karışım oranı)\s*\.?", re.I)
MONTHS_EN = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                         "september", "october", "november", "december"], 1)}
QUOTE_PAIRS = {"‘": "’", "“": "”"}


def unquote_block(text):
    """
    Tirnak isaretleri zorunlu metnin SINIRIDIR: acilis metnin basinda, ESI kapanis metnin sonunda (ardindan yalniz
    nokta) ve aradaki tirnaklar dengeliyse ikisi de (acilistan sonraki bosluk dahil) atilir. Aksi halde (tek tarafli,
    karisik tur, blok ortada kapaniyor, ic tirnak eksik) metne DOKUNULMAZ: eksik tirnak tahmin edilmez.
    -> (metin, tirnak_atildi_mi)
    """
    o = text[:1]
    c = QUOTE_PAIRS.get(o)
    if not c or text.count(o) != text.count(c):
        return text, False
    depth = 0
    for i, ch in enumerate(text):
        depth += (ch == o) - (ch == c)
        if depth == 0:
            rest = text[i + 1:].strip(" ")
            if rest not in ("", "."):
                # kapanis turu G4.2: blok metin bitmeden kapaniyor. Kalan kisimda HIC tirnak yoksa (TR-III-9a (a):
                # '“ Saç boyaları ... yaşanmışsa.” Fenilendiaminler (Toluendiaminler) içerir.') dis tirnak cifti
                # bellidir ve atilir; kalan kisimda tirnak varsa (TR-III-203 (c) iki blok) DOKUNULMAZ.
                if any(q in rest for q in "‘’“”\"'"):
                    return text, False
                return (text[1:i].strip() + " " + rest).strip(), True
            return (text[1:i].strip() + text[i + 1:].strip(" ")).strip(), True
    return text, False


def split_print_block(seg):
    """-> None (kalip degil / kaynak artigi) ya da ([(text, source_text, tirnak_atildi_mi)], effective_from)."""
    m = PRINT_HEADER_RE.match(seg)
    if not m:
        return None  # TR-III-8c '“ , Aşağıdakiler ...': baslik basta degil, onceki uyaridan artik -> dokunulmaz
    rest = seg[m.end():].strip()
    if PRINT_HEADER_ANY_RE.search(rest):
        return None  # TR-III-16: baslik iki kez yazilmis (kaynak artigi) -> dokunulmaz
    parts = []
    mr = MIXING_RATIO_RE.match(rest)
    if mr:
        parts.append((mr.group(0).strip(), mr.group(0).strip(), False))
        rest = rest[mr.end():].strip()
    if rest:
        txt, unq = unquote_block(rest)
        parts.append((txt, rest, unq))
    if not parts:
        return None
    eff = None
    if m.group("date"):
        d, mon, y = m.group("date").split()
        eff = f"{int(y):04d}-{MONTHS_EN[mon.lower()]:02d}-{int(d):02d}"
    return parts, eff


def build_label_warnings(i_text):
    reqs = []
    for labels, seg in [x for sec in LABEL_HEADER_RE.split(i_text or "") for x in split_subparts(sec)]:
        seg = re.sub(r"\s+", " ", seg).strip(" ;")
        if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}", seg):
            continue
        sub = {"subparts": labels} if labels else {}
        block = split_print_block(seg)
        if block is not None:
            parts, eff = block
            for txt, src, _ in parts:
                reqs.append({"type": "label_warning", **sub, "text": FOOTNOTE_MARK_RE.sub("", txt),
                             **({"effective_from": eff} if eff else {}), "source_text": src})
            continue
        m = FLUORIDE_LABEL_RE.match(seg)
        if m:
            g = m.groupdict()
            contains = (g["contains"] or g["contains_tr"]).strip()
            exempt = g["exempt"] or f"{g['exempt_tr']} ({g['eg_tr'].strip()})"
            reqs.append({"type": "label_warning", **sub, "text": contains, "source_text": contains})
            reqs.append({"type": "label_warning", **sub, "text": (g["text"] or g["text_tr"]).strip(),
                         "product_types": ["toothpaste"],
                         "concentration_range": {"min_percent": to_float(g["a"] or g["a_tr"]),
                                                 "max_percent": to_float(g["b"] or g["b_tr"]),
                                                 "equivalent_to": "F", "of": "group_total"},
                         "related_entries": fluorine_members(), "exempt_if_labelled_as": exempt.strip(),
                         "source_text": seg[len(contains):].strip(" .")})
            continue
        r = {"type": "label_warning", **sub, "text": FOOTNOTE_MARK_RE.sub("", seg), "source_text": seg}
        for kind, rx in LABEL_CONDITIONS:
            m = rx.match(seg)
            if not m:
                continue
            g = m.groupdict()
            r["text"] = FOOTNOTE_MARK_RE.sub("", (g.get("text") or g.get("text_tr") or "").strip())
            if kind == "designed_for_children":
                v = (g.get("v") or g.get("v_tr")).lower()
                r.update({"product_types": ["leave_on_products"], "children_under_age": AGE_WORDS.get(v) or to_float(v),
                          "children_relation": "designed_for"})
            elif kind == "toothpaste_only":
                r["product_types"] = ["toothpaste"]
            else:
                r["above_percent"] = to_float(g.get("v") or g.get("v_tr"))
            break
        # Tirnak siniri kurali TUM label_warning'lere (baslikli/basliksiz ayrimi yok): EU/TR-III-207 "(a) (b) “ Saç
        # boyaları ...”". Baslik ifadesi iceren metin kaynak artigidir (TR-III-8c '“ , Aşağıdakiler ...'): dokunulmaz.
        if not PRINT_HEADER_ANY_RE.search(r["text"]):
            r["text"] = unquote_block(r["text"])[0]
        reqs.append(r)
    return reqs


# ---------------- kurala uygulama ----------------

def strip_own(rule):
    new = json.loads(json.dumps(rule))
    if "limits" in new:
        kept = [x for x in new["limits"] if "source_text" not in x]
        for x in kept:  # v1.7: kip her calismada kaynak metinden yeniden yazilir
            x.pop("product_form", None)
        if kept:
            new["limits"] = kept
        else:
            new.pop("limits")
    new.pop("requirements", None)
    new.pop("structuring", None)
    new.pop("footnotes", None)
    for k in ("covers_salts", "covers_free_base"):  # v1.3: dipnottan (scope_extension) yeniden uretilir
        (new.get("scope") or {}).pop(k, None)
    return new


SUBSTANCE_GROUPS = json.loads(Path(__file__).resolve().parents[1].joinpath(
    "definitions", "substance_groups.json").read_text(encoding="utf-8"))["groups"]
OWN_ENTRY_GROUP_RE = re.compile(
    r"substances of this entry|cetrimonium chloride and steartrimonium chloride|setrimonyum klorür ve steartrimonyum"
    r"|o-Phenylphenol and Sodium o-Phenylphenate combined", re.I)
GROUP_BASIS_RE = re.compile(r"\(as (?P<eq>[\w ]+?)\)|\((?P<eq_tr>[\wçğıöşü ]+?) olarak\)", re.I)


TEXT_FIXES = json.loads(Path(__file__).resolve().parents[1].joinpath(
    "definitions", "text_fixes.json").read_text(encoding="utf-8"))["fixes"]
# Kimyasal adda satir sonu artigi: "3,4- diklorofenil" -> "3,4-diklorofenil", "2- hydroxypropyl" -> "2-hydroxypropyl".
# Askida tire ("3- and 4-", "2- veya 3-") korunur.
CHEM_HYPHEN_RE = re.compile(r"(?<=[\d′'’)\]])-\s+(?=[A-Za-zÇĞİÖŞÜçğıöşüα-ω(\[\d])(?!(?:and|or|ve|veya|ile)\b)")


def normalize_chem(text, jurisdiction):
    t = CHEM_HYPHEN_RE.sub("-", text)
    for f in TEXT_FIXES:
        if f["jurisdiction"] == jurisdiction:
            t = t.replace(f["wrong"], f["right"])
    return t


def finish_groups(rule, reqs):
    """group_total_max: uyeler (related_entries) ve esas (basis). Grup tanimi definitions/substance_groups.json."""
    own = f"{rule['annex']}-{rule['entry']}"
    for q in reqs:
        if q["type"] != "group_total_max":
            continue
        if "related_entries" not in q:
            grp = next((g for g in SUBSTANCE_GROUPS if re.search(g["match"], q.get("text", ""), re.I)), None)
            if grp:
                q["related_entries"] = list(grp["members"])
                if own not in q["related_entries"]:
                    q["related_entries"].append(own)
                q["basis"], q["equivalent_to"] = grp["basis"], grp["equivalent_to"][rule["jurisdiction"]]
            elif OWN_ENTRY_GROUP_RE.search(q.get("text", "")):
                q["related_entries"] = [own]
        if "basis" not in q:
            m = GROUP_BASIS_RE.search(q.get("text", "") + " " + q.get("source_text", ""))
            eq = m and (m.group("eq") or m.group("eq_tr")).strip()
            if eq and eq.lower() in ("acid", "asit"):
                q["basis"] = "as_acid"
            elif eq:
                q["basis"], q["equivalent_to"] = "as_equivalent", eq
    return reqs


def status(has_text, parsed_any, unparsed_any):
    if not has_text:
        return "not_applicable"
    if unparsed_any:
        return "partial" if parsed_any else "none"
    return "complete"


ANNEX_II_THRESHOLD_EN = re.compile(
    rf"if (?:it|they) contains?\s*(?P<op>>|≥)\s*(?P<v>{NUM})\s*%\s*w\s*/\s*w\s+(?P<what>.+?)\s*(?=\s+or if |$|;)", re.I)  # EU-II-1541: "... benzene or if they contain ..."
ANNEX_II_FORMALDEHYDE_EN = re.compile(
    rf"if the maximum theoretical concentration of releasable formaldehyde, irrespective of the source, in the mixture as "
    rf"placed on the market is\s*(?P<op>>|≥)\s*(?P<v>{NUM})\s*%(?:\s*w\s*/\s*w)?", re.I)
ANNEX_II_THRESHOLD_TR = re.compile(
    rf"%\s*(?P<v>{NUM})\s*[’']?\w*\s*(?P<op>eşit ve fazla|fazla)\s+(?P<what>[^%]+?)(?=\s+veya\s*%|\s+içerirse)", re.I)
ANNEX_II_EXCEPTION = re.compile(
    r"except if the full refining history is known and it can be shown that the substance from which it is produced "
    r"is not a carcinogen"
    r"|tüm rafine edilme geçmişi bilinen ve ürünün üret[i]?l?l?diği madde(?:nin|lerin) karsinojen olmadığının gösterildiği "
    r"durumlar hariç", re.I)
ANNEX_II_FORMALDEHYDE_TR = re.compile(
    rf"salınabilir formaldehitin maksimum teorik konsantrasyonu,? kaynağa bakılmaksızın,? a/a cinsinden\s*%\s*(?P<v>{NUM})"
    rf"\s*[’']?\w*\s*(?P<op>eşit ve fazla|fazla) ise", re.I)
ANNEX_II_COND_HINT = re.compile(r"if (?:it|they)\b|a/a cinsinden|refining history|rafine edilme geçmişi|releasable formaldehyde", re.I)

# --- v2.1 (kapanis turu G1.1): Ek II adindaki KULLANIM AMACI ve ISTISNA kosullari -------------------------------
# Tetikleyiciler: adda bir kullanim/istisna kosulu oldugunu gosteren ifadeler. Her tetikleyici ya asagidaki bir
# taniyicinin eslesme araliginin icinde kalir (yapilandirildi), ya urun tipi kapsamina cevrilmistir (scope; G1.1
# kapsami disi, "sac boyalarinda kullanildiginda"), ya da structuring.unparsed'a yazilir. Ucuncu bir yol yok.
ANNEX_II_TRIGGER = re.compile(
    r"\bwhen used\b|\bexcept\b|\bexception\b|\bother than\b|\bexcluding\b"
    r"|kullanıldığında|hariç|haricindeki|dışında|istisna olmak üzere"
    r"|\bprovided\b|\bshall\b|koşuluyla|olmalıdır", re.I)  # ek kosul cumleleri (II-358, II-360)
# "when used / kullanildiginda" urun tipine indirgenip scope'a yazildiysa (scope != all) G1.1'in konusu degil.
ANNEX_II_SCOPE_TRIGGER = re.compile(r"\bwhen used\b|kullanıldığında", re.I)
ROMAN = r"(?:VI|IV|V|III|II)"
_ANNEX_II_RECOGNIZERS = []  # (regex, kurucu): kurucu(eslesme) -> requirement sozlugu


def _ii(rx, flags=re.I):
    def deco(fn):
        _ANNEX_II_RECOGNIZERS.append((re.compile(rx, flags), fn))
        return fn
    return deco


def _clean(s):
    return re.sub(r"\s+", " ", s).strip(" ,.;")


@_ii(r",?\s*when used as a fragrance ingredient"
     r"|,?\s*koku bileşeni olarak kullanıldığında"
     r"|kullanıldığında\s*\([^)]*\),\s*koku bileşeni")  # TR-II-1133: kaynakta sozcuk sirasi ters
def _fragrance(m):
    return {"type": "prohibited_only_for_purpose", "purpose": "fragrance_ingredient", "source_text": _clean(m.group(0))}


# AB: "with the exception of X under the conditions set out (under|in) entry/reference No N in Annex R"
@_ii(rf"(?:with the exception of|except(?: for)?)\s+(?P<what>[^;]*?)\s*(?:under the conditions (?:set out|laid down)\s+)?"
     rf"(?:provided for\s+)?(?:(?:under|in)\s+)?(?:entry|reference (?:No|number))\s+(?P<no>\d+[a-z]?)\s+(?:in|of)\s+Annex\s+"
     rf"(?P<annex>{ROMAN})\b(?!\s+to\b)")
def _en_entry(m):
    q = {"type": "exception_listed_in_annex", "related_entries": [f"{m.group('annex')}-{m.group('no')}"],
         "source_text": _clean(m.group(0))}
    what = _clean(m.group("what"))
    if what and not re.fullmatch(r"(?:entry|the substances listed|the uses of the sulphate)", what, re.I):
        q["text"] = what
    return q


# AB: "with the exception of those given / the one listed / those special cases included in Annex R"
@_ii(rf"(?:with the exception of|except)\s+(?:those|the one)\s+(?:special cases\s+)?(?:given|listed|included)\s+in\s+"
     rf"Annex\s+(?P<annex>{ROMAN})\b(?!\s+to\b)")
def _en_annex(m):
    return {"type": "exception_listed_in_annex", "annexes": [m.group("annex")], "source_text": _clean(m.group(0))}


# AB: "with the exception of X under the conditions laid down in Annex R" (sira numarasiz)
@_ii(rf"with the exception of (?P<what>[^,;]+?) under the conditions (?:laid down|set out) in Annex (?P<annex>{ROMAN})\b"
     rf"(?!\s+to\b)")
def _en_annex_named(m):
    return {"type": "exception_listed_in_annex", "annexes": [m.group("annex")], "text": _clean(m.group("what")),
            "source_text": _clean(m.group(0))}


# AB: "..., and (of) X (of|prepared from) (the) colouring agents when listed in Annex IV"
@_ii(r",?\s*and (?:of )?(?:the )?(?P<what>(?:(?!Annex|exception)[^;])+?) (?:of|prepared from) (?:the )?colouring agents "
     r"when listed in Annex IV")
def _en_colorants(m):
    return {"type": "exception_listed_in_annex", "annexes": ["IV"], "text": _clean(m.group("what")),
            "source_text": _clean(m.group(0))}


# AB: "with the exception of those specified elsewhere in this list / in this Annex" (Ek II'nin kendisi)
@_ii(r"with the exception of those specified elsewhere in this (?:list|Annex)")
def _en_self(m):
    return {"type": "exception_listed_in_annex", "annexes": ["II"], "source_text": _clean(m.group(0))}


@_ii(r",?\s*except as impurity in (?P<what>[^,;]+)")
def _en_impurity(m):
    return {"type": "exception_as_impurity_in", "text": _clean(m.group("what")), "source_text": _clean(m.group(0))}


@_ii(r"except for normal content in (?:the )?natural essences used|Kullanılan doğal esanslardaki normal içerik hariç"
     r"(?: olmak üzere)?")
def _natural(m):
    return {"type": "exception_natural_essence_content", "source_text": _clean(m.group(0))}


# AB: "X, with the exception of <adi verilen madde>" (adin sonunda; Annex/those/the one icermeyen duz madde adi)
@_ii(r",\s*with the exception of (?P<what>(?!those\b|the one\b)[a-z][a-z \-]+?)\s*$")
def _en_substance(m):
    return {"type": "exception_substance", "text": _clean(m.group("what")), "source_text": _clean(m.group(0))}


# TR: "..., <adi verilen madde> hariç" (adin sonunda, ekten/atiftan bagimsiz duz madde adi)
@_ii(r",\s*(?P<what>(?![^,]*\bEk\b)[a-zçğıöşü][a-zçğıöşü \-]{2,40}?) hariç\s*$")
def _tr_substance(m):
    return {"type": "exception_substance", "text": _clean(m.group("what")), "source_text": _clean(m.group(0))}


@_ii(r",?\s*(?P<what>[^,;]+?)[’'`]?\w*\s+safsızlık olarak bulunduğu durum hariç")
def _tr_impurity(m):
    what = re.sub(r"[’'`]\w*$", "", _clean(m.group("what")))
    return {"type": "exception_as_impurity_in", "text": what, "source_text": _clean(m.group(0))}


# TR: "bu listenin baska bir yerinde belirtilenler disindaki" / "bu EK'te spesifik olarak belirtilen yerler disinda"
@_ii(r",?\s*bu (?:listenin başka bir yerinde belirtilenler dışındaki|EK[’'`]?\w*\s+spesifik olarak belirtilen yerler "
     r"dışında)")
def _tr_self(m):
    return {"type": "exception_listed_in_annex", "annexes": ["II"], "source_text": _clean(m.group(0))}


# TR: Ek/ sira atfi ile istisna; istisna ifadesi atiftan SONRA gelir (Turkce on-ek yapisi). Her "Ek R [N]" atfi bir
# kayit uretir: sira numarasi varsa related_entries, yoksa annexes. Baska yonetmeligin eki ("Yonetmeligin Ek VI'si")
# kozmetik eki degildir: bu taniyici onu atlar (tetikleyici unparsed'a duser).
TR_ANNEX_REF = re.compile(
    rf"(?<!Yönetmeliğin )\bE[Kk]\s+(?P<annex>{ROMAN})(?![IVX])[’'`]?\w*,?(?:\s+(?P<no>\d+[a-z]?)(?=\s*(?:\.|üncü|inci|ıncı|"
    rf"uncu|numaralı|no[’'`]?lu))\s*\S*\s*(?:satır\w*|madde\w*)?)?")
TR_EXCEPTION_END = re.compile(r"hariç(?: olmak üzere)?|dışında|istisna olmak üzere")


def tr_annex_exceptions(name):
    """TR on-ek istisnalari: [(aralik_bas, aralik_son, requirement)]. Atif ile bir sonraki istisna sozcugu arasi."""
    out = []
    if "Yönetmeliğin Ek" in name:
        return out
    for ex in TR_EXCEPTION_END.finditer(name):
        start = max([e for _, e, _ in out] + [0])  # onceki istisnanin bittigi yer
        seg = name[start:ex.end()]
        refs = list(TR_ANNEX_REF.finditer(seg))
        if not refs:
            continue
        s0 = start + refs[0].start()
        grup = []
        for r in refs:
            q = {"type": "exception_listed_in_annex"}
            if r.group("no"):
                q["related_entries"] = [f"{r.group('annex')}-{r.group('no')}"]
            else:
                q["annexes"] = [r.group("annex")]
            q["source_text"] = _clean(name[s0:ex.end()])
            grup.append(q)
        out.append((s0, ex.end(), grup))
    return out


def annex_ii_name_conditions(base):
    """G1.1: (taninan kosullar [requirement], taninmayan tetikleyici parcalari [metin], scope'a gitmis mi).
    Ad ice aktaricinin yazdigi (normallestirilmemis) bicimiyle okunur: source_text kaynak parcasidir (DECISIONS 75)."""
    name = base["substance"]["name"] or ""
    # D1 taniyicilarinin (esik, rafinasyon gecmisi istisnasi) araliklari zaten yapilandirilmis sayilir
    spans = [(m.start(), m.end()) for rx in (ANNEX_II_EXCEPTION, ANNEX_II_THRESHOLD_EN, ANNEX_II_FORMALDEHYDE_EN,
                                              ANNEX_II_FORMALDEHYDE_TR, ANNEX_II_THRESHOLD_TR)
             for m in rx.finditer(name)]
    reqs = []
    for rx, fn in _ANNEX_II_RECOGNIZERS:
        for m in rx.finditer(name):
            if any(m.start() < e and m.end() > s for s, e in spans):
                continue
            spans.append((m.start(), m.end()))
            reqs.append((m.start(), fn(m)))
    for s, e, grup in tr_annex_exceptions(name):
        if not any(s < e0 and e > s0 for s0, e0 in spans):
            reqs += [(s, q) for q in grup]
            spans.append((s, e))
    scoped = (base.get("scope") or {}).get("product_types") not in (["all"], None)
    unparsed = []
    for t in ANNEX_II_TRIGGER.finditer(name):
        if any(s <= t.start() < e for s, e in spans):
            continue
        if scoped and ANNEX_II_SCOPE_TRIGGER.fullmatch(t.group(0)):
            continue
        a = max(0, t.start() - 80)
        unparsed.append(f"ad: …{name[a:t.end() + 120]}…" if a or t.end() + 120 < len(name) else f"ad: {name}")
    reqs = [q for _, q in sorted(reqs, key=lambda x: x[0])]
    # ayni istisna atfi iki kez yazilmasin (birlesik kayit: ayni tip + ayni hedef)
    merged = []
    for q in reqs:
        if q not in merged:
            merged.append(q)
    return merged, unparsed


def enrich_annex_ii(base):
    """D1: Ek II madde adindaki kosullar (safsizlik esigi, rafinasyon gecmisi istisnasi).
    G1.1 (v2.1): kullanim amaci (koku bileseni) ve istisnalar; taninmayan kosul structuring.unparsed'a."""
    name = base["substance"]["name"]
    cond_reqs, cond_unparsed = annex_ii_name_conditions(base)
    if not ANNEX_II_COND_HINT.search(name):
        if not cond_reqs and not cond_unparsed:
            return base, None
        st = {"limits": "not_applicable", "label_warnings": "not_applicable",
              "other_conditions": status(True, bool(cond_reqs), bool(cond_unparsed))}
        if cond_unparsed:
            st["unparsed"] = cond_unparsed
        if cond_reqs:
            base["requirements"] = cond_reqs
        base["structuring"] = st
        return base, st
    reqs, found = [], 0
    for rx in (ANNEX_II_THRESHOLD_EN, ANNEX_II_FORMALDEHYDE_EN):
        for m in rx.finditer(name):
            what = m.groupdict().get("what") or "releasable formaldehyde (theoretical, in the mixture as placed on the market)"
            reqs.append({"type": "prohibited_if_content_above", "text": re.sub(r"\s+", " ", what).strip(" .,"),
                         "value": to_float(m.group("v")), "unit": "%", "inclusive": m.group("op") == "≥",
                         "source_text": m.group(0).strip()})
            found += 1
    for m in ANNEX_II_FORMALDEHYDE_TR.finditer(name):
        reqs.append({"type": "prohibited_if_content_above",
                     "text": "salınabilir formaldehit (teorik, piyasaya sürülen karışımda)",
                     "value": to_float(m.group("v")), "unit": "%",
                     "inclusive": m.group("op").lower().startswith("eşit"), "source_text": m.group(0).strip()})
        found += 1
    if "a/a cinsinden" in name and not ANNEX_II_FORMALDEHYDE_TR.search(name):
        for m in ANNEX_II_THRESHOLD_TR.finditer(name):
            reqs.append({"type": "prohibited_if_content_above", "text": re.sub(r"\s+", " ", m.group("what")).strip(" .,"),
                         "value": to_float(m.group("v")), "unit": "%",
                         "inclusive": m.group("op").lower().startswith("eşit"), "source_text": m.group(0).strip()})
            found += 1
    for m in ANNEX_II_EXCEPTION.finditer(name):
        reqs.append({"type": "exception_known_refining_history_non_carcinogen", "source_text": m.group(0).strip()})
        found += 1
    hints = len(ANNEX_II_COND_HINT.findall(name))
    reqs += cond_reqs
    st = {"limits": "not_applicable", "label_warnings": "not_applicable",
          "other_conditions": "complete" if found and found >= min(hints, 1) else "none"}
    if not found:
        st["unparsed"] = [f"ad: {name[:300]}"]
    if cond_unparsed:
        st["other_conditions"] = "partial" if (found or cond_reqs) else "none"
        st["unparsed"] = st.get("unparsed", []) + cond_unparsed
    if reqs:
        base["requirements"] = reqs
    base["structuring"] = st
    return base, st


FUNCTION_ONLY_RE = re.compile(
    r"^\s*(?:rust inhibitor|anti-?corrosive agent|korozyon önleyici|pas önleyici|pas giderici)\s*$", re.I)


def footnote_dates(text):
    import enrich_dates
    return enrich_dates.footnote_dates(text) or enrich_dates.tr_footnote_dates(text)


def footnote_status(footnotes):
    """v1.9 structuring.footnotes: dipnot yok -> not_applicable; hepsi unstructured -> none; bazisi -> partial;
    hicbiri -> complete (footnotes[].effect'ten)."""
    if not footnotes:
        return "not_applicable"
    un = sum(f.get("effect") == "unstructured" for f in footnotes)
    return "none" if un == len(footnotes) else "partial" if un else "complete"


def merge_footnotes(base, st):
    """Dipnotlari uygular. Islenemeyen dipnot unparsed'a yazilir; sutuna bagliysa (g/h/i) o sutunun boyutu da
    kismi/hic olur; satir duzeyindeyse yalniz structuring.footnotes'a yansir (v1.9)."""
    for dim, msg in FN.apply_footnotes(base, FOOTNOTES, split_subparts, except_types, footnote_dates):
        if st is None:
            continue
        if dim != "footnotes":
            st[dim] = {"complete": "partial", "not_applicable": "none"}.get(st[dim], st[dim])
        st.setdefault("unparsed", []).append(msg)
    if st is not None:
        unparsed = st.pop("unparsed", None)
        st["footnotes"] = footnote_status(base.get("footnotes"))
        if unparsed:
            st["unparsed"] = unparsed
    return st


# Ice aktaricinin "ELLE KONTROL" bayraklari: yapilandirma tamamlandiysa dusurulur (structuring tek dogruluk kaynagi).
FLAG_DIMENSION = (
    (r"sinir degeri yapilandirilmadi \([^)]*\)", "limits", "sinir degeri kismen yapilandirildi (structuring.unparsed)"),
    (r"diger kosul var \((?:h|i)\)", "other_conditions", "diger kosul kismen yapilandirildi (structuring.unparsed)"),
    (r"etiket uyarisi var \(i\)", "label_warnings", "etiket uyarisi kismen yapilandirildi (structuring.unparsed)"),
)


def clean_notes(base, st):
    notes = base.get("notes") or ""
    m = re.search(r"\s*ELLE KONTROL: (.*?)\.?$", notes)
    if not m or not st:
        return
    unmapped = any(l.get("applies_to") == "unmapped_scope" for l in base.get("limits", []))         or "unmapped_scope" in base.get("scope", {}).get("product_types", [])
    kept = []
    for item in re.split(r";\s*", m.group(1)):
        out = item
        for rx, dim, partial in FLAG_DIMENSION:
            if re.fullmatch(rx, item):
                out = None if st[dim] in ("complete", "not_applicable") else (partial if st[dim] == "partial" else item)
        # v2.2: f sutunu bayragi structuring.scope'a gore (eskiden limits'e bakiliyordu; f'in boyutu artik scope)
        if (item == "urun tipi kosulu var (f)" or item.startswith("kategori hem izinli hem haric")) and not unmapped \
                and st.get("scope", st["limits"]) in ("complete", "not_applicable"):
            out = None
        if out:
            kept.append(out)
    base["notes"] = notes[:m.start()] + (" ELLE KONTROL: " + "; ".join(kept) + "." if kept else "")


CHEM_TEXT_TYPES = ("max_impurity_content", "free_from", "prohibited_if_content_above")


def normalize_texts(base):
    """Yapilandirilmis ad/metin alanlarinda satir sonu artiklari (kaynak alanlari aynen kalir)."""
    jur = base.get("jurisdiction", "")
    if base.get("substance", {}).get("name"):
        base["substance"]["name"] = normalize_chem(base["substance"]["name"], jur)
    for q in base.get("requirements", []):
        if q["type"] in CHEM_TEXT_TYPES and q.get("text"):
            q["text"] = normalize_chem(q["text"], jur)
    return base


def assign_limit_forms(base):
    """
    v1.7 limits[].product_form: kip, sinirin alt bent metninden (product_text; alt bentsiz kuralda f'in tamami).
    Bendin tamamina bagli kip ("(c) deodorants, not in form of spray") bentteki her sinira; listedeki tek tipe bagli
    kip (V-25 "Deodorants (non-spray)") yalniz o tipin sinirina. "spray and non-spray" -> kip yazilmaz.
    scope.product_form ile ayni kip tekrar yazilmaz (kural duzeyi zaten kapsiyor).
    """
    import scope_parser as SP
    raw = base.get("raw_columns") or {}
    f = raw.get("product_type_body_parts", "")
    labelled = any(labels for labels, _ in split_subparts(f))
    rule_form = base.get("scope", {}).get("product_form")
    for lim in base.get("limits", []):
        seg = lim.get("product_text") or ("" if labelled else f)
        if not seg:
            continue
        target = set(lim.get("applies_to_all_of") or [lim.get("applies_to")])
        for tags, form in PF.item_bindings(seg, SP._split, SP._categories):
            if (tags is None or target & set(tags)) and form != rule_form:
                lim["product_form"] = form


# g sutunu = "Maximum concentration in ready for use preparation" olan ekler (Ek IV'te bu baslik h sutunundadir)
G_IS_MAX_CONCENTRATION = ("III", "V", "VI")


def assign_operators(base, st):
    """
    H4 (sema v1.0): value'lu her requirement'a kaynak parcasindan esitsizlik yonu (operator) yazilir.
    Tip adi kategoridir, yon veridir: max_peroxide_value + "less than" -> "<" (tip adi degistirilmez).
    Yon taninmazsa operator YAZILMAZ: needs_review=true, ilgili boyut kismi, parca structuring.unparsed'a (tahmin yok).

    v1.1 operator_source: "condition_text" = yon kosul metnindeki acik ifadeden. "column_g_header" = deger Ek III/V/VI
    g sutunundan geliyor, kendi metninde HIC yon ifadesi yok ve sutunun mevzuattaki basligi "Maximum concentration in
    ready for use preparation" / "Kullanima hazir urunlerdeki maksimum konsantrasyon" -> "<=" (transkripsiyon; limits.
    max_percent ayni kabulle yazilir). Metinde CELISEN yonler varsa baslik kullanilmaz: needs_review.
    """
    raw = base.get("raw_columns") or {}
    out = []
    for q in base.get("requirements", []):
        if "value" not in q:
            out.append(q)
            continue
        src_text = q.get("source_text", "")
        if "value_max" in q:
            op = comparison_operator(src_text, True, q["value"])
            source = "condition_text" if op else None
        else:
            ops = direction_ops(src_text, q["value"])
            op = next(iter(ops)) if len(ops) == 1 and "between" not in ops else None
            source = "condition_text" if op else None
            if not ops and base.get("annex") in G_IS_MAX_CONCENTRATION and src_text \
                    and src_text in raw.get("max_concentration", ""):
                op, source = "<=", "column_g_header"
        q = {k: v for k, v in q.items() if k not in ("operator", "operator_source", "needs_review")}
        pos = list(q).index("value_max" if "value_max" in q else "value") + 1
        items = list(q.items())
        extra = [("operator", op), ("operator_source", source)] if op else [("needs_review", True)]
        q = dict(items[:pos] + extra + items[pos:])
        if not op and st is not None:
            src = q.get("source_text", "")
            dim = ("limits" if src and src in raw.get("max_concentration", "")
                   else "label_warnings" if q["type"] == "label_warning" or (src and src in raw.get("label_warnings", ""))
                   else "other_conditions")
            st[dim] = {"complete": "partial", "not_applicable": "none"}.get(st[dim], st[dim])
            st.setdefault("unparsed", []).append(f"esitsizlik yonu taninmadi ({q['type']}): {src[:200]}")
        out.append(q)
    if out:
        base["requirements"] = out


# ---------------- G3.1: max_impurity_content olcum tabani (requirements[].concentration_in, sema v2.3) ----------------
PURITY_HEAD_RE = re.compile(r"purity criteri\w*|impurity profile|saflık kriter\w*|safsızlık profili", re.I)
EXTRACT_RE = re.compile(r"in the extract/oil|in the extract|ekstredeki/yağdaki|ekstredeki", re.I)
COLOURANT_RE = re.compile(r"in the colouring agent|boya maddesindeki", re.I)
IMPURITY_IN_RE = re.compile(r"(?i:impurity) (?:of [^,;]+? )?in (?P<x>[A-Z][\w\- ]+?)(?=\s+(?:for|must|should|is|shall)\b|[.,;]|$)"
                            r"|(?:^|[\s,:])(?P<x_tr>[A-ZÇĞİÖŞÜ][\wçğıöşü\- ]*?)(?:[’'`]\w+)?\s+içindeki\b")


def _translit(s):
    """INCI/Ingilizce yazim -> Turkce okunus karsilastirmasi icin (Ethoxydiglycol ~ Etoksidiglikol)."""
    s = re.sub(r"[^a-zçğıöşü]", "", (s or "").casefold())
    for a, b in (("th", "t"), ("ph", "f"), ("x", "ks"), ("y", "i"), ("c", "k"), ("ı", "i"), ("ü", "u"), ("ö", "o"),
                 ("ş", "s"), ("ç", "c"), ("ğ", "g"), ("q", "k"), ("w", "v")):
        s = s.replace(a, b)
    return s


def _own_substance(base, x):
    """x kaydin kendi maddesi mi (INCI, ad ya da adin parantezli kisaltmasi; Turkce yazim da)?"""
    sub = base.get("substance") or {}
    names = list(sub.get("inci") or []) + [sub.get("name") or ""]
    names += re.findall(r"\(([A-Z][A-Za-z0-9]{2,})\)", " ".join(names))
    xt = _translit(x)
    return bool(xt) and any(xt == _translit(n) or (len(xt) >= 4 and xt in _translit(n)) for n in names if n)


def impurity_base(base, q, raw):
    """max_impurity_content'in olculdugu taban, YALNIZ kaynak metinden: (deger | None, gerekce)."""
    src = q.get("source_text") or ""
    cell = next((raw.get(k, "") for k in ("other", "max_concentration", "label_warnings")
                 if src and src[:25] in (raw.get(k) or "")), "")
    head = cell[:cell.find(src[:25])] if cell and src[:25] in cell else ""
    if PURITY_HEAD_RE.search(head) or PURITY_HEAD_RE.search(src):
        return "substance", "maddenin saflik olcutu ('Purity criteria' / 'impurity profile')"
    if EXTRACT_RE.search(src):
        return "raw_material", "'in the extract/oil' (hammadde)"
    if COLOURANT_RE.search(src):
        return "substance", "'in the colouring agent' (boyar maddenin kendisi)"
    m = IMPURITY_IN_RE.search(src)
    if m:
        x = (m.group("x") or m.group("x_tr") or "").strip()
        if _own_substance(base, x):
            return "substance", f"'impurity in {x}': kaydin kendi maddesi"
    return None, "kaynak metinde taban yazmiyor ya da uc degerden birine birebir uymuyor"


def assign_impurity_bases(base, st):
    """G3.1: her max_impurity_content'e concentration_in; okunamazsa alan yazilmaz, boyut kismi, parca unparsed'da."""
    raw = base.get("raw_columns") or {}
    for q in base.get("requirements") or []:
        if q["type"] != "max_impurity_content":
            continue
        val, _ = impurity_base(base, q, raw)
        q.pop("concentration_in", None)
        if val:
            items = list(q.items())
            pos = next((i + 1 for i, (k, _) in enumerate(items) if k == "unit"), len(items))
            q.clear()
            q.update(dict(items[:pos] + [("concentration_in", val)] + items[pos:]))
        elif st is not None:
            src = q.get("source_text", "")
            dim = "limits" if src and src in raw.get("max_concentration", "") else "other_conditions"
            st[dim] = {"complete": "partial", "not_applicable": "none"}.get(st[dim], st[dim])
            rest = st.pop("unparsed", None) or []
            rest.append(f"safsizlik esiginin olculdugu taban okunamadi (max_impurity_content): {src[:200]}")
            st["unparsed"] = rest


# Elle modellenmis korunan pilotlar (docs/import-reports/protected-pilots-lag.md, 2026-12-07): otomatik kosul
# yapilandirmasi uygulanmaz; structuring pilot_structuring ile mekanik hesaplanir (G2.3).
MANUAL_PILOTS = {"EU-III-328", "TR-III-328", "EU-III-376", "EU-IV-49", "TR-IV-49", "EU-V-12", "TR-V-12", "EU-V-3",
                 "TR-V-3", "EU-VI-27a", "TR-VI-27a"}


def add_scope_dimension(st, scope_result):
    """structuring.scope'u ekler; unparsed her zaman son anahtar kalir."""
    val, un = scope_result
    rest = st.pop("unparsed", None) or []
    st["scope"] = val
    rest += [u for u in un if u not in rest]
    if rest:
        st["unparsed"] = rest


def scope_status(base):
    """
    v2.2 (kapanis turu G2.2) structuring.scope: urun tipi sutununun (raw_columns.product_type_body_parts; Ek III/V/VI
    f, Ek IV g) kapsama cevrilme durumu. f bos -> not_applicable; f'in eslenmeyen parcasi yok -> complete; bir kismi
    eslenmemis (scope'ta ya da bir alt bent siniri hedefinde unmapped_scope) -> partial; hicbir urun tipine
    eslenmemis -> none. Eslenemeyen parca structuring.unparsed'a "f: ..." olarak yazilir. -> (deger, unparsed)
    """
    import scope_parser as SP
    f = ((base.get("raw_columns") or {}).get("product_type_body_parts") or "").strip()
    if not f:
        return "not_applicable", []
    pts = (base.get("scope") or {}).get("product_types") or []
    un = []
    if "unmapped_scope" in pts:
        bents = SP._unmapped_bents(f)
        un += [f"f: {b}" for b in bents] or [f"f: {f[:300]}"]
    lims = base.get("limits") or []
    for lim in lims:
        if lim.get("applies_to") == "unmapped_scope":
            msg = f"f: ({lim.get('subpart')}) {lim.get('product_text')}" if lim.get("subpart") else \
                f"f: {lim.get('product_text') or f[:300]}"
            if msg not in un and not any(msg[3:] in u for u in un):
                un.append(msg)
    if not un:
        return "complete", []
    mapped = any(p != "unmapped_scope" for p in pts) or any(
        (lim.get("applies_to") not in (None, "unmapped_scope")) or lim.get("applies_to_all_of") for lim in lims)
    return ("partial" if mapped else "none"), un


# ---------------- G2.3: korunan pilotlarin structuring'i (mekanik karsilastirma, elle yazilmaz) -----------------
NUM_TOKEN_RE = re.compile(rf"({NUM})\s*(?:%|ppm|mg/kg|μg/kg|kDa)|%\s*({NUM})")
PILOT_FN_MARK_RE = re.compile(r"(?<![\w(])\(\s*(\d{1,2})\s*\)")


def _norm_txt(t):
    t = PILOT_FN_MARK_RE.sub(" ", t or "")
    return re.sub(r"[\W_]+", " ", t.casefold()).strip()


def _pilot_numbers(rule):
    nums = set()

    def walk(o, key=None):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in ("raw_columns", "source", "verification", "dates", "substance"):
                    walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            nums.add(round(float(o), 6))
    walk(rule)
    return nums


def _pilot_tags(rule):
    tags = set((rule.get("scope") or {}).get("excluded_product_types") or [])
    for c in rule.get("conditions") or []:
        tags |= set(c.get("excluded_product_types") or []) | set(c.get("exception_product_types") or [])
        if "children_under_3" in (c.get("excluded_user_groups") or []):
            tags.add("children_under_3_products")
    for q in rule.get("requirements") or []:
        tags |= set(q.get("product_types") or []) | set(q.get("except_product_types") or [])
    return tags


def pilot_structuring(rule):
    """
    Korunan (elle modellenmis) pilotun structuring'i, pilotun KENDI yapilandirilmis alanlari ile kaynak sutunlarinin
    mekanik karsilastirmasindan (deger elle yazilmaz; sema v2.2 geregi defterli eklenir, rule_protection):
      limits (g) / other_conditions (h): sutundaki her sayisal deger pilotun yapilandirilmis alanlarinda var; h'deki
        her yasak cumlesinin urun tipi etiketleri (scope_parser) pilot kosullarinda var; unrepresentable_conditions bos.
      label_warnings (i): otomatik etiket ayristiricisinin cikardigi her uyari metni pilot uyarilarinda var.
      footnotes: kaynak hucrede dipnot isareti var ama footnotes[] yok -> none (dipnot islenmemis).
      scope: scope_status.
    Saglanmayan boyut partial (bir kismi yapilandirilmis) ya da none; nedeni unparsed'a.
    """
    import scope_parser as SP
    raw = rule.get("raw_columns") or {}
    nums = _pilot_numbers(rule)
    st, un = {}, []
    unrep = bool(rule.get("unrepresentable_conditions"))
    for dim, col in (("limits", "max_concentration"), ("other_conditions", "other"), ("label_warnings", "label_warnings")):
        text = raw.get(col, "") or ""
        if not text.strip():
            st[dim] = "not_applicable"
            continue
        clean = PILOT_FN_MARK_RE.sub(" ", text)
        missing = [m.group(1) or m.group(2) for m in NUM_TOKEN_RE.finditer(clean)
                   if round(to_float(m.group(1) or m.group(2)), 6) not in nums]
        if dim == "other_conditions":
            have = _pilot_tags(rule)
            for sent in re.split(r"(?<=\.)\s+", clean):
                _, excl = SP._split(sent)
                want = set(SP._excluded_tags(excl))
                m = re.search(r"except for (\w+)|(\w+) hariç", sent, re.I)
                if m:
                    want |= set(SP._categories(m.group(1) or m.group(2)))
                if want - have:
                    missing.append(sent.strip()[:120])
            if unrep:
                missing.append("unrepresentable_conditions dolu")
        if dim == "label_warnings":
            have = [_norm_txt(w.get("text") if isinstance(w, dict) else w) for w in rule.get("warnings") or []]
            have += [_norm_txt(q.get("text")) for q in rule.get("requirements") or [] if q.get("type") == "label_warning"]
            for q in build_label_warnings(text):
                # ayni uyari farkli dipnot isaretleriyle art arda yazilmis olabilir (V-3 "( 12 ) ... ( 2 )"):
                # dipnot isaretlerinden bolunen her parca ayri karsilastirilir
                for part in PILOT_FN_MARK_RE.split(q.get("source_text") or q.get("text") or ""):
                    n = _norm_txt(part)
                    if n and not n.isdigit() and n not in have:
                        missing.append(part.strip()[:120])
        structured = bool(rule.get("limits")) if dim == "limits" else bool(
            rule.get("conditions") or rule.get("requirements") or rule.get("label_requirement")) \
            if dim == "other_conditions" else bool(rule.get("warnings") or rule.get("label_requirement"))
        if not missing and structured:
            st[dim] = "complete"
        else:
            st[dim] = "partial" if structured else "none"
            un += [f"pilot {col}: elle modellenmis alanlarda bulunamadi: {x}" for x in missing] or \
                [f"pilot {col}: yapilandirilmis alan yok"]
    marks = sorted({m.group(1) for c in ("max_concentration", "other", "label_warnings")
                    for m in PILOT_FN_MARK_RE.finditer(raw.get(c, "") or "")}, key=int)
    if rule.get("footnotes"):
        st["footnotes"] = footnote_status(rule["footnotes"])
    elif marks:
        st["footnotes"] = "none"
        un += [f"pilot: dipnot ({n}) kaynakta isaretli, kayitta islenmemis (footnotes[] yok)" for n in marks]
    else:
        st["footnotes"] = "not_applicable"
    sc, sc_un = scope_status(rule)
    st["scope"] = sc
    un += sc_un
    if un:
        st["unparsed"] = un
    return st


def enrich(rule):
    base, st = enrich_core(rule)
    set_nano_scope(base)  # v1.2: TUM kurallar (Ek II dahil); deger preamble.json'daki nano hukmunden
    return normalize_texts(base), st


def enrich_core(rule):
    base = strip_own(rule)
    raw = base.get("raw_columns") or {}
    if base["annex"] == "II":
        base, st = enrich_annex_ii(base)
        merge_footnotes(base, st)
        assign_operators(base, st)
        if st is not None:
            add_scope_dimension(st, ("not_applicable", []))  # v2.2: Ek II'de urun tipi sutunu yok
        return base, st
    if rule.get("rule_id") in MANUAL_PILOTS and "status" in rule and protection_reason(rule):
        # v2.2 (kapanis turu G2.3): structuring pilotun kendi alanlarinin kaynak sutunlariyla MEKANIK
        # karsilastirmasindan (pilot_structuring); sema geregi eklenir (rule_protection SCHEMA_REQUIRED_ADDITIONS,
        # defterli). Pilotun baska hicbir alani degismez.
        out = json.loads(json.dumps(rule))
        out["structuring"] = pilot_structuring(rule)
        return out, out["structuring"]
    if "status" in rule and protection_reason(rule) and "structuring" not in rule:
        # Elle modellenmis pilot kural (kosullar elle: conditions/warnings ...; hic otomatik yapilandirilmamis).
        # v1.4'te raw_columns kaynaktan eklendi; otomatik yapilandirma uygulanmaz (onceki davranis korunur).
        # ("status" sarti: status'suz sentetik kayitlar korunan sayilmaz.)
        # v1.6: kayit OLDUGU GIBI doner (strip_own'suz): elle yazilan requirements (or. V-12 grup toplami) silinmez.
        # structuring isteğe bagli alan oldugu icin korunan pilota YAZILMAZ (koruma kapisi engellerdi); geri kalan
        # pilotlar docs/import-reports/protected-pilots-lag.md'de listeli.
        return json.loads(json.dumps(rule)), None
    if not any(raw.get(k) for k in ("max_concentration", "other", "label_warnings")):
        # Tekduzelik: her Ek III-VI kaydinda structuring bulunur (motor "structuring var mi?" diye sormaz). Kosul sutunu
        # yoksa uc boyut not_applicable; dipnot boyutu footnotes[]'ten (Ek IV 194 kayit, hepsi not_applicable).
        st = {"limits": "not_applicable", "other_conditions": "not_applicable", "label_warnings": "not_applicable"}
        merge_footnotes(base, st)
        add_scope_dimension(st, scope_status(base))
        base["structuring"] = st
        clean_notes(base, st)
        return base, st
    fmap = subpart_map(raw.get("product_type_body_parts", ""))
    owned_limits = bool(base.get("limits"))  # ice aktarici / elle: dokunma
    unparsed = []
    # G1.2 (ii): ayristirici kaynak satir yapisindan etiketlenmis metni okur (raw_columns degismez)
    praw = dict(raw, **(row_labeled_raw(base) or {}))

    limits_g, un_g, reqs_g = ([], [], []) if owned_limits else build_limits(base, praw)
    reqs_h, limits_h, un_h, consumed_h = build_requirements_h(base, praw.get("other", ""), fmap)
    reqs_nomax = []
    if limits_g and not owned_limits:
        # G1.2 (i): g'de degeri olmayan bentler kaybolmaz (no_maximum); islev bendinin amaci requirements'a.
        # h'den gelen sinirlar (or. karistirma sonrasi azami) da o bendin karsiligidir.
        nomax, reqs_nomax = no_max_limits(base, fmap, praw.get("max_concentration", ""), limits_g + limits_h)
        limits_g += nomax
    reqs_i = build_label_warnings(praw.get("label_warnings", ""))
    if owned_limits:
        limits_h = [l for l in limits_h if not any(
            o.get("concentration_in") == "after_mixing_oxidative" for o in base["limits"])]
        un_g = []
    unparsed = un_g + un_h

    new_limits = (base.get("limits") or []) + limits_g + limits_h
    if new_limits:
        base["limits"] = new_limits
        assign_limit_forms(base)
    reqs = reqs_g + reqs_nomax + reqs_h + reqs_i
    f_txt = raw.get("product_type_body_parts", "")
    if FUNCTION_ONLY_RE.match(f_txt):  # EU-III-17 "Rust inhibitor": urun degil kullanim amaci
        reqs.insert(0, {"type": "permitted_use_purpose", "text": f_txt.strip(), "source_text": f_txt.strip()})
    finish_groups(base, reqs)
    if reqs:
        base["requirements"] = reqs
    st = {
        "limits": status(bool(raw.get("max_concentration")), owned_limits or bool(limits_g), bool(un_g)),
        "other_conditions": status(bool(raw.get("other")), bool(reqs_h or limits_h or consumed_h), bool(un_h)),
        "label_warnings": status(bool(raw.get("label_warnings")), bool(reqs_i), False),
    }
    # v2.2 (G2.2): urun tipi eslenemeyen alt bent (applies_to=unmapped_scope) artik limits boyutunu DUSURMEZ
    # (g degeri ayristirildi); f sutununun boyutu structuring.scope'tur.
    if unparsed:
        st["unparsed"] = unparsed
    merge_footnotes(base, st)
    assign_operators(base, st)  # dipnot requirement'lari da dahil; notlar structuring'e gore temizlenmeden ONCE
    assign_impurity_bases(base, st)  # v2.3 (G3.1)
    add_scope_dimension(st, scope_status(base))
    base["structuring"] = st
    clean_notes(base, st)
    return base, st


def insert_object_keys(text, obj, items):
    """Elle bicimli dosyada '"obj": {...}' nesnesinin SONUNA anahtarlari metin icinde ekler (nanomaterial.
    insert_scope_keys ile ayni yontem); baska satira dokunmaz. Nesne yoksa ya da anahtar zaten varsa None."""
    m = re.search(rf'"{obj}"\s*:\s*\{{', text)
    if not m:
        return None
    depth, i, in_str = 1, m.end(), False
    while i < len(text) and depth:
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    if depth:
        return None
    close = i - 1
    body = text[m.end():close]
    if any(f'"{k}"' in body for k in items):
        return None
    last = m.end() + len(body.rstrip())
    vals = [f'"{k}": {json.dumps(v, ensure_ascii=False)}' for k, v in items.items()]
    if "\n" in body:
        line_start = text.rfind("\n", 0, last) + 1
        indent = re.match(r"[ \t]*", text[line_start:]).group(0)
        ins = "".join(f",\n{indent}{v}" for v in vals)
    else:
        ins = "".join(f", {v}" for v in vals)
    return text[:last] + ins + text[last:]


def insert_top_key(text, key, value):
    """Elle bicimli dosyada ust duzey anahtari 'verification'dan once (yoksa kapanis '}'tan once) metin icinde ekler;
    baska hicbir satira dokunmaz. Anahtar zaten varsa None."""
    if f'"{key}"' in text:
        return None
    block = json.dumps(value, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    anchor = ',\n  "verification": '
    if anchor in text:
        i = text.index(anchor)
        return text[:i] + f',\n  "{key}": {block}' + text[i:]
    j = text.rstrip().rfind("}")
    head = text[:j].rstrip()
    return head + f',\n  "{key}": {block}\n' + text[j:]


def order_keys(rule):
    """Alanlari sabit sirada yazar (raw_columns'tan sonra limits/requirements/structuring)."""
    order = ["rule_id", "jurisdiction", "annex", "entry", "rule_type", "substance", "scope", "raw_columns",
             "limits", "requirements", "structuring"]
    out = {k: rule[k] for k in order if k in rule}
    out.update({k: v for k, v in rule.items() if k not in out})
    if "verification" in out:  # kapanis turu: verification daima SON anahtar (kutuphane_yaz metin duzeyinde yazar)
        out["verification"] = out.pop("verification")
    return out


def main():
    global FOOTNOTES
    import enrich_dates
    tr_rules = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path("rules/tr").glob("*.json"))]
    FOOTNOTES = FN.FootnoteIndex(enrich_dates.consolidated_footnotes(), FN.load_tr_notes(), tr_rules)
    counts = {"limits": Counter(), "other_conditions": Counter(), "label_warnings": Counter(), "footnotes": Counter()}
    req_types, manual, written = Counter(), [], 0
    unparsed_examples = []
    guard = Guard("enrich_conditions.py")  # korunan dosyaya yalniz sema geregi eklemeler, kayitli
    for path in sorted(Path("rules").glob("*/*.json")):
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        new, st = enrich(rule)
        if st:
            for k in counts:
                counts[k][st[k]] += 1
            for r in new.get("requirements", []):
                req_types[r["type"]] += 1
            for u in st.get("unparsed", []):
                unparsed_examples.append((rule["rule_id"], u))
        new = order_keys(new)
        if new == rule:
            continue
        canonical = json.dumps(rule, ensure_ascii=False, indent=2) + "\n" == text
        if not canonical:
            # v1.2: elle bicimli dosyada TEK degisiklik nano kapsam alanlarinin eklenmesiyse metin icinde eklenir
            # (bicim korunur); sonuc beklenen sozlukle birebir ayni degilse yazilmaz.
            over, add = diff_paths(json.loads(text), new)
            if not over and add and all(p.startswith("structuring.") and p.count(".") == 1 for p, _ in add):
                # v2.2 (G2.2): elle bicimli korunan dosyanin structuring nesnesine yeni boyut (scope) metin icinde
                patched = insert_object_keys(text, "structuring", {p.split(".", 1)[1]: v for p, v in add})
                if patched and json.loads(patched) == new and guard.write(path, json.loads(text), new, patched):
                    written += 1
                    continue
            if not over and add and all(p == "structuring" for p, _ in add):
                # v2.2 (G2.3): elle bicimli pilota structuring blogu metin icinde eklenir (bicim korunur)
                patched = insert_top_key(text, "structuring", new["structuring"])
                if patched and json.loads(patched) == new and guard.write(path, json.loads(text), new, patched):
                    written += 1
                    continue
            if not over and add and all(p.startswith("scope.nanomaterial_") for p, _ in add):
                patched = insert_scope_keys(text, new["scope"]["nanomaterial_covered"],
                                            new["scope"]["nanomaterial_basis"])
                if patched and json.loads(patched) == new and guard.write(path, json.loads(text), new, patched):
                    written += 1
                    continue
            manual.append(rule["rule_id"])
            continue
        if guard.write(path, json.loads(text), new, json.dumps(new, ensure_ascii=False, indent=2) + "\n"):
            written += 1
    guard.finish()

    lines = ["# Koşul yapılandırma raporu (Ek III–VI)", "",
             "Üreten: `scripts/enrich_conditions.py`. Her kuralın `structuring` alanı ayrıntıyı verir.", "",
             "| Sütun | tam | kısmi | hiç | uygulanamaz |", "|---|---|---|---|---|"]
    names = {"limits": "Maks. konsantrasyon (g)", "other_conditions": "Diğer koşullar (h)",
             "label_warnings": "Etiket uyarıları (i)", "footnotes": "Satır dipnotları"}
    for k, c in counts.items():
        lines.append(f"| {names[k]} | {c['complete']} | {c['partial']} | {c['none']} | {c['not_applicable']} |")
    lines += ["", "## Üretilen koşul tipleri", ""] + [f"- {t}: {n}" for t, n in req_types.most_common()]
    lines += ["", "## Elle biçimlendirilmiş dosyalar (yazılmadı)", ""] + ([f"- {r}" for r in manual] or ["Yok."])
    lines += ["", "## Ayrıştırılamayan parçalar (elle yapılandırılacak)", ""]
    lines += [f"- {r}: {u[:300]}" for r, u in unparsed_examples] or ["Yok."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = ", ".join(f"{k}: tam {c['complete']} kismi {c['partial']} hic {c['none']}" for k, c in counts.items())
    print(f"kosullar: {summary}; elle bicimli {len(manual)}; degisen {written} -> {REPORT}")


if __name__ == "__main__":
    sys.exit(main())
