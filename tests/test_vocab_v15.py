"""
Sema v1.5: (1) esanlamli 'inhalation_exposure' kaldirildi, (2) urun tipi sozlugundeki urun-tipi-olmayan degerler
(acik konu envanteri), (3) ust tip genislemesi: bath_shower_products, face_cream.
Beklenen degerler kaynak metinden turetilmistir; alinti yorumdadir.
"""
import glob
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_rules as V  # noqa: E402
from scope_parser import parse_scope  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


def errors(rule):
    from jsonschema import Draft202012Validator
    return list(Draft202012Validator(SCHEMA).iter_errors(rule))


def pt(text):
    return parse_scope(text)[0]["product_types"]


class InhalationSynonymRemoved(unittest.TestCase):
    def test_schema_rejects_legacy_value_everywhere(self):
        # EU-VI-27a h: "Not to be used in applications that may lead to exposure of the end-user's lungs by
        # inhalation." -> tek kanonik değer inhalation_exposure_products; eşanlamlı değer artık sözlükte yok
        r = load("EU-VI-27a")
        self.assertEqual(r["scope"]["excluded_product_types"], ["inhalation_exposure_products"])
        self.assertEqual(errors(r), [])
        r["scope"]["excluded_product_types"] = ["inhalation_exposure"]
        self.assertTrue(errors(r))
        # EU-V-3 (elle modellenmiş koşul) da aynı sözlüğe bağlı
        v3 = load("EU-V-3")
        v3["conditions"][0]["excluded_product_types"] = ["oral_products", "inhalation_exposure"]
        self.assertTrue(errors(v3))

    def test_no_record_keeps_legacy_value(self):
        hits = [p for p in glob.glob(str(ROOT / "rules" / "*" / "*.json"))
                if '"inhalation_exposure"' in Path(p).read_text(encoding="utf-8")]
        self.assertEqual(hits, [])

    def test_validator_recognises_only_canonical_value_in_conditions(self):
        # EU-V-3 h: "Not to be used in applications that may lead to exposure of the end-user's lungs by
        # inhalation." -> yasak conditions[] içinde temsil edilmişse "eksik kısıt" HATA'sı çıkmaz; ama yalnız kanonik
        # değerle (eşanlamlı tanıma genişletmesi geri alındı)
        base = {"scope": {"product_types": ["all"]}, "limits": [{"applies_to": "all", "max_percent": 0.5}],
                "raw_columns": {"product_type_body_parts": "", "max_concentration": "0,5 %", "label_warnings": "",
                                "other": "Not to be used in applications that may lead to exposure of the end-user's "
                                         "lungs by inhalation."},
                "substance": {"name": "Salicylic acid", "cas": [], "ec": []}, "annex": "V"}
        ok = {**base, "conditions": [{"applies_to_substances": ["x"],
                                      "excluded_product_types": ["inhalation_exposure_products"]}]}
        legacy = {**base, "conditions": [{"applies_to_substances": ["x"], "excluded_product_types": ["inhalation_exposure"]}]}
        is_missing = lambda r: any("eksik kisit" in p for p in V.check_semantic_consistency(r)[0])  # noqa: E731
        self.assertFalse(is_missing(ok))
        self.assertTrue(is_missing(legacy))


class NonProductValuesInventory(unittest.TestCase):
    """Açık konu (DECISIONS 2026-12-04): değiştirilmedi. Karar uygulanınca bu envanter testleri güncellenmeli."""

    def test_markers_only_in_applies_to(self):
        # limits.applies_to sözlüğünde olup ürün tipi sözlüğünde olmayanlar: işaretler ve madde hâlleri.
        # EU-V-12 g: "0,4 % (as acid) for single ester / 0,8 % (as acid) for mixtures of esters" -> ürün değil,
        # maddenin hâli
        lim = SCHEMA["$defs"]["limit"]["properties"]["applies_to"]["enum"]
        prod = SCHEMA["$defs"]["product_type"]["enum"]
        self.assertEqual(set(lim) - set(prod), {"other_products", "single_ester", "mixture_of_esters", "intersection"})

    def test_union_value_only_in_pilot(self):
        # EU-III-376 f: "(a) Body lotion (b) other leave-on and rinse-off products" -> "durulanan + durulanmayan"
        # birleşimi = tüm ürünler; bendin anlamı "(a) dışındaki ürünler" (other_products ile aynı). Yalnız bu pilotta
        users = [Path(p).stem for p in glob.glob(str(ROOT / "rules" / "*" / "*.json"))
                 if "other_leave_on_and_rinse_off" in Path(p).read_text(encoding="utf-8")]
        self.assertEqual(users, ["EU-III-376"])


class SubtypesNotWidened(unittest.TestCase):
    def test_bath_shower(self):
        # EU-III-75 (c) "Shower gel/bath products", TR-III-1b (a) "Banyo ürünleri", TR-V-25 "Duş jelleri"
        self.assertEqual(pt("Shower gel/bath products"), ["bath_shower_products"])
        self.assertEqual(pt("Banyo ürünleri"), ["bath_shower_products"])
        self.assertIn("bath_shower_products", pt("Vücut sabunları/Duş jelleri"))
        # EU-V-25 "Body soaps/Shower gels": sabun + duş jeli
        self.assertTrue({"soap", "bath_shower_products"} <= set(pt("Body soaps/Shower gels")))

    def test_face_cream(self):
        # EU-III-378 f: "Face cream" (%7), EU-V-32 (b) "Face creams", TR-V-32 (b) "Yüz kremleri" -> face_cream;
        # face_products'a genişlerse %7 sınırı makyaj, yüz temizleyici dahil her yüz ürününe uygulanırdı
        self.assertEqual(pt("Face cream"), ["face_cream"])
        self.assertEqual(pt("Face creams ( 21 )"), ["face_cream"])
        self.assertEqual(pt("Yüz kremleri"), ["face_cream"])
        hier = json.loads((ROOT / "definitions" / "product_type_hierarchy.json").read_text(encoding="utf-8"))["parents"]
        self.assertEqual(hier["face_cream"], ["face_products", "leave_on_products"])
        self.assertEqual(pt("Hand cream"), ["hand_products"])  # alt tipi yok: değişmez

    def test_limits_follow_subtypes_in_library(self):
        # TR-III-1b (a) "Banyo ürünleri" %18 eskiden unmapped_scope (motorda kullanılamıyordu)
        lim = [l for l in load("TR-III-1b")["limits"] if l.get("subpart") == "a"][0]
        self.assertEqual((lim["applies_to"], lim["max_percent"]), ("bath_shower_products", 18.0))
        lim = load("EU-III-378")["limits"][0]
        self.assertEqual((lim["applies_to"], lim["max_percent"]), ("face_cream", 7.0))


if __name__ == "__main__":
    unittest.main()
