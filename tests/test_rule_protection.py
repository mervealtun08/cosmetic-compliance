"""
rule_protection iki kip (2026-12-02): korunan dosyada deger uzerine yazma YASAK; semanin zorunlu kildigi eksik alan
EKLENEBILIR ve deftere yazilir; bunun disindaki her yazma engellenir ve raporlanir.
Girdiler sentetiktir; gercek kural dosyalari ve defter kullanilmaz (gecici dizin).
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import rule_protection as P  # noqa: E402

AUTO = "Otomatik aktarım (x)"


def rule(status="auto_checked", reqs=None, notes=AUTO, dates=None):
    return {"rule_id": "EU-V-99", "status": status, "notes": notes,
            "dates": dates or {"applies_from": "2020-01-01", "placing_prohibited_from": None},
            "requirements": reqs if reqs is not None else
            [{"type": "not_for_children_under_age", "value": 3.0, "source_text": "children under 3 years"}]}


def with_op(r, **extra):
    r = json.loads(json.dumps(r))
    r["requirements"][0].update({"operator": "<", **extra})
    return r


class Modes(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.file = self.tmp / "EU-V-99.json"
        self.guard = P.Guard("test", ledger=self.tmp / "ledger.json", blocked_path=self.tmp / "blocked.json",
                             report=self.tmp / "report.md")

    def write(self, old, new):
        self.file.write_text(json.dumps(old), encoding="utf-8")
        ok = self.guard.write(self.file, old, new, json.dumps(new))
        return ok, json.loads(self.file.read_text(encoding="utf-8"))

    def test_schema_required_addition_allowed_and_logged(self):
        # korunan dosyaya şemanın zorunlu kıldığı operator eklenir; değer / sürüm / yol deftere
        old = rule()
        ok, on_disk = self.write(old, with_op(old, operator_source="condition_text"))
        self.assertTrue(ok)
        self.assertEqual(on_disk["requirements"][0]["operator"], "<")
        self.guard.finish()
        ledger = json.loads((self.tmp / "ledger.json").read_text(encoding="utf-8"))
        self.assertEqual([(e["path"], e["value"], e["schema_version"]) for e in ledger],
                         [("requirements[0].operator", "<", "v1.0"),
                          ("requirements[0].operator_source", "condition_text", "v1.1")])
        self.assertIn("requirements[0].operator", (self.tmp / "report.md").read_text(encoding="utf-8"))

    def test_value_overwrite_blocked(self):
        # korunan dosyada var olan değer (yaş 3 -> 6) asla değişmez, aynı yazmadaki izinli ekleme de yazılmaz
        old = rule()
        new = with_op(old, operator_source="condition_text")
        new["requirements"][0]["value"] = 6.0
        ok, on_disk = self.write(old, new)
        self.assertFalse(ok)
        self.assertEqual(on_disk, old)
        self.assertEqual([(b["path"], b["why"]) for b in self.guard.blocked],
                         [("requirements[0].value", "deger uzerine yazma")])

    def test_non_required_addition_blocked(self):
        # şemanın zorunlu kılmadığı alan (needs_review, yeni koşul) ve null doldurma korunan dosyada engellenir
        old = rule()
        new = json.loads(json.dumps(old))
        new["requirements"][0]["needs_review"] = True
        new["dates"]["placing_prohibited_from"] = "2030-01-01"
        ok, on_disk = self.write(old, new)
        self.assertFalse(ok)
        self.assertEqual(on_disk, old)
        self.assertEqual(sorted(b["why"] for b in self.guard.blocked),
                         ["null alan doldurma (sema geregi degil)", "sema geregi olmayan ekleme"])

    def test_list_length_change_blocked(self):
        old = rule()
        new = json.loads(json.dumps(old))
        new["requirements"].append({"type": "general_use", "source_text": "x"})
        self.assertFalse(self.write(old, new)[0])

    def test_unprotected_file_free(self):
        old = rule(status="draft")
        new = json.loads(json.dumps(old))
        new["requirements"][0]["value"] = 6.0
        ok, on_disk = self.write(old, new)
        self.assertTrue(ok)
        self.assertEqual(on_disk["requirements"][0]["value"], 6.0)
        self.guard.finish()
        self.assertEqual(json.loads((self.tmp / "ledger.json").read_text(encoding="utf-8")), [])  # defter yalnız korunan

    def test_ledger_is_append_only_and_blocked_is_per_script(self):
        (self.tmp / "ledger.json").write_text(json.dumps([{"date": "d", "rule_id": "EU-V-56", "file": "f",
                                                           "path": "p", "value": "<", "schema_version": "v1.0",
                                                           "script": "s", "protection": "x"}]), encoding="utf-8")
        old = rule()
        self.write(old, with_op(old, operator_source="condition_text"))
        self.guard.finish()
        ledger = json.loads((self.tmp / "ledger.json").read_text(encoding="utf-8"))
        self.assertEqual(ledger[0]["rule_id"], "EU-V-56")  # eski kayıt yerinde, ilk sırada
        self.assertEqual(len(ledger), 3)


class Paths(unittest.TestCase):
    def test_diff_paths(self):
        over, add = P.diff_paths({"a": {"b": 1, "c": [1, 2]}, "d": None}, {"a": {"b": 2, "c": [1, 2], "e": 3}, "d": 4})
        self.assertEqual(sorted(over), [("a.b", 1, 2), ("d", None, 4)])
        self.assertEqual(add, [("a.e", 3)])

    def test_pattern(self):
        self.assertEqual(P.path_pattern("requirements[12].operator"), "requirements[].operator")
        self.assertIn(P.path_pattern("requirements[3].operator_source"), P.SCHEMA_REQUIRED_ADDITIONS)


if __name__ == "__main__":
    unittest.main()
