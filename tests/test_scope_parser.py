"""
scope_parser regresyon testleri.

Her test, 2026-11-25 denetiminde yanlış ayrıştırıldığı tespit edilen gerçek bir kaynak
ifadesine dayanır. Çalıştırma (proje klasöründeyken):
    py -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from scope_parser import parse_scope  # noqa: E402


def pt(scope):
    return scope["product_types"]


def ex(scope):
    return scope.get("excluded_product_types", [])


class TestExceptionsEnglish(unittest.TestCase):
    def test_triclocarban_all_except_mouthwash(self):  # EU-V-23
        s, _ = parse_scope(
            "All cosmetic products, with the exception of mouthwash.",
            "Not to be used in toothpaste intended for children under 6 years of age.",
        )
        self.assertEqual(pt(s), ["all"])
        # Yalniz agiz gargarasi haric; dis macunu haric DEGIL (kullanici dogrulamasi 2026-11-26, sozluk v0.5)
        self.assertEqual(ex(s), ["mouthwash"])

    def test_musk_all_except_oral(self):  # EU-III-96, 97, 182
        s, _ = parse_scope("All cosmetic products, with the exception of oral products")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["oral_products"])

    def test_only_negative_eye(self):  # EU-IV
        s, _ = parse_scope("Not to be used in eye products")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["eye_products"])

    def test_only_negative_mucous(self):  # EU-IV
        s, _ = parse_scope("Not to be used in products applied on mucous membranes")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["mucous_membrane_products"])

    def test_triclosan_lists(self):  # EU-V-25
        s, _ = parse_scope(
            "Toothpastes; Hand soaps; Body soaps/Shower gels; Deodorants (non-spray); "
            "Face powders and blemish concealers; Nail products for cleaning the fingernails "
            "and toenails before the application of artificial nail systems;",
            "Not to be used in toothpaste intended for children under 3 years of age.",
        )
        # v0.9: "Toothpastes" alt tipe eşlenir, oral_products'a genişletilmez
        for tag in ("toothpaste", "hand_products", "body_products",
                    "deodorants_antiperspirants", "face_products", "nail_products"):
            self.assertIn(tag, pt(s))
        self.assertNotIn("oral_products", pt(s))
        self.assertNotIn("toothpaste", ex(s))
        self.assertNotIn("oral_products", ex(s))

    def test_benzophenone3_including_spray_not_globally_excluded(self):  # EU-VI-4
        s, flags = parse_scope(
            "a) Face products, hand products, and lip products, excluding propellant and pump "
            "spray products b) Body products, including propellant and pump spray products "
            "c) Other products"
        )
        self.assertNotIn("inhalation_exposure_products", ex(s))  # (a)'ya ozgu dislama genel kapsama yazilmaz

    def test_homosalate_face_except_spray(self):  # EU-VI-3
        s, _ = parse_scope("Face products with the exception of propellent spray products")
        self.assertEqual(pt(s), ["face_products"])
        # v1.7: "propellent spray" = itici gazli (aerosol); pompali sprey izinli -> kural duzeyi kip non_aerosol,
        # maruziyet dislamasi DEGIL (eskiden butun spreyleri yasaklayan inhalation_exposure_products yaziliyordu)
        self.assertEqual(ex(s), [])
        self.assertEqual(s["product_form"], "non_aerosol")

    def test_benzoic_acid_oral_positive_not_excluded(self):  # EU-V-1
        s, _ = parse_scope(
            "Rinse-off products, except oral products: 2,5 % (acid) | Oral products: 1,7 % (acid) "
            "| Leave-on products: 0,5 % (acid)"
        )
        self.assertIn("oral_products", pt(s))
        self.assertNotIn("oral_products", ex(s))

    def test_other_products_subparts_cover_all(self):  # EU-III-98 (2026-11-26: unmapped yerine all)
        s, _ = parse_scope(
            "(a) Rinse-off hair products (b) Other products except body lotion, eye shadow, "
            "mascara, eyeliner, lipstick, roll-on deodorant (c) Body lotion, eye shadow, mascara, "
            "eyeliner, lipstick, roll-on deodorant"
        )
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), [])  # (b)'deki "haric" yalniz (b)'ye ait; (c) o urunleri zaten kapsiyor

    def test_exception_word_not_matched_inside_words(self):
        s, _ = parse_scope("Rinse-off products", "Exceptional cases are listed elsewhere.")
        self.assertEqual(pt(s), ["rinse_off_products"])
        self.assertEqual(ex(s), [])


class TestExceptionsTurkish(unittest.TestCase):
    def test_tr_all_except_oral(self):  # TR-III-96, 97, 182
        s, _ = parse_scope("Ağız bakım ürünleri hariç, tüm kozmetik ürünler")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["oral_products"])

    def test_tr_eye_negative(self):  # TR-IV-3, 21, 107
        s, _ = parse_scope("Göz ürünlerinde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["eye_products"])

    def test_tr_eye_negative_hyphenated(self):  # TR-IV-78
        s, _ = parse_scope("Göz ürünlerinde kullanılma-malıdır")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["eye_products"])

    def test_tr_mucous_negative(self):  # TR-IV
        s, _ = parse_scope("Mukoz membrana uygulanan ürünlerde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["mucous_membrane_products"])

    def test_tr_truncated_negative_stays_unmapped(self):  # TR-IV-59
        s, _ = parse_scope("uygulanan ürünlerde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["unmapped_scope"])

    def test_tr_other_column_negative(self):  # TR-V-49
        s, _ = parse_scope("", "Ağız bakım ürünlerinde ve mukoz membrana uygulanan ürünlerde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["all"])
        self.assertIn("oral_products", ex(s))
        self.assertIn("mucous_membrane_products", ex(s))

    def test_tr_other_column_eye_oral(self):  # TR-V-59
        s, _ = parse_scope("", "Ağız bakım ürünleri ve göz ürünlerinde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["all"])
        self.assertIn("oral_products", ex(s))
        self.assertIn("eye_products", ex(s))

    def test_tr_only_rinse_off_not_oral(self):  # TR-III-54
        s, _ = parse_scope("Sadece durulanan ürünlerde kullanılmalıdır. Ağız bakım ürünlerinde kullanılmamalıdır.")
        self.assertEqual(pt(s), ["rinse_off_products"])
        self.assertIn("oral_products", ex(s))

    def test_tr_face_except_spray(self):  # TR-VI-3
        s, _ = parse_scope("İtici sprey ürünleri hariç yüz ürünleri")
        self.assertEqual(pt(s), ["face_products"])
        self.assertEqual((ex(s), s["product_form"]), ([], "non_aerosol"))  # v1.7: itici sprey = aerosol

    def test_tr_leave_on_other_than_oral(self):  # TR-V-53
        s, _ = parse_scope("a) Durulanan ürünler b) Ağız bakım ürünleri dışındaki durulanmayan ürünler")
        self.assertIn("rinse_off_products", pt(s))
        self.assertIn("leave_on_products", pt(s))
        # Dislama yalniz (b)'ye ait: durulanan agiz urunu (dis macunu) (a)'da izinli -> genel dislama yok
        self.assertNotIn("oral_products", ex(s))


class TestTurkishMorphologyAndBoundaries(unittest.TestCase):
    def test_disinda_is_not_dis_oral(self):  # TR-III-100, 197, 286
        s, _ = parse_scope(
            "Durulanan ürünler",
            "Üründe mikroorganizma gelişimini önlemek dışındaki amaçlarla kullanılmalıdır.",
        )
        self.assertEqual(pt(s), ["rinse_off_products"])
        self.assertEqual(ex(s), [])

    def test_parenthesis_does_not_cut_tr_span(self):  # TR-V-11, TR-III-44, TR-III-50
        s, _ = parse_scope("", "Aerosol dağıtıcılarda (spreylerde) kullanılmamalıdır.")
        # v1.7: bicim yasagi -> kural duzeyi kip; parantez yasak araligini kesmez
        self.assertEqual((ex(s), s["product_form"]), ([], "non_spray"))

    def test_parenthesis_does_not_cut_en_span(self):  # EU-V-58
        # Parantez dislama araligini kesmez (etiketsiz hali); etiketli halde dislama yalniz (b) bendine aittir
        s, _ = parse_scope("", "Not to be used in lip products, oral products (other than mouthwashes), and spray products")
        self.assertIn("lip_products", ex(s))
        # v1.7: listedeki "spray products" kalemi bicim yasagidir -> kip (maruziyet dislamasi degil)
        self.assertNotIn("inhalation_exposure_products", ex(s))
        self.assertEqual(s["product_form"], "non_spray")

    def test_subpart_only_exclusion_not_global(self):  # EU-V-58, TR-III-44 (2026-11-25)
        s, _ = parse_scope(
            "(a) Mouthwashes (b) Other products",
            "(b) Not to be used in lip products, oral products (other than mouthwashes), and spray products",
        )
        self.assertEqual(ex(s), [])
        s, _ = parse_scope("(a) Saç ürünleri (b) Tırnak ürünleri",
                           "(a) Aerosol dağıtıcılarda (spreylerde) kullanılmamalıdır. (b) pH < 4")
        self.assertEqual(ex(s), [])
        s, _ = parse_scope("(a) Hair products (b) Nail products", "(a) (b) Not to be used in aerosol dispensers (sprays)")
        # (a) (b) tum bentleri kapsar -> kural duzeyi; v1.7: bicim yasagi kip olarak
        self.assertEqual((ex(s), s.get("product_form")), ([], "non_spray"))

    def test_tr_parenthetical_hariç(self):  # TR-V-58
        s, _ = parse_scope(
            "Ağız çalkalama suları Diğer ürünler",
            "Dudak ürünleri, ağız bakım ürünleri (ağız çalkalama suları hariç), ve sprey ürünlerde kullanılmamalıdır.",
        )
        self.assertIn("lip_products", ex(s))
        self.assertEqual(s.get("product_form"), "non_spray")  # v1.7: "sprey ürünler" kalemi bicim yasagi

    def test_line_break_hyphen(self):  # TR-V-7
        s, _ = parse_scope("(a)Durulanan ürünler (b)Durulanma- yan ürünler")
        self.assertEqual(sorted(pt(s)), ["leave_on_products", "rinse_off_products"])

    def test_colouring_eyelashes_en_matches_tr(self):  # EU-III-8b / TR-III-8b
        s_en, _ = parse_scope("Products intended for colouring eyelashes")
        s_tr, _ = parse_scope("Kirpik boyama amaçlı ürünler")
        self.assertEqual(pt(s_en), ["eyelash_dye_products"])
        self.assertEqual(pt(s_en), pt(s_tr))

    def test_child_qualified_exclusion_keeps_category(self):  # EU-V-25, TR-V-12a
        s, _ = parse_scope("Toothpastes; Hand soaps", "Not to be used in toothpaste intended for children under 3 years of age.")
        self.assertIn("toothpaste", pt(s))  # v0.9: alt tip (eskiden oral_products'a genişliyordu)
        self.assertNotIn("toothpaste", ex(s))
        self.assertNotIn("oral_products", ex(s))
        s, _ = parse_scope("", "Üç yaşın altındaki çocukların bez bölgesine uygulanmak üzere tasarlanmış durulanmayan ürünlerde kullanılmamalıdır.")
        self.assertNotIn("leave_on_products", ex(s))
        self.assertIn("children_under_3_products", ex(s))

    def test_tr_sunscreen_koruma(self):  # TR-III-308
        s, _ = parse_scope(
            "(a) Durulanmayan ürünler (b) Durulanan ürünler",
            "Güneşten koruma ürünlerinde ve kullandıktan sonra doğal/yapay UV ışığına maruz kalınması amaçlanan ürünlerde kullanılmamalıdır.",
        )
        self.assertIn("sunscreen_products", ex(s))  # etiketsiz: tum kurala uygulanir; "(a) için:" ise yalniz (a)'ya

    def test_toenails_not_foot(self):  # TR-V-25
        s, _ = parse_scope("El ve ayak tırnaklarının temizlenmesi için tırnak ürünleri")
        self.assertNotIn("foot_products", pt(s))
        self.assertIn("nail_products", pt(s))

    def test_child_qualifier_only_affects_its_item(self):  # EU-V-52
        s, _ = parse_scope(
            "",
            "Not to be used in products for children under 3 years of age, in oral products and in "
            "products intended for application around the eyes or on the lips.",
        )
        for tag in ("children_under_3_products", "oral_products", "eye_products", "lip_products"):
            self.assertIn(tag, ex(s))

    def test_no_use_in(self):  # EU-III-187
        s, _ = parse_scope("Solvent in hair dye products", "No use in aerosol dispensers (sprays)")
        # EU-III-187 h "No use in aerosol dispensers (sprays)" -> v1.7: kural duzeyi kip non_spray
        self.assertEqual((ex(s), s.get("product_form")), ([], "non_spray"))

    def test_eyelashes_eyebrows_en_tr(self):  # III-48
        s_en, _ = parse_scope("Only for colouring eyelashes and eyebrows")
        s_tr, _ = parse_scope("Sadece kaş ve kirpikleri boyamak için")
        self.assertEqual(pt(s_en), ["eyelash_dye_products"])
        self.assertEqual(pt(s_tr), ["eyelash_dye_products"])

    def test_mucuous_typo(self):  # EU-V-24
        s, _ = parse_scope("Not to be used in products applied on mucuous membranes")
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), ["mucous_membrane_products"])


class TestAnnexII(unittest.TestCase):
    def test_hair_dye_en_not_all_hair(self):  # EU-II-1212
        s, _ = parse_scope(
            "6-Methoxy-2,3-Pyridinediamine and its HCl salt, when used as a substance in hair dye products",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["hair_dye_products"])

    def test_hair_dye_tr_not_all_hair(self):  # TR-II-1212
        s, _ = parse_scope(
            "6-Metoksi-2,3-Piridindiamin ve HCl tuzları, saç boyalarında kullanıldığında",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["hair_dye_products"])

    def test_safrole_is_all(self):  # EU-II-360
        s, _ = parse_scope(
            "Safrole except for normal content in the natural essences used and provided the "
            "concentration does not exceed: 100 ppm in the finished product, 50 ppm in products "
            "for dental and oral hygiene",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["all"])
        self.assertEqual(ex(s), [])

    def test_furocoumarins_is_all(self):  # EU-II-358
        s, _ = parse_scope(
            "Furocoumarines (e. g. trioxysalen (INN), 8- methoxypsoralen, 5-methoxypsoralen) except "
            "for normal content in natural essences used. In sun protection and in bronzing "
            "products, furocoumarines shall be below 1 mg/kg",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["all"])

    def test_mineral_wool_el_yapimi_is_not_hand(self):  # TR-II-1127
        s, _ = parse_scope(
            "Mineral yün, bu EK'te spesifik olarak belirtilen yerler dışında; [alkalin oksit ve "
            "toprak alkali oksit içeren rastgele dizilimli el yapımı camsı (silikat) fiberleri]",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["all"])

    def test_pdf_interleaved_digits(self):  # EU-II-1367
        s, _ = parse_scope(
            "Pigment Blue 15; CI 74160) when 32 used as a substance in hair dye products",
            is_annex_ii=True,
        )
        self.assertEqual(pt(s), ["hair_dye_products"])

    def test_eyelash_dye_after_comma_en(self):  # EU-II-1384
        s, _ = parse_scope(
            "... when used as a substance in hair dye products, including eyebrow dye products, "
            "and eyelash dye products",
            is_annex_ii=True,
        )
        self.assertEqual(sorted(pt(s)), ["eyelash_dye_products", "hair_dye_products"])

    def test_eyelash_dye_tr_not_eye_products(self):  # TR-II-1384
        s, _ = parse_scope(
            "... kaş boyaları ve kirpik boyaları da dahil olmak üzere saç boyalarında kullanıldığında,",
            is_annex_ii=True,
        )
        self.assertEqual(sorted(pt(s)), ["eyelash_dye_products", "hair_dye_products"])

    def test_fragrance_context_is_all(self):  # EU-II-424
        s, _ = parse_scope("Benzyl cyanide, when used as a fragrance ingredient", is_annex_ii=True)
        self.assertEqual(pt(s), ["all"])


class TestOxidativeHairDye(unittest.TestCase):
    """v0.8: Ek III f sutunundaki okside edici / okside edici olmayan ayrimi (AB 131, TR 127 kural)."""

    def test_non_oxidative_en(self):  # EU-III-189
        s, _ = parse_scope("Hair dye substance in non-oxidative hair dye products")
        self.assertEqual(pt(s), ["non_oxidative_hair_dye_products"])

    def test_non_oxidative_tr(self):  # TR-III-189: "saç boya maddeleri" ayri tip uretmez
        s, _ = parse_scope("Okside edici olmayan saç boyalarında kullanılan saç boya maddeleri")
        self.assertEqual(pt(s), ["non_oxidative_hair_dye_products"])

    def test_oxidative_en_tr(self):  # EU/TR-III-16
        self.assertEqual(pt(parse_scope("Hair dye substance in oxidative hair dye products")[0]),
                         ["oxidative_hair_dye_products"])
        self.assertEqual(pt(parse_scope("Okside edici saç boyalarında kullanılan saç boya maddeleri")[0]),
                         ["oxidative_hair_dye_products"])

    def test_oksidatif_variants(self):  # TR-III-326, TR-III-99
        self.assertEqual(pt(parse_scope("Oksidatif olmayan saç boyama ürünleri")[0]),
                         ["non_oxidative_hair_dye_products"])
        self.assertIn("oxidative_hair_dye_products", pt(parse_scope("(a) Oksidatif saç boyaları (b) Saç düzleştirici ürünler")[0]))

    def test_both_subparts(self):  # EU/TR-III-193
        s, _ = parse_scope("(a) Hair dye substance in oxidative hair dye products "
                           "(b) Hair dye substance in non-oxidative hair dye products")
        self.assertEqual(pt(s), ["oxidative_hair_dye_products", "non_oxidative_hair_dye_products"])
        s, _ = parse_scope("(a) Okside edici saç boyalarında kullanılan saç boya maddeleri "
                           "(b) Okside edici olmayan saç boyalarında kullanılan saç boya maddeleri")
        self.assertEqual(pt(s), ["oxidative_hair_dye_products", "non_oxidative_hair_dye_products"])

    def test_with_eyelash(self):  # EU/TR-III-206
        s, _ = parse_scope("(a) Hair dye substance in oxidative hair dye products (b) Products intended for colouring eyelashes")
        self.assertEqual(pt(s), ["oxidative_hair_dye_products", "eyelash_dye_products"])
        s, _ = parse_scope("(a) Okside edici saç boyalarında kullanılan saç boya maddeleri (b) Kirpik boyama amaçlı ürünler")
        self.assertEqual(pt(s), ["oxidative_hair_dye_products", "eyelash_dye_products"])

    def test_unqualified_unchanged(self):
        self.assertEqual(pt(parse_scope("Solvent in hair dye products")[0]), ["hair_dye_products"])
        s, _ = parse_scope("Rinse-off products other than hair dye products")
        self.assertEqual(ex(s), ["hair_dye_products"])

    def test_excluded_parent_of_included_subtype_not_excluded(self):
        # alt tip izinliyken ust tipin genel dislamasi yazilmaz (farkli bentler)
        s, _ = parse_scope("Oxidative hair dye products; rinse-off products other than hair dye products")
        self.assertNotIn("hair_dye_products", ex(s))


class TestExcludedParentGuard(unittest.TestCase):
    """
    "Hariç tutulan üst tipin alt tipi izinliyse üst tip genel kapsamdan dışlanmaz" (scope_parser._covers).
    Mevcut 4639 kuralın hiçbiri bu yolu tetiklemiyor; girdiler sentetiktir. Koruma yalnız alt -> üst yönünde
    çalışmalı: kardeş alt tip ya da ters yön (üst tip izinli, alt tip hariç) dışlamayı düşürmemeli.
    """

    # --- uçtan uca (parse_scope, gerçek hiyerarşi dosyası) ---
    def test_included_subtype_keeps_parent_out_of_exclusions(self):
        s, flags = parse_scope("Non-oxidative hair dye products; leave-on products excluding hair dye products")
        self.assertIn("non_oxidative_hair_dye_products", pt(s))
        self.assertNotIn("hair_dye_products", ex(s))
        self.assertTrue(any("hair_dye_products" in f for f in flags))  # elle kontrol bayrağı

    def test_parent_excluded_when_no_subtype_included(self):
        s, _ = parse_scope("Leave-on products excluding hair dye products")
        self.assertEqual(pt(s), ["leave_on_products"])
        self.assertEqual(ex(s), ["hair_dye_products"])

    def test_sibling_subtype_does_not_cover(self):
        # okside edici olmayan izinli, okside edici hariç -> okside edici dışlanmaya devam eder
        s, _ = parse_scope("Non-oxidative hair dye products; rinse-off products other than oxidative hair dye products")
        self.assertIn("oxidative_hair_dye_products", ex(s))

    def test_included_parent_does_not_cover_excluded_child(self):
        # ters yön: üst tip izinli, alt tip hariç -> alt tip dışlanmaya devam eder (meşru daraltma)
        s, _ = parse_scope("Hair dye products other than oxidative hair dye products")
        self.assertEqual(pt(s), ["hair_dye_products"])
        self.assertEqual(ex(s), ["oxidative_hair_dye_products"])

    # --- birim (_covers, sentetik hiyerarşi; definitions dosyasına bağlı değil) ---
    def test_covers_with_synthetic_hierarchy(self):
        from unittest import mock
        import scope_parser
        fake = {"child_a": ["parent", "grandparent"], "child_b": ["parent", "grandparent"]}
        with mock.patch.object(scope_parser, "_parents", lambda: fake):
            self.assertTrue(scope_parser._covers("parent", ["child_a"]))        # alt tip izinli -> üst kapsanır
            self.assertTrue(scope_parser._covers("grandparent", ["child_a"]))   # dolaylı üst de kapsanır
            self.assertTrue(scope_parser._covers("child_a", ["child_a"]))       # aynı tip
            self.assertFalse(scope_parser._covers("parent", ["other"]))         # alt tip izinli değil
            self.assertFalse(scope_parser._covers("child_b", ["child_a"]))      # kardeş kapsamaz
            self.assertFalse(scope_parser._covers("child_a", ["parent"]))       # ters yön kapsamaz


class TestSubtypeNotWidened(unittest.TestCase):
    """v0.9: sözlükte alt tipi olan ürün adı üst tipe genişletilmez (nokta kontrolü, 2026-12-02)."""

    def test_toothpaste(self):  # EU/TR-III-372 (a), III-325 (b); AB III-12 "tooth paste"
        self.assertEqual(sorted(pt(parse_scope("(a) Toothpaste (b) Mouthwash")[0])), ["mouthwash", "toothpaste"])
        self.assertEqual(sorted(pt(parse_scope("a) Ağız çalkalama suyu b) Diş macunu")[0])), ["mouthwash", "toothpaste"])
        self.assertIn("toothpaste", pt(parse_scope("Oral products, including mouth rinse, tooth paste")[0]))

    def test_hair_lotion_and_shampoo(self):  # EU/TR-III-22 (c)
        self.assertEqual(sorted(pt(parse_scope("Hair lotions and shampoos")[0])), ["hair_lotion", "shampoo"])
        self.assertEqual(sorted(pt(parse_scope("Saç losyonları ve şampuanlar")[0])), ["hair_lotion", "shampoo"])

    def test_rinse_off_shampoo_is_only_shampoo(self):  # EU/TR-V-32 (d): şampuan zaten durulanan ürün
        self.assertEqual(pt(parse_scope("Rinse-off shampoo")[0]), ["shampoo"])
        self.assertEqual(pt(parse_scope("Durulanan şampuanlar")[0]), ["shampoo"])
        self.assertEqual(pt(parse_scope("Rinse-off anti-dandruff shampoo")[0]), ["antidandruff_shampoo"])  # III-310

    def test_shampoo_not_lost(self):  # EU/TR-III-57 (b): şampuan eskiden hiç eşleşmiyordu
        self.assertEqual(sorted(pt(parse_scope("Shampoo and face products")[0])), ["face_products", "shampoo"])

    def test_antidandruff_not_plain_shampoo(self):
        self.assertEqual(pt(parse_scope("Antidandruff shampoos")[0]), ["antidandruff_shampoo"])

    def test_unrelated_rinse_off_kept(self):
        self.assertEqual(pt(parse_scope("Rinse-off products")[0]), ["rinse_off_products"])


class TestNonSprayIsNotProhibition(unittest.TestCase):
    """v0.9: f'teki 'non-spray' bir yasak değil; sütun spreye başka yerde izin veriyorsa genel dışlama yok."""

    def test_iii_297_following_spray_products(self):  # EU/TR-III-297
        s, _ = parse_scope(
            "(a) Oxidative hair dye products (b) Non-oxidative hair dye products (c) Rinse-off products other than "
            "hair dye products (d) Other non-spray cosmetic products (e) The following spray products: fine "
            "fragrances, hair sprays, antiperspirants and deodorants",
            "(a) to (e): Not to be used in eye products and oral products.")
        self.assertNotIn("inhalation_exposure_products", ex(s))
        s, _ = parse_scope(
            "(a) Okside edici saç boyası ürünleri (d) Sprey olmayan diğer kozmetik ürünler "
            "(e)Aşağıdki sprey ürünler: Saf kokular , saç spreyleri", "")
        self.assertNotIn("inhalation_exposure_products", ex(s))

    def test_spray_and_non_spray(self):  # EU-III-70/75/382
        s, _ = parse_scope("(a) Fragrance products (hydroalcoholic and non-hydroalcoholic, spray and non-spray) "
                           "(b) Deodorant")
        self.assertNotIn("inhalation_exposure_products", ex(s))
        s, _ = parse_scope("(d) Leave-on skin and hair products (non-spray/non-aerosol) "
                           "(e) Leave-on hair products (spray/aerosol)")
        self.assertNotIn("inhalation_exposure_products", ex(s))

    def test_only_non_spray_binds_to_its_item(self):  # EU/TR-V-25 (v1.7: v0.9 ihtiyatli dislama kapandi)
        # "Deodorants (non-spray)" kip YALNIZ deodoranta ait: genel inhalasyon dislamasi yok, tip haritasi var
        s, flags = parse_scope("Toothpastes; Hand soaps; Deodorants (non-spray); Face powders")
        self.assertNotIn("inhalation_exposure_products", ex(s))
        self.assertEqual(s["product_type_forms"], {"deodorants_antiperspirants": "non_spray"})
        self.assertFalse(flags)
        s, _ = parse_scope("(a) Diş macunları El sabunları Vücut sabunları/Duş jelleri Deodorantlar (sprey olmayan) "
                           "Yüz pudraları")
        self.assertEqual(s["product_type_forms"], {"deodorants_antiperspirants": "non_spray"})  # duş jeli değil

    def test_explicit_prohibition_still_excludes(self):
        s, flags = parse_scope("Hair products", "Not to be used in aerosol dispensers (sprays)")
        # v1.7: acik BICIM yasagi -> kural duzeyi kip; maruziyet yolu yasagi (asagida) inhalasyon dislamasi kalir
        self.assertEqual((ex(s), s.get("product_form")), ([], "non_spray"))
        s, _ = parse_scope("", "Solunum yoluyla nihai kullanıcının akciğerlerinin maruz kalmasına neden olabilecek "
                               "uygulamalarda kullanılmamalıdır.")
        self.assertIn("inhalation_exposure_products", ex(s))

    def test_spray_permission_helper(self):
        import scope_parser as S
        self.assertTrue(S._spray_permitted("Deodorant products (spray/aerosol)"))
        self.assertTrue(S._spray_permitted("Aerosol antiperspirants or deodorants"))
        self.assertFalse(S._spray_permitted("Deodorants (non-spray)"))
        self.assertFalse(S._spray_permitted("deodorants, not in form of spray"))
        self.assertFalse(S._spray_permitted("Sprey formunda olmayan deodorantlar"))


if __name__ == "__main__":
    unittest.main()
