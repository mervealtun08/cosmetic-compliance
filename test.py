#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kozmetik Formülasyon Mevzuat Uygunluk Kural Motoru (İP3 - v1.2)
-------------------------------------------------------------
- Excel formülasyon şablonlarını (Sürüm 1.1) okur ve 'q.s.' tamamlamalarını hesaplar.
- INCI / CI / CAS eşleştirmesi ve normalizasyonu yapar.
- Çoklu ham maddeden gelen bileşen katkılarını (C_min ve worst-case C_max) toplar.
- Hazır karışımlardaki taşıyıcı/çözücü bileşenleri (AQUA, GLYCERIN vb.) pozitif listeye zorlamaz.
- Sprey/pudra dışı ürünlerde solunum maruziyeti yasağını otomatik geçirir.
- Gıda katkısı saflık referanslarını (E 172(*) vb.) bilgilendirme notu olarak raporlar.
- AB (EC 1223/2009) ve Türkiye (RG 08.05.2023/32184 mük.) JSON kurallarını çalıştırır.
- 3 durumlu deterministik karar üretir: 'uygun', 'uygun_degil', 'uzman_incelemesi_gerekli'.

Kullanım:
    python test.py --rules ./rules --inputs "$HOME\Downloads\testvaka" --allow-draft --out compliance_results.json
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Set, Tuple
import pandas as pd


# ============================================================================
# 1. VERİ MODELLERİ
# ============================================================================

@dataclass
class RawMaterialIngredient:
    hm_code: str
    inci_raw: str
    inci_norm: str
    cas_no: Optional[str] = None
    ec_no: Optional[str] = None
    ci_no: Optional[str] = None
    pct_min: Optional[float] = None
    pct_max: Optional[float] = None
    source_type: str = "kasitli_bilesen"
    row_type: str = "bilesim"
    is_nano: bool = False
    notes: Optional[str] = None


@dataclass
class RawMaterial:
    phase: str
    hm_code: str
    trade_name: str
    supplier: str
    formula_pct: Optional[float]
    is_qs: bool
    declared_function: str
    is_natural_complex: bool
    composition_status: str  # tam | kismi | beyan_edilmemis
    notes: Optional[str] = None
    ingredients: List[RawMaterialIngredient] = field(default_factory=list)


@dataclass
class FormulationProduct:
    product_code: str
    product_name: str
    jurisdiction_request: str  # TR | AB | Her ikisi
    product_category: str
    is_rinse_off: Optional[bool]
    application_area: str
    target_age_group: str
    product_form: str
    evaluation_date: date
    market_status: str
    first_placed_date: Optional[date]
    has_chemical_reaction: bool
    template_version: str
    raw_materials: List[RawMaterial] = field(default_factory=list)
    parse_warnings: List[str] = field(default_factory=list)


@dataclass
class IngredientExposure:
    canonical_key: str
    display_name: str
    cas_set: List[str]
    ec_set: List[str]
    ci_set: List[str]
    c_min: float
    c_max: float
    is_uncertain: bool
    is_nano: bool
    declared_functions: List[str]
    hm_codes: List[str]
    sources: List[Dict[str, Any]]  # İzlenebilirlik: hangi HM'den ne kadar geldi


@dataclass
class RuleFinding:
    rule_id: str
    jurisdiction: str
    annex: str
    entry: str
    substance_name: str
    matched_ingredient: str
    verdict: str  # uygun | uygun_degil | uzman_incelemesi_gerekli
    c_min: float
    c_max: float
    limit_max: Optional[float]
    reason: str
    source_reference: str
    label_warnings: List[str] = field(default_factory=list)
    info_notes: List[str] = field(default_factory=list)


# ============================================================================
# 2. INCI / CI / CAS NORMALİZASYON KATMANI
# ============================================================================

SYNONYM_TO_CANONICAL: Dict[str, Dict[str, str]] = {
    "TITANIUM DIOXIDE": {"canonical": "TITANIUM DIOXIDE", "ci": "77891", "cas": "13463-67-7"},
    "CI 77891": {"canonical": "TITANIUM DIOXIDE", "ci": "77891", "cas": "13463-67-7"},
    "77891": {"canonical": "TITANIUM DIOXIDE", "ci": "77891", "cas": "13463-67-7"},
    "ZINC OXIDE": {"canonical": "ZINC OXIDE", "ci": "77947", "cas": "1314-13-2"},
    "CI 77947": {"canonical": "ZINC OXIDE", "ci": "77947", "cas": "1314-13-2"},
    "CI 77491": {"canonical": "IRON OXIDES (CI 77491)", "ci": "77491", "cas": "1309-37-1"},
    "CI 77492": {"canonical": "IRON OXIDES (CI 77492)", "ci": "77492", "cas": "51274-00-1"},
    "CI 77499": {"canonical": "IRON OXIDES (CI 77499)", "ci": "77499", "cas": "1317-61-9"},
    "IRON OXIDE": {"canonical": "IRON OXIDES", "ci": "77491", "cas": "1309-37-1"},
    "IRON OXIDES": {"canonical": "IRON OXIDES", "ci": "77491", "cas": "1309-37-1"},
    "CI 15850": {"canonical": "CI 15850", "ci": "15850", "cas": "5858-81-1"},
    "CI 19140": {"canonical": "CI 19140", "ci": "19140", "cas": "1934-21-0"},
    "P-HYDROXYANISOL": {"canonical": "P-HYDROXYANISOLE", "ci": "", "cas": "150-76-5"},
    "P-HYDROXYANISOLE": {"canonical": "P-HYDROXYANISOLE", "ci": "", "cas": "150-76-5"},
    "HYDROQUINONE METHYLETHER": {"canonical": "P-HYDROXYANISOLE", "ci": "", "cas": "150-76-5"},
    "MEQUINOL": {"canonical": "P-HYDROXYANISOLE", "ci": "", "cas": "150-76-5"},
}


def clean_str(val: Any) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    return str(val).strip()


def normalize_ingredient(inci_raw: str, cas_raw: str = "", ec_raw: str = "") -> Tuple[str, str, Optional[str], Optional[str]]:
    text = re.sub(r"\s+", " ", clean_str(inci_raw)).upper()
    cas_norm = clean_str(cas_raw) or None
    ci_no: Optional[str] = None

    ci_match = re.search(r"\(?\bCI\s*(\d{5})\b\)?", text)
    if ci_match:
        ci_no = ci_match.group(1)

    base_name = re.sub(r"\(\s*CI\s*\d{5}\s*\)", "", text).strip()

    if text in SYNONYM_TO_CANONICAL:
        info = SYNONYM_TO_CANONICAL[text]
        return info["canonical"], base_name, ci_no or info.get("ci") or None, cas_norm or info.get("cas") or None
    if base_name in SYNONYM_TO_CANONICAL:
        info = SYNONYM_TO_CANONICAL[base_name]
        return info["canonical"], base_name, ci_no or info.get("ci") or None, cas_norm or info.get("cas") or None
    if ci_no and f"CI {ci_no}" in SYNONYM_TO_CANONICAL:
        info = SYNONYM_TO_CANONICAL[f"CI {ci_no}"]
        return info["canonical"], base_name, ci_no, cas_norm or info.get("cas") or None

    canonical = base_name if base_name else text
    return canonical, base_name, ci_no, cas_norm


# ============================================================================
# 3. EXCEL ŞABLON OKUYUCU (SÜRÜM 1.1 PARSER)
# ============================================================================

def parse_bool_tr(val: Any) -> Optional[bool]:
    s = clean_str(val).lower()
    if s in ("evet", "true", "1", "yes"):
        return True
    if s in ("hayir", "hayır", "false", "0", "no"):
        return False
    return None


def parse_date_tr(val: Any) -> Optional[date]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (datetime, date)):
        return val.date() if isinstance(val, datetime) else val
    s = clean_str(val)
    if not s:
        return None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def parse_float(val: Any) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = clean_str(val).replace("%", "").replace(",", ".").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_formulation_excel(filepath: str) -> FormulationProduct:
    df = pd.read_excel(filepath, sheet_name="Formulasyon", header=None, engine="openpyxl")
    warnings: List[str] = []

    b1_header_idx = None
    b2_header_idx = None
    b3_header_idx = None

    for idx, row in df.iterrows():
        c0 = clean_str(row.iloc[0])
        c1 = clean_str(row.iloc[1]) if len(row) > 1 else ""
        if c0 == "Urun kodu" and c1 == "Urun adi":
            b1_header_idx = idx
        elif c0 == "Faz" and c1 == "Ham madde kodu":
            b2_header_idx = idx
        elif c0 == "Ham madde kodu" and c1 == "INCI adi":
            b3_header_idx = idx

    if b1_header_idx is None or b2_header_idx is None or b3_header_idx is None:
        raise ValueError(f"Gecersiz sablon yapisi ({filepath}): 3 blok basliklari bulunamadi.")

    # --- BLOK 1 ---
    p_row = df.iloc[b1_header_idx + 1]
    eval_date = parse_date_tr(p_row.iloc[8]) or date.today()
    product = FormulationProduct(
        product_code=clean_str(p_row.iloc[0]),
        product_name=clean_str(p_row.iloc[1]),
        jurisdiction_request=clean_str(p_row.iloc[2]) or "Her ikisi",
        product_category=clean_str(p_row.iloc[3]),
        is_rinse_off=parse_bool_tr(p_row.iloc[4]),
        application_area=clean_str(p_row.iloc[5]),
        target_age_group=clean_str(p_row.iloc[6]),
        product_form=clean_str(p_row.iloc[7]),
        evaluation_date=eval_date,
        market_status=clean_str(p_row.iloc[9]),
        first_placed_date=parse_date_tr(p_row.iloc[10]),
        has_chemical_reaction=bool(parse_bool_tr(p_row.iloc[11])),
        template_version=clean_str(p_row.iloc[12]) or "1.1",
    )

    # --- BLOK 2 ---
    hm_map: Dict[str, RawMaterial] = {}
    for idx in range(b2_header_idx + 1, b3_header_idx):
        row = df.iloc[idx]
        hm_code = clean_str(row.iloc[1]) if len(row) > 1 else ""
        if not hm_code or hm_code.startswith("3 -"):
            continue
        pct_raw = clean_str(row.iloc[4])
        is_qs = "q.s" in pct_raw.lower() or "qs" in pct_raw.lower()
        pct_val = None if is_qs else parse_float(row.iloc[4])

        rm = RawMaterial(
            phase=clean_str(row.iloc[0]),
            hm_code=hm_code,
            trade_name=clean_str(row.iloc[2]),
            supplier=clean_str(row.iloc[3]),
            formula_pct=pct_val,
            is_qs=is_qs,
            declared_function=clean_str(row.iloc[5]),
            is_natural_complex=bool(parse_bool_tr(row.iloc[6])),
            composition_status=clean_str(row.iloc[7]).lower() or "tam",
            notes=clean_str(row.iloc[8]) or None,
        )
        hm_map[hm_code] = rm
        product.raw_materials.append(rm)

    known_sum = sum(rm.formula_pct for rm in product.raw_materials if rm.formula_pct is not None)
    qs_items = [rm for rm in product.raw_materials if rm.is_qs]
    if len(qs_items) == 1:
        rem = round(100.0 - known_sum, 6)
        if rem < 0:
            warnings.append(f"q.s. oncesi formul toplami %100'u asiyor ({known_sum:.4f}%).")
            qs_items[0].formula_pct = 0.0
        else:
            qs_items[0].formula_pct = rem
    elif len(qs_items) > 1:
        warnings.append("Birden fazla 'q.s.' ham maddesi tespit edildi; kesin dagilim belirsiz.")
    else:
        if abs(known_sum - 100.0) > 0.05:
            warnings.append(f"Formul yuzdeleri toplami 100 degil: {known_sum:.4f}%")

    # --- BLOK 3 ---
    for idx in range(b3_header_idx + 1, len(df)):
        row = df.iloc[idx]
        hm_code = clean_str(row.iloc[0])
        if not hm_code or hm_code.upper().startswith(("KAYNAK", "NOT")):
            continue
        inci_raw = clean_str(row.iloc[1])
        if not inci_raw:
            continue

        cas_raw = clean_str(row.iloc[2])
        ec_raw = clean_str(row.iloc[3])
        pct_min = parse_float(row.iloc[4])
        pct_max = parse_float(row.iloc[5])
        if pct_min is not None and pct_max is None:
            pct_max = pct_min

        canonical, inci_norm, ci_no, cas_norm = normalize_ingredient(inci_raw, cas_raw, ec_raw)
        ing = RawMaterialIngredient(
            hm_code=hm_code,
            inci_raw=inci_raw,
            inci_norm=canonical,
            cas_no=cas_norm,
            ec_no=ec_raw or None,
            ci_no=ci_no,
            pct_min=pct_min,
            pct_max=pct_max,
            source_type=clean_str(row.iloc[6]).lower() or "kasitli_bilesen",
            row_type=clean_str(row.iloc[7]).lower() or "bilesim",
            is_nano=bool(parse_bool_tr(row.iloc[8])),
            notes=clean_str(row.iloc[9]) or None,
        )
        if hm_code in hm_map:
            hm_map[hm_code].ingredients.append(ing)
        else:
            warnings.append(f"Blok 3'teki {hm_code} kodu Blok 2'de bulunamadi.")

    product.parse_warnings = warnings
    return product


# ============================================================================
# 4. KONSANTRASYON VE EN KÖTÜ DURUM (WORST-CASE) HESAPLAMA KATMANI
# ============================================================================

def compute_exposures(product: FormulationProduct) -> Dict[str, IngredientExposure]:
    exposures: Dict[str, IngredientExposure] = {}

    for rm in product.raw_materials:
        h_j = rm.formula_pct if rm.formula_pct is not None else 0.0
        comp_rows = [ing for ing in rm.ingredients if ing.row_type == "bilesim"]

        for ing in comp_rows:
            key = ing.inci_norm
            if key not in exposures:
                exposures[key] = IngredientExposure(
                    canonical_key=key,
                    display_name=ing.inci_raw,
                    cas_set=[],
                    ec_set=[],
                    ci_set=[],
                    c_min=0.0,
                    c_max=0.0,
                    is_uncertain=False,
                    is_nano=False,
                    declared_functions=[],
                    hm_codes=[],
                    sources=[],
                )
            exp = exposures[key]

            if ing.cas_no and ing.cas_no not in exp.cas_set:
                exp.cas_set.append(ing.cas_no)
            if ing.ec_no and ing.ec_no not in exp.ec_set:
                exp.ec_set.append(ing.ec_no)
            if ing.ci_no and ing.ci_no not in exp.ci_set:
                exp.ci_set.append(ing.ci_no)
            if ing.is_nano:
                exp.is_nano = True
            if rm.declared_function and rm.declared_function not in exp.declared_functions:
                exp.declared_functions.append(rm.declared_function)
            if rm.hm_code and rm.hm_code not in exp.hm_codes:
                exp.hm_codes.append(rm.hm_code)

            if rm.composition_status == "beyan_edilmemis" or (ing.pct_min is None and ing.pct_max is None):
                contrib_min = 0.0
                contrib_max = h_j
                exp.is_uncertain = True
                mode = "worst_case_undeclared"
            else:
                b_min = ing.pct_min or 0.0
                b_max = ing.pct_max if ing.pct_max is not None else b_min
                contrib_min = (h_j * b_min) / 100.0
                contrib_max = (h_j * b_max) / 100.0
                if abs(b_max - b_min) > 1e-6:
                    exp.is_uncertain = True
                mode = "exact" if abs(b_max - b_min) <= 1e-6 else "range"

            exp.c_min = round(exp.c_min + contrib_min, 6)
            exp.c_max = round(exp.c_max + contrib_max, 6)
            exp.sources.append({
                "hm_code": rm.hm_code,
                "trade_name": rm.trade_name,
                "formula_pct": h_j,
                "b_min": ing.pct_min,
                "b_max": ing.pct_max,
                "contrib_min": round(contrib_min, 6),
                "contrib_max": round(contrib_max, 6),
                "mode": mode,
            })

    return exposures


# ============================================================================
# 5. DETERMINİSTİK KURAL MOTORU
# ============================================================================

CATEGORY_TO_DSL_TYPES: Dict[str, List[str]] = {
    "yuz bakim kremi": ["leave_on_products", "face_products", "other_products"],
    "goz cevresi urunu": ["leave_on_products", "eye_products", "other_products"],
    "vucut losyonu": ["leave_on_products", "body_products", "other_products"],
    "serum": ["leave_on_products", "other_products"],
    "sampuan": ["rinse_off_products", "hair_products", "other_products"],
    "sac kremi": ["rinse_off_products", "hair_products", "other_products"],
    "sac boyasi": ["hair_dye_products", "hair_products", "other_products"],
    "dus jeli": ["rinse_off_products", "other_products"],
    "sabun / sabun bari": ["rinse_off_products", "soap_products", "other_products"],
    "gunes urunu": ["sun_products", "leave_on_products", "other_products"],
    "makyaj urunu": ["leave_on_products", "makeup_products", "other_products"],
    "dudak urunu": ["lip_products", "leave_on_products", "other_products"],
    "agiz bakim urunu": ["oral_products", "other_products"],
    "dis beyazlatici": ["tooth_whitening_products", "oral_products", "other_products"],
    "tirnak urunu": ["nail_products", "other_products"],
    "deodorant": ["deodorant_products", "leave_on_products", "other_products"],
    "parfum": ["fragrance_products", "leave_on_products", "other_products"],
    "tuy dokucu": ["depilatory_products", "other_products"],
}


class DeterministicRuleEngine:
    def __init__(self, rules: List[Dict[str, Any]], allow_draft: bool = False):
        self.rules = rules
        self.allow_draft = allow_draft

    @classmethod
    def from_directory(cls, rules_dir: str, allow_draft: bool = False) -> "DeterministicRuleEngine":
        rules: List[Dict[str, Any]] = []
        for path in sorted(glob.glob(os.path.join(rules_dir, "**", "*.json"), recursive=True)):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    rules.extend(data)
                elif isinstance(data, dict) and "rule_id" in data:
                    rules.append(data)
        return cls(rules=rules, allow_draft=allow_draft)

    def _product_dsl_tags(self, product: FormulationProduct) -> List[str]:
        tags = {"all", "other_products"}
        cat_key = product.product_category.lower().strip()
        if cat_key in CATEGORY_TO_DSL_TYPES:
            tags.update(CATEGORY_TO_DSL_TYPES[cat_key])

        if product.is_rinse_off is True:
            tags.add("rinse_off_products")
            tags.discard("leave_on_products")
        elif product.is_rinse_off is False:
            tags.add("leave_on_products")
            tags.discard("rinse_off_products")

        area = product.application_area.lower().strip()
        if area == "dudak":
            tags.add("lip_products")
        elif area == "tirnak":
            tags.add("nail_products")
        elif area in ("agiz mukozasi", "dis"):
            tags.add("oral_products")
        elif area == "goz cevresi":
            tags.add("eye_products")

        form = product.product_form.lower().strip()
        if "sprey" in form or "aerosol" in form:
            tags.add("spray_aerosol")
            tags.add("inhalation_exposure_products")
        if "pudra" in form or "toz" in form:
            tags.add("loose_powder")

        return list(tags)

    def _match_rule_to_exposure(self, rule: Dict[str, Any], exp: IngredientExposure) -> bool:
        sub = rule.get("substance", {})

        rule_cas = set(sub.get("cas") or [])
        if rule_cas and rule_cas.intersection(exp.cas_set):
            return True

        rule_ci = clean_str(sub.get("colour_index")).lstrip("0")
        if rule_ci and any(c.lstrip("0") == rule_ci for c in exp.ci_set):
            return True

        candidates = []
        if sub.get("inci"):
            candidates.extend(sub["inci"] if isinstance(sub["inci"], list) else [sub["inci"]])
        if sub.get("name"):
            candidates.append(sub["name"])

        for cand in candidates:
            canon_cand, _, cand_ci, _ = normalize_ingredient(cand)
            if canon_cand == exp.canonical_key:
                return True
            if cand_ci and any(c.lstrip("0") == cand_ci.lstrip("0") for c in exp.ci_set):
                return True

        return False

    def _is_rule_in_force(self, rule: Dict[str, Any], product: FormulationProduct) -> Tuple[bool, str]:
        dates = rule.get("dates") or {}
        eval_d = product.evaluation_date
        applies_from = parse_date_tr(dates.get("applies_from"))
        placing_from = parse_date_tr(dates.get("placing_prohibited_from"))
        avail_from = parse_date_tr(dates.get("availability_prohibited_from"))

        if applies_from and eval_d < applies_from:
            return False, f"Kural henuz yururlukte degil (applies_from: {applies_from})."

        is_already_placed = "arz edildi" in product.market_status.lower()
        if is_already_placed:
            if avail_from and eval_d >= avail_from:
                return True, f"Piyasada bulundurma yasagi aktif ({avail_from})."
            if placing_from and not avail_from and eval_d >= placing_from:
                return True, f"Yasak tarihi aktif ({placing_from})."
        else:
            if placing_from and eval_d >= placing_from:
                return True, f"Piyasaya arz yasagi aktif ({placing_from})."

        return True, "Yururlukte"

    def _check_structuring_and_status(self, rule: Dict[str, Any]) -> Optional[str]:
        if rule.get("status") != "verified" and not self.allow_draft:
            return f"Kural dogrulanmamis (status='{rule.get('status')}')."

        struct = rule.get("structuring") or {}
        for k, v in struct.items():
            if v in ("partial", "unrepresented", "incomplete", "manual_review"):
                return f"Kural kosulu tam yapilandirilmamis (structuring.{k}='{v}')."
        return None

    def _evaluate_single_rule(
        self,
        rule: Dict[str, Any],
        exp: IngredientExposure,
        product: FormulationProduct,
        product_tags: List[str],
    ) -> Optional[RuleFinding]:
        in_force, _ = self._is_rule_in_force(rule, product)
        if not in_force:
            return None

        rule_id = rule["rule_id"]
        jurisdiction = rule["jurisdiction"]
        annex = rule["annex"]
        entry = str(rule["entry"])
        sub_name = rule.get("substance", {}).get("name", exp.display_name)
        src_ref = f"{jurisdiction} Ek {annex} No {entry} ({rule.get('source', {}).get('identifier', '')})"

        struct_issue = self._check_structuring_and_status(rule)
        if struct_issue:
            return RuleFinding(
                rule_id=rule_id,
                jurisdiction=jurisdiction,
                annex=annex,
                entry=entry,
                substance_name=sub_name,
                matched_ingredient=exp.canonical_key,
                verdict="uzman_incelemesi_gerekli",
                c_min=exp.c_min,
                c_max=exp.c_max,
                limit_max=None,
                reason=struct_issue,
                source_reference=src_ref,
            )

        rule_type = rule.get("rule_type")
        scope = rule.get("scope") or {}
        scope_types = scope.get("product_types") or ["all"]
        excluded_types = scope.get("excluded_product_types") or []

        # 1. EK II - YASAKLI MADDELER
        if annex == "II" or rule_type == "prohibition":
            if exp.c_max > 0:
                return RuleFinding(
                    rule_id=rule_id,
                    jurisdiction=jurisdiction,
                    annex=annex,
                    entry=entry,
                    substance_name=sub_name,
                    matched_ingredient=exp.canonical_key,
                    verdict="uygun_degil",
                    c_min=exp.c_min,
                    c_max=exp.c_max,
                    limit_max=0.0,
                    reason=f"Yasakli madde (Ek II). Formülde tespit edilen konsantrasyon: %{exp.c_min:.4f} - %{exp.c_max:.4f}.",
                    source_reference=src_ref,
                )

        # 2. KAPSAM (SCOPE) KONTROLÜ
        if any(ex_t in product_tags for ex_t in excluded_types):
            return RuleFinding(
                rule_id=rule_id,
                jurisdiction=jurisdiction,
                annex=annex,
                entry=entry,
                substance_name=sub_name,
                matched_ingredient=exp.canonical_key,
                verdict="uygun_degil",
                c_min=exp.c_min,
                c_max=exp.c_max,
                limit_max=None,
                reason=f"Urun kategorisi/formu bu madde icin yasakli kapsamda ({excluded_types}).",
                source_reference=src_ref,
            )

        if "all" not in scope_types and not any(st in product_tags for st in scope_types):
            if annex in ("IV", "V", "VI"):
                return RuleFinding(
                    rule_id=rule_id,
                    jurisdiction=jurisdiction,
                    annex=annex,
                    entry=entry,
                    substance_name=sub_name,
                    matched_ingredient=exp.canonical_key,
                    verdict="uygun_degil",
                    c_min=exp.c_min,
                    c_max=exp.c_max,
                    limit_max=None,
                    reason=f"Madde yalnizca {scope_types} urunlerinde izinli; mevcut urun kapsami: {product_tags}.",
                    source_reference=src_ref,
                )
            return None

        # 3. EK KOŞULLAR (REQUIREMENTS) KONTROLÜ
        warnings_list: List[str] = []
        info_notes: List[str] = []
        active_subparts: Optional[List[str]] = None

        limits = rule.get("limits") or []
        applicable_limits = [
            lim for lim in limits
            if lim.get("applies_to") in product_tags or lim.get("applies_to") == "all"
        ]
        if applicable_limits:
            active_subparts = [lim.get("subpart") for lim in applicable_limits if lim.get("subpart")]

        for req in rule.get("requirements") or []:
            req_subparts = req.get("subparts")
            if active_subparts and req_subparts and not set(active_subparts).intersection(req_subparts):
                continue

            r_type = req.get("type")
            if r_type in ("no_aerosol_spray", "no_inhalation_exposure"):
                # Sprey, aerosol veya gevsek toz pudra ise ihlal; krem/losyon ise sorun yok
                if "spray_aerosol" in product_tags or "loose_powder" in product_tags:
                    return RuleFinding(
                        rule_id=rule_id,
                        jurisdiction=jurisdiction,
                        annex=annex,
                        entry=entry,
                        substance_name=sub_name,
                        matched_ingredient=exp.canonical_key,
                        verdict="uygun_degil",
                        c_min=exp.c_min,
                        c_max=exp.c_max,
                        limit_max=None,
                        reason=f"Sprey/aerosol/toz solunum maruziyeti yasagi ihlali: {req.get('source_text', '')}",
                        source_reference=src_ref,
                    )
                else:
                    info_notes.append(f"Solunum maruziyeti kisiti mevcut; urun formu ({product.product_form}) uygun.")
            elif r_type == "excluded_product_types":
                ex_pts = req.get("product_types") or []
                if any(pt in product_tags for pt in ex_pts):
                    return RuleFinding(
                        rule_id=rule_id,
                        jurisdiction=jurisdiction,
                        annex=annex,
                        entry=entry,
                        substance_name=sub_name,
                        matched_ingredient=exp.canonical_key,
                        verdict="uygun_degil",
                        c_min=exp.c_min,
                        c_max=exp.c_max,
                        limit_max=None,
                        reason=f"Yasakli urun tipi kosulu ihlali: {req.get('source_text', '')}",
                        source_reference=src_ref,
                    )
            elif r_type == "not_for_children_under_age":
                age_str = product.target_age_group.lower()
                limit_age = float(req.get("value", 0))
                if ("3 yas alti" in age_str and limit_age >= 3) or ("3-12" in age_str and limit_age > 3):
                    return RuleFinding(
                        rule_id=rule_id,
                        jurisdiction=jurisdiction,
                        annex=annex,
                        entry=entry,
                        substance_name=sub_name,
                        matched_ingredient=exp.canonical_key,
                        verdict="uygun_degil",
                        c_min=exp.c_min,
                        c_max=exp.c_max,
                        limit_max=None,
                        reason=f"Hedef yas grubu ({product.target_age_group}) yas siniriyla ({limit_age} yas alti yasak) celisiyor.",
                        source_reference=src_ref,
                    )
            elif r_type == "label_warning":
                if req.get("text"):
                    warnings_list.append(req["text"])
            elif r_type == "purity_criteria_reference":
                # Gida katkisi saflik kriteri (E 172(*) vb.) bilgilendirme notu olarak eklenir
                info_notes.append(f"Saflik kriteri referansi: {req.get('source_text', '')}")
            elif r_type == "professional_use_only":
                info_notes.append("Yalnizca profesyonel kullanim kosulu.")
            else:
                return RuleFinding(
                    rule_id=rule_id,
                    jurisdiction=jurisdiction,
                    annex=annex,
                    entry=entry,
                    substance_name=sub_name,
                    matched_ingredient=exp.canonical_key,
                    verdict="uzman_incelemesi_gerekli",
                    c_min=exp.c_min,
                    c_max=exp.c_max,
                    limit_max=None,
                    reason=f"Ozel saflik/teknik kosul dogrulamasi gerekli ({r_type}): {req.get('source_text', '')}",
                    source_reference=src_ref,
                )

        # 4. KONSANTRASYON SINIRI KONTROLÜ
        if not applicable_limits:
            return RuleFinding(
                rule_id=rule_id,
                jurisdiction=jurisdiction,
                annex=annex,
                entry=entry,
                substance_name=sub_name,
                matched_ingredient=exp.canonical_key,
                verdict="uygun",
                c_min=exp.c_min,
                c_max=exp.c_max,
                limit_max=None,
                reason="Sayisal ust sinir bulunmuyor; kapsam kosullari saglandi.",
                source_reference=src_ref,
                label_warnings=warnings_list,
                info_notes=info_notes,
            )

        strictest_limit = min(applicable_limits, key=lambda x: float(x["max_percent"]))
        max_allowed = float(strictest_limit["max_percent"])
        basis = strictest_limit.get("basis", "as_is")

        if basis != "as_is":
            return RuleFinding(
                rule_id=rule_id,
                jurisdiction=jurisdiction,
                annex=annex,
                entry=entry,
                substance_name=sub_name,
                matched_ingredient=exp.canonical_key,
                verdict="uzman_incelemesi_gerekli",
                c_min=exp.c_min,
                c_max=exp.c_max,
                limit_max=max_allowed,
                reason=f"Sinir degeri stokiyometrik bazda ('{basis}') tanimli; molekuler agirlik donusumu gerekli.",
                source_reference=src_ref,
                label_warnings=warnings_list,
                info_notes=info_notes,
            )

        if exp.c_min > max_allowed + 1e-9:
            verdict = "uygun_degil"
            reason = f"Kesin konsantrasyon (%{exp.c_min:.4f}) izin verilen maksimum siniri (%{max_allowed:.4f}) asiyor."
        elif exp.c_max > max_allowed + 1e-9:
            verdict = "uzman_incelemesi_gerekli"
            reason = (
                f"En kotu durum (worst-case) konsantrasyonu (%{exp.c_max:.4f}) siniri (%{max_allowed:.4f}) asiyor, "
                f"ancak kesin alt sinir (%{exp.c_min:.4f}) sinir altinda. Hammadde tam dagilimi gerekli."
            )
        else:
            verdict = "uygun"
            reason = (
                f"Konsantrasyon (%{exp.c_min:.4f} - %{exp.c_max:.4f}) maksimum sinir (%{max_allowed:.4f}) icinde."
            )

        return RuleFinding(
            rule_id=rule_id,
            jurisdiction=jurisdiction,
            annex=annex,
            entry=entry,
            substance_name=sub_name,
            matched_ingredient=exp.canonical_key,
            verdict=verdict,
            c_min=exp.c_min,
            c_max=exp.c_max,
            limit_max=max_allowed,
            reason=reason,
            source_reference=src_ref,
            label_warnings=warnings_list,
            info_notes=info_notes,
        )

    def evaluate_for_jurisdiction(self, product: FormulationProduct, jurisdiction: str) -> Dict[str, Any]:
        exposures = compute_exposures(product)
        product_tags = self._product_dsl_tags(product)
        jur_rules = [r for r in self.rules if r.get("jurisdiction") == jurisdiction]

        findings: List[RuleFinding] = []
        triggered_rules_count = 0

        global_expert_reasons: List[str] = []
        if product.has_chemical_reaction:
            global_expert_reasons.append("Uretim surecinde kimyasal reaksiyon (sabunlasma/notralizasyon vb.) beyan edilmis.")
        if product.parse_warnings:
            global_expert_reasons.extend(product.parse_warnings)

        # Her INCI bileseninin eslestigi ekleri takip et (ham madde duzeyinde pozitif liste kontrolu icin)
        ingredient_matched_annexes: Dict[str, Set[str]] = {k: set() for k in exposures}

        for canon_key, exp in exposures.items():
            matched_rules = [r for r in jur_rules if self._match_rule_to_exposure(r, exp)]
            for rule in matched_rules:
                ingredient_matched_annexes[canon_key].add(rule.get("annex", ""))
                triggered_rules_count += 1
                finding = self._evaluate_single_rule(rule, exp, product, product_tags)
                if finding:
                    findings.append(finding)

        # Pozitif liste kontrolu HAM MADDE (HM) duzeyinde yapilir:
        # Ornegin bir karisim 'Koruyucu' beyan edilmisse, icindeki en az bir aktif bilesenin Ek V'te olmasi yeterlidir;
        # karisimin icindeki AQUA, GLYCERIN veya booster'lar tek tek Ek V'te aranmaz.
        func_annex_map = {
            "Boyar madde": "IV",
            "Koruyucu": "V",
            "UV filtresi": "VI",
        }
        for rm in product.raw_materials:
            req_annex = func_annex_map.get(rm.declared_function)
            if not req_annex:
                continue
            comp_ings = [ing for ing in rm.ingredients if ing.row_type == "bilesim"]
            if not comp_ings:
                continue
            has_positive_active = any(
                req_annex in ingredient_matched_annexes.get(ing.inci_norm, set())
                for ing in comp_ings
            )
            if not has_positive_active:
                global_expert_reasons.append(
                    f"[{rm.hm_code} - {rm.trade_name}] '{rm.declared_function}' isleviyle beyan edilmis ancak "
                    f"icindeki hicbir bilesen {jurisdiction} Ek {req_annex} pozitif listesinde bulunamadi."
                )

        has_non_compliant = any(f.verdict == "uygun_degil" for f in findings)
        has_expert_needed = bool(global_expert_reasons) or any(f.verdict == "uzman_incelemesi_gerekli" for f in findings)

        if has_non_compliant:
            final_verdict = "uygun_degil"
        elif has_expert_needed:
            final_verdict = "uzman_incelemesi_gerekli"
        else:
            final_verdict = "uygun"

        return {
            "product_code": product.product_code,
            "product_name": product.product_name,
            "jurisdiction": jurisdiction,
            "evaluation_date": str(product.evaluation_date),
            "product_tags": product_tags,
            "final_verdict": final_verdict,
            "global_expert_reasons": global_expert_reasons,
            "triggered_rules_count": triggered_rules_count,
            "findings": [asdict(f) for f in findings],
            "exposures": {k: asdict(v) for k, v in exposures.items()},
        }

    def evaluate(self, product: FormulationProduct) -> Dict[str, Any]:
        req = product.jurisdiction_request.strip().lower()
        if req == "tr":
            targets = ["TR"]
        elif req in ("ab", "eu"):
            targets = ["EU"]
        else:
            targets = ["TR", "EU"]

        return {
            "product_code": product.product_code,
            "product_name": product.product_name,
            "results": {jur: self.evaluate_for_jurisdiction(product, jur) for jur in targets},
        }


# ============================================================================
# 6. KOMUT SATIRI (CLI) ÇALIŞTIRICISI
# ============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Kozmetik Mevzuat Deterministik Kural Motoru")
    parser.add_argument("--rules", required=True, help="JSON kural dosyalarinin bulundugu klasor")
    parser.add_argument("--inputs", required=True, help="Formülasyon Excel (.xlsx) dosyalarinin bulundugu klasor veya tek dosya")
    parser.add_argument("--allow-draft", action="store_true", help="status='draft' olan kurallari da degerlendirmeye dahil et")
    parser.add_argument("--out", default="compliance_results.json", help="Cikti JSON dosya yolu")
    args = parser.parse_args()

    engine = DeterministicRuleEngine.from_directory(args.rules, allow_draft=args.allow_draft)
    print(f"Yuklenen toplam kural sayisi: {len(engine.rules)} (allow_draft={args.allow_draft})")

    if os.path.isdir(args.inputs):
        excel_files = sorted(glob.glob(os.path.join(args.inputs, "*.xlsx")))
    else:
        excel_files = [args.inputs]

    all_reports = []
    for fpath in excel_files:
        if os.path.basename(fpath).startswith("~$"):
            continue
        product = parse_formulation_excel(fpath)
        report = engine.evaluate(product)
        all_reports.append(report)

        summary_str = ", ".join(
            f"{jur}: {res['final_verdict'].upper()}"
            for jur, res in report["results"].items()
        )
        print(f"[{product.product_code}] {product.product_name} -> {summary_str}")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(all_reports, f, ensure_ascii=False, indent=2)
    print(f"Detayli izlenebilirlik raporu kaydedildi: {args.out}")


if __name__ == "__main__":
    main()