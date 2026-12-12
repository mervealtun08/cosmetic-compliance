"""
Sema v1.6: urun tipi olmayan degerlerin kararlari uygulandi, iki enum tek tanima indi, isaretler siniflandi,
kullanilmayan degerler tam taramayla silindi. Beklenen degerler kaynak metinden turetilmistir; alinti yorumdadir.
"""
import glob
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_rules as V  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))
KINDS_PATH = ROOT / "definitions" / "product_type_kinds.json"
KINDS = json.loads(KINDS_PATH.read_text(encoding="utf-8"))["values"]
ENUM = SCHEMA["$defs"]["product_type"]["enum"]


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


def all_rules():
    for p in glob.glob(str(ROOT / "rules" / "*" / "*.json")):
        yield json.loads(Path(p).read_text(encoding="utf-8"))


def limit_errors(lim):
    from jsonschema import Draft202012Validator
    return list(Draft202012Validator({**SCHEMA["$defs"]["limit"], "$defs": SCHEMA["$defs"]}).iter_errors(lim))


class Intersection(unittest.TestCase):
    def test_applies_to_and_all_of_are_exclusive(self):
        # EU-III-286 f: "(a) Rinse-off hair products" -> ürün hem durulanan hem saç ürünü: kesişim
        base = {"max_percent": 2.5, "concentration_in": "ready_for_use_preparation"}
        self.assertEqual(limit_errors({**base, "applies_to_all_of": ["rinse_off_products", "hair_products"]}), [])
        self.assertTrue(limit_errors({**base, "applies_to": "hair_products",
                                      "applies_to_all_of": ["rinse_off_products", "hair_products"]}))  # ikisi birden
        self.assertTrue(limit_errors(base))  # hiçbiri
        self.assertTrue(limit_errors({**base, "applies_to": "intersection"}))  # işaret sözlükte yok

    def test_library_uses_all_of_only(self):
        # 21 kesişim sınırı (EU/TR-III-21, 286, 2a, 51, 98; EU-III-381, 70) + v1.7'de kip silindikten sonra eşlenen 3
        # (EU-III-75 (e), EU/TR-III-324 (d) "Leave-on hair products (spray/aerosol)") applies_to_all_of'ta
        # + 2026-12-11 düzeltme turu (ADIMLAR 2b): EU/TR-III-99 (c) "Self-tanning products for the face"
        #   unmapped_scope -> applies_to_all_of [self_tanning_products, face_products] (2 sınır daha)
        lims = [l for r in all_rules() for l in r.get("limits", []) if "applies_to_all_of" in l]
        self.assertEqual(len(lims), 26)
        self.assertFalse([l for l in lims if "applies_to" in l])
        q = [l for l in load("TR-III-286")["limits"] if l.get("subpart") == "a"][0]  # "Durulanan saç ürünleri" %2,5
        self.assertEqual((q["applies_to_all_of"], q["max_percent"]), (["rinse_off_products", "hair_products"], 2.5))


class V12EstersLikeV12a(unittest.TestCase):
    def test_v12_single_limit_plus_group_total(self):
        # EU-V-12 g: "0,4 % (as acid) for single ester 0,8 % (as acid) for mixtures of esters"
        # TR-V-12 g: "Tek ester için % 0,4 (asit olarak) Ester karışımları için % 0,8 (asit olarak)"
        # -> %0,4 maddenin normal sınırı (her ester tek başına), %0,8 esterlerin toplamı (grup toplamı)
        for rid in ("EU-V-12", "TR-V-12"):
            r = load(rid)
            self.assertEqual([(l["applies_to"], l["max_percent"], l["basis"]) for l in r["limits"]],
                             [("all", 0.4, "as_acid")], rid)
            g = [q for q in r["requirements"] if q["type"] == "group_total_max"]
            self.assertEqual([(q["value"], q["basis"], q["operator"], q["operator_source"], q["related_entries"])
                              for q in g], [(0.8, "as_acid", "<=", "column_g_header", ["V-12"])], rid)
            self.assertIn(g[0]["source_text"], r["raw_columns"]["max_concentration"])  # kaynak metinden

    def test_same_pattern_as_v12a_and_symmetric(self):
        # EU-V-12a g: "... 0,8 % (as acid) for mixtures of substances mentioned in entry 12 and 12a" -> group_total_max
        a = [q for q in load("EU-V-12a")["requirements"] if q["type"] == "group_total_max" and q["value"] == 0.8][0]
        v = [q for q in load("EU-V-12")["requirements"] if q["type"] == "group_total_max"][0]
        self.assertEqual({k: v[k] for k in ("type", "unit", "basis", "operator", "operator_source")},
                         {k: a[k] for k in ("type", "unit", "basis", "operator", "operator_source")})
        strip = lambda q: {k: x for k, x in q.items() if k != "source_text"}  # noqa: E731
        self.assertEqual(strip(v), strip(load("TR-V-12")["requirements"][0]))  # AB-TR simetrik


class OtherProducts(unittest.TestCase):
    def test_iii_376_other_products(self):
        # EU-III-376 f: "(a) Body lotion (b) other leave-on and rinse-off products", g: "(a) 0,05 % ... (b) 0,3 % RE"
        # -> (b) = bu kuralın öteki bendinde (body lotion) eşleşmeyen her şey; (a)+(b) birlikte tüm ürünler: scope all
        r = load("EU-III-376")
        self.assertEqual(r["scope"]["product_types"], ["all"])
        self.assertEqual([(l["applies_to"], l["max_percent"]) for l in r["limits"]],
                         [("body_lotion", 0.05), ("other_products", 0.3)])

    def test_other_products_only_in_limits(self):
        # other_products yalnız limits.applies_to'da anlamlı; kapsamda kullanılırsa HATA (III-297 değişmezi: scope all)
        self.assertEqual(KINDS["other_products"]["allowed_in"], ["limits.applies_to"])
        bad = {"scope": {"product_types": ["other_products"]}, "limits": []}
        self.assertTrue(V.marker_problems(bad, KINDS))
        ok = {"scope": {"product_types": ["all"]}, "limits": [{"applies_to": "other_products"}]}
        self.assertEqual(V.marker_problems(ok, KINDS), [])


class SingleVocabulary(unittest.TestCase):
    def test_one_definition(self):
        self.assertEqual(SCHEMA["$defs"]["limit"]["properties"]["applies_to"]["$ref"], "#/$defs/product_type")
        self.assertEqual(V.check_vocabulary(SCHEMA, KINDS_PATH), [])
        self.assertIn("other_products", ENUM)

    def test_inline_copy_detected(self):
        # Sözlüğün ikinci bir kopyası açılırsa (ileride biri güncellenip öteki unutulmasın) doğrulayıcı durur
        broken = json.loads(json.dumps(SCHEMA))
        broken["$defs"]["limit"]["properties"]["applies_to"] = {"enum": list(ENUM)}
        problems = V.check_vocabulary(broken, KINDS_PATH)
        self.assertTrue(any("$ref" in p for p in problems))
        self.assertTrue(any("satir ici kopyasi" in p for p in problems))


class Kinds(unittest.TestCase):
    def test_every_value_classified_markers_explained(self):
        self.assertEqual(set(KINDS), set(ENUM))
        markers = {v for v, k in KINDS.items() if k["kind"] == "marker"}
        self.assertEqual(markers, {"all", "other_products", "unmapped_scope"})
        for v in markers:
            self.assertTrue(KINDS[v]["meaning"].strip() and KINDS[v]["allowed_in"], v)
        self.assertIn("alt bentlerinde eşleşmeyen her şey", KINDS["other_products"]["meaning"])

    def test_missing_classification_detected(self):
        tmp = Path(tempfile.mkdtemp()) / "k.json"
        data = json.loads(KINDS_PATH.read_text(encoding="utf-8"))
        del data["values"]["face_cream"]
        tmp.write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("siniflamada yok: face_cream", V.check_vocabulary(SCHEMA, tmp))


class UnusedValues(unittest.TestCase):
    def test_zero_use_values_deleted(self):
        # Tam tarama: general, oral_hygiene hiçbir kural/tanım dosyasında (değer ya da anahtar) yoktu -> silindi
        for v in ("general", "oral_hygiene"):
            self.assertNotIn(v, ENUM)
            self.assertFalse([p for p in glob.glob(str(ROOT / "rules" / "*" / "*.json")) + glob.glob(str(ROOT / "definitions" / "*.json"))
                              if f'"{v}"' in Path(p).read_text(encoding="utf-8")], v)

    def test_toothpaste_children_kept_because_referenced(self):
        # toothpaste_children kural dosyalarında kullanılmıyor AMA product_type_hierarchy.json'da tanımlı -> silinmedi
        # (kullanıcı kuralı: bir tanesi bile kullanılıyorsa dokunma). Çocuk diş macunu koşulu ayrı modelleniyor:
        # "Not to be used in toothpaste intended for children under 3 years of age" -> not_for_children_under_age +
        # product_types ["toothpaste"]
        self.assertIn("toothpaste_children", ENUM)
        hier = json.loads((ROOT / "definitions" / "product_type_hierarchy.json").read_text(encoding="utf-8"))["parents"]
        self.assertIn("toothpaste_children", hier)


if __name__ == "__main__":
    unittest.main()
