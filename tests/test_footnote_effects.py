"""
H6 (sema v1.3): dipnot effect siniflamasi. Her effect degeri icin en az bir test; beklenen deger dipnot METNINDEN
turetilmistir (betik ciktisindan kopyalanmamistir), alinti yorumdadir.

Tanimlar (schema/rule.schema.json footnotes.effect):
  applied           kosulu degistirir/uygular (sayisal, kipsel) -- bir sinirin hangi urune uygulandigi dahil
  dates             gecis tarihleri belirler
  scope_extension   kuralin kapsamini GENISLETIR
  scope_restriction kuralin IZIN VERDIGI kapsamdan urun/form CIKARIR (su an veride sifir ornek)
  informative       hicbir hukuki sonuc dogurmaz
  unstructured      taninmadi: structuring.unparsed, motor cekimser
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_conditions as E  # noqa: E402
import footnotes as FN  # noqa: E402
import validate_rules as V  # noqa: E402
from scope_parser import parse_scope  # noqa: E402

FN17_EU = "( 17 ) The free base and salts of this hair colouring ingredient, unless prohibited under Annex II, " \
          "are permitted for use."
FN17_TR = "(17) Ek II’de bir kısıtlama olmadıkça, bu saç renklendirici bileşenin serbest baz ve tuzlarının " \
          "kullanımına izin verilir."


def rule(f="", g="", h="", i="", jur="EU", annex="III", entry="999", name="x"):
    raw = {k: v for k, v in (("product_type_body_parts", f), ("max_concentration", g), ("other", h),
                             ("label_warnings", i)) if v}
    return {"rule_id": f"{jur}-{annex}-{entry}", "jurisdiction": jur, "annex": annex, "entry": entry,
            "substance": {"name": name, "cas": [], "ec": []}, "source": {"verbatim": ""}, "notes": "",
            "dates": {"applies_from": None, "placing_prohibited_from": None, "availability_prohibited_from": None},
            "scope": {"product_types": parse_scope(f, h)[0]["product_types"]}, "raw_columns": raw}


def enrich_with(r, notes, jur="EU"):
    idx = FN.FootnoteIndex(**{jur.lower(): {(r["annex"], r["entry"]): notes}})
    old, E.FOOTNOTES = E.FOOTNOTES, idx
    try:
        return E.enrich(r)
    finally:
        E.FOOTNOTES = old


HAIR_DYE = dict(f="Hair dye substance in oxidative hair dye products", g="After mixing under oxidative conditions "
                "the maximum concentration applied to hair must not exceed 1,0 %")


class ScopeExtension(unittest.TestCase):
    def test_footnote_17_extends_to_free_base_and_salts(self):
        # Ek III dipnot (17): "The free base and salts of this hair colouring ingredient, unless prohibited under
        # Annex II, are permitted for use." -> serbest baz VE tuzlar da kapsamda: covers_free_base, covers_salts
        new, _ = enrich_with(rule(**HAIR_DYE, entry="189"), [("17", FN17_EU)])
        self.assertEqual(new["footnotes"][0]["effect"], "scope_extension")
        self.assertIs(new["scope"]["covers_salts"], True)
        self.assertIs(new["scope"]["covers_free_base"], True)

    def test_footnote_17_turkish(self):
        # TR dipnot (17): "... serbest baz ve tuzlarının kullanımına izin verilir." -> aynı genişleme
        # TR'de dipnot satırdaki "(17)" işaretinden bulunur (FootnoteIndex tr/tr_rules yolu)
        r = rule(**HAIR_DYE, jur="TR", entry="189")
        r["source"]["verbatim"] = "189 | 4-Nitro-o-fenilendiamin (17) | 4-Nitro-o-Phenylenediamine | 99-56-9"
        idx = FN.FootnoteIndex(tr={"III": {"17": FN17_TR}}, tr_rules=[r])
        old, E.FOOTNOTES = E.FOOTNOTES, idx
        try:
            new, _ = E.enrich(r)
        finally:
            E.FOOTNOTES = old
        self.assertEqual(new["footnotes"][0]["effect"], "scope_extension")
        self.assertEqual((new["scope"]["covers_salts"], new["scope"]["covers_free_base"]), (True, True))

    def test_annex_ii_proviso_not_written_per_record(self):
        # "unless prohibited under Annex II" kayıt bazında yazılmaz: genel kural definitions/precedence.json
        # (AB Article 14(1)(a), TR Madde 17(1)(a)). Kayıtta Ek II'ye özgü alan olmamalı.
        new, _ = enrich_with(rule(**HAIR_DYE, entry="189"), [("17", FN17_EU)])
        self.assertFalse([k for k in new["scope"] if "annex" in k.lower()])
        self.assertEqual(V.check_precedence(ROOT / "definitions" / "precedence.json"), [])

    def test_extension_removed_when_footnote_gone(self):
        # Genişleme yalnız dipnottan gelir: dipnot yoksa önceki çalışmadan kalan covers_* silinir (idempotent)
        r = rule(**HAIR_DYE, entry="189")
        r["scope"].update(covers_salts=True, covers_free_base=True)
        new, _ = enrich_with(r, [])
        self.assertNotIn("covers_salts", new["scope"])


class Informative(unittest.TestCase):
    def test_cross_reference_is_informative(self):
        # EU-III-100 dipnot (12): "For use as a preservative, see AnnexV, No 23." -> yalnız yol gösterir; kullanım
        # amacına göre bölünme Madde 14'ten gelir, hedef related_entries'te -> informative
        new, _ = enrich_with(rule(**HAIR_DYE, entry="100"),
                             [("12", "( 12 ) For use as a preservative, see Annex V, No 23.")])
        n = new["footnotes"][0]
        self.assertEqual((n["effect"], n.get("related_entries")), ("informative", ["V-23"]))
        self.assertNotIn("covers_salts", new["scope"])

    def test_publication_reference_is_informative(self):
        # EU-II-293 dipnot (1): "OJ L 159, 29.6.1996, p. 1" -> yayın künyesi, hukuki sonuç yok
        self.assertEqual(FN.classify("OJ L 159, 29.6.1996, p. 1", "II", E.footnote_dates)[0], "informative")

    def test_legal_wording_detector(self):
        # validate_rules: informative dipnotta hüküm ifadesi HATA. Dipnot 17 (eski hatalı sınıflama) yakalanır,
        # gerçek çapraz atıf ve künyeler yakalanmaz
        self.assertTrue(V.LEGAL_EFFECT_RE.search(FN17_EU))  # "permitted"
        self.assertTrue(V.LEGAL_EFFECT_RE.search(FN17_TR))  # "izin verilir"
        for t in ("For use as a preservative, see Annex V, No 23.", "OJ L 159, 29.6.1996, p. 1",
                  "Koruyucu olarak kullanımı için Ek V, 23 üncü satıra bakınız.", "Modified INNM-name."):
            self.assertIsNone(V.LEGAL_EFFECT_RE.search(t), t)


class Applied(unittest.TestCase):
    def test_limit_target_is_applied_not_scope_restriction(self):
        # EU-V-56 dipnot (12): "Solely for products which might be used for children under 3 years of age."
        # Madde çocuk ürünlerinde YASAK demiyor; uyarının/sınırın HANGİ ürüne uygulandığını belirliyor -> applied
        # (scope_restriction tanımı: izin verilen kapsamdan ürün/form ÇIKARMAK; bu o değil)
        r = rule("Rinse-off products", "0,02 %", i="Not to be used for children under 3 years of age ( 12 )",
                 annex="V", entry="56")
        new, _ = enrich_with(r, [("12", "( 12 ) Solely for products which might be used for children under 3 "
                                        "years of age.")])
        self.assertEqual(new["footnotes"][0]["effect"], "applied")
        self.assertNotEqual(new["footnotes"][0]["effect"], "scope_restriction")


class Dates(unittest.TestCase):
    def test_transitional_dates(self):
        # EU-II-1380 dipnot (6): "From 23 August 2019 cosmetic products containing that substance shall not be
        # placed on the Union market. From 23 August 2021 ... shall not be made available ..." -> geçiş tarihleri
        text = ("( 6 ) From 23 August 2019 cosmetic products containing that substance shall not be placed on the "
                "Union market. From 23 August 2021 cosmetic products containing that substance shall not be made "
                "available on the Union market.")
        self.assertEqual(FN.classify(text, "II", E.footnote_dates)[0], "transitional_dates")
        new, _ = enrich_with(rule(annex="II", entry="1380", name="if it contains > 0,1 % w/w x"), [("6", text)])
        self.assertEqual(new["footnotes"][0]["effect"], "dates")


class Unstructured(unittest.TestCase):
    def test_unrecognized_stays_unstructured(self):
        # EU-VI-10 dipnot (7): "Benzophenone as an impurity and/or degradation product of Octocrylene shall be kept
        # at trace level." -> tanınan kalıp yok: unstructured + structuring.unparsed (motor çekimser)
        r = rule("a) Propellant spray products b) Other products", "a) 9 % b) 10 %", annex="VI", entry="10")
        new, st = enrich_with(r, [("7", "( 7 ) Benzophenone as an impurity and/or degradation product of "
                                        "Octocrylene shall be kept at trace level.")])
        self.assertEqual(new["footnotes"][0]["effect"], "unstructured")
        self.assertTrue(any(u.startswith("dipnot (7)") for u in st["unparsed"]))


class ScopeRestrictionAndSchema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))
        cls.fn = cls.schema["properties"]["footnotes"]["items"]["properties"]["effect"]

    def test_effect_vocabulary_and_definitions(self):
        # scope_restriction sözlükte var (simetri; şu an sıfır örnek) ve tanım applied ile ayrımı söyler
        self.assertEqual(set(self.fn["enum"]), {"applied", "dates", "scope_extension", "scope_restriction",
                                                "informative", "unstructured"})
        for word in ("scope_extension", "scope_restriction", "informative", "unstructured", "applied", "dates"):
            self.assertIn(word, self.fn["description"])
        self.assertIn("bu DEGILDIR, o 'applied'dir", self.fn["description"])

    def test_scope_restriction_accepted_by_schema(self):
        from jsonschema import Draft202012Validator
        item = {**self.schema["properties"]["footnotes"]["items"], "$defs": self.schema["$defs"]}
        v = Draft202012Validator(item)
        ok = {"no": "99", "text": "Not permitted in spray products.", "kind": "unrecognized",
              "effect": "scope_restriction"}
        self.assertEqual(list(v.iter_errors(ok)), [])
        self.assertTrue(list(v.iter_errors({**ok, "effect": "guess"})))


class Precedence(unittest.TestCase):
    def test_broken_or_missing_precedence_detected(self):
        tmp = Path(tempfile.mkdtemp())
        self.assertTrue(V.check_precedence(tmp / "yok.json"))
        real = json.loads((ROOT / "definitions" / "precedence.json").read_text(encoding="utf-8"))
        bad = json.loads(json.dumps(real))
        bad["annex_ii_overrides"]["applies_to_annexes"] = ["II", "III", "IV", "V", "VI"]  # Ek II kendini ezemez
        (tmp / "p.json").write_text(json.dumps(bad), encoding="utf-8")
        self.assertTrue(V.check_precedence(tmp / "p.json"))

    def test_basis_text_is_verbatim_from_source(self):
        # Dayanak metni kaynaktan birebir: AB Article 14(1)(a) (kaynak dosya yerelde varsa denetlenir)
        src = ROOT / "sources" / "raw" / "eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html"
        if not src.exists():
            self.skipTest("kaynak dosya yok (repoya girmez)")
        import re
        html = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", src.read_text(encoding="utf-8")))
        real = json.loads((ROOT / "definitions" / "precedence.json").read_text(encoding="utf-8"))
        self.assertIn("(a) prohibited substances — prohibited substances listed in Annex II;",
                      real["annex_ii_overrides"]["EU"])
        self.assertIn("prohibited substances — prohibited substances listed in Annex II", html)


if __name__ == "__main__":
    unittest.main()
