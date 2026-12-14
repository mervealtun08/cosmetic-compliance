"""
B grubu 2. kisim: Ek IV'e structuring (dort boyut) ve matching; matching kurali colour_index'i tanimlayici sayar;
Ek IV is_group ad kuraliyla (lakes / pigments). Beklenen degerler kaynak metinden; alinti yorumda.
"""
import glob
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from rule_protection import protection_reason  # noqa: E402
from substance_group import is_group_name, set_group_fields  # noqa: E402


def annex_iv():
    for p in glob.glob(str(ROOT / "rules" / "*" / "*-IV-*.json")):
        yield json.loads(Path(p).read_text(encoding="utf-8"))


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


class Structuring(unittest.TestCase):
    def test_every_unprotected_annex_iv_record_has_structuring(self):
        missing = [r["rule_id"] for r in annex_iv() if "structuring" not in r and not protection_reason(r)]
        self.assertEqual(missing, [])

    def test_protected_pilots_structuring_mechanical(self):
        # kapanis turu G2.3 (sema v2.2): korunan pilota structuring sema geregi, defterli eklenir; deger pilotun kendi
        # alanlarinin kaynak sutunlariyla mekanik karsilastirmasindan. IV-49: g/h/i bos, f kapsama cevrilmis.
        for rid in ("EU-IV-49", "TR-IV-49"):
            self.assertEqual(load(rid)["structuring"], {"limits": "not_applicable", "other_conditions": "not_applicable",
                                                        "label_warnings": "not_applicable", "footnotes": "not_applicable",
                                                        "scope": "complete"}, rid)

    def test_contentless_record_all_not_applicable(self):
        # EU-IV-100: g/h/i sutunlari bos -> dort boyut not_applicable
        st = load("EU-IV-100")["structuring"]
        self.assertEqual({k: st[k] for k in ("limits", "other_conditions", "label_warnings", "footnotes")},
                         dict.fromkeys(("limits", "other_conditions", "label_warnings", "footnotes"), "not_applicable"))


class Matching(unittest.TestCase):
    def test_colour_index_is_identifier(self):
        # 281 Ek IV kaydinin tek tanimlayicisi colour_index: manual_review DEGIL
        s = set_group_fields({"name": "x", "inci": None, "cas": [], "ec": [], "colour_index": "CI 10006"}, "EU")
        self.assertNotIn("matching", s)
        s = set_group_fields({"name": "x", "inci": None, "cas": [], "ec": []}, "EU")
        self.assertEqual(s["matching"], "manual_review")
        self.assertEqual(sum(1 for r in annex_iv() if r["substance"].get("matching")), 0)


class Group(unittest.TestCase):
    def test_lakes_salts_pigments(self):
        # EU-IV-21 "Sodium 4-[(2-hydroxy-1-naphthyl)azo]benzenesulphonate and its insoluble barium, strontium and
        # zirconium lakes, salts and pigments" / TR "... ve onun çözünmeyen baryum, stronsiyum ve zirkonyum lakları,
        # tuzları ve pigmentleri"
        self.assertTrue(load("EU-IV-21")["substance"].get("is_group"))
        self.assertTrue(load("TR-IV-21")["substance"].get("is_group"))
        self.assertTrue(is_group_name("X and its insoluble zirconium lakes and pigments", "EU"))
        self.assertTrue(is_group_name("X ve onun çözünmeyen zirkonyum lakeleri", "TR"))

    def test_thirty_four_records(self):
        c = Counter(r["jurisdiction"] for r in annex_iv() if r["substance"].get("is_group"))
        self.assertEqual(dict(c), {"EU": 17, "TR": 17})


if __name__ == "__main__":
    unittest.main()
