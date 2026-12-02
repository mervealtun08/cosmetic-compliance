"""
H4 (sema v1.0): sayisal kosullarda esitsizlik yonu (requirements[].operator) regresyon testleri.

Beklenen degerler MEVZUAT METNINDEN turetilmistir (betik ciktisindan kopyalanmamistir): her testte kaynak alinti
yorum olarak verilir ve beklenen operatorun gerekcesi yazilir. Onceki turda iki test hatanin kendisini sabitlemisti
("Toothpaste" -> oral_products); bu yuzden burada tip adi ile kaynagin celistigi durumlar ozellikle sinanir.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_conditions as E  # noqa: E402
from operators import comparison_operator as op  # noqa: E402
from scope_parser import parse_scope  # noqa: E402


def rule(f="", g="", h="", i="", jur="EU", annex="III", name="x"):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h),
                             ("label_warnings", i)) if v}
    return {"rule_id": f"{jur}-{annex}-1", "jurisdiction": jur, "annex": annex, "entry": "999999",
            "substance": {"name": name, "cas": [], "ec": []},
            "scope": {"product_types": parse_scope(f, h)[0]["product_types"]}, "raw_columns": raw}


def reqs(r, t):
    return [q for q in r.get("requirements", []) if q["type"] == t]


class TypeNameContradictsSource(unittest.TestCase):
    """Oncelik: tip adi 'max' (<=) ama kaynak 'less than' / "'den az" (<). Sinir degerinin kendisi uygun DEGILDIR."""

    def test_peroxide_value_is_strict(self):
        # EU-III-103, Ek III h: "Peroxide value less than 10 mmoles/L"
        # TR-III-103, Ek III h: "Peroksit değeri 10 mmol/L’den az"
        # "less than" / "'den az" = kesin eşitsizlik: 10,0 mmol/L UYGUN DEĞİL -> "<" (tip adı max_ olsa da)
        for jur, h in (("EU", "Peroxide value less than 10 mmoles/L"), ("TR", "Peroksit değeri 10 mmol/L’den az")):
            new, _ = E.enrich(rule(f="Hair products", h=h, jur=jur))
            q = reqs(new, "max_peroxide_value")[0]
            self.assertEqual((q["value"], q["operator"]), (10.0, "<"), jur)
            self.assertEqual(q["type"], "max_peroxide_value")  # tip adı değiştirilmez: kategori

    def test_free_allyl_alcohol_is_strict(self):
        # EU-III-135, Ek III h: "Level of free allyl alcohol in the ester shall be less than 0,1 %"
        # TR-III-135, Ek III h: "Esterdeki serbest allil alkol düzeyi % 0,1’den az olmalıdır"
        # -> %0,1 tam değeri uygun değil: "<"
        for jur, h in (("EU", "Level of free allyl alcohol in the ester shall be less than 0,1 %"),
                       ("TR", "Esterdeki serbest allil alkol düzeyi % 0,1’den az olmalıdır")):
            new, _ = E.enrich(rule(f="Hair products", h=h, jur=jur))
            q = reqs(new, "max_free_allyl_alcohol_in_ester")[0]
            self.assertEqual((q["value"], q["operator"]), (0.1, "<"), jur)


class DirectionPatterns(unittest.TestCase):
    def test_maximum_is_inclusive(self):
        # Ek III h: "Maximum nitrosamine content: 50 μg/kg" / "Maksimum nitrozamin içeriği 50 μg/kg"
        # "maximum" = en çok bu kadar; 50 μg/kg uygundur -> "<="
        self.assertEqual(op("Maximum nitrosamine content: 50 μg/kg"), "<=")
        self.assertEqual(op("Maksimum nitrozamin içeriği 50 μg/kg"), "<=")
        # Ek III h (flor grubu): "... total F concentration must not exceed 0,15 %" / "... % 0,15’i geçmemelidir"
        # "must not exceed" = aşmamalı: 0,15 uygundur -> "<=". "permitted under this Annex" karşılaştırma değildir.
        self.assertEqual(op("When mixed with other fluorine compounds permitted under this Annex, "
                            "total F concentration must not exceed 0,15 %"), "<=")

    def test_more_than_is_strict_greater(self):
        # EU-II-1123, Ek II ad: "if it contains > 0,005 % w/w benzo[a]pyrene"
        # TR-II-1123: "% 0,005’den fazla benzo[a]piren" -> yasak YALNIZ %0,005'ten fazlaysa: ">"
        self.assertEqual(op("if it contains > 0,005 % w/w benzo[a]pyrene"), ">")
        self.assertEqual(op("% 0,005’den fazla benzo[a]piren"), ">")

    def test_maximum_theoretical_is_a_quantity_name(self):
        # Ek II (formaldehit salan maddeler): "if the maximum theoretical concentration of releasable formaldehyde,
        # irrespective of the source, in the mixture as placed on the market is ≥ 0,1 % w/w"
        # "maximum theoretical concentration" ölçülen niceliğin adıdır; karşılaştırma "≥": %0,1 dahil yasak -> ">="
        self.assertEqual(op("if the maximum theoretical concentration of releasable formaldehyde, irrespective of the "
                            "source, in the mixture as placed on the market is ≥ 0,1 % w/w"), ">=")
        # TR: "salınabilir formaldehitin maksimum teorik konsantrasyonu ... % 0.1’e eşit ve fazla ise" -> ">="
        self.assertEqual(op("salınabilir formaldehitin maksimum teorik konsantrasyonu, kaynağa bakılmaksızın, "
                            "a/a cinsinden % 0.1’e eşit ve fazla ise"), ">=")

    def test_children_under_age(self):
        # EU-III-324 h: "Not to be used in preparations for children under 6 years of age"
        # TR-III-1a h: "3 yaş altı çocuklara yönelik ürünlerde kullanılmamalıdır"
        # "under 6" = 6 yaşından küçük (6 yaşındaki çocuk dahil değil) -> "<"
        self.assertEqual(op("Not to be used in preparations for children under 6 years of age"), "<")
        self.assertEqual(op("Not to be used in products for children under three years of age"), "<")
        self.assertEqual(op("3 yaş altı çocuklara yönelik ürünlerde kullanılmamalıdır"), "<")

    def test_minimum_and_ranges(self):
        # EU-III-61 h: "Minimum purity: 99 %" / TR-III-61: "Minimum saflık: % 99" -> en az %99: ">="
        self.assertEqual(op("Minimum purity: 99 %"), ">=")
        self.assertEqual(op("Minimum saflık: % 99"), ">=")
        # EU-III-15a h: "pH < 12,7" -> ">=" DEĞİL, kesin küçük: "<"
        self.assertEqual(op("pH < 12,7"), "<")
        # EU-III-2a h: "ready for use pH 7 to 12,7" / TR-III-2a: "kullanıma hazır üründe pH 7 – 9,5" -> aralık
        self.assertEqual(op("ready for use pH 7 to 12,7", has_range=True), "between")
        self.assertEqual(op("kullanıma hazır üründe pH 7 – 9,5", has_range=True), "between")
        # Ek III (Al/Zr): "... must be between 2 and 10" / "... 2 ile 10 arasında olmalıdır" -> aralık
        self.assertEqual(op("The ratio of the number of aluminium atoms to that of zirconium atoms must be "
                            "between 2 and 10", has_range=True), "between")
        self.assertEqual(op("Alüminyum atom sayılarının zirkonyum atom sayılarına oranı 2 ile 10 arasında olmalıdır",
                            has_range=True), "between")


class ValueBinding(unittest.TestCase):
    """Bir metinde birden çok değer varsa yön yalnız o değere bağlı ifadeden alınır (ödünç alınmaz)."""

    V12A_EU = ("0,14 % (as acid) for the sum of the individual concentrations 0,8 % (as acid) for mixtures of "
               "substances mentioned in entry 12 and 12a, where the sum of the individual concentrations of butyl- "
               "and propylparaben and their salts does not exceed 0,14 %")
    V12A_TR = ("Tek başına konsantrasyonları toplamı için % 0, 14 (asit olarak). Butil ve propilparabenin ve "
               "tuzlarının tek tek konsantrasyonları nın toplamı % 0,14’ü geçmeyecek şekilde, 12 ve 12a numaralı "
               "satırlarda belirtilen madde karışımları için % 0,8 (asit olarak)")

    def test_v12a_direction_belongs_to_0_14_only(self):
        # EU-V-12a g (yukarıda): yön ifadesi yalnız "does not exceed 0,14 %" -> 0,14 için "<="
        # 0,8 için metinde KENDİ yön ifadesi yok -> None (0,14'ün cümlesinden ödünç almak yasak)
        self.assertEqual(op(self.V12A_EU, value=0.14), "<=")
        self.assertIsNone(op(self.V12A_EU, value=0.8))
        # TR-V-12a: "% 0,14’ü geçmeyecek" geriye 0,14'e bağlanır; % 0,8 yönsüz -> None
        self.assertEqual(op(self.V12A_TR, value=0.14), "<=")
        self.assertIsNone(op(self.V12A_TR, value=0.8))

    def test_coordinated_values_share_verb(self):
        # EU-V-7 h: "... the combined concentration (as phenol) shall not exceed 0,2 % in rinse-off and 0,15 % in
        # leave-on products" -> fiil iki sıralı öğeyi de yönetir: ikisi de "<="
        t = ("When o-Phenylphenol and Sodium o-Phenylphenate are used together, the combined concentration "
             "(as phenol) shall not exceed 0,2 % in rinse-off and 0,15 % in leave-on products")
        self.assertEqual(op(t, value=0.2), "<=")
        self.assertEqual(op(t, value=0.15), "<=")


class NoDefaultDirection(unittest.TestCase):
    """Yön tanınmazsa operator YAZILMAZ; needs_review + structuring.unparsed (tahmin yok)."""

    def test_no_direction_word_returns_none(self):
        # EU-III-286 g: "2,5 % for the individual concentrations or the sum of the individual concentrations of
        # cetrimonium chloride and steartrimonium chloride" -> metinde yön ifadesi yok: None (tip adı "max" olsa da)
        self.assertIsNone(op("2,5 % for the individual concentrations or the sum of the individual concentrations "
                             "of cetrimonium chloride and steartrimonium chloride"))

    def test_contradictory_directions_return_none(self):
        # Sentetik: iki zıt yön aynı değere -> hangisi olduğu bilinemez: None
        self.assertIsNone(op("not less than 5 % and less than 5 %"))

    def test_assign_operators_marks_needs_review(self):
        base = {"raw_columns": {"max_concentration": "2,5 % for the individual concentrations"},
                "requirements": [{"type": "group_total_max", "value": 2.5, "unit": "%",
                                  "source_text": "2,5 % for the individual concentrations"},
                                 {"type": "max_peroxide_value", "value": 10.0,
                                  "source_text": "Peroxide value less than 10 mmoles/L"},
                                 {"type": "label_warning", "text": "Contains X", "source_text": "Contains X"}]}
        st = {"limits": "complete", "other_conditions": "complete", "label_warnings": "complete"}
        E.assign_operators(base, st)
        g, p, w = base["requirements"]
        self.assertNotIn("operator", g)
        self.assertIs(g["needs_review"], True)
        self.assertEqual(st["limits"], "partial")  # değer g sütunundan: limits boyutu kısmi
        self.assertTrue(any("esitsizlik yonu taninmadi" in u for u in st["unparsed"]))
        self.assertEqual(p["operator"], "<")
        self.assertNotIn("operator", w)  # value yok: operator gerekmez
        self.assertEqual(list(p)[:3], ["type", "value", "operator"])  # operator value'nun hemen ardında


class SchemaV10(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))
        # requirement alt şeması; "#/$defs/..." atıfları çözülsün diye kök $defs eklenir
        cls.v = Draft202012Validator({**schema["properties"]["requirements"]["items"], "$defs": schema["$defs"]})

    def ok(self, q):
        return not list(self.v.iter_errors(q))

    def test_value_requires_operator_or_needs_review(self):
        base = {"type": "max_peroxide_value", "value": 10.0, "source_text": "x"}
        self.assertFalse(self.ok(base))
        self.assertTrue(self.ok({**base, "operator": "<"}))
        self.assertTrue(self.ok({**base, "needs_review": True}))
        self.assertFalse(self.ok({**base, "operator": "<", "needs_review": True}))
        self.assertFalse(self.ok({**base, "operator": "=="}))

    def test_between_requires_value_max(self):
        base = {"type": "ph_range", "value": 7.0, "source_text": "x"}
        self.assertFalse(self.ok({**base, "operator": "between"}))
        self.assertTrue(self.ok({**base, "value_max": 9.5, "operator": "between"}))
        self.assertFalse(self.ok({**base, "value_max": 9.5, "operator": "<="}))


if __name__ == "__main__":
    unittest.main()
