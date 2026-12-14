"""
Sema v1.9: structuring dort degerinin tanimi (none = icerik var ama yapilandirilmadi; not_applicable = icerik yok),
iki yonlu dogrulama ve structuring.footnotes boyutu. Beklenen degerler kaynak metinden; alinti yorumda.
"""
import glob
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_conditions as E  # noqa: E402
import validate_rules as V  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


class Definitions(unittest.TestCase):
    def test_every_dimension_documents_none_vs_not_applicable(self):
        props = SCHEMA["properties"]["structuring"]["properties"]
        for dim in ("limits", "other_conditions", "label_warnings", "footnotes"):
            d = props[dim]["description"]
            self.assertIn("not_applicable = kaynakta yapilandirilacak icerik YOK", d, dim)
            self.assertIn("none = icerik VAR ama hicbiri", d, dim)
        self.assertIn("footnotes", SCHEMA["properties"]["structuring"]["required"])


class TwoWayCheck(unittest.TestCase):
    def test_empty_column_none_is_error(self):
        r = {"raw_columns": {"max_concentration": "1 %", "other": "", "label_warnings": ""},
             "structuring": {"limits": "complete", "other_conditions": "none", "label_warnings": "not_applicable",
                             "footnotes": "not_applicable"}}
        self.assertTrue([p for p in V.structuring_value_problems(r) if "other_conditions=none" in p])

    def test_filled_column_not_applicable_is_error(self):
        r = {"raw_columns": {"max_concentration": "", "other": "pH < 4", "label_warnings": ""},
             "structuring": {"limits": "not_applicable", "other_conditions": "not_applicable",
                             "label_warnings": "not_applicable", "footnotes": "not_applicable"}}
        self.assertTrue([p for p in V.structuring_value_problems(r) if "other_conditions=not_applicable" in p])

    def test_vi_10_fixed(self):
        # EU-VI-10 h sutunu bos (raw_columns.other == ""); eksik olan satir dipnotu (7) "Benzophenone as an impurity
        # and/or degradation product of Octocrylene shall be kept at trace level." -> other_conditions not_applicable,
        # eksiklik structuring.footnotes'ta
        for rid in ("EU-VI-10", "TR-VI-10"):
            st = load(rid)["structuring"]
            self.assertEqual(st["other_conditions"], "not_applicable", rid)
            self.assertEqual(st["footnotes"], "partial", rid)


class FootnoteDimension(unittest.TestCase):
    def test_status_rule(self):
        self.assertEqual(E.footnote_status([]), "not_applicable")
        self.assertEqual(E.footnote_status([{"effect": "unstructured"}]), "none")
        self.assertEqual(E.footnote_status([{"effect": "unstructured"}, {"effect": "dates"}]), "partial")
        self.assertEqual(E.footnote_status([{"effect": "applied"}, {"effect": "informative"}]), "complete")

    def test_distribution_and_records(self):
        # Yalniz structuring'i olan kayitlar (kullanici karari): 1375 / 295 / 3 / 2; 2026-12-07 Ek IV turunda kosul
        # sutunu bos 192 Ek IV kaydina da structuring yazildi (hepsi dipnotsuz) -> not_applicable 1375 + 192 = 1567
        # 2026-12-14 kapanis turu G1.1: adinda kullanim/istisna kosulu olan 101 Ek II kaydi (dipnotsuz) -> 1668
        c, odd = Counter(), set()
        for p in glob.glob(str(ROOT / "rules" / "*" / "*.json")):
            r = json.loads(Path(p).read_text(encoding="utf-8"))
            st = r.get("structuring")
            if st:
                c[st["footnotes"]] += 1
                if st["footnotes"] in ("partial", "none"):
                    odd.add((r["rule_id"], st["footnotes"]))
        # G1.2: III-15a/15b g sutunu kaynak satir yapisindan etiketlendi; dipnot (4)/(5) (NaOH esasi + toplam) artik
        # uygulanabiliyor -> EU-III-15a partial ve EU/TR-III-15b none -> complete (295 + 3 = 298)
        # G2.3: 11 korunan pilota structuring eklendi; 5'inde kaynak hucrede dipnot isareti var ama footnotes[] yok
        # (pilotta islenmemis) -> none; 6'sinda dipnot yok -> not_applicable (1668 + 6 = 1674)
        self.assertEqual(dict(c), {"not_applicable": 1674, "complete": 298, "partial": 2, "none": 5})
        self.assertEqual(odd, {("EU-VI-10", "partial"), ("TR-VI-10", "partial"), ("EU-V-3", "none"), ("TR-V-3", "none"),
                               ("EU-VI-27a", "none"), ("TR-VI-27a", "none"), ("TR-III-328", "none")})


if __name__ == "__main__":
    unittest.main()
