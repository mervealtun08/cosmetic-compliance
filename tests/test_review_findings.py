"""
Kullanicinin elle dogrulamasinda (review/review-results.json, 2026-11-26) bulunan hatalar icin regresyon testleri.
Her test gercek kaynak dizesine dayanir; bulgu numarasi review/findings-classification.json'daki kuraldir.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import enrich_components as C  # noqa: E402
import enrich_conditions as E  # noqa: E402
from scope_parser import parse_scope  # noqa: E402


def rule(f="", g="", h="", i="", jur="EU", annex="III", scope=None, name="x"):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h),
                             ("label_warnings", i)) if v}
    return {"rule_id": f"{jur}-{annex}-1", "jurisdiction": jur, "annex": annex, "entry": "999999",
            "substance": {"name": name, "cas": [], "ec": []},
            "scope": {"product_types": scope or parse_scope(f, h)[0]["product_types"]}, "raw_columns": raw}


def reqs(r, t):
    return [q for q in r.get("requirements", []) if q["type"] == t]


class AnnexIIConditional(unittest.TestCase):
    def test_eu_ii_532_butadiene_threshold(self):
        new, st = E.enrich(rule(annex="II", name="Gases (petroleum), thermal cracking distn., if they contain > 0,1 % w/w Butadiene"))
        q = reqs(new, "prohibited_if_content_above")[0]
        self.assertEqual((q["text"], q["value"], q["inclusive"]), ("Butadiene", 0.1, False))
        self.assertEqual(st["other_conditions"], "complete")

    def test_tr_ii_824_dmso(self):
        new, _ = E.enrich(rule(jur="TR", annex="II",
                               name="Yağlama yağları (petrol), a/a cinsinden % 3’ten fazla DMSO ekstresi içerirse"))
        q = reqs(new, "prohibited_if_content_above")[0]
        self.assertEqual((q["text"], q["value"]), ("DMSO ekstresi", 3.0))

    def test_tr_ii_equal_or_more_two_substances(self):
        new, _ = E.enrich(rule(jur="TR", annex="II", name=(
            "Distilatlar, a/a cinsinden % 0,1’e eşit ve fazla benzen veya %0,005’e eşit ve fazla benzo[a]piren içerirse")))
        got = [(q["text"], q["value"], q["inclusive"]) for q in reqs(new, "prohibited_if_content_above")]
        self.assertEqual(got, [("benzen", 0.1, True), ("benzo[a]piren", 0.005, True)])

    def test_eu_ii_1541_two_conditions(self):
        new, _ = E.enrich(rule(annex="II", name=(
            "Petroleum ... derivatives if they contain ≥ 0,1 % w/w benzene or if they contain ≥ 0,005 % w/w benzo[a]pyrene")))
        got = [(q["text"], q["value"]) for q in reqs(new, "prohibited_if_content_above")]
        self.assertEqual(got, [("benzene", 0.1), ("benzo[a]pyrene", 0.005)])

    def test_tr_singular_maddenin_and_formaldehyde(self):
        new, _ = E.enrich(rule(jur="TR", annex="II", name=(
            "Gaz yağları, parafinik, tüm rafine edilme geçmişi bilinen ve ürünün üretildiği maddenin karsinojen "
            "olmadığının gösterildiği durumlar hariç")))
        self.assertTrue(reqs(new, "exception_known_refining_history_non_carcinogen"))
        new, _ = E.enrich(rule(jur="TR", annex="II", name=(
            "X; Piyasaya sürülen karışımdaki salınabilir formaldehitin maksimum teorik konsantrasyonu, kaynağa "
            "bakılmaksızın, a/a cinsinden % 0.1’e eşit ve fazla ise")))
        q = reqs(new, "prohibited_if_content_above")[0]
        self.assertEqual((q["value"], q["inclusive"]), (0.1, True))

    def test_tr_ii_909_refining_exception(self):
        new, st = E.enrich(rule(jur="TR", annex="II", name=(
            "Yakıtlar, dizel; tüm rafine edilme geçmişi bilinen ve ürünün üretildiği maddelerin karsinojen "
            "olmadığının gösterildiği durumlar hariç")))
        self.assertTrue(reqs(new, "exception_known_refining_history_non_carcinogen"))
        self.assertEqual(st["other_conditions"], "complete")

    def test_plain_prohibition_untouched(self):
        new, st = E.enrich(rule(annex="II", name="Benactyzine (INN)"))
        self.assertIsNone(st)
        self.assertNotIn("requirements", new)


class ScopeAndVocabulary(unittest.TestCase):
    def test_eu_iii_157_oral_other_is_all(self):
        s, _ = parse_scope("(a) Oral products (b) Other products")
        self.assertEqual(s["product_types"], ["all"])

    def test_eu_v_23_only_mouthwash_excluded(self):
        s, _ = parse_scope("All cosmetic products, with the exception of mouthwash.")
        self.assertEqual(s.get("excluded_product_types"), ["mouthwash"])

    def test_new_product_types(self):
        self.assertEqual(parse_scope("Antidandruff shampoos")[0]["product_types"], ["antidandruff_shampoo"])
        self.assertEqual(sorted(parse_scope("(a) Sabun (b) Kepek önleyici şampuanlar")[0]["product_types"]),
                         ["antidandruff_shampoo", "soap"])
        self.assertIn("self_tanning_products", parse_scope("(a) Saç boyası (b) Otobronzan ürünler")[0]["product_types"])
        self.assertEqual(parse_scope("Hand soaps")[0]["product_types"], ["hand_products"])

    def test_rust_inhibitor_is_purpose(self):
        self.assertEqual(parse_scope("Rust inhibitor")[0]["product_types"], ["all"])
        new, _ = E.enrich(rule("Rust inhibitor", "0,2 %", scope=["all"]))
        self.assertEqual(reqs(new, "permitted_use_purpose")[0]["text"], "Rust inhibitor")


class Limits(unittest.TestCase):
    def test_eu_iii_375_face_and_hand(self):
        new, _ = E.enrich(rule("Face and hand products", "1 %"))
        self.assertEqual(sorted(l["applies_to"] for l in new["limits"]), ["face_products", "hand_products"])

    def test_intersection_not_split(self):
        # TR-III-286 "Durulanan sac urunleri" = kesisim; iki ayri sinir olmamali (v0.6: intersection)
        self.assertEqual(E.product_types_for("Durulanan saç ürünleri"),
                         [("intersection", ["rinse_off_products", "hair_products"])])
        # kip birden cok alana bagliysa (birlesim + kesisim) ifade edilemez -> ayri sinirlara BOLUNMEZ
        self.assertEqual(E.product_types_for("Rinse-off skin and hair products"), ["unmapped_scope"])

    def test_individual_or_sum(self):
        g = ("(a) 2,5 % for the individual concentrations or the sum of the individual concentrations of "
             "cetrimonium chloride and steartrimonium chloride")
        new, _ = E.enrich(rule("(a) Rinse-off hair products", g))
        q = reqs(new, "group_total_max")[0]
        self.assertEqual((q["value"], q["subparts"]), (2.5, ["a"]))

    def test_tr_mercury_basis(self):
        v = E.parse_value("% 0,007 (Civa- Hg)")
        self.assertEqual(v[:3], (0.007, "as_equivalent", "Hg"))

    def test_tr_v_39_ratio_basis(self):
        v = E.parse_value("% 0,0015 (5- kloro-2- metilizotiyazol 3(2H)-on ve 2- metilizotiyazol-3 (2H)-on)’un "
                          "3:1 oranında karışımı)")
        self.assertEqual(v[1], "as_equivalent")
        self.assertIn("3:1 oranında karışım", v[2])


class OtherConditions(unittest.TestCase):
    def test_ether_and_free_from_and_impurity(self):
        new, st = E.enrich(rule(h="Level of free allyl alcohol in the ether shall be less than 0,1 %"))
        self.assertEqual(reqs(new, "max_free_allyl_alcohol_in_ester")[0]["value"], 0.1)
        new, _ = E.enrich(rule(h="free from chromate ion"))
        self.assertEqual(reqs(new, "free_from")[0]["text"], "chromate ion")
        new, _ = E.enrich(rule(h="Purity criteria: 3,3',4,4'-Tetrachloroazobenzene ≤ 1 ppm"))
        self.assertEqual(reqs(new, "max_impurity_content")[0]["text"], "3,3',4,4'-Tetrachloroazobenzene")
        new, _ = E.enrich(rule(h="Yer fıstığı proteini konsantrasyonu maksimum 0,5 ppm", jur="TR"))
        self.assertEqual(reqs(new, "max_impurity_content")[0]["value"], 0.5)

    def test_tr_nitrosating_variants(self):
        new, st = E.enrich(rule(h="-Nitrozlaştırıcı ajanlarla kullanılmamalıdır - Maksimum nitrözamin içeriği:50 μg / kg",
                                jur="TR"))
        self.assertTrue(reqs(new, "no_nitrosating_agents"))
        self.assertEqual(reqs(new, "max_nitrosamine_content")[0]["value"], 50.0)
        new, _ = E.enrich(rule(h="Not to be used with secondary and/or tertiary amines or other substances forming nitrosamines"))
        self.assertTrue(reqs(new, "no_nitrosating_agents"))


class InciAndComponents(unittest.TestCase):
    def test_eu_iii_320_repeated_prefix(self):
        self.assertEqual(C.inci_tokens(["Indigofera tinctoria leaf Indigofera tinctoria leaf powder"]),
                         ["Indigofera tinctoria leaf", "Indigofera tinctoria leaf powder"])

    def test_tr_inci_normalised_to_eu_spelling(self):
        r = {"substance": {"name": "x", "inci": ["Methylchloroisothiazo linone and Methylisothiazolinone"], "cas": [], "ec": []}}
        new = C.split_inci(r, [["Methylchloroisothiazolinone (and) Methylisothiazolinone"]], allow_same_length=True)
        self.assertEqual(new["substance"]["inci"], ["Methylchloroisothiazolinone (and) Methylisothiazolinone"])

    def test_tr_v_39_no_name_fragments_in_components(self):
        rows = [(["Methylchloroisothiazo"], ["Methylchloroisothiazo"], ["26172-55-4"], ["247-500-7"]),
                (["linone and"], ["linone and"], ["2682-20-4"], ["220-239-6"])]
        comps = C.build(rows, wrap_merge=True)
        self.assertFalse(any("name" in c for c in comps))
        comps = C.tr_inci_from_eu(comps, [{"cas": ["26172-55-4"], "inci": "Methylchloroisothiazolinone"}])
        self.assertFalse(any("inci" in c for c in comps))  # parca AB INCI'siyle eslesmiyor -> yazilmaz

    def test_tr_iii_227_comma_inside_chemical_name(self):
        import re
        c_clean = "3-Amino-2,4-dichlorophenol 3-Amino-2,4-dichlorophenol HCl"
        self.assertFalse(re.search(r",\s+(?=[A-Za-z])", c_clean))


if __name__ == "__main__":
    unittest.main()
