"""
H10 (sema v1.2): scope.nanomaterial_covered / nanomaterial_basis.

Dayanak (beklenen degerler buradan turetilir; betik ciktisindan kopyalanmamistir):
  Preamble to Annexes II to VI, (3)
  AB: "Substances listed in Annexes III to VI do not cover nanomaterials, except where specifically mentioned."
  TR: "Spesifik olarak belirtildiği durumlar hariç olmak üzere, Ek III’den Ek VI’ya kadar olan eklerde listelenen
       maddeler nanomateryalleri kapsamaz."
Okuma:
  - Hukum yalniz Ek III-VI'yi sayar; Ek II'yi SAYMAZ -> Ek II kaydi maddenin nano formunu da kapsar (yasak).
  - Ek III-VI: "belirtildigi durumlar haric" -> nano acikca aniliyorsa kapsar; anilmiyorsa kapsamaz.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import nanomaterial as N  # noqa: E402
import rule_protection as P  # noqa: E402


def rule(annex, name="x", inci=None, form=None, raw=None, rid=None):
    s = {"name": name, "inci": inci, "cas": [], "ec": []}
    if form:
        s["form"] = form
    return {"rule_id": rid or f"EU-{annex}-1", "annex": annex, "substance": s,
            "scope": {"product_types": ["all"]}, "raw_columns": raw or {}}


class AnnexIINotExempted(unittest.TestCase):
    """Yasakli maddenin nano formu kapsam disi sayilmamali (projenin en buyuk yanlis negatifi riski)."""

    def test_banned_substance_nano_form_is_covered(self):
        # Hukum "Annexes III to VI" der; Ek II listede yok. EU-II-1727 "Silver (nano)" Ek II'de yasak:
        # nano formu kapsam DISI sayilirsa yasakli nano gumus serbest gorunur -> True, annex_ii_not_exempted
        self.assertEqual(N.nano_scope(rule("II", "Silver (nano) [1 nm < particle diameter ≤ 100 nm]")),
                         (True, "annex_ii_not_exempted"))

    def test_annex_ii_covers_nano_even_without_mention(self):
        # Ek II'de nano anilmasa da istisna uygulanmaz: yasakli maddenin (or. kursun) nano formu da yasak -> True
        self.assertEqual(N.nano_scope(rule("II", "Lead and its compounds")), (True, "annex_ii_not_exempted"))
        # TR metni de yalniz "Ek III’den Ek VI’ya kadar" der
        self.assertEqual(N.nano_scope(rule("II", "Kurşun ve bileşikleri", rid="TR-II-1")),
                         (True, "annex_ii_not_exempted"))

    def test_preamble_rule_excludes_annex_ii(self):
        # definitions/preamble.json'daki hukmun ek listesi metindeki "Annexes III to VI" araligi olmali; II yok
        self.assertEqual(N.exempt_annexes(), ("III", "IV", "V", "VI"))
        self.assertNotIn("II", N.exempt_annexes())


class AnnexIIIToVI(unittest.TestCase):
    def test_not_mentioned_not_covered(self):
        # Ek III-VI, nano anilmiyor: "do not cover nanomaterials" -> False, preamble_exemption
        for annex in ("III", "IV", "V", "VI"):
            self.assertEqual(N.nano_scope(rule(annex, "Benzoic acid")), (False, "preamble_exemption"), annex)

    def test_explicit_inci_or_form(self):
        # EU-VI-27a INCI "Titanium Dioxide (nano)": "except where specifically mentioned" -> True
        self.assertEqual(N.nano_scope(rule("VI", "Titanium dioxide", ["Titanium Dioxide (nano)"])),
                         (True, "explicitly_mentioned"))
        self.assertEqual(N.nano_scope(rule("III", "Hydroxyapatite", form="nano")), (True, "explicitly_mentioned"))

    def test_explicit_in_condition_text(self):
        # EU-IV-126a h: "Only nanomaterials having the following characteristics shall be allowed" -> acik anma
        self.assertEqual(N.nano_scope(rule("IV", "Silica", raw={"other": "Only nanomaterials having the following "
                                                                        "characteristics shall be allowed"})),
                         (True, "explicitly_mentioned"))
        # TR-IV-126a: "... aşağıdaki nitelikleri taşıyan nanomateryallere izin verilir"
        self.assertEqual(N.nano_scope(rule("IV", "Silika", raw={"other": "aşağıdaki nitelikleri taşıyan "
                                                                         "nanomateryallere izin verilir"})),
                         (True, "explicitly_mentioned"))

    def test_substring_is_not_a_mention(self):
        # EU/TR-III-149 "Allyl nonanoate" / "Allil nonanoat": allil esteri, nanomateryal DEGIL. Eski ice aktarici
        # alt dizeyle form=nano yaziyordu; True yazmak giris nano formu kapsiyor gibi gosterir (sahte izin) -> False
        self.assertEqual(N.nano_scope(rule("III", "Allyl nonanoate", ["Allyl nonanoate"])),
                         (False, "preamble_exemption"))
        self.assertEqual(N.nano_scope(rule("III", "Allil nonanoat", ["Allyl nonanoate"], rid="TR-III-149")),
                         (False, "preamble_exemption"))
        self.assertIsNone(N.NANO_WORD_RE.search("Allyl nonanoate; Isononanoate; izononanoat"))

    def test_negated_mention_is_not_coverage(self):
        # Olumsuz anma acik kapsam degildir; Ek III-VI'da guvenli yon False (nano formuna izin yok)
        self.assertEqual(N.nano_scope(rule("V", "X", raw={"other": "Non-nano grades only"})),
                         (False, "preamble_exemption"))


class PreambleIsTheSource(unittest.TestCase):
    def test_annex_list_must_match_text(self):
        # Ek listesi kodda sabitlenmez; preamble.json'daki liste metindeki aralikla celisirse durur
        tmp = Path(tempfile.mkdtemp()) / "preamble.json"
        bad = {"general_rules": [{"key": "nano_not_covered", "annexes": ["II", "III", "IV", "V", "VI"],
                                  "EU": "Substances listed in Annexes III to VI do not cover nanomaterials, "
                                        "except where specifically mentioned."}]}
        tmp.write_text(json.dumps(bad), encoding="utf-8")
        with self.assertRaises(SystemExit):
            N.exempt_annexes.__wrapped__(tmp)


class SchemaAndWrites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from jsonschema import Draft202012Validator
        cls.v = Draft202012Validator(json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8")))
        cls.base = json.loads((ROOT / "rules" / "eu" / "EU-II-1727.json").read_text(encoding="utf-8"))

    def errs(self, r):
        return list(self.v.iter_errors(r))

    def test_schema_rejects_annex_ii_false(self):
        r = json.loads(json.dumps(self.base))
        self.assertEqual(self.errs(r), [])
        r["scope"].update(nanomaterial_covered=False, nanomaterial_basis="preamble_exemption")
        self.assertTrue(self.errs(r))  # Ek II'de false ve preamble_exemption yasak
        r["scope"].update(nanomaterial_covered=False, nanomaterial_basis="annex_ii_not_exempted")
        self.assertTrue(self.errs(r))  # gerekce ile deger celisiyor
        del r["scope"]["nanomaterial_covered"]
        self.assertTrue(self.errs(r))  # zorunlu alan

    def test_in_place_insert_keeps_format(self):
        # Elle bicimli dosya: yalniz iki anahtar eklenir, diger satirlar aynen kalir
        text = '{\n  "rule_id": "EU-III-9",\n  "scope": {\n    "product_types": ["all"]\n  },\n  "x": [1, 2]\n}\n'
        out = N.insert_scope_keys(text, False, "preamble_exemption")
        self.assertEqual(json.loads(out)["scope"], {"product_types": ["all"], "nanomaterial_covered": False,
                                                    "nanomaterial_basis": "preamble_exemption"})
        self.assertIn('  "x": [1, 2]\n', out)  # elle bicim (tek satir dizi) korunur
        one_line = '{"rule_id": "EU-III-9", "scope": {"product_types": ["all"]}}'
        self.assertEqual(json.loads(N.insert_scope_keys(one_line, True, "explicitly_mentioned"))["scope"]
                         ["nanomaterial_basis"], "explicitly_mentioned")

    def test_protected_file_may_receive_nano_fields(self):
        # Korunan dosyaya v1.2 zorunlu alanlari eklenebilir (deftere yazilir); deger degistirilemez
        old = {"rule_id": "EU-V-99", "status": "auto_checked", "notes": "elle", "scope": {"product_types": ["all"]}}
        new = json.loads(json.dumps(old))
        new["scope"].update(nanomaterial_covered=False, nanomaterial_basis="preamble_exemption")
        allowed, blocked = P.classify_write(old, new)
        self.assertEqual(blocked, [])
        self.assertEqual({(p, ver) for p, _, ver in allowed},
                         {("scope.nanomaterial_covered", "v1.2"), ("scope.nanomaterial_basis", "v1.2")})


if __name__ == "__main__":
    unittest.main()
