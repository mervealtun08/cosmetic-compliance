"""
3. yeniden kontrol (review/recheck-3-results.json, 2026-11-27) bulgulari icin regresyon testleri:
grup toplami uyeleri/esasi, florlu dis macunu etiket kosulu, 'haric' sinirlari, satir dipnotlari, not temizligi,
ad/safsizlik metni artiklari. Dizeler kural dosyalarindaki / kaynaktaki gercek metinlerdir.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import enrich_conditions as E  # noqa: E402
import footnotes as FN  # noqa: E402
from scope_parser import parse_scope  # noqa: E402

FLUORINE = ["III-26", "III-27", "III-28", "III-29", "III-30", "III-31", "III-32", "III-33", "III-34", "III-35",
            "III-36", "III-37", "III-38", "III-39", "III-40", "III-41", "III-42", "III-43", "III-47", "III-56"]


def rule(f="", g="", h="", i="", jur="EU", annex="III", entry="999", scope=None, name="x", notes=""):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h),
                             ("label_warnings", i)) if v}
    return {"rule_id": f"{jur}-{annex}-{entry}", "jurisdiction": jur, "annex": annex, "entry": entry,
            "substance": {"name": name, "cas": [], "ec": []}, "source": {"verbatim": ""}, "notes": notes,
            "scope": {"product_types": scope or parse_scope(f, h)[0]["product_types"]}, "raw_columns": raw}


def reqs(r, t):
    return [q for q in r.get("requirements", []) if q["type"] == t]


class GroupMembersAndBasis(unittest.TestCase):
    def test_fluorine_group(self):  # TR-III-43 bulgusu: uye listesi yoktu
        for jur, g in (("EU", "0,15 % calculated as F. When mixed with other fluorine compounds permitted under this "
                              "Annex, total F concentration must not exceed 0,15 %"),
                       ("TR", "F olarak hesaplandığında % 0,15. Bu ekte izin verilen diğer Flor bileşikleri ile karışım "
                              "halinde kullanıldığında toplam F konsantrasyonu % 0,15’i geçmemeli")):
            new, _ = E.enrich(rule("Oral products" if jur == "EU" else "Ağız bakım ürünleri", g, jur=jur, entry="43"))
            q = reqs(new, "group_total_max")[0]
            self.assertEqual(q["related_entries"], FLUORINE)
            self.assertEqual((q["basis"], q["equivalent_to"]), ("as_equivalent", "F"))

    def test_strontium_and_mercury_groups(self):
        new, _ = E.enrich(rule("Toothpaste", "3,5 % (as strontium). When mixed with other permitted strontium compounds "
                                             "the total strontium content must not exceed 3,5 %", entry="58"))
        self.assertEqual(reqs(new, "group_total_max")[0]["related_entries"], ["III-57", "III-58", "III-63", "III-64"])
        new, _ = E.enrich(rule(g="0,007 % (of Hg) If mixed with other mercurial compounds authorised by this Regulation, "
                                 "the maximum concentration of Hg remains fixed at 0,007 %", annex="V", entry="16",
                               scope=["all"]))
        q = reqs(new, "group_total_max")[0]
        self.assertEqual((q["related_entries"], q["equivalent_to"]), (["V-16", "V-17"], "Hg"))

    def test_v12a_groups_as_acid(self):  # EU-V-12a bulgusu: 'asit olarak' grup toplamlarinda yoktu
        new, _ = E.enrich(rule(g="0,14 % (as acid) for the sum of the individual concentrations 0,8 % (as acid) for "
                                 "mixtures of substances mentioned in entry 12 and 12a, where the sum of the individual "
                                 "concentrations of butyl- and propylparaben and their salts does not exceed 0,14 %",
                               annex="V", entry="12a", scope=["all"]))
        got = [(q["value"], q["related_entries"], q["basis"]) for q in reqs(new, "group_total_max")]
        self.assertEqual(got, [(0.14, ["V-12a"], "as_acid"), (0.8, ["V-12", "V-12a"], "as_acid")])


class FluorideToothpasteLabel(unittest.TestCase):
    def test_split_into_unconditional_and_conditional(self):  # TR-III-43 bulgusu
        for jur, i in (
                ("EU", "Contains magnesium fluorosilicate. For any toothpaste with compounds containing fluorine in a "
                       "concentration of 0,1 to 0,15 % calculated as F unless it is already labelled as contra-indicated "
                       "for children (e.g. ‘for adult use only’) the following labelling is obligatory: ‘Children of 6 "
                       "years and younger: use a pea-sized amount for supervised brushing to minimise swallowing. In case "
                       "of intake of fluoride from other sources consult a dentist or doctor.’"),
                ("TR", "Magnezyum florosilikat içerir. F olarak hesaplandığında % 0,1 ile % 0,15 arasında flor içeren diş "
                       "macunlarının çocukların kullanımı için kontrendike olduğu etikette belirtilmedikçe (örn: “Sadece "
                       "yetişkinler içindir”) aşağıdaki şekilde etiketleme yapılması zorunludur. “6 yaş ve daha küçük "
                       "çocuklarda: yutmayı en aza indirgemek amacıyla yetişkin gözetiminde fırçanın üzerine bezelye "
                       "büyüklüğünde sürülmelidir. Diğer yollardan florür alınması durumunda bir diş hekimine veya doktora "
                       "danışınız.”")):
            new, st = E.enrich(rule(i=i, jur=jur, scope=["oral_products"]))
            plain, cond = reqs(new, "label_warning")
            self.assertNotIn("product_types", plain)
            self.assertTrue(plain["text"].lower().startswith(("contains", "magnezyum")))
            self.assertEqual(cond["product_types"], ["toothpaste"])
            self.assertEqual(cond["concentration_range"],
                             {"min_percent": 0.1, "max_percent": 0.15, "equivalent_to": "F", "of": "group_total"})
            self.assertEqual(cond["related_entries"], FLUORINE)
            self.assertIn("kontrendike" if jur == "TR" else "contra-indicated", cond["exempt_if_labelled_as"])
            self.assertTrue(cond["text"].startswith(("Children of 6", "6 yaş")))

    def test_other_label_conditions(self):
        cases = [
            ("For leave-on products designed for children under three years of age: ‘Do not use on the nappy area’", "EU",
             {"text": "Do not use on the nappy area", "children_under_age": 3.0, "children_relation": "designed_for",
              "product_types": ["leave_on_products"]}),
            ("Üç yaşından küçük çocuklar için tasarlanmış durulanmayan ürünler için: “Bebek bezi bölgesinde "
             "kullanılmamalıdır.”", "TR", {"children_under_age": 3.0, "product_types": ["leave_on_products"]}),
            ("For toothpaste containing Triclocarban the following labelling is obligatory: ‘ Not to be used for children "
             "under 6 years of age’.", "EU", {"text": "Not to be used for children under 6 years of age",
                                              "product_types": ["toothpaste"]}),
            ("Above 2 %: Contains ammonia", "EU", {"text": "Contains ammonia", "above_percent": 2.0}),
            ("%2’nin üzerindeki konsantrasyonlar için: Amonyak içerir.", "TR", {"above_percent": 2.0}),
            ("Contains glutaral ( 9 )", "EU", {"text": "Contains glutaral"}),
        ]
        for i, jur, want in cases:
            q = reqs(E.enrich(rule(i=i, jur=jur, scope=["all"]))[0], "label_warning")[0]
            self.assertEqual({k: q.get(k) for k in want}, want, i)


class ExceptLimits(unittest.TestCase):
    def test_exact_exceptions(self):  # TR-V-1 bulgusu
        for t, want in (("Rinse-off products, except oral products", ("rinse_off_products", ["oral_products"])),
                        ("Ağız bakım ürünleri hariç durulanan ürünler", ("rinse_off_products", ["oral_products"])),
                        ("Rinse-off products other than hair dye products", ("rinse_off_products", ["hair_dye_products"])),
                        ("Saç boyası ürünleri hariç durulanan ürünler", ("rinse_off_products", ["hair_dye_products"])),
                        ("Ağız bakım ürünleri dışındaki durulanmayan ürünler", ("leave_on_products", ["oral_products"]))):
            self.assertEqual(E.product_types_for(t), [("except", *want)], t)
            self.assertEqual(E.limit_target(E.product_types_for(t)[0]),
                             {"applies_to": want[0], "except_product_types": want[1]})

    def test_broad_exceptions_stay_unmapped(self):
        # eye shadow -> eye_products, roll-on deodorant -> tum deodorantlar: dislama genisler, yanlis bilgi olur
        for t in ("Other products except body lotion, eye shadow, mascara, eyeliner, lipstick, roll-on deodorant",
                  "Rinse-off skin products (except hand wash) and rinse-off hair products"):
            self.assertEqual(E.product_types_for(t), ["unmapped_scope"], t)
        # kapanis turu G2.1: saç dalgalandırıcı artik sozlukte (hair_waving_products), banyo urunleri -> bath_shower
        self.assertEqual(E.product_types_for("Diğer ürünler (banyo ürünleri ve saç dalgalandırıcı ürünler hariç)"),
                         [("except", "other_products", ["bath_shower_products", "hair_waving_products"])])

    def test_tr_v1_limits_complete(self):
        r = rule("Ağız bakım ürünleri hariç durulanan ürünler Ağız bakım ürünleri Durulanmayan ürünler",
                 "% 2,5 (asit) % 1,7 (asit) % 0,5 (asit)", jur="TR", annex="V", entry="1",
                 scope=["oral_products", "rinse_off_products", "leave_on_products"])
        r["raw_columns"]["product_type_body_parts"] = "Ağız bakım ürünleri hariç durulanan ürünler"
        r["raw_columns"]["max_concentration"] = "% 2,5 (asit)"
        new, st = E.enrich(r)
        self.assertEqual(new["limits"][0]["except_product_types"], ["oral_products"])
        self.assertEqual(st["limits"], "complete")


class Footnotes(unittest.TestCase):
    def test_classify(self):
        cases = [
            ("This limit applies to the substance and not to the finished cosmetic product.", "substance_not_product"),
            ("Bu limit maddeye uygulanır, bitmiş kozmetik ürüne uygulanmaz.", "substance_not_product"),
            ("Solely for products, other than bath products/shower gels and shampoo, which might be used for children "
             "under 3 years of age.", "children_products_only"),
            ("Yalnızca 3 yaşından küçük çocuklar için kullanılabilecek banyo ürünleri / duş jelleri ve şampuan dışındaki "
             "ürünler için.", "children_products_only"),
            ("Yalnızca 3 yaşın altındaki çocuklar için kullanılabilecek ve ciltle uzun süre temas halinde kalan ürünler "
             "için.", "children_products_only"),
            ("Concerns any products aimed to be applied on a large part of the body.", "large_body_area"),
            ("Only if the concentration exceeds 0,05 %.", "label_threshold"),
            ("Yalnızca konsantrasyonu % 0,05'i aşarsa.", "label_threshold"),
            ("Not required if concentration is 0,5 % or less and when it is used only for product protection purposes.",
             "label_exemption"),
            ("In case of combined use of zinc oxide and zinc oxide (nano), the sum shall not exceed the limit given in "
             "column g.", "combined_use_sum"),
            ("Bis-(Dietilaminohidroksibenzoil Benzoil) Piperazine ve Bis-(Dietilaminohidroksibenzoil Benzoil) Piperazine "
             "(nano) kombinasyonu kullanıldığında toplam % 10 u aşmamalıdır.", "combined_use_sum"),
            ("These substances may be used singly or in combination provided that the sum of the ratios of the levels of "
             "each of them in the cosmetic product expressed with reference to the maximum level authorised for each of "
             "them does not exceed 1.", "sum_of_ratios"),
            ("Metilizotiyazolinon aynı zamanda 57 numaralı satırda da düzenlenmiştir. Metilkloroizotiyazolinon ve "
             "Metilizotiyazolinon karışımının aynı üründe tek başına Metilizotiyazolinon ile birlikte kullanımı uygun "
             "değildir.", "mutually_exclusive"),
            ("Since that substance is a monoterpene, it is subject to the restriction on peroxide value set out in entry "
             "130.", "subject_to_entry"),
            ("Koruyucu dışındaki kullanım için Ek III, No. 100'e bakınız.", "cross_reference"),
            ("For use as a UV-filter, see Annex VI, No 30 and No 30a.", "cross_reference"),
            ("Directive 2005/36/EC of the European Parliament and of the Council of 7 September 2005 on the recognition "
             "of professional qualifications (OJ L 255, 30.9.2005, p. 22).", "informative"),
            ("Benzophenone as an impurity and/or degradation product of Octocrylene shall be kept at trace level.",
             "unrecognized"),
        ]
        for text, kind in cases:
            self.assertEqual(FN.classify(text, "V")[0], kind, text)
        self.assertEqual(FN.classify("For use as a UV-filter, see Annex VI, No 30 and No 30a.", "IV")[1],
                         {"related_entries": ["VI-30", "VI-30a"]})
        self.assertEqual(FN.classify("Koruyucu dışındaki kullanım için Ek III, No. 100'e bakınız.", "V")[1],
                         {"related_entries": ["III-100"]})

    def test_marker_is_not_a_paragraph_reference(self):
        rx = FN.mark_re("1")
        self.assertTrue(rx.search("o- Fenilendiamin(1) ’in N-substitüe türevleri"))
        for t in ("Kozmetik Ürünler Yönetmeliği Madde 22 (1)(g)’de", "Article 19(1), point (g)",
                  "(1), (2) ve (3)’ün karışımı", "(1) 9,10-Antrasen dion"):
            self.assertFalse(rx.search(t), t)
        self.assertTrue(FN.mark_re("11").search("çocuklarda kullanılmamalıdır. ( 11) (b) ve (c)"))

    def test_v56_footnotes_applied(self):  # EU-V-56 bulgusu: (11)(12)(13) yapilandirilmamisti
        r = rule("(a) Rinse-off products (b) Leave-on products (c) Deo-dorants/anti-perspirants",
                 "(a) 0,02 % (b) 0,01 %, (c) 0,0075 %",
                 "Not to be used in oral and lip products (a) Not to be used in products for children under 3 years of "
                 "age, except in bath products/shower gels and shampoo (b) Not to be used in body lotion and body cream "
                 "( 13 ) (b) and (c) Not to be used in products for children under 3 years of age",
                 "(a) Not to be used for children under 3 years of age ( 11 ) (b) and (c) Not to be used for children "
                 "under 3 years of age ( 12 )", annex="V", entry="56")
        eu = {("V", "56"): [("13", "( 13 ) Concerns any products aimed to be applied on a large part of the body."),
                            ("11", "( 11 ) Solely for products, other than bath products/shower gels and shampoo, which "
                                   "might be used for children under 3 years of age."),
                            ("12", "( 12 ) Solely for products which might be used for children under 3 years of age.")]}
        old, E.FOOTNOTES = E.FOOTNOTES, FN.FootnoteIndex(eu=eu)
        try:
            new, st = E.enrich(r)
        finally:
            E.FOOTNOTES = old
        self.assertEqual(st["other_conditions"], "complete")
        nc = reqs(new, "not_for_children_under_age")
        self.assertEqual(nc[0]["except_product_types"], ["bath_shower_products", "shampoo"])
        self.assertTrue(any(q.get("body_area") == "large_body_area" and q.get("subparts") == ["b"]
                            for q in reqs(new, "excluded_product_types")))
        la, lbc = reqs(new, "label_warning")
        self.assertEqual((la["children_under_age"], la["children_relation"], la["except_product_types"]),
                         (3.0, "may_be_used_by", ["bath_shower_products", "shampoo"]))
        self.assertNotIn("except_product_types", lbc)
        self.assertEqual({n["effect"] for n in new["footnotes"]}, {"applied"})

    def test_unstructured_footnote_marks_partial(self):  # EU-VI-10 (7)
        r = rule("a) Propellant spray products b) Other products", "a) 9 % b) 10 %", annex="VI", entry="10")
        eu = {("VI", "10"): [("7", "( 7 ) Benzophenone as an impurity and/or degradation product of Octocrylene shall be "
                                   "kept at trace level.")]}
        old, E.FOOTNOTES = E.FOOTNOTES, FN.FootnoteIndex(eu=eu)
        try:
            new, st = E.enrich(r)
        finally:
            E.FOOTNOTES = old
        # v1.9: satir dipnotu yalniz structuring.footnotes'u dusurur; h sutunu bos -> other_conditions not_applicable
        # (eskiden "none" yaziyordu: icerik yokken "kacirildi" diyordu)
        self.assertEqual(st["other_conditions"], "not_applicable")
        self.assertEqual(st["footnotes"], "none")
        self.assertTrue(any(u.startswith("dipnot (7)") for u in st["unparsed"]))

    def test_combined_use_members_from_shared_footnote(self):  # VI-30 / VI-30a
        text = "►M12 ( 3 ) In case of combined use of zinc oxide and zinc oxide (nano), the sum shall not exceed the limit " \
               "given in column g. ◄"
        idx = FN.FootnoteIndex(eu={("VI", "30"): [("3", text)], ("VI", "30a"): [("3", text)]})
        old, E.FOOTNOTES = E.FOOTNOTES, idx
        try:
            new, _ = E.enrich(rule(g="25 % ( 3 )", annex="VI", entry="30", scope=["all"]))
        finally:
            E.FOOTNOTES = old
        q = reqs(new, "group_total_max")[0]
        self.assertEqual((q["value"], q["related_entries"]), (25.0, ["VI-30", "VI-30a"]))


class NotesAndTexts(unittest.TestCase):
    def test_stale_flags_dropped(self):  # TR-III-43 bulgusu: 'complete' ile 'ELLE KONTROL' celisiyordu
        r = rule("Ağız bakım ürünleri", "F olarak hesaplandığında % 0,15", jur="TR",
                 notes="Otomatik aktarım (x). ELLE KONTROL: sinir degeri yapilandirilmadi (g); urun tipi kosulu var (f); "
                       "etiket uyarisi var (i).")
        new, _ = E.enrich(r)
        self.assertEqual(new["notes"], "Otomatik aktarım (x).")

    def test_chem_name_artifacts(self):  # TR-V-23 bulgusu
        self.assertEqual(E.normalize_chem("1-(4-Klorofenil)-3-(3,4- diklorofenil) üre", "TR"),
                         "1-(4-Klorofenil)-3-(3,4-diklorofenil) üre")
        self.assertEqual(E.normalize_chem("3,3',4,4'-Tetrak loroazoksibenzen", "TR"), "3,3',4,4'-Tetrakloroazoksibenzen")
        self.assertEqual(E.normalize_chem("3- and 4-(4-Hydroxy-4-methylpentyl)", "EU"), "3- and 4-(4-Hydroxy-4-methylpentyl)")
        new, _ = E.enrich(rule(h="Saflık kriteri: 3,3',4,4'- Tetrakloroazobenzen <1 ppm 3,3',4,4'-Tetrak loroazoksibenzen "
                                 "<1 ppm", jur="TR", annex="V", scope=["all"]))
        self.assertEqual([q["text"] for q in reqs(new, "max_impurity_content")],
                         ["3,3',4,4'-Tetrakloroazobenzen", "3,3',4,4'-Tetrakloroazoksibenzen"])


if __name__ == "__main__":
    unittest.main()
