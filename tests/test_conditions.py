"""
enrich_conditions.py icin regresyon testleri (gercek AB/TR kaynak dizeleri).
Calistirma:  py -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import enrich_conditions as E  # noqa: E402


def rule(f="", g="", h="", i="", jur="EU", scope=None):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h),
                             ("label_warnings", i)) if v}
    return {"rule_id": f"{jur}-III-1", "jurisdiction": jur, "annex": "III", "entry": "1",
            "scope": {"product_types": scope or ["all"]}, "raw_columns": raw}


class Subparts(unittest.TestCase):
    def test_grouped_labels(self):
        self.assertEqual(E.split_subparts("For (a) and (b): 0,05 %"), [(["a", "b"], "0,05 %")])

    def test_tr_group_and_no_space_label(self):
        # TR-III-219: "a)Oksidatif ..." ve "(a) ve (b) için:"
        out = E.split_subparts("a)Oksidatif X. (a) ve (b) için: — Nitroza edici madde/maddelerle kullanmayınız.")
        self.assertEqual([l for l, _ in out], [["a"], ["a", "b"]])

    def test_article_reference_is_not_a_subpart(self):
        out = E.split_subparts("indicated in the list of ingredients referred to in Article 19(1), point (g), when")
        self.assertEqual(len(out), 1)
        self.assertIn("point (g)", out[0][1])

    def test_subpart_ranges(self):
        # III-297: "(a) to (e)" / TR "(a) dan (e) ye" tum bentleri kapsar; III-382: "(a) – (e)"
        for t in ("(a) to (e): X", "(a) dan (e) ye: X", "(a) – (e) X"):
            self.assertEqual(E.split_subparts(t), [(["a", "b", "c", "d", "e"], "X")], t)

    def test_nested_roman_split(self):
        # 2026-12-06: EU-III-2a g "(a) (i) 8 % (ii) 11 % (b) 5 %" -> alt-alt bent etiketleri (onceden bolunmuyordu)
        out = E.split_subparts("(a) (i) 8 % (ii) 11 % (b) 5 %")
        self.assertEqual(out, [(["a(i)"], "8 %"), (["a(ii)"], "11 %"), (["b"], "5 %")])


class Values(unittest.TestCase):
    def test_simple_and_tr(self):
        self.assertEqual(E.parse_value("0,4 %")[:2], (0.4, "as_is"))
        self.assertEqual(E.parse_value("% 0,5")[:2], (0.5, "as_is"))

    def test_equivalent_basis(self):
        self.assertEqual(E.parse_value("6 % (as NH 3 )")[1:3], ("as_equivalent", "NH 3"))
        self.assertEqual(E.parse_value("%6 (NH3 olarak)")[1:3], ("as_equivalent", "NH3"))

    def test_two_values_with_two_bases_rejected(self):
        # EU-III-50: iki deger tek parcada -> yapilandirilmaz
        self.assertIsNone(E.parse_value("20 % (as anhydrous aluminium zirconium chloride hydroxide) 5,4 % (as zirconium)"))
        self.assertIsNone(E.parse_value("%18 (borik asit olarak) %8 (borik asit olarak)"))

    def test_tr_prefix_basis_and_sentence_tail(self):
        # TR-III-26
        v = E.parse_value("F olarak hesaplandığında % 0,15. Bu ekte izin verilen diğer Flor bileşikleri ile "
                          "karışım halinde kullanıldığında toplam F konsantrasyonu % 0,15’i geçmemelidir.")
        self.assertEqual(v[:3], (0.15, "as_equivalent", "F"))
        self.assertTrue(v[4].startswith("Bu ekte"))

    def test_footnote_and_date_prefix(self):
        self.assertEqual(E.parse_value("1,5 % ( 4 )")[0], 1.5)
        self.assertEqual(E.parse_value("As from 3 September 2017: 0,5 %")[0], 0.5)


class Limits(unittest.TestCase):
    def test_subparts_map_to_product_types(self):
        new, st = E.enrich(rule("(a) Leave-on products (b) Rinse-off products", "(a) 0,1 % (b) 0,2 %",
                                scope=["leave_on_products", "rinse_off_products"]))
        self.assertEqual([(l["subpart"], l["applies_to"], l["max_percent"]) for l in new["limits"]],
                         [("a", "leave_on_products", 0.1), ("b", "rinse_off_products", 0.2)])
        self.assertEqual(st["limits"], "complete")

    def test_unlabelled_multiple_values_not_distributed(self):
        # EU-III-57: "3,5 % ... 2,1 % ..." etiketsiz -> hicbir alt bende yazilmaz
        g = ("3,5 % (as strontium). When mixed with other permitted strontium compounds the total strontium content "
             "must not exceed 3,5 % 2,1 % (as strontium). When mixed with other permitted strontium compounds the "
             "total strontium content must not exceed 2,1 %")
        new, st = E.enrich(rule("(a) Toothpaste (b) Hair products", g))
        self.assertNotIn("limits", new)
        self.assertNotIn("requirements", new)
        self.assertEqual(st["limits"], "none")

    def test_group_total(self):
        new, st = E.enrich(rule("Oral products", "0,15 % calculated as F. When mixed with other fluorine compounds "
                                "permitted under this Annex, total F concentration must not exceed 0,15 %",
                                scope=["oral_products"]))
        self.assertEqual(st["limits"], "complete")
        g = [q for q in new["requirements"] if q["type"] == "group_total_max"]
        self.assertEqual((g[0]["value"], g[0]["text"]), (0.15, "fluorine compounds"))

    def test_existing_importer_limits_untouched(self):
        r = rule("", "0,5 %")
        r["limits"] = [{"applies_to": "all", "max_percent": 0.5, "basis": "as_acid",
                        "concentration_in": "ready_for_use_preparation"}]
        new, _ = E.enrich(r)
        self.assertEqual(new["limits"], r["limits"])


class OtherConditions(unittest.TestCase):
    def test_after_mixing_tr_unlabelled_goes_to_oxidative_only(self):
        # TR-III-248: TR'de ilk cumlenin (a) etiketi yok
        f = ("(a) Okside edici saç boyalarında kullanılan saç boya maddeleri "
             "(b) Okside edici olmayan saç boyalarında kullanılan saç boya maddeleri")
        h = "Oksidatif koşullar altında karıştırıldıktan sonra saça uygulanan maksimum konsantrasyon % 3,0’ı aşmamalıdır."
        new, _ = E.enrich(rule(f, "(b) % 1,85", h, jur="TR", scope=["hair_dye_products"]))
        mix = [l for l in new["limits"] if l["concentration_in"] == "after_mixing_oxidative"]
        self.assertEqual([(l["subpart"], l["max_percent"]) for l in mix], [("a", 3.0)])

    def test_allergen_declaration_en_and_tr(self):
        en = ("The presence of the substance or substances shall be indicated as ‘Rose Ketones’ in the list of "
              "ingredients referred to in Article 19(1), point (g), when the concentration of the substance or "
              "substances exceeds: — 0,001 % in leave-on products — 0,01 % in rinse-off products.")
        tr = ("Konsantrasyonunun —durulanmayan ürünlerde % 0,001 —durulanan ürünlerde % 0,01 oranlarını aşması "
              "durumunda, bu maddenin varlığı, Kozmetik Ürünler Yönetmeliği Madde 22 (1)(g)’de bahsi geçen, "
              "“ÜRÜN BİLEŞENLERİ” listesinde ‘Rose Ketones’ olarak belirtilmiş olmalıdır")
        for jur, h in (("EU", en), ("TR", tr)):
            new, st = E.enrich(rule(h=h, jur=jur))
            q = new["requirements"][0]
            self.assertEqual((q["type"], q["declared_as"], q["leave_on_above_percent"], q["rinse_off_above_percent"]),
                             ("ingredient_list_declaration", "Rose Ketones", 0.001, 0.01), jur)
            self.assertEqual(st["other_conditions"], "complete", jur)

    def test_nitrosamine_block(self):
        h = ("For (a) and (b): — Do not use with nitrosating agents — Maximum nitrosamine content: 50 μg /kg "
             "— Keep in nitrite-free containers")
        new, st = E.enrich(rule("(a) X (b) Y", h=h))
        types = {(q["type"], tuple(q["subparts"])) for q in new["requirements"]}
        self.assertEqual(types, {("no_nitrosating_agents", ("a", "b")), ("max_nitrosamine_content", ("a", "b")),
                                 ("nitrite_free_container", ("a", "b"))})
        self.assertEqual(st["other_conditions"], "complete")

    def test_footnote_reference_is_not_unparsed(self):
        new, st = E.enrich(rule(h="Peroxide value less than 10 mmoles/L ( 15 )"))
        self.assertEqual(st["other_conditions"], "complete")
        self.assertEqual(new["requirements"][0]["value"], 10.0)

    def test_ph_min_and_leftover_digits_flagged(self):
        new, st = E.enrich(rule(h="pH > 6"))
        self.assertEqual((new["requirements"][0]["type"], new["requirements"][0]["value"]), ("ph_min", 6.0))
        _, st2 = E.enrich(rule(h="Not more than 1 % 2-(6-hydroxy-3-oxo-3H-xanthen-9-yl) benzoic acid"))
        self.assertEqual(st2["other_conditions"], "none")

    def test_nested_roman_in_h_structured(self):
        # 2026-12-06: iki kademeli h artik alt-alt bentlere baglanir (EU-III-2a h "(a) (i) General use ready for use
        # pH 7 to 9,5 (ii) Professional use ..."); onceden elle kontrole birakiliyordu
        new, st = E.enrich(rule("(a) Hair waving", h="(a) (i) General use ready for use pH 7 to 9,5 (ii) Professional use"))
        self.assertEqual(st["other_conditions"], "complete")
        self.assertEqual([(q["type"], q["subparts"]) for q in new["requirements"]],
                         [("ph_range", ["a(i)"]), ("general_use", ["a(i)"]), ("professional_use_only", ["a(ii)"])])


class SubpartExclusions(unittest.TestCase):
    def test_tr_iii_44_and_eu_v_58(self):
        new, st = E.enrich(rule("(a) Saç ürünleri (b) Tırnak ürünleri", "(a) % 2 (b) % 2",
                                "(a) Aerosol dağıtıcılarda (spreylerde) kullanılmamalıdır. (b) pH < 4", jur="TR",
                                scope=["hair_products", "nail_products"]))
        self.assertEqual([(l["subpart"], l["applies_to"], l["max_percent"]) for l in new["limits"]],
                         [("a", "hair_products", 2.0), ("b", "nail_products", 2.0)])
        req = {q["type"]: q.get("subparts") for q in new["requirements"]}
        self.assertEqual(req, {"no_aerosol_spray": ["a"], "ph_max": ["b"]})
        new, _ = E.enrich(rule("(a) Mouthwashes (b) Other products", "(a) 0,15 % (b) 0,4 %",
                               "(b) Not to be used in lip products, oral products (other than mouthwashes), and spray products"))
        q = [x for x in new["requirements"] if x["type"] == "excluded_product_types"][0]
        self.assertEqual(q["subparts"], ["b"])
        self.assertIn("lip_products", q["product_types"])


class NarrowedExclusion(unittest.TestCase):
    def test_nappy_area_not_generalised(self):
        # EU-V-12a: bebek bezi bolgesi kosulu "3 yas alti urunler"e genellestirilmemeli (dogrulama sayfasinda bulundu)
        new, st = E.enrich(rule(h="Not to be used in leave-on products designed for application on the nappy area "
                                  "of children under three years of age."))
        self.assertFalse([q for q in new.get("requirements", []) if q["type"] == "excluded_product_types"])
        # v0.6: daraltma kaybolmadan yapilandirilir (yalniz durulanmayan urunler, bez bolgesi, 3 yas alti)
        q = [q for q in new["requirements"] if q["type"] == "not_for_children_under_age"][0]
        self.assertEqual((q["value"], q["product_types"], q["body_area"]), (3.0, ["leave_on_products"], "nappy_area"))
        self.assertEqual(st["other_conditions"], "complete")


class LabelWarnings(unittest.TestCase):
    def test_subpart_warning_text_verbatim(self):
        new, st = E.enrich(rule(i="(a) Contains thioglycolate. Avoid contact with eyes. (b) For professional use only"))
        w = [(q["subparts"], q["text"]) for q in new["requirements"]]
        self.assertEqual(w, [(["a"], "Contains thioglycolate. Avoid contact with eyes."),
                             (["b"], "For professional use only")])
        self.assertEqual(st["label_warnings"], "complete")


if __name__ == "__main__":
    unittest.main()
