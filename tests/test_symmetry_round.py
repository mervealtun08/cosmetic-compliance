"""
2. yeniden kontrol (review/recheck-results.json, 2026-11-26) ve AB-TR simetri kontrolu (scripts/check_symmetry.py)
ile bulunan hatalar icin regresyon testleri. Dizeler kural dosyalarindaki gercek kaynak metinleridir.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import enrich_conditions as E  # noqa: E402
from scope_parser import parse_scope  # noqa: E402
from subparts import split_subparts  # noqa: E402


def rule(f="", g="", h="", jur="EU", scope=None):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h)) if v}
    return {"rule_id": f"{jur}-III-1", "jurisdiction": jur, "annex": "III", "entry": "999999",
            "substance": {"name": "x", "cas": [], "ec": []},
            "scope": {"product_types": scope or parse_scope(f, h)[0]["product_types"]}, "raw_columns": raw}


def reqs(r, t):
    return [q for q in r.get("requirements", []) if q["type"] == t]


class S1Fluoride(unittest.TestCase):
    def test_tr_fluoride_group_total(self):  # TR-III-28...56
        new, st = E.enrich(rule("Ağız bakım ürünleri", "F olarak hesaplandığında % 0,15. Bu ekte izin verilen diğer Flor "
                                "bileşikleri ile karışım halinde kullanıldığında toplam F konsantrasyonu % 0,15’i geçmemeli",
                                jur="TR"))
        self.assertEqual(st["limits"], "complete")
        self.assertEqual((new["limits"][0]["max_percent"], new["limits"][0]["equivalent_to"]), (0.15, "F"))
        self.assertEqual(reqs(new, "group_total_max")[0]["value"], 0.15)


class S2Basis(unittest.TestCase):
    def test_en_after_mixing_unparenthesised_basis(self):  # EU-III-8
        new, st = E.enrich(rule("Hair dye substance in oxidative hair dye products", h=(
            "(a) General use (b) Professional use For (a) and (b): After mixing under oxidative conditions the maximum "
            "concentration applied to hair must not exceed 3 % calculated as free base")))
        self.assertEqual({l["equivalent_to"] for l in new["limits"]}, {"free base"})
        self.assertEqual(st["other_conditions"], "complete")

    def test_tr_after_mixing_basis_variants(self):  # TR-III-8, 206, 223
        for h, eq in (("Oksidatif koşullar altında karıştırıldıktan sonra saça uygulanan serbest baz olarak hesaplanan "
                       "maksimum konsantrasyon % 3’ü aşmamalıdır.", "serbest baz"),
                      ("Oksidatif koşullar altında karıştırıldıktan sonra saça uygulanan maksimum konsantrasyon % 2,5’i "
                       "aşmamalıdır (sülfat olarak hesaplandığında).", "sülfat"),
                      ("Oksidatif koşullar altında karıştırıldıktan sonra saça uygulanan maksimum konsantrasyon % 2’yi "
                       "aşmamalıdır (hidroklorür olarak).", "hidroklorür")):
            new, st = E.enrich(rule("Okside edici saç boyalarında kullanılan saç boya maddeleri", h=h, jur="TR"))
            self.assertEqual(new["limits"][0]["equivalent_to"], eq, h)
            self.assertEqual(st["other_conditions"], "complete", h)

    def test_alternative_expression_is_second_limit(self):  # III-203
        new, _ = E.enrich(rule("(a) Hair dye substance in oxidative hair dye products (b) Hair dye substance in "
                               "non-oxidative hair dye products", "(b) 0,68 % as free base (1,0 % as dihydrochloride)"))
        got = sorted((l["max_percent"], l["equivalent_to"]) for l in new["limits"] if "max_percent" in l)
        self.assertEqual(got, [(0.68, "free base"), (1.0, "dihydrochloride")])

    def test_whole_column_basis_sentence(self):  # III-2b
        for g, eq in (("(a) 8 % (b) 11 % The abovementioned percentages are calculated as thioglycolic acid",
                       "thioglycolic acid"),
                      ("(a) % 8 (b) % 11 Yukarıda belirtilen yüzdeler tiyoglikolik asit olarak hesaplanmıştır.",
                       "tiyoglikolik asit")):
            new, st = E.enrich(rule("Hair waving or straightening products", g))
            # kapanis turu G2.1: f iki tipe eslenir (dalgalandirici + duzlestirici) -> her deger iki sinir
            self.assertEqual([l["equivalent_to"] for l in new["limits"]], [eq, eq, eq, eq])
            self.assertEqual(st["limits"], "complete")

    def test_after_mixing_for_use(self):  # III-14 / III-94
        for g in ("0,02 % (after mixing for use)", "%0,7 (kullanım için karıştırıldıktan sonra)"):
            self.assertEqual(E.parse_value(g)[6], "after_mixing_for_use")


class S4S5S6Conditions(unittest.TestCase):
    def test_secondary_amine_raw_materials_not_impurity(self):  # EU-III-62
        new, st = E.enrich(rule(h="— Maximum secondary amine content: 0,5 % (applies to raw materials) — "
                                  "Maximum nitrosamine content: 50 μg/kg"))
        q = reqs(new, "max_secondary_amine_content")[0]
        self.assertEqual((q["value"], q.get("applies_to_raw_materials")), (0.5, True))
        self.assertFalse(reqs(new, "max_impurity_content"))
        self.assertEqual(st["other_conditions"], "complete")

    def test_secondary_amine_in_g_column(self):  # III-60
        new, st = E.enrich(rule(g="Maximum secondary amine content: 0,5 %", scope=["all"]))
        self.assertEqual(reqs(new, "max_secondary_amine_content")[0]["value"], 0.5)
        self.assertEqual(st["limits"], "complete")

    def test_en_variants(self):
        cases = [
            ("The presence of the substance or substances shall be indicated as ‘Cananga Odorata Oil/Extract’ in the list "
             "of ingredients referred to in Article 19(1), point (g), when the concentration exceeds of the substance or "
             "substances: — 0,001 % in leave-on products — 0,01 % in rinse-off products.", "ingredient_list_declaration"),
            ("Maximum concentration of peanut proteins: 0,5 ppm ( 22 )", "max_impurity_content"),
            ("Purity criteria as set out in Commission Directive 95/45/EC (E 150a-d)", "purity_criteria_reference"),
            ("Di-n-hexyl phthalate (DnHexP) as an unavoidable trace impurity in DHHB must not exceed 10 ppm.",
             "max_impurity_content"),
        ]
        for h, t in cases:
            new, st = E.enrich(rule(h=h, scope=["all"]))
            self.assertTrue(reqs(new, t), h)
            # kapanis turu G3.1: max_impurity_content'in olculdugu taban kaynakta yazmiyorsa (yer fistigi proteini) ya
            # da "impurity in X"teki X kaydin kendi maddesi degilse (sentetik kaydin adi "x") boyut kismi kalir
            want = "partial" if t == "max_impurity_content" else "complete"
            self.assertEqual(st["other_conditions"], want, h)

    def test_tr_variants(self):
        cases = [
            ("Aerosollerde (spreylerde) kullanılmamalıdır.", "no_aerosol_spray"),  # v1.7: bicim yasagi
            ("Nihai kullanıcının akciğerlerinin solunum yoluyla maruziyetine yol açabilecek uygulamalarda kullanılmamalıdır.",
             "no_inhalation_exposure"),
            ("Sekonder ve/veya tersiyer aminlerle ya da nitrozamin oluşturabilecek diğer maddelerle kullanılmamalıdır.",
             "no_nitrosating_agents"),
            ("Yalnızca profesyonel kullanım", "professional_use_only"),
        ]
        for h, t in cases:
            new, st = E.enrich(rule(h=h, jur="TR", scope=["all"]))
            self.assertTrue(reqs(new, t), h)
            self.assertEqual(st["other_conditions"], "complete", h)

    def test_tr_impurity_list_unit_before_value(self):  # TR-IV-51
        new, st = E.enrich(rule(h="Saflık kriterleri: anilin ≤ %0,2 2-naftol ≤ %0,2 4-amino azobenzen ≤ %0,1", jur="TR",
                                scope=["all"]))
        self.assertEqual([q["value"] for q in reqs(new, "max_impurity_content")], [0.2, 0.2, 0.1])
        self.assertEqual(st["other_conditions"], "complete")

    def test_duplicated_source_sentence(self):  # TR-III-88
        new, st = E.enrich(rule(h="Peroksit değeri 20 mmol/L’den az (15) listesinde belirtilmiş olmalıdır. "
                                  "Peroksit değeri 20 mmol/L’den az (15)", jur="TR", scope=["all"]))
        self.assertEqual(len(reqs(new, "max_peroxide_value")), 1)


class S7S8Limits(unittest.TestCase):
    def test_tr_value_then_product_without_labels(self):  # TR-III-96
        new, st = E.enrich(rule("Ağız bakım ürünleri hariç, tüm kozmetik ürünler",
                                "%1,0 saf kokularda %0,4 tuvalet sularında (eau de toilette) (c) %0,03 diğer ürünlerde",
                                jur="TR"))
        got = [(l["subpart"], l["applies_to"], l["max_percent"]) for l in new["limits"]]
        self.assertEqual(got, [("a", "fine_fragrance", 1.0), ("b", "eau_de_toilette", 0.4), ("c", "other_products", 0.03)])

    def test_intersection_limit(self):  # III-286
        new, st = E.enrich(rule("(a) Rinse-off hair products (b) Leave-on face products", "(a) 2,5 % (b) 0,5 %"))
        # v1.6: kesişim YALNIZ applies_to_all_of ile; applies_to yazılmaz ("intersection" işareti sözlükten kalktı)
        self.assertEqual([(l.get("applies_to"), l["applies_to_all_of"]) for l in new["limits"]],
                         [(None, ["rinse_off_products", "hair_products"]),
                          (None, ["leave_on_products", "face_products"])])
        self.assertEqual(st["limits"], "complete")

    def test_concurrent_limits_different_bases(self):  # III-50
        new, st = E.enrich(rule("Anti-perspirants", "20 % (as anhydrous aluminium zirconium chloride hydroxide) "
                                                    "5,4 % (as zirconium)"))
        self.assertEqual(sorted(l["max_percent"] for l in new["limits"]), [5.4, 20.0])
        self.assertEqual(st["limits"], "complete")

    def test_value_leaked_into_product_column(self):  # EU-V-58
        self.assertEqual(E.product_types_for("Other products: (b) 0,4 %"), ["other_products"])


class S9Narrowing(unittest.TestCase):
    def test_toothpaste_children(self):  # EU-V-23 / V-25
        new, st = E.enrich(rule(h="Not to be used in toothpaste intended for children under 6 years of age.", scope=["all"]))
        q = reqs(new, "not_for_children_under_age")[0]
        self.assertEqual((q["value"], q["product_types"]), (6.0, ["toothpaste"]))
        self.assertFalse(reqs(new, "excluded_product_types"))

    def test_exception_reference_is_not_a_subpart(self):  # III-324 (k)
        for h in ("Not to be used in preparations for children under 6 years of age, with the exception of (k) "
                  "‘Toothpaste’.", "“Diş Macunu” (k) hariç, 6 yaş altı çocuklara yönelik preparatlarda kullanılmaz."):
            self.assertEqual([lab for lab, _ in split_subparts(h)], [[]], h)
            new, st = E.enrich(rule("(k) Toothpaste", h=h, scope=["oral_products"]))
            q = reqs(new, "not_for_children_under_age")[0]
            self.assertNotIn("subparts", q)
            self.assertEqual(q["except_product_types"], ["toothpaste"])

    def test_tr_exception_bath_shampoo(self):  # TR-V-56 (a)
        new, _ = E.enrich(rule(h="(a) Banyo ürünleri, duş jelleri ve şampuan hariç olmak üzere, 3 yaş altı çocuklara "
                                 "yönelik ürünlerde kullanılmamalıdır.", jur="TR", scope=["all"]))
        q = reqs(new, "not_for_children_under_age")[0]
        self.assertEqual(q["except_product_types"], ["bath_shower_products", "shampoo"])

    def test_ratio_and_e_number_ranges_are_not_labels(self):  # TR-V-52, EU-IV-146
        self.assertEqual([lab for lab, _ in split_subparts("TiO2 üzerinde % 20 (a/a) AgCl.")], [[]])
        self.assertEqual([lab for lab, _ in split_subparts("Directive 95/45/EC (E 150a-d)")], [[]])


if __name__ == "__main__":
    unittest.main()
