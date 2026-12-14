"""
Ice aktarici duzeltme turu (2026-12-06): iki kademeli alt bent, uyari basliklari, TR saflik, nano formu, is_group /
matching ayrimi, INCI baglac artigi, mg/kg. Beklenen degerler kaynak metinden; alinti yorumda.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_conditions as E  # noqa: E402
from nanomaterial import nano_only_form  # noqa: E402
from source_text import split_inci_joiners  # noqa: E402
from substance_group import is_group_name, set_group_fields  # noqa: E402
from subparts import split_subparts  # noqa: E402


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


def reqs(rule, t):
    return [q for q in rule.get("requirements", []) if q["type"] == t]


class NestedSubparts(unittest.TestCase):
    def test_roman_after_letter_and_alone(self):
        # EU-III-2a g: "(a) (i) 8 % (ii) 11 % (b) 5 % ..."; TR-III-15a g: "(b) (i) % 2 ( 4) (b) (ii) % 4,5 ( 4)"
        self.assertEqual([l for l, _ in split_subparts("(a) (i) 8 % (ii) 11 % (b) 5 %")], [["a(i)"], ["a(ii)"], ["b"]])
        self.assertEqual([l for l, _ in split_subparts("(a) % 5 (b) (i) % 2 (b) (ii) % 4,5")],
                         [["a"], ["b(i)"], ["b(ii)"]])

    def test_letter_i_without_roman_ii_is_ninth_subpart(self):
        # EU-III-324 f: "(h) Hand wash (i) Hydroalcoholic-based fragrances" -> (i) dokuzuncu harf bendi, roma rakami degil
        self.assertEqual([l for l, _ in split_subparts("(h) Hand wash (i) Hydroalcoholic-based fragrances (j) Lip")],
                         [["h"], ["i"], ["j"]])
        self.assertIn("i", {l.get("subpart") for l in load("EU-III-324")["limits"]})

    def test_iii_2a_limits(self):
        # EU-III-2a g "(a) (i) 8 % (ii) 11 % (b) 5 % (c) 2 % (d) 11 %" -> 5 sinir; "g: (a) (i)..." unparsed'dan kalkar
        for rid in ("EU-III-2a", "TR-III-2a"):
            r = load(rid)
            # kapanis turu G2.1: "(a) Hair waving or straightening products" iki tip (dalgalandirici + duzlestirici;
            # birlesim -> her tipe ayri sinir, D4), "(b) Depilatories" tuy dokucu, "(d) eyelash waving" kirpik permasi
            self.assertEqual([(l["subpart"], l["max_percent"], l.get("applies_to")) for l in r["limits"]],
                             [("a(i)", 8.0, "hair_waving_products"), ("a(i)", 8.0, "hair_straightening_products"),
                              ("a(ii)", 11.0, "hair_waving_products"), ("a(ii)", 11.0, "hair_straightening_products"),
                              ("b", 5.0, "depilatory_products"), ("c", 2.0, None), ("d", 11.0, "eyelash_waving_products")],
                             rid)
            self.assertFalse([u for u in r["structuring"].get("unparsed", []) if u.startswith(("g:", "h:"))], rid)

    def test_tr_iii_2a_use_types_follow_g_order(self):
        # TR-III-2a h "(a) Genel kullanım ... pH 7 – 9,5 Profesyonel kullanım ... pH 7 – 9,5" (h'de (i)/(ii) yok);
        # g "(a) (i) % 8 (ii) % 11"; i "(a) (ii), (d) Sadece profesyonel kullanım içindir" -> genel a(i), profesyonel a(ii)
        r = load("TR-III-2a")
        self.assertEqual([q["subparts"] for q in reqs(r, "general_use")], [["a(i)"]])
        self.assertEqual([q["subparts"] for q in reqs(r, "professional_use_only")], [["a(ii)"], ["d"]])
        # celiskili cift (ikisi birden subparts ["a"]) kalkti
        self.assertFalse([q for q in r["requirements"] if q.get("subparts") == ["a"]
                          and q["type"] in ("general_use", "professional_use_only")])

    def test_tr_iii_15a(self):
        # TR-III-15a h "(b) (i) Genel Kullanım (b) (ii) Profesyonel Kullanım" -> sinirlar ve kullanim turu b(i)/b(ii)
        r = load("TR-III-15a")
        self.assertEqual([(l["subpart"], l["max_percent"]) for l in r["limits"] if "max_percent" in l],
                         [("a", 5.0), ("b(i)", 2.0), ("b(ii)", 4.5)])
        # kapanis turu G1.2: g'de degeri olmayan (c) ve (d) bentleri kaybolmaz (no_maximum)
        self.assertEqual([(l["subpart"], l.get("applies_to")) for l in r["limits"] if l.get("no_maximum")],
                         [("c", "depilatory_products"), ("d", "other_products")])
        self.assertEqual([q["subparts"] for q in reqs(r, "professional_use_only")], [["b(ii)"]])


class LabelHeaders(unittest.TestCase):
    HEADERS = ("Kullanım koşulları", "Etikette belirtilecek", "Conditions of use", "Warnings to be printed",
               "Warnings:", "Uyarılar:")

    def test_no_header_text_in_warnings(self):
        for rid in ("EU-III-2a", "TR-III-2a", "EU-III-2b", "TR-III-2b"):
            for q in reqs(load(rid), "label_warning"):
                self.assertFalse([h for h in self.HEADERS if h in q["text"]], (rid, q["text"]))

    def test_subparts_as_in_source(self):
        # EU-III-2a i "Warnings to be printed on the label: (a)(i) (b) (c) Contains thioglycolate ... (a)(ii) (d) For
        # professional use only ..."; TR "(a) (i), (b), (c) Tiyoglikolat içerir ... (a) (ii), (d) Sadece profesyonel"
        for rid in ("EU-III-2a", "TR-III-2a"):
            subs = [q.get("subparts") for q in reqs(load(rid), "label_warning")]
            self.assertIn(["a(i)", "b", "c"], subs, rid)
            self.assertIn(["a(ii)", "d"], subs, rid)

    def test_header_closes_label_group(self):
        # EU-III-2b i "... Wear suitable gloves Warnings: Contains thioglycolate ... (b) For professional use only" ->
        # baslik sonrasi etiketsiz uyari kuralin tamamina ait (onceki "(a) (b)" grubuna yapismaz)
        w = E.build_label_warnings("Conditions of use: (a) (b) Wear suitable gloves Warnings: Contains thioglycolate "
                                   "(b) For professional use only")
        self.assertEqual([(q.get("subparts"), q["text"]) for q in w],
                         [(["a", "b"], "Wear suitable gloves"), (None, "Contains thioglycolate"),
                          (["b"], "For professional use only")])


class TrPurity(unittest.TestCase):
    def test_normalization_five_spellings(self):
        # TR-IV-126 "Saflık > % 97", TR-VI-29 "Saflık ≥ % 98", TR-VI-34 "Saflık ≥ 97 %", TR-VI-23a "Saflık ≥ 98.5 olmalı"
        self.assertEqual(E.normalize_purity("Saflık > % 97"), (97.0, ">"))
        self.assertEqual(E.normalize_purity("Saflık ≥ % 98"), (98.0, ">="))
        self.assertEqual(E.normalize_purity("Saflık ≥ 97 %"), (97.0, ">="))
        self.assertEqual(E.normalize_purity("Saflık ≥ 98.5 olmalı"), (98.5, ">="))  # isaretsiz: yuzde (DECISIONS)
        self.assertEqual(E.normalize_purity("Saflık ≥ 98,5 %"), (98.5, ">="))

    def test_tr_records_get_min_purity(self):
        want = {"TR-IV-126": (97.0, ">"), "TR-IV-126a": (97.0, ">"), "TR-VI-23a": (98.5, ">="),
                "TR-VI-29": (98.0, ">="), "TR-VI-34": (97.0, ">=")}
        for rid, (v, op) in want.items():
            self.assertEqual([(q["value"], q["operator"], q["unit"]) for q in reqs(load(rid), "min_purity")],
                             [(v, op, "%")], rid)

    def test_purity_criteria_list_is_not_threshold(self):
        # TR-IV-51 "Saflık kriterleri: anilin ≤ %0,2 ..." -> safsizlik listesi, min_purity DEGIL
        new, _ = E.enrich({"rule_id": "TR-IV-1", "jurisdiction": "TR", "annex": "IV", "entry": "1",
                           "substance": {"name": "x", "cas": [], "ec": []}, "scope": {"product_types": ["all"]},
                           "raw_columns": {"other": "Saflık kriterleri: anilin ≤ %0,2 2-naftol ≤ %0,2"}})
        self.assertFalse(reqs(new, "min_purity"))
        self.assertEqual(len(reqs(new, "max_impurity_content")), 2)


class NanoForm(unittest.TestCase):
    def test_including_as_nanomaterial_has_no_form(self):
        # EU-VI-29 "1,3,5-Triazine, 2,4,6-tris[1,1'-biphenyl]-4-yl-, including as nanomaterial" /
        # TR "... nanomateryal olarak içeren"; INCI "Tris-biphenyl triazine, Tris-biphenyl triazine (nano)"
        for rid in ("EU-VI-29", "TR-VI-29"):
            r = load(rid)
            self.assertNotIn("form", r["substance"], rid)
            self.assertTrue(r["scope"]["nanomaterial_covered"], rid)  # nano kapsami yine acik

    def test_nano_only_entries_keep_form(self):
        # EU-VI-30a INCI "Zinc Oxide (nano)" (ayri non-nano kardesi VI-30 var) -> form nano kalir
        self.assertEqual(load("EU-VI-30a")["substance"].get("form"), "nano")
        self.assertTrue(nano_only_form("Zinc oxide", "Zinc Oxide (nano)"))
        self.assertFalse(nano_only_form("..., nanomateryal olarak içeren", "Tris-biphenyl triazine (nano)"))


class GroupAndMatching(unittest.TestCase):
    def test_group_from_name_text(self):
        self.assertTrue(is_group_name("Thioglycolic acid and its salts", "EU"))
        self.assertTrue(is_group_name("İnorganik sülfitler ve bisülfitler", "TR"))
        self.assertTrue(is_group_name("Kurşun ve bileşikleri", "TR"))
        self.assertFalse(is_group_name("Nitric acid, nickel salt", "EU"))  # tekil tuz: belirli madde
        self.assertFalse(is_group_name("Reaction mass of: Ca salicylates ...; Ca phenates ...", "EU"))  # tek UVCB

    def test_compound_word_plural_family(self):
        # EU-II-1485 "1,2-Benzenedicarboxylic acid; di-C6-8-branched alkylesters, C7-rich" / TR-II-1485 "... di-C6-8-dallı
        # yapıda alkilesterleri ..." -> bilesik kelime sonunda COGUL aile ifadesi: grup (AB-TR simetrik)
        for rid in ("EU-II-1485", "TR-II-1485"):
            self.assertTrue(load(rid)["substance"].get("is_group"), rid)
        self.assertTrue(is_group_name("Nitroderivatives of carbazole", "EU"))  # EU-II-72

    def test_compound_word_singular_is_specific(self):
        # EU-II-1151 "dipentylester", TR-II-1151 "dipentilester", TR-VI-28 "Hekzilester", EU-II-1486 "diester of ..."
        # -> tekil bicim belirli maddedir, grup degil
        for rid in ("EU-II-1151", "TR-II-1151", "TR-VI-28", "EU-II-1486"):
            self.assertNotIn("is_group", load(rid)["substance"], rid)
        self.assertFalse(is_group_name("Benzoik asit, 2-[-4-(dietilamino)-2-hidroksibenzoil]-. Hekzilester", "TR"))

    def test_eu_ii_1155_not_group_but_manual(self):
        # EU-II-1155 tekil azo boyasi; CAS yok, EC var -> grup DEGIL; CAS ve INCI yok -> manual_review
        s = load("EU-II-1155")["substance"]
        self.assertNotIn("is_group", s)
        self.assertEqual(s.get("matching"), "manual_review")

    def test_fields_independent(self):
        s = set_group_fields({"name": "Lead and its compounds", "inci": None, "cas": ["7439-92-1"], "ec": []}, "EU")
        self.assertEqual((s.get("is_group"), s.get("matching")), (True, None))
        s = set_group_fields({"name": "Cobalt lithium nickel oxide", "inci": None, "cas": [], "ec": ["442-750-5"]}, "EU")
        self.assertEqual((s.get("is_group"), s.get("matching")), (None, "manual_review"))


class InciJoiners(unittest.TestCase):
    def test_plus_and_comma_are_joiners(self):
        # EU-III-250 c "HC Red No 10 + HC Red No 11"; V-17 c "Phenyl Mercuric Acetate, Phenyl Mercuric Benzoate"
        self.assertEqual(split_inci_joiners("HC Red No 10 + HC Red No 11"), ["HC Red No 10", "HC Red No 11"])
        self.assertEqual(split_inci_joiners("HC Red No 10 HC Red No 11 +"), ["HC Red No 10 HC Red No 11"])
        self.assertEqual(split_inci_joiners("(+)-Limonene"), ["(+)-Limonene"])  # ad icindeki isaret korunur

    def test_library_has_no_joiner_residue(self):
        import glob
        bad = []
        for p in glob.glob(str(ROOT / "rules" / "*" / "*.json")):
            s = json.loads(Path(p).read_text(encoding="utf-8"))["substance"]
            for i in (s.get("inci") or []) + [c.get("inci") or "" for c in s.get("components", [])]:
                if i.strip().endswith(("+", ",")) or i.strip().startswith(("+", ",")):
                    bad.append((p, i))
        self.assertEqual(bad, [])
        for rid in ("EU-III-250", "TR-III-250"):
            self.assertEqual(load(rid)["substance"]["inci"], ["HC Red No 10", "HC Red No 11"], rid)


class MgPerKg(unittest.TestCase):
    def test_iii_194(self):
        # EU/TR-III-194 g "100 mg/kg" -> 100 mg/kg = 100 ppm = %0,01; kaynak birim source_text'te
        for rid in ("EU-III-194", "TR-III-194"):
            r = load(rid)
            self.assertEqual([(l["max_percent"], l["source_text"]) for l in r["limits"]], [(0.01, "100 mg/kg")], rid)
            self.assertEqual(r["structuring"]["limits"], "complete", rid)

    def test_parse_value_mg_kg(self):
        self.assertAlmostEqual(E.parse_value("100 mg/kg")[0], 0.01)
        self.assertAlmostEqual(E.parse_value("5 mg / kg")[0], 0.0005)


if __name__ == "__main__":
    unittest.main()
