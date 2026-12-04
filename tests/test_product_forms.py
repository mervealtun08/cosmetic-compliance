"""
Sema v1.7: urun bicimi (kip) ekseni. Birlesim kurali DEGISMEZ'dir (definitions/product_forms.json combination_rule);
testler motorun bakis kuralinin calistirilabilir tanimi (product_forms.in_scope / applicable_limits) uzerinden.
Beklenen degerler kaynak metinden; alinti yorumda.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import product_forms as PF  # noqa: E402
import validate_rules as V  # noqa: E402
from scope_parser import parse_scope  # noqa: E402

NOT, PUMP, AERO = "not_sprayed", "pump_spray", "aerosol"


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


def lims(rule, types, state):
    return [(l.get("subpart"), l["max_percent"]) for l in PF.applicable_limits(rule, types, state)]


class CombinationInvariant(unittest.TestCase):
    """DEGISMEZ: etkin durum = scope.product_form ∩ product_type_forms[T] ∩ limits[].product_form; yokluk = kisit yok."""

    def test_absence_means_no_constraint(self):
        self.assertEqual(PF.admits(None), {NOT, PUMP, AERO})
        r = {"scope": {"product_types": ["all"]}, "limits": [{"applies_to": "all", "max_percent": 1.0}]}
        for s in (NOT, PUMP, AERO):
            self.assertEqual(lims(r, ["face_products"], s), [(None, 1.0)])

    def test_levels_only_narrow_never_widen(self):
        # Kural duzeyi non_aerosol, sinir non_spray: kesisim = yalniz sprey olmayan; sinir aerosol'u geri ALAMAZ
        r = {"scope": {"product_types": ["all"], "product_form": "non_aerosol"},
             "limits": [{"applies_to": "all", "max_percent": 1.0, "product_form": "non_spray"}]}
        self.assertEqual(lims(r, ["face_products"], NOT), [(None, 1.0)])
        self.assertEqual(lims(r, ["face_products"], PUMP), [])   # kapsamda ama sinir uymuyor
        self.assertFalse(PF.in_scope(r, ["face_products"], AERO))  # kural duzeyi disarida birakti

    def test_contradiction_is_data_error(self):
        # Kural non_spray, sinir spray -> sinir hicbir urune uygulanamaz: validate_rules HATA
        r = {"scope": {"product_types": ["all"], "product_form": "non_spray"},
             "limits": [{"applies_to": "all", "max_percent": 1.0, "product_form": "spray"}]}
        self.assertTrue(PF.contradictions(r))
        r["limits"][0]["product_form"] = "non_spray"
        self.assertEqual(PF.contradictions(r), [])

    def test_other_products_counts_form(self):
        # EU-III-297 f: "(d) Other non-spray cosmetic products (e) The following spray products: fine fragrances,
        # hair sprays, antiperspirants and deodorants" -> sprey olmayan deodorant (d)'ye, sprey deodorant (e)'ye,
        # sprey güneş koruyucu hiçbirine (Madde 14(1)(b): kısıtlamaya uygun kullanım yok)
        r = load("EU-III-297")
        self.assertEqual(lims(r, ["deodorants_antiperspirants"], NOT), [("d", 2.6)])
        self.assertEqual(lims(r, ["deodorants_antiperspirants"], AERO), [("e", 2.6)])
        self.assertEqual(lims(r, ["sunscreen_products"], PUMP), [])

    def test_type_map_narrows_only_its_type(self):
        # EU-V-25 f: "...; Deodorants (non-spray); Face powders ..." -> sprey deodorant kapsam dışı, roll-on içinde;
        # sprey yüz pudrası da içinde (kip yalnız deodoranta ait; eski genel inhalasyon dışlaması kalktı)
        r = load("EU-V-25")
        self.assertFalse(PF.in_scope(r, ["deodorants_antiperspirants"], AERO))
        self.assertTrue(PF.in_scope(r, ["deodorants_antiperspirants"], NOT))
        self.assertTrue(PF.in_scope(r, ["face_products"], PUMP))


class SourceToForm(unittest.TestCase):
    def test_four_values_and_non_aerosol(self):
        # EU-III-381 f: "(a) Non-aerosol antiperspirants or deodorants (b) Aerosol antiperspirants or deodorants"
        # -> pompalı sprey deodorant (a)'ya düşer; non_aerosol olmasa ne (a) ne (b) olurdu
        r = load("EU-III-381")
        forms = {l.get("subpart"): l.get("product_form") for l in r["limits"] if l.get("subpart") in ("a", "b")}
        self.assertEqual(forms, {"a": "non_aerosol", "b": "aerosol"})
        self.assertEqual(lims(r, ["deodorants_antiperspirants"], PUMP), [("a", 7.73)])

    def test_iii_197_false_permit_closed(self):
        # EU-III-197 (c) "deodorants, not in form of spray" / TR "(c) Sprey formunda olmayan deodorantlar"
        for rid in ("EU-III-197", "TR-III-197"):
            r = load(rid)
            self.assertEqual(r["scope"]["product_type_forms"], {"deodorants_antiperspirants": "non_spray"}, rid)
            self.assertFalse(PF.in_scope(r, ["deodorants_antiperspirants"], AERO), rid)  # sahte izin kapandı

    def test_propellant_is_aerosol(self):
        # EU-VI-3 "Face products with the exception of propellent spray products" -> pompalı sprey yüz ürünü izinli
        r = load("EU-VI-3")
        self.assertEqual(r["scope"].get("product_form"), "non_aerosol")
        self.assertTrue(PF.in_scope(r, ["face_products"], PUMP))
        self.assertFalse(PF.in_scope(r, ["face_products"], AERO))


class SprayAndNonSprayUnchanged(unittest.TestCase):
    def test_iii_70_and_382_have_no_form(self):
        # EU-III-70 (d) / EU-III-382 (a): "Fragrance products (hydroalcoholic and non-hydroalcoholic, spray and
        # non-spray)" -> bütün biçimler: kip YAZILMAZ, inhalasyon dışlaması YOK
        for rid in ("EU-III-70", "EU-III-382"):
            r = load(rid)
            self.assertNotIn("product_form", r["scope"], rid)
            self.assertFalse([l for l in r["limits"] if l.get("product_form")], rid)
            self.assertNotIn("inhalation_exposure_products", r["scope"].get("excluded_product_types", []), rid)
        self.assertEqual(PF.detect("spray and non-spray"), (None, True))

    def test_validator_rejects_form_on_all_forms_text(self):
        r = load("EU-III-382")
        r["limits"][0]["product_form"] = "spray"  # (a) "spray and non-spray"
        self.assertTrue(any("butun bicimler" in p for p in V.check_semantic_consistency(r)[0]))


class FormBansConverted(unittest.TestCase):
    CONVERTED = ["EU-III-187", "EU-III-188", "EU-III-50", "EU-V-11", "EU-V-13", "EU-V-48", "EU-VI-29",
                 "TR-III-187", "TR-III-188", "TR-III-50", "TR-V-11", "TR-V-13", "TR-V-48", "TR-VI-29"]

    def test_fourteen_form_bans_are_forms_not_exposure(self):
        # Ör. EU-V-11 h "Not to be used in aerosol dispensers (sprays)", TR "Aerosol dağıtıcılarda (spreylerde)
        # kullanılmamalıdır" -> biçim yasağı: scope.product_form non_spray; maruziyet dışlaması (gevşek tozu da
        # yasaklardı) yazılmaz
        for rid in self.CONVERTED:
            sc = load(rid)["scope"]
            self.assertEqual(sc.get("product_form"), "non_spray", rid)
            self.assertNotIn("inhalation_exposure_products", sc.get("excluded_product_types", []), rid)

    def test_exposure_route_ban_stays(self):
        # "Not to be used in applications that may lead to exposure of the end-user's lungs by inhalation" ->
        # maruziyet yolu (tozları da kapsar): inhalation_exposure_products kalır, kip yazılmaz
        s, _ = parse_scope("", "Not to be used in applications that may lead to exposure of the end-user's lungs "
                               "by inhalation")
        self.assertEqual(s.get("excluded_product_types"), ["inhalation_exposure_products"])
        self.assertNotIn("product_form", s)


class SubpartBanRule(unittest.TestCase):
    def test_iii_381_ban_bound_to_q(self):
        # EU-III-381 h: "For (q): Not to be used in sunscreen products that may lead to exposure of the end user's
        # lungs by inhalation." -> yalnız (q), yalnız (güneş koruyucu ∩ solunum maruziyeti); kural düzeyinde yok
        r = load("EU-III-381")
        self.assertNotIn("excluded_product_types", r["scope"])
        q = [x for x in r["requirements"] if x["type"] == "excluded_product_types"]
        self.assertEqual([(x["subparts"], x["product_types_all_of"]) for x in q],
                         [(["q"], ["sunscreen_products", "inhalation_exposure_products"])])

    def test_rule_level_exclusion_from_subpart_ban_is_error(self):
        r = load("EU-III-381")
        r["scope"]["excluded_product_types"] = ["inhalation_exposure_products"]  # eski hatalı hâl
        self.assertTrue(V.subpart_ban_problems(r))
        # "(a) to (e):" (III-297) ve "For (a) and (b):" (III-372) tüm bentleri kapsar: kural düzeyi doğru
        self.assertEqual(V.subpart_ban_problems(load("EU-III-372")), [])


if __name__ == "__main__":
    unittest.main()
