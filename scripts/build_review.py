"""
Elle dogrulama icin tabakali, tekrarlanabilir bir ornek secer ve review/review.html kontrol sayfasini uretir.

Her kural icin bir kart:
- Sol: kaynak satiri KAYNAKTAN YENIDEN OKUNARAK (AB: konsolide HTML; TR: Word, otomatik numaralar dahil).
  Yeniden okunan metin source.verbatim'den farkliysa "kaynak okuma farki" uyarisi gosterilir.
- Sag: JSON'daki her alan sade Turkce cumlelerle (kimlik, components, kapsam, limits, requirements,
  elle eklenen alanlar, tarihler, structuring). Gosterilmeyen alan veya bilinmeyen kosul tipi varsa betik HATA verir.
- 6 maddelik kontrol listesi (✓ / ✗ / not); isaretler tarayicida saklanir, "Sonuclari indir" ile
  review/review-results.json alinir. Sonra:  py scripts/apply_review.py review/review-results.json

Calistirma:  py scripts/build_review.py
"""
import html
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from enrich_components import eu_grid, tr_grid

RULES = Path("rules")
OUT_DIR = Path("review")
SEED = 20261204  # 2. bagimsiz dogrulama turu (1. tur: 2026); QUOTAS 1. turla ayni

# (yetki, ek) -> ornek sayisi
QUOTAS = {("EU", "II"): 10, ("TR", "II"): 10, ("EU", "III"): 15, ("TR", "III"): 15,
          ("EU", "IV"): 4, ("TR", "IV"): 4, ("EU", "V"): 4, ("TR", "V"): 4, ("EU", "VI"): 4, ("TR", "VI"): 4}
N_PARTIAL = 5
# Onceki turlarda duzeltilen kurallar (regresyon) ve elle eklenmis alan tasiyan kurallar (gosterim kapsami)
FORCED = {
    "duzeltilmis": ["TR-III-44", "EU-III-157", "TR-III-306", "TR-III-298", "EU-V-23"],
    "elle_alanli": ["EU-V-12a", "EU-III-328", "EU-V-56", "EU-IV-49"],
}

CHECKS = [("kimlik", "Kimlik (ad, INCI, CAS, EC)"), ("kapsam", "Kapsam (izinli / hariç ürünler)"),
          ("sinir", "Sınırlar (değer, alt bent, ürün)"), ("kosul", "Diğer koşullar"),
          ("uyari", "Etiket uyarıları"), ("tarih", "Tarih ve değişiklik tüzüğü")]

META_KEYS = {"rule_id", "jurisdiction", "annex", "entry", "rule_type", "status", "verified_by", "verified_date",
             "raw_columns", "eu_counterpart", "tr_counterpart", "source", "notes"}
RENDERED_KEYS = {"substance", "scope", "limits", "requirements", "structuring", "dates", "warnings",
                 "label_requirement", "conditions", "exceptions", "unrepresentable_conditions", "related_rules",
                 "footnotes"}
SUBSTANCE_KEYS = {"name", "inci", "cas", "ec", "components", "is_group", "matching", "form", "colour_index", "colour",
                  "cas_ec_pairing"}

PT = {
    "all": "tüm kozmetik ürünler", "other_products": "diğer ürünler (öteki bentler dışında)",
    "body_lotion": "vücut losyonu",
    "mucous_membrane_products": "mukoz membran ürünleri", "oral_products": "ağız bakım ürünleri",
    "toothpaste_children": "çocuk diş macunu", "shampoo": "şampuan",
    "hair_lotion": "saç losyonu", "face_cream": "yüz kremi",
    "hair_dye_products": "saç boyası ürünleri",
    "oxidative_hair_dye_products": "okside edici saç boyaları",
    "non_oxidative_hair_dye_products": "okside edici olmayan saç boyaları",
    "eyelash_dye_products": "kirpik boyası ürünleri", "rinse_off_products": "durulanan ürünler",
    "eye_products": "göz ürünleri", "leave_on_products": "durulanmayan ürünler",
    "inhalation_exposure_products": "sprey/solunumla maruziyet ürünleri", "nail_products": "tırnak ürünleri",
    "hair_products": "saç ürünleri", "face_products": "yüz ürünleri", "body_products": "vücut ürünleri",
    "hand_products": "el ürünleri", "foot_products": "ayak ürünleri", "lip_products": "dudak ürünleri",
    "deodorants_antiperspirants": "deodorant/terleme önleyiciler", "sunscreen_products": "güneş koruma ürünleri",
    "children_under_3_products": "3 yaş altı çocuk ürünleri", "unmapped_scope": "EŞLEŞTİRİLEMEDİ (elle bakılacak)",
    "mouthwash": "ağız gargarası", "soap": "sabun", "antidandruff_shampoo": "kepek önleyici şampuan",
    "fine_fragrance": "parfüm (fine fragrance)", "eau_de_toilette": "eau de toilette", "fragrance_cream": "parfümlü krem",
    "self_tanning_products": "otobronzan ürünler",
    "toothpaste": "diş macunu", "bath_shower_products": "banyo ürünleri/duş jelleri", "body_cream": "vücut kremi",
}
CONC_IN = {"ready_for_use_preparation": "kullanıma hazır üründe", "finished_product": "bitmiş üründe",
           "after_mixing_oxidative": "oksidatif karıştırma sonrası saça/kirpiğe uygulanan",
           "after_mixing_for_use": "kullanım için karıştırıldıktan sonra"}
# Kartta gosterilen alt alanlar; burada olmayan bir alan kurala eklenirse check_coverage durdurur
LIMIT_FIELDS = {"applies_to", "applies_to_all_of", "max_percent", "basis", "equivalent_to", "concentration_in",
                "original_value", "subpart", "product_text", "source_text", "except_product_types", "product_form"}
REQ_FIELDS = {"type", "subparts", "value", "value_max", "unit", "inclusive", "leave_on_above_percent",
              "rinse_off_above_percent", "declared_as", "product_types", "text", "source_text", "except_product_types",
              "body_area", "numerator", "denominator", "related_entries", "condition", "applies_to_raw_materials",
              "basis", "equivalent_to", "concentration_range", "exempt_if_labelled_as", "children_under_age",
              "children_relation", "prolonged_skin_contact", "above_percent", "exempt_if", "operator", "operator_source", "needs_review", "footnote_ref", "product_types_all_of",
              "effective_from"}
FORM_TR = {"spray": "yalnız sprey", "aerosol": "yalnız aerosol (itici gazlı)", "non_spray": "sprey olmayan",
           "non_aerosol": "aerosol olmayan (pompalı sprey dahil)"}
SCOPE_FIELDS = {"product_types", "excluded_product_types", "nanomaterial_covered", "nanomaterial_basis",
                "covers_salts", "covers_free_base", "product_form", "product_type_forms"}
NANO_BASIS = {"annex_ii_not_exempted": "Ek II: ön açıklama (3) istisnası uygulanmaz (yasaklı maddenin nano formu da yasak)",
              "explicitly_mentioned": "nano formu kayıtta açıkça anılıyor",
              "preamble_exemption": "ön açıklama (3): Ek III–VI maddeleri, belirtilmedikçe nanomateryali kapsamaz"}
OPERATOR_TEXT = {"<": "< (sınır dahil değil)", "<=": "≤ (sınır dahil)", ">": "> (sınır dahil değil)",
                 ">=": "≥ (sınır dahil)", "between": "aralık (iki uç dahil)"}


def req_extra(q):
    """Gereksinimi daraltan / genisleten ek alanlar (sema v0.6)."""
    out = []
    if q.get("effective_from"):  # v1.8 "As from <tarih>, to be printed on the label"
        out.append(f"{q['effective_from']} tarihinden itibaren")
    if q.get("product_types_all_of"):  # v1.7 kesisim
        out.append("yalnız şu tiplerin HEPSİNE ait ürünler: " + " ∩ ".join(pt(x) for x in q["product_types_all_of"]))
    if q.get("product_types") and q["type"] != "excluded_product_types":
        out.append("yalnız şu ürünlerde: " + ", ".join(pt(x) for x in q["product_types"]))
    if q.get("except_product_types"):
        out.append("şu ürünler HARİÇ: " + ", ".join(pt(x) for x in q["except_product_types"]))
    if q.get("body_area") == "nappy_area":
        out.append("bebek bezi bölgesine uygulanan")
    if q.get("body_area") == "large_body_area":
        out.append("vücudun büyük bölümüne uygulanan ürünler")
    if q.get("basis") == "as_acid":
        out.append("asit olarak")
    elif q.get("basis") == "as_equivalent":
        out.append(f"{q.get('equivalent_to', '?')} olarak")
    if q.get("children_under_age") is not None:
        rel = {"designed_for": "için tasarlanmış", "may_be_used_by": "tarafından kullanılabilecek"}[q["children_relation"]]
        out.append(f"yalnız {num(q['children_under_age'])} yaş altı çocuklar {rel} ürünlerde")
    if q.get("prolonged_skin_contact"):
        out.append("ve ciltle uzun süre temas eden")
    cr = q.get("concentration_range")
    if cr:
        of = " (toplam)" if cr.get("of") == "group_total" else ""
        out.append(f"yalnız konsantrasyon{of} %{num(cr['min_percent'])}–%{num(cr['max_percent'])}"
                   + (f" ({cr['equivalent_to']} olarak)" if cr.get("equivalent_to") else "") + " ise")
    if q.get("above_percent") is not None:
        out.append(f"yalnız konsantrasyon %{num(q['above_percent'])} üstündeyse")
    if q.get("exempt_if_labelled_as"):
        out.append(f"etikette zaten “{q['exempt_if_labelled_as']}” yazıyorsa gerekmez")
    ex = q.get("exempt_if")
    if ex:
        parts = ([f"konsantrasyon ≤ %{num(ex['max_percent'])}"] if "max_percent" in ex else []) +             (["yalnız ürünü korumak için kullanılıyorsa"] if ex.get("purpose") == "product_protection_only" else [])
        out.append("şu koşulların hepsinde gerekmez: " + " ve ".join(parts))
    if q.get("related_entries"):
        lab = "toplama giren maddeler" if q["type"] in ("group_total_max", "sum_of_ratios_max", "label_warning")             else "ilgili madde"
        out.append(f"{lab}: " + ", ".join(q["related_entries"]))
    if q.get("condition"):
        out.append("koşul: " + q["condition"])
    if q.get("applies_to_raw_materials"):
        out.append("hammaddeye uygulanır")
    if q.get("inclusive") is False and q["type"] == "max_impurity_content":
        out.append("sınır dahil değil (<)")
    if q.get("operator"):  # v1.0: yon veriden (kaynak metinden), tip adindan degil
        out.append("yön: " + OPERATOR_TEXT[q["operator"]]
                   + (" — g sütunu başlığından ('maksimum konsantrasyon')"
                      if q.get("operator_source") == "column_g_header" else ""))
    if q.get("needs_review"):
        out.append("YÖN TANINMADI (elle kontrol)")
    return (" — " + "; ".join(out)) if out else ""
BASIS = {"as_is": "", "as_acid": " (asit olarak)", "retinol_equivalent": " (retinol eşdeğeri)"}

EU_HEAD = {"II": ["Ref", "Madde adı", "CAS", "EC"],
           "III": ["Ref", "Kimyasal ad", "INCI", "CAS", "EC", "Ürün tipi (f)", "Maks. kons. (g)", "Diğer (h)", "Uyarı (i)"],
           "IV": ["Ref", "Kimyasal ad", "Renk indeksi", "CAS", "EC", "Renk", "Ürün tipi", "Maks. kons.", "Diğer", "Uyarı"],
           "V": ["Ref", "Kimyasal ad", "INCI", "CAS", "EC", "Ürün tipi (f)", "Maks. kons. (g)", "Diğer (h)", "Uyarı (i)"],
           "VI": ["Ref", "Kimyasal ad", "INCI", "CAS", "EC", "Ürün tipi (f)", "Maks. kons. (g)", "Diğer (h)", "Uyarı (i)"]}


def pt(x):
    return PT.get(x, x)


def sub(q):
    s = q.get("subparts") or ([q["subpart"]] if q.get("subpart") else [])
    return f"({', '.join(s)}) " if s else ""


def num(v):
    return f"{v:g}".replace(".", ",")


REQ = {
    "label_warning": lambda q: f"Etikette zorunlu uyarı: “{q['text']}”",
    "ingredient_list_declaration": lambda q: (
        f"İçerik listesinde belirtilmeli{(' (“' + q['declared_as'] + '” adıyla)') if q.get('declared_as') else ''}: "
        f"durulanmayan üründe %{num(q['leave_on_above_percent'])}, durulanan üründe %{num(q['rinse_off_above_percent'])} üstünde"),
    "no_nitrosating_agents": lambda q: "Nitrozlaştırıcı maddelerle kullanılmaz",
    "nitrite_free_container": lambda q: "Nitrit içermeyen kapta saklanmalı",
    "max_nitrosamine_content": lambda q: f"Nitrozamin en fazla {num(q['value'])} {q.get('unit', '')}",
    "max_secondary_amine_content": lambda q: f"Sekonder amin en fazla %{num(q['value'])}",
    "max_peroxide_value": lambda q: f"Peroksit değeri {num(q['value'])} {q.get('unit', '')} altında",
    "max_free_allyl_alcohol_in_ester": lambda q: f"Esterde serbest allil alkol %{num(q['value'])} altında",
    "ph_max": lambda q: f"pH {'≤' if q.get('inclusive') else '<'} {num(q['value'])}",
    "ph_min": lambda q: f"pH {'≥' if q.get('inclusive') else '>'} {num(q['value'])}",
    "ph_range": lambda q: f"pH {num(q['value'])} – {num(q['value_max'])} aralığında",
    "purity_criteria_reference": lambda q: f"Saflık ölçütüne atıf: {q['source_text']}",
    "no_inhalation_exposure": lambda q: "Solunum yoluyla akciğere maruziyete yol açabilecek uygulamalarda kullanılmaz",
    "no_aerosol_spray": lambda q: "Aerosol/sprey ürünlerde kullanılmaz",
    "professional_use_only": lambda q: "Yalnız profesyonel kullanım",
    "general_use": lambda q: "Genel kullanım",
    "purpose_not_preservative": lambda q: "Koruyucu dışındaki amaçlarla kullanılmalı",
    "purpose_apparent_from_presentation": lambda q: "Bu amaç ürünün sunumundan anlaşılmalı",
    "not_for_children_under_age": lambda q: f"{num(q['value'])} yaş altı çocuk ürünlerinde kullanılmaz",
    "avoid_nitrosamine_formation": lambda q: "Nitrozamin oluşumundan kaçınılmalı",
    "max_impurity_content": lambda q: f"Safsızlık sınırı: {q.get('text', '')} en fazla {num(q['value'])} {q.get('unit', '')}",
    "group_total_max": lambda q: (f"Grup toplam sınırı: {q.get('text') or ('dipnot (' + q['footnote_ref'] + ') maddeleri' if q.get('footnote_ref') else '')} "
                                  f"birlikte en fazla %{num(q['value'])}"),
    "excluded_product_types": lambda q: "Şu ürünlerde kullanılmaz: " + ", ".join(pt(x) for x in q.get("product_types", [])),
    "prohibited_if_content_above": lambda q: (f"YASAK, ancak yalnız şu koşulda: {q.get('text', '')} içeriği "
                                              f"{'≥' if q.get('inclusive') else '>'} %{num(q['value'])} ise"),
    "exception_known_refining_history_non_carcinogen": lambda q: (
        "İstisna: tüm rafinasyon geçmişi biliniyor ve üretildiği maddenin kanserojen olmadığı gösterilebiliyorsa yasak değil"),
    "free_from": lambda q: f"Şunu içermemeli: {q.get('text', '')}",
    "min_purity": lambda q: f"Saflık en az %{num(q['value'])}",
    "permitted_use_purpose": lambda q: f"Yalnız şu amaçla kullanılabilir: {q.get('text', '')}",
    "atom_ratio_range": lambda q: (f"Atom oranı {q['numerator']} / {q['denominator']}: "
                                   f"{num(q['value'])} – {num(q['value_max'])} arasında olmalı"),
    "sum_of_ratios_max": lambda q: (f"Birlikte kullanımda her maddenin (kendi izinli üst sınırına oranlanmış) "
                                    f"düzeylerinin toplamı en fazla {num(q['value'])}"),
    "mutually_exclusive_with": lambda q: "Aynı üründe birlikte kullanılamaz (iki kayıt birbirini dışlar)",
    "subject_to_entry": lambda q: "Ayrıca ilgili maddenin kısıtlamasına tabidir",
}
FOOTNOTE_KIND = {
    "transitional_dates": "geçiş tarihi (Tarihler'e işlendi)", "cross_reference": "çapraz atıf (koşul değil)",
    "informative": "bilgi (koşul değil)", "salts_permitted": "serbest baz ve tuzları da kapsanır (kapsam genişletir)",
    "substance_not_product": "sınır maddeye uygulanır", "children_products_only": "uyarı yalnız çocuk ürünlerinde",
    "large_body_area": "vücudun büyük bölümüne uygulanan ürünler", "label_threshold": "uyarı eşiği",
    "label_exemption": "uyarı muafiyeti", "combined_use_sum": "birlikte kullanım toplamı",
    "sum_of_ratios": "oranlar toplamı ≤ 1", "hydroxide_basis": "NaOH ağırlığı esası", "mutually_exclusive": "birbirini dışlar",
    "subject_to_entry": "başka maddenin kısıtlamasına tabi", "unrecognized": "TANINMADI"}
FOOTNOTE_EFFECT = {"applied": "işlendi", "informative": "bilgi (hukuki sonuç yok)", "dates": "tarihlere işlendi",
                   "scope_extension": "kapsamı genişletir", "scope_restriction": "kapsamdan ürün/form çıkarır",
                   "unstructured": "İŞLENEMEDİ (elle)"}


# ---------------- ornek secimi ----------------

def load_rules():
    rules = {}
    for p in sorted(RULES.glob("*/*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        rules[r["rule_id"]] = r
    return rules


def select(rules):
    rng = random.Random(SEED)
    chosen, strata = [], {}
    for (jur, annex), n in QUOTAS.items():
        pool = sorted(rid for rid, r in rules.items() if r["jurisdiction"] == jur and r["annex"] == annex)
        for rid in rng.sample(pool, min(n, len(pool))):
            chosen.append(rid)
            strata[rid] = f"{jur} Ek {annex}"
    partial = sorted(rid for rid, r in rules.items()
                     if (r.get("structuring") or {}).get("limits") == "partial"
                     or (r.get("structuring") or {}).get("other_conditions") == "partial")
    for rid in rng.sample([x for x in partial if x not in strata], N_PARTIAL):
        chosen.append(rid)
        strata[rid] = "kısmi yapılandırılmış"
    for label, rids in FORCED.items():
        for rid in rids:
            if rid in rules and rid not in strata:
                chosen.append(rid)
                strata[rid] = {"duzeltilmis": "önceden düzeltilmiş (regresyon)",
                               "elle_alanli": "elle eklenmiş alanlı"}[label]
    return chosen, strata


# ---------------- kaynaktan yeniden okuma ----------------

def tokens(text):
    t = re.sub(r"\(\s*\d{1,2}\s*\)", " ", (text or "").lower().replace("\xad", ""))
    t = re.sub(r"[►◄▼]\s*[mcb]?\d*", " ", t)
    return Counter(re.findall(r"[0-9a-zçğıöşüâîû]+", t))


def reread(rule, eu, tr):
    key = (rule["annex"], rule["entry"])
    if rule["jurisdiction"] == "EU":
        rows = eu.get(key) or []
        head = EU_HEAD[rule["annex"]]
        table = [r["cells"] for r in rows]
        where = "AB konsolide HTML (EUR-Lex), ek tablosu"
    else:
        rows = tr.get(key) or []
        head = EU_HEAD[rule["annex"]]
        table = [[" / ".join(c) for c in r["cells"]] for r in rows]
        locs = sorted({r["loc"] for r in rows})
        where = "TR Word, " + ", ".join(f"tablo {t + 1} satır {s + 1}" for t, s in locs[:3]) + (" …" if len(locs) > 3 else "")
    # Ayni hucre metni rowspan ile tekrar eder: sutun basina tekrarsiz birlestir (karsilastirma icin)
    joined = []
    for ci in range(len(head)):
        seen = []
        for row in table:
            v = row[ci] if ci < len(row) else ""
            if v and v not in seen:
                seen.append(v)
        joined.append(" ".join(seen))
    # Kelime VARLIGI karsilastirilir (tekrar sayisi degil): kaynakta olup kayitta hic gecmeyen kelime = okuma kaybi
    src_tok, verb_tok = set(tokens(" ".join(joined))), set(tokens(rule["source"]["verbatim"]))
    missing = sorted(src_tok - verb_tok)
    extra = sorted(verb_tok - src_tok)
    return {"head": head, "table": table, "where": where, "found": bool(rows),
            "missing": missing, "extra": extra}


# ---------------- sag taraf: JSON'u sade Turkce yaz ----------------

def check_coverage(rule):
    unknown = [k for k in rule if k not in META_KEYS | RENDERED_KEYS]
    unknown += [f"substance.{k}" for k in rule["substance"] if k not in SUBSTANCE_KEYS]
    unknown += [f"requirements.type={q['type']}" for q in rule.get("requirements", []) if q["type"] not in REQ]
    unknown += sorted({f"requirements.{k}" for q in rule.get("requirements", []) for k in q if k not in REQ_FIELDS})
    unknown += sorted({f"limits.{k}" for l in rule.get("limits", []) for k in l if k not in LIMIT_FIELDS})
    unknown += [f"scope.{k}" for k in rule["scope"] if k not in SCOPE_FIELDS]
    if unknown:
        sys.exit(f"HATA: {rule['rule_id']} kartinda gosterilmeyen alan(lar): {unknown}. "
                 "build_review.py'ye gosterim ekleyin.")


def render_json(rule):
    E = html.escape
    out = []

    def sec(title, items):
        if items:
            out.append(f"<h4>{E(title)}</h4><ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")

    s = rule["substance"]
    ident = [f"Ad: <b>{E(s['name'])}</b>",
             f"INCI: {E(' | '.join(s['inci'])) if s.get('inci') else '—'}",
             f"CAS: {E(', '.join(s['cas'])) or '—'}", f"EC: {E(', '.join(s['ec'])) or '—'}"]
    for k, lab in (("colour_index", "Renk indeksi"), ("colour", "Renk"), ("form", "Form")):
        if s.get(k):
            ident.append(f"{lab}: {E(str(s[k]))}")
    if s.get("cas_ec_pairing") == "not_in_source":
        ident.append("CAS–EC eşleşmesi kaynakta yok: numaralar küme olarak geçerli, sıra eşlemesi yapılmaz")
    if s.get("is_group"):
        ident.append("Madde grubu (CAS ile eşleştirme elle)" if s.get("matching") == "manual_review" else "Madde grubu")
    elif s.get("matching"):
        ident.append(f"Eşleştirme: {E(s['matching'])}")
    sec("Kimlik", ident)
    if s.get("components"):
        rows = "".join(
            f"<tr><td>{E(c.get('name', ''))}</td><td>{E(c.get('inci', ''))}</td>"
            f"<td>{E(', '.join(c['cas']))}</td><td>{E(', '.join(c['ec']))}</td></tr>" for c in s["components"])
        out.append("<h4>Bileşenler (hangi CAS hangi EC/INCI)</h4><table class='mini'><tr><th>Ad</th><th>INCI</th>"
                   f"<th>CAS</th><th>EC</th></tr>{rows}</table>")

    sc = rule["scope"]
    items = ["Geçerli: " + ", ".join(E(pt(x)) for x in sc["product_types"])]
    if sc.get("excluded_product_types"):
        items.append("Hariç (tüm kural için): " + ", ".join(E(pt(x)) for x in sc["excluded_product_types"]))
    ext = [lab for k, lab in (("covers_free_base", "serbest bazı"), ("covers_salts", "tuzları")) if sc.get(k)]
    if ext:
        items.append("Kapsam genişlemesi (dipnot): maddenin " + " ve ".join(ext) + " da kapsanır "
                     "(Ek II yasağı her zaman önce gelir: definitions/precedence.json)")
    if sc.get("product_form"):  # v1.7
        items.append("Kip (tüm kural): " + FORM_TR[sc["product_form"]])
    for t_, f_ in (sc.get("product_type_forms") or {}).items():
        items.append(f"Kip ({E(pt(t_))}): " + FORM_TR[f_])
    if "nanomaterial_covered" in sc:
        items.append(("Nano formu KAPSAR" if sc["nanomaterial_covered"] else "Nano formu KAPSAMAZ")
                     + " — " + NANO_BASIS.get(sc.get("nanomaterial_basis"), E(str(sc.get("nanomaterial_basis")))))
    sec("Kapsam", items)

    lims = []
    for l in rule.get("limits", []):
        basis = BASIS.get(l.get("basis", "as_is"), "")
        if l.get("basis") == "as_equivalent":
            basis = f" ({E(l.get('equivalent_to') or '?')} olarak)"
        if l.get("applies_to_all_of"):  # v1.6: kesisim yalniz applies_to_all_of ile (urun tum tiplere birden ait)
            target = " ∩ ".join(pt(x) for x in l["applies_to_all_of"]) + " (hepsine birden ait ürünler)"
        else:
            target = pt(l["applies_to"])
        if l.get("product_form"):  # v1.7
            target += f" [{FORM_TR[l['product_form']]}]"
        if l.get("except_product_types"):
            target += " (şunlar HARİÇ: " + ", ".join(pt(x) for x in l["except_product_types"]) + ")"
        txt = (f"{E(sub(l))}{E(target)}: en fazla <b>%{num(l['max_percent'])}</b>{basis}, "
               f"{E(CONC_IN.get(l['concentration_in'], l['concentration_in']))}")
        if l.get("product_text"):
            txt += f" <span class='src'>[kaynak ürün metni: “{E(l['product_text'])}”]</span>"
        if l.get("original_value"):
            txt += f" <span class='src'>[özgün: {E(l['original_value'])}]</span>"
        lims.append(txt)
    sec("Sınırlar", lims)

    reqs = [f"{E(sub(q))}{E(REQ[q['type']](q) + req_extra(q))}" for q in rule.get("requirements", [])
            if q["type"] != "label_warning"]
    sec("Diğer koşullar", reqs)
    warn = [f"{E(sub(q))}{E(REQ['label_warning'](q) + req_extra(q))}" for q in rule.get("requirements", [])
            if q["type"] == "label_warning"]
    sec("Etiket uyarıları", warn)
    fns = []
    for n in rule.get("footnotes", []):
        bad = n["effect"] == "unstructured"
        fns.append(f"({E(n['no'])}) {'<span class=bad>' if bad else ''}{E(FOOTNOTE_KIND[n['kind']])} — "
                   f"{E(FOOTNOTE_EFFECT[n['effect']])}{'</span>' if bad else ''}"
                   + (f"; atıf: {E(', '.join(n['related_entries']))}" if n.get("related_entries") else "")
                   + f" <span class='src'>[“{E(n['text'])}”]</span>")
    sec("Satır dipnotları", fns)

    manual = []
    for w in rule.get("warnings", []):
        manual.append(f"Uyarı: “{E(w['text'])}” — ne zaman: {E(w['required_when'])}")
    lr = rule.get("label_requirement")
    if lr:
        th = ", ".join(f"{'durulanmayan' if t['product_class'] == 'leave_on' else 'durulanan'} %{num(t['above_percent'])} üstü"
                       for t in lr["thresholds"])
        manual.append(f"Etiket gerekliliği ({E(lr.get('where', ''))}, {E(lr.get('legal_reference', ''))}): {E(th)}")
    for c in rule.get("conditions", []):
        manual.append("Koşul: " + E(json.dumps(c, ensure_ascii=False)))
    for x in rule.get("exceptions", []):
        manual.append(f"İstisna: {E(x['description'])}" + (f" — sınırlar: {E(json.dumps(x['limits'], ensure_ascii=False))}" if x.get("limits") else ""))
    for u in rule.get("unrepresentable_conditions", []):
        manual.append(f"Yapılandırılamayan koşul: “{E(u)}”")
    for rr in rule.get("related_rules", []):
        manual.append(f"İlgili kural: {E(rr['rule_id'])} ({E(rr['relation'])})")
    sec("Elle eklenmiş alanlar", manual)

    d = rule["dates"]
    sec("Tarihler", [f"Uygulama başlangıcı: {E(str(d['applies_from'] or '—'))}",
                     f"Uyumsuz ürün piyasaya arz yasağı: {E(str(d['placing_prohibited_from'] or '— (ayrı geçiş yok)'))}",
                     f"Uyumsuz ürün piyasada bulundurma yasağı: {E(str(d['availability_prohibited_from'] or '— (ayrı geçiş yok)'))}",
                     f"Getiren tüzük/yönetmelik: {E(rule['source']['introduced_by'])}"])

    st = rule.get("structuring")
    if st:
        tr = {"complete": "tam", "partial": "KISMİ", "none": "YOK", "not_applicable": "—"}
        items = [f"Sınırlar: {tr[st['limits']]}, diğer koşullar: {tr[st['other_conditions']]}, "
                 f"uyarılar: {tr[st['label_warnings']]}, dipnotlar: {tr[st.get('footnotes', 'not_applicable')]}"]
        items += [f"<span class='bad'>Ayrıştırılamadı:</span> {E(u)}" for u in st.get("unparsed", [])]
        sec("Yapılandırma durumu", items)
    m = re.search(r"ELLE KONTROL:(.*)", rule.get("notes", ""))
    if m:
        sec("İçe aktarıcı notu", [E("ELLE KONTROL:" + m.group(1))])
    return "".join(out)


def render_source(rule, rr):
    E = html.escape
    rows = "".join("<tr>" + "".join(f"<td>{E(c)}</td>" for c in row) + "</tr>" for row in rr["table"])
    head = "".join(f"<th>{E(h)}</th>" for h in rr["head"])
    part = [f"<div class='where'>Konum: {E(rule['source']['location'])} — {E(rr['where'])}</div>"]
    if rule["jurisdiction"] == "EU":
        part.append("<div class='where'><a href='https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02009R1223-20260518' "
                    "target='_blank'>EUR-Lex konsolide metni aç</a></div>")
    if rr["found"]:
        part.append(f"<div class='scroll'><table class='src'><tr>{head}</tr>{rows}</table></div>")
    else:
        part.append("<div class='warn'>Satır kaynaktan yeniden okunamadı; aşağıdaki kayıtlı metne ve asıl belgeye bakın.</div>")
    if rr["missing"] or rr["extra"] or not rr["found"]:
        miss = E(" ".join(rr["missing"][:40]))
        ext = E(" ".join(rr["extra"][:40]))
        part.append("<div class='warn'><b>Kaynak okuma farkı:</b> yeniden okunan metin ile JSON'daki kayıtlı metin (verbatim) "
                    "aynı değil. Asıl belgeye bakın."
                    + (f"<br>Kaynakta olup kayıtta olmayan: <code>{miss}</code>" if miss else "")
                    + (f"<br>Kayıtta olup kaynakta olmayan: <code>{ext}</code>" if ext else "")
                    + f"<br><small>Kayıtlı metin: {E(rule['source']['verbatim'])}</small></div>")
    return "".join(part)


PAGE = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Kural doğrulama</title>
<style>
body{font-family:system-ui,Segoe UI,Arial;margin:0;background:#f4f5f7;color:#1d1d1f}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:10px 18px;z-index:5;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header b{font-size:15px}.prog{font-weight:600}
.note{background:#fff8e1;border-left:4px solid #f0b400;padding:8px 18px;font-size:13px}
.card{background:#fff;margin:16px 18px;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,.12)}
.card h3{margin:0;padding:10px 14px;border-bottom:1px solid #eee;font-size:15px}
.card h3 small{color:#666;font-weight:400}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:0}
.cols>div{padding:10px 14px;min-width:0}.cols>div:first-child{border-right:1px solid #eee}
h4{margin:10px 0 4px;font-size:13px;color:#444}ul{margin:0 0 4px 18px;padding:0;font-size:13px}li{margin:2px 0}
table.src{border-collapse:collapse;font-size:12px}table.src td,table.src th{border:1px solid #ddd;padding:3px 5px;vertical-align:top}
table.src th{background:#f0f0f0}.scroll{overflow-x:auto}
table.mini{border-collapse:collapse;font-size:12px}table.mini td,table.mini th{border:1px solid #ddd;padding:2px 4px}
.where{font-size:12px;color:#555;margin-bottom:4px}.warn{background:#fff3cd;border:1px solid #f0c36d;padding:6px;margin:6px 0;font-size:12px}
.src{color:#666;font-size:12px}.bad{color:#b00020;font-weight:600}
.checks{border-top:1px solid #eee;padding:8px 14px;display:grid;grid-template-columns:repeat(3,1fr);gap:6px 14px;font-size:13px}
.checks label{cursor:pointer}.chk{display:flex;gap:6px;align-items:center}
.done h3{background:#e8f5e9}.err h3{background:#fdecea}
textarea{width:100%;min-height:34px;font-size:12px;grid-column:1/-1}
button{padding:6px 12px}
</style></head><body>
<header><b>Kural doğrulama örneklemi</b><span class="prog" id="prog"></span>
<label>Doğrulayan: <input id="who" placeholder="Ad Soyad"></label>
<button onclick="exportResults()">Sonuçları indir</button></header>
<div class="note">Her kartta solda kaynak satırı (kaynaktan yeniden okunmuş), sağda JSON'un söyledikleri var. Altı maddenin her biri için:
kaynakla aynıysa ✓, değilse ✗ işaretleyip nota ne gördüğünüzü yazın. Alan iki tarafta da yoksa ✓.
<b>Sol taraf yarım ya da eksik görünüyorsa, konum bilgisiyle asıl PDF/Word satırına bakın.</b>
İşaretler bu tarayıcıda otomatik saklanır; bitince "Sonuçları indir" deyip dosyayı review/ klasörüne koyun.</div>
__CARDS__
<script>
const RULES = __RULES__;
const CHECKS = __CHECKS__;
const KEY = "__KEYPREFIX__-__STAMP__";
let state = JSON.parse(localStorage.getItem(KEY) || "{}");
function save(){localStorage.setItem(KEY, JSON.stringify(state)); refresh();}
function setv(rid, k, v){state[rid] = state[rid] || {checks:{}, note:""}; state[rid].checks[k] = v; save();}
function setn(rid, v){state[rid] = state[rid] || {checks:{}, note:""}; state[rid].note = v; save();}
function refresh(){
  let done = 0;
  for (const rid of RULES){
    const s = state[rid] || {checks:{}, note:""};
    const n = CHECKS.filter(c => s.checks[c[0]]).length;
    const err = CHECKS.some(c => s.checks[c[0]] === "err");
    const card = document.getElementById("c-" + rid);
    card.classList.toggle("done", n === CHECKS.length && !err);
    card.classList.toggle("err", err);
    if (n === CHECKS.length) done++;
    for (const c of CHECKS){
      for (const v of ["ok","err"]){
        const el = document.getElementById(`${rid}-${c[0]}-${v}`); if (el) el.checked = s.checks[c[0]] === v;
      }
    }
    const t = document.getElementById("n-" + rid); if (t && document.activeElement !== t) t.value = s.note || "";
  }
  document.getElementById("prog").textContent = `${done} / ${RULES.length} kural tamamlandı`;
}
function exportResults(){
  const who = document.getElementById("who").value.trim();
  if (!who){ alert("Lütfen doğrulayan adını yazın."); return; }
  const out = {reviewer: who, date: new Date().toISOString().slice(0,10), seed: __SEED__, results: state};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], {type: "application/json"}));
  a.download = "__FILENAME__"; a.click();
}
refresh();
</script></body></html>"""


def card(rule, stratum, rr, extra=""):
    E = html.escape
    rid = rule["rule_id"]
    checks = "".join(
        f"<div class='chk'><span>{E(lab)}</span>"
        f"<label><input type='radio' name='{rid}-{k}' id='{rid}-{k}-ok' onclick=\"setv('{rid}','{k}','ok')\">✓</label>"
        f"<label><input type='radio' name='{rid}-{k}' id='{rid}-{k}-err' onclick=\"setv('{rid}','{k}','err')\">✗</label></div>"
        for k, lab in CHECKS)
    cp = rule.get("eu_counterpart") or ""
    return (f"<div class='card' id='c-{rid}'><h3>{E(rid)} <small>— {E(stratum)} · {E(rule['rule_type'])} · "
            f"durum: {E(rule['status'])}{(' · AB karşılığı: ' + E(cp)) if cp else ''}</small></h3>"
            f"{extra}<div class='cols'><div><h4>Kaynak (yeniden okundu)</h4>{render_source(rule, rr)}</div>"
            f"<div><h4>JSON'un söyledikleri</h4>{render_json(rule)}</div></div>"
            f"<div class='checks'>{checks}<textarea id='n-{rid}' placeholder='Not (✗ ise ne yanlış?)' "
            f"oninput=\"setn('{rid}', this.value)\"></textarea></div></div>")


def main():
    rules = load_rules()
    chosen, strata = select(rules)
    eu, tr = eu_grid(), tr_grid()
    cards, sample, diff = [], [], 0
    for rid in chosen:
        rule = rules[rid]
        check_coverage(rule)
        rr = reread(rule, eu, tr)
        diff += bool(rr["missing"] or rr["extra"] or not rr["found"])
        cards.append(card(rule, strata[rid], rr))
        sample.append({"rule_id": rid, "stratum": strata[rid], "source_read_difference": bool(rr["missing"] or rr["extra"])})
    OUT_DIR.mkdir(exist_ok=True)
    page = (PAGE.replace("__CARDS__", "\n".join(cards))
            .replace("__FILENAME__", "review-results.json").replace("__KEYPREFIX__", "review")
            .replace("__RULES__", json.dumps(chosen))
            .replace("__CHECKS__", json.dumps(CHECKS, ensure_ascii=False))
            .replace("__STAMP__", f"{SEED}-{len(chosen)}")
            .replace("__SEED__", str(SEED)))
    (OUT_DIR / "review.html").write_text(page, encoding="utf-8")
    (OUT_DIR / "sample.json").write_text(json.dumps({"seed": SEED, "quotas": {f"{j}-{a}": n for (j, a), n in QUOTAS.items()},
                                                     "rules": sample}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    c = Counter(strata[r] for r in chosen)
    print(f"{len(chosen)} kural -> {OUT_DIR / 'review.html'} (kaynak okuma farki: {diff}); tabakalar: {dict(c)}")


def substantive(html_fragment):
    """Karsilastirma icin: ice aktarici notu bolumu atilir, kimyasal ad satir sonu artigi birlestirilir
    (bunlar mekanik degisikliklerdir; testlerle ve R6 temsilcisiyle kontrol edilir)."""
    from bs4 import BeautifulSoup
    from enrich_conditions import CHEM_HYPHEN_RE
    soup = BeautifulSoup(html_fragment, "html.parser")
    for h in soup.find_all("h4"):
        if h.get_text(strip=True) == "İçe aktarıcı notu":
            nxt = h.find_next_sibling()
            if nxt is not None and nxt.name == "ul":
                nxt.decompose()
            h.decompose()
    return CHEM_HYPHEN_RE.sub("-", norm_text(str(soup)).replace("JSON'un söyledikleri", "")).strip()


def norm_text(html_fragment):
    from bs4 import BeautifulSoup
    return re.sub(r"\s+", " ", BeautifulSoup(html_fragment, "html.parser").get_text(" ", strip=True)).strip()


ROUNDS = {
    # tur: girdi sonuc dosyalari (sirayla birlesir, sonraki oncekini ezer), eski gorunumun aranacagi sayfalar, cikti
    2: {"inputs": ["review-results.json"], "baselines": ["review.html"],
        "out": "recheck.html", "results": "recheck-results.json", "key": "recheck"},
    3: {"inputs": ["review-results.json", "recheck-results.json", "corrections.json"],
        "baselines": ["recheck.html", "review.html"],
        "out": "recheck-3.html", "results": "recheck-3-results.json", "key": "recheck3"},
    4: {"inputs": ["review-results.json", "recheck-results.json", "corrections.json", "recheck-3-results.json"],
        "baselines": ["recheck-3.html", "recheck.html", "review.html"],
        "out": "recheck-4.html", "results": "recheck-4-results.json", "key": "recheck4"},
}


def fix_groups_r4(rules):
    """4. tur: 3. tur bulgulari uzerine yapilan sistemik duzeltmelerin gruplari (her birinden 1 rastgele temsilci)."""
    def has(rule, pred):
        return any(pred(q) for q in rule.get("requirements", []))
    from enrich_conditions import CHEM_HYPHEN_RE as hyph
    groups = {
        "R1": ("Grup toplamı: üyeler (related_entries) ve esas (definitions/substance_groups.json)",
               lambda r: has(r, lambda q: q["type"] == "group_total_max")),
        "R2": ("Florlu diş macunu: 'X içerir' + koşullu çocuk uyarısı (diş macunu, toplam F %0,1–0,15, kontrendike muafiyeti)",
               lambda r: has(r, lambda q: q["type"] == "label_warning" and q.get("concentration_range"))),
        "R3": ("'hariç / except / other than' sınırları (except_product_types)",
               lambda r: any(l.get("except_product_types") for l in r.get("limits", []))),
        "R4": ("Satır dipnotu koşula işlendi (çocuk ürünü, eşik, muafiyet, birlikte kullanım, hammadde...)",
               lambda r: any(n["effect"] == "applied" for n in r.get("footnotes", []))),
        "R5": ("Satır dipnotu: çapraz atıf / bilgi (koşul değil)",
               lambda r: any(n["effect"] == "informative" for n in r.get("footnotes", []))),
        "R6": ("Kimyasal ad / safsızlık adı: satır sonu artığı birleştirildi ('3,4- dikloro' -> '3,4-dikloro')",
               lambda r: bool(hyph.search((r["source"].get("verbatim") or "").split(" | ")[1] if " | " in
                                          (r["source"].get("verbatim") or "") else ""))),
    }
    return {g: (desc, sorted(rid for rid, r in rules.items() if pred(r))) for g, (desc, pred) in groups.items()}

# 3. tur: AB-TR simetri duzeltme gruplari (scripts/check_symmetry.py). Her gruptan, ornekleme disindan 1 rastgele
# temsilci gosterilir (amacli secim: hata oranina girmez, ayri 'simetri-grubu' tabakasi).
SYMMETRY_GROUPS = {
    "S1": ("TR flor bileşikleri: grup toplamı 'geçmemeli' (sınır hiç çıkmıyordu)",
           [f"TR-III-{n}" for n in (28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 47, 56)]),
    "S2": ("Esas ifadesi ayrı yerde: 'calculated as free base', 'serbest baz olarak hesaplanan', '(sülfat olarak)'",
           ["EU-III-8", "EU-III-8a", "EU-III-9", "EU-III-219", "TR-III-8", "TR-III-8a", "TR-III-9", "TR-III-198",
            "TR-III-206", "TR-III-208", "TR-III-223", "TR-III-225", "TR-III-232", "TR-III-292", "TR-III-315",
            "TR-III-203", "TR-III-226", "EU-III-203", "EU-III-226", "TR-III-15c"]),
    "S3": ("Artıklar: boş 'As from' önekleri, 'Yalnızca/Sadece', yinelenen cümle",
           ["EU-III-298", "EU-III-305", "EU-III-8c", "EU-III-222", "TR-III-313", "TR-III-314", "TR-III-323",
            "TR-III-88", "TR-III-297", "TR-III-265"]),
    "S4": ("Sekonder amin: g sütununda ve '(applies to raw materials)'", ["EU-III-60", "EU-III-61", "EU-III-62",
                                                                       "TR-III-60", "TR-III-61"]),
    "S5": ("İngilizce varyantlar: 'indicated as ...', 'peanut proteins', Directive 95/45/EC, 'trace impurity'",
           ["EU-III-347", "EU-III-360", "EU-III-371", "EU-III-306", "EU-IV-116", "EU-IV-143", "EU-IV-146", "EU-VI-28"]),
    "S6": ("Türkçe varyantlar: aerosol, inhalasyon, sekonder amin, safsızlık listesi, '<1 ppm', '1:1 karışım'",
           ["TR-V-48", "TR-VI-29", "TR-IV-144", "TR-III-17", "TR-IV-51", "TR-V-23", "TR-III-263"]),
    "S7": ("Değer + ürün aynı hücrede / satır eşlemesi", ["TR-III-96", "TR-III-97", "TR-III-102", "TR-V-1", "EU-V-58"]),
    "S8": ("Kesişim kapsamı (durulanan + saç vb.)", ["EU-III-286", "EU-III-51", "TR-III-51", "EU-III-21"]),
    "S9": ("Daraltmalar: diş macunu, bez bölgesi, istisna atfı '(k)', AgCl/TiO2 '(a/a)'",
           ["EU-V-25", "EU-III-324", "TR-III-324", "TR-V-12a", "TR-V-56", "TR-V-52", "EU-V-7"]),
}


def merged_results(names):
    out = {}
    for n in names:
        p = OUT_DIR / n
        if p.exists():
            out.update(json.loads(p.read_text(encoding="utf-8")).get("results", {}))
    return out


def recheck(round_no=2):
    """
    review/recheck*.html: onceki turlarda ✗ isaretlenen ya da eksik kalan kurallar + hatasiz isaretlenip duzeltmelerle
    JSON gosterimi degisen kurallar (+ 3. turda simetri grubu temsilcileri). Eski gosterim, kartin en son gosterildigi
    sayfadan okunur.
    """
    import random
    from bs4 import BeautifulSoup
    cfg = ROUNDS[round_no]
    rules = load_rules()
    sample = json.loads((OUT_DIR / "sample.json").read_text(encoding="utf-8"))
    res = {"results": merged_results(cfg["inputs"])}
    cls_path = OUT_DIR / "findings-classification.json"
    classes = json.loads(cls_path.read_text(encoding="utf-8")) if cls_path.exists() else {}
    pages = [BeautifulSoup((OUT_DIR / b).read_text(encoding="utf-8"), "html.parser") for b in cfg["baselines"]]
    keys = [k for k, _ in CHECKS]
    labels = dict(CHECKS)
    eu, tr = eu_grid(), tr_grid()
    cards, chosen, reasons, mechanical = [], [], Counter(), []
    items = [(it["rule_id"], it["stratum"], None) for it in sample["rules"]]
    for prev in range(3, round_no):  # onceki turlarin grup temsilcileri artik incelenmis kurallardir
        prev_cards = OUT_DIR / f"{ROUNDS[prev]['key']}-cards.json"
        for rid, st in json.loads(prev_cards.read_text(encoding="utf-8"))["cards"].items():
            if rid not in {i[0] for i in items}:
                items.append((rid, st, None))
    if round_no >= 3:
        rng, shown = random.Random(SEED + round_no), {i[0] for i in items}
        groups = SYMMETRY_GROUPS if round_no == 3 else fix_groups_r4(rules)
        prefix = "simetri-grubu" if round_no == 3 else "duzeltme-grubu"
        for g, (desc, ids) in groups.items():
            pool = sorted(i for i in ids if i in rules and i not in shown)
            if pool:
                pick = rng.choice(pool)
                shown.add(pick)
                items.append((pick, f"{prefix} {g}", desc))
    for rid, stratum, group_desc in items:
        rule = rules[rid]
        check_coverage(rule)
        r = res.get("results", {}).get(rid, {"checks": {}, "note": ""})
        bad = [k for k in keys if r.get("checks", {}).get(k) == "err"]
        incomplete = group_desc is None and any(k not in r.get("checks", {}) for k in keys)
        old_card = next((c for c in (p.find(id=f"c-{rid}") for p in pages) if c is not None), None)
        old_right = old_card.select_one(".cols > div:nth-of-type(2)") if old_card else None
        new_right = render_json(rule)
        raw_changed = old_right is not None and norm_text(str(old_right)).replace("JSON'un söyledikleri", "").strip() \
            != norm_text(new_right).strip()
        changed = raw_changed and substantive(str(old_right)) != substantive(new_right)
        if raw_changed and not changed and not (bad or incomplete or group_desc):
            mechanical.append(rid)
        if not (bad or incomplete or changed or group_desc):
            continue
        reason = "hata" if bad else ("eksik" if incomplete else ("degisti" if changed else "simetri"))
        reasons[reason] += 1
        E = html.escape
        info = [f"<b>Neden yeniden kontrol:</b> " + {
            "hata": "önceki turda ✗ işaretlendi", "eksik": "önceki turda eksik işaretlendi",
            "degisti": "önceki turda hatasızdı; düzeltmeler sonrası JSON değişti",
            "simetri": (f"örneklemde yoktu; {'AB–TR simetri' if round_no == 3 else '3. tur sistemik'} "
                        f"düzeltmesinin temsilcisi ({E(group_desc or '')})")}[reason]]
        if bad:
            info.append("İlk tur ✗: " + E(", ".join(labels[b] for b in bad)))
        if r.get("note"):
            info.append(f"Önceki notunuz: “{E(r['note'])}”")
        c = classes.get(rid)
        if c:
            kind = {"yanlis_bilgi": "yanlış bilgi", "eksik_isaretli": "eksik (işaretli)"}.get(c["class"], c["class"])
            info.append(f"Sınıf: {E(kind)} · kök neden: {E(c.get('root_cause', ''))} · düzeltme: {E(c.get('fix', ''))}")
        if old_right is not None:
            import difflib
            a = norm_text(str(old_right)).replace("JSON'un söyledikleri", "").strip()
            b = norm_text(new_right).strip()
            ops = [(a[max(0, i1 - 25):i2 + 25], b[max(0, j1 - 25):j2 + 25])
                   for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if t != "equal"]
            if ops:
                info.append("Değişen kısım(lar): " + " · ".join(
                    f"<code>…{E(x)}…</code> → <code>…{E(y)}…</code>" for x, y in ops[:4])
                    + (f" (+{len(ops) - 4} değişiklik daha)" if len(ops) > 4 else ""))
        old_html = (f"<details><summary>Önceki turdaki JSON görünümü</summary>{old_right.decode_contents()}</details>"
                    if old_right is not None else "")
        extra = "<div class='warn' style='margin:8px 14px'>" + "<br>".join(info) + old_html + "</div>"
        cards.append(card(rule, stratum, reread(rule, eu, tr), extra))
        chosen.append(rid)
    if mechanical:
        cards.insert(0, "<div class='warn' style='margin:8px 0'><b>Gösterilmeyen mekanik değişiklikler ("
                     + str(len(mechanical)) + " kural):</b> yalnız içe aktarıcı notu (eski “ELLE KONTROL” bayrakları) "
                     "ve/veya kimyasal adda satır sonu artığı (“3,4- dikloro” → “3,4-dikloro”) değişti; içerik aynı. "
                     + html.escape(", ".join(mechanical)) + "</div>")
    page = (PAGE.replace("__CARDS__", "\n".join(cards))
            .replace("__RULES__", json.dumps(chosen))
            .replace("__CHECKS__", json.dumps(CHECKS, ensure_ascii=False))
            .replace("__STAMP__", f"{SEED}-{cfg['key']}-{len(chosen)}")
            .replace("__SEED__", str(SEED))
            .replace("__FILENAME__", cfg["results"]).replace("__KEYPREFIX__", cfg["key"])
            .replace("<b>Kural doğrulama örneklemi</b>", f"<b>Yeniden kontrol, {round_no}. tur (düzeltmeler sonrası)</b>"))
    (OUT_DIR / cfg["out"]).write_text(page, encoding="utf-8")
    strata = {rid: st for rid, st, _ in items if rid in chosen}
    (OUT_DIR / f"{cfg['key']}-cards.json").write_text(
        json.dumps({"round": round_no, "cards": strata}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(chosen)} kural -> {OUT_DIR / cfg['out']}; nedenler: {dict(reasons)}; "
          f"mekanik (gosterilmedi): {len(mechanical)}")


if __name__ == "__main__":
    if "--recheck" in sys.argv:
        recheck(int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 2)
    else:
        main()
