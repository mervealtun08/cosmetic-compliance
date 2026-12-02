"""
enrich_components.py, enrich_dates.py ve amendments.py icin regresyon testleri.
Her test gercek kaynak dizesine dayanir (AB konsolide HTML, TR Word, degisiklik tuzukleri).

Calistirma:  py -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import amendments  # noqa: E402
import enrich_components as C  # noqa: E402
import enrich_dates as D  # noqa: E402


def comps(rows, wrap_merge=False):
    return C.build(rows, wrap_merge)


class RowComponents(unittest.TestCase):
    def test_eu_iii_157_one_row_per_component(self):
        # AB HTML: her bilesen ayri <tr>; ilk satirda "43052-87-5/" ve EC "-/" (EC yok)
        rows = [
            (["1-(2,6,6-trimethyl-2- cyclohexen-1-yl)-2-buten-1-one ( 16 ) ( 38 )"], ["Alpha-Damascone;"], ["43052-87-5/"], ["-/"]),
            (["1-(2,6,6-trimethyl-2- cyclohexen-1-yl)-2-buten-1-one ( 16 ) ( 38 )"], ["cis-Rose ketone 1"], ["23726-94-5"], ["245-845-8"]),
        ]
        c = comps(rows)
        self.assertEqual(len(c), 2)
        self.assertEqual(c[0]["cas"], ["43052-87-5"])
        self.assertEqual(c[0]["ec"], [])
        self.assertEqual(c[0]["inci"], "Alpha-Damascone")
        self.assertEqual(c[1], {"cas": ["23726-94-5"], "ec": ["245-845-8"],
                                "name": "1-(2,6,6-trimethyl-2- cyclohexen-1-yl)-2-buten-1-one",
                                "inci": "cis-Rose ketone 1"})

    def test_eu_iii_24_in_row_pairs_with_dash(self):
        # "557-34-6/ 5970-45-6" <-> "209-170-2/ -": ikinci CAS'in EC'si yok
        c = comps([(["Water-soluble zinc salts"], ["Zinc Acetate"], ["557-34-6/ 5970-45-6"], ["209-170-2/ -"])])
        self.assertEqual([x["cas"] for x in c], [["557-34-6"], ["5970-45-6"]])
        self.assertEqual([x["ec"] for x in c], [["209-170-2"], []])

    def test_eu_iv_126_carbon_black_stays_single(self):
        # 2 CAS / 4 EC tek satirda: kaynakta eslesme yok -> tek bilesen
        c = comps([(["Carbon black"], None, ["1333-86-4, 7440-44-0"],
                    ["215-609-9, 231-153-3, 931-328-0, 931-334-3"])])
        self.assertEqual(len(c), 1)
        self.assertEqual(len(c[0]["cas"]), 2)
        self.assertEqual(len(c[0]["ec"]), 4)

    def test_eu_v_28_unequal_counts_single(self):
        c = comps([(["Polyhexamethylene biguanide hydrochloride"], ["Polyaminopropyl biguanide"],
                    ["32289-58-0, 27083-27-8, 28757-47-3, 133029-32-0"], ["608-723-9 608-042-7"])])
        self.assertEqual(len(c), 1)

    def test_eu_iii_70_inci_paragraphs_pair(self):
        # AB HTML'de INCI hucresinde her ad ayri <p>
        c = comps([(["Citral"], ["Citral", "Geranial", "Neral"], ["5392-40-5 141-27-5 106-26-3"],
                    ["226-394-6 205-476-5 203-379-2"])])
        self.assertEqual([x["inci"] for x in c], ["Citral", "Geranial", "Neral"])


class IndexComponents(unittest.TestCase):
    def test_eu_ii_1460_bracket_index(self):
        name = ["Nickel(II) trifluoroacetate [1] Nickel(II) propionate [2]"]
        c = comps([(name, None, ["16083-14-0 [1] 3349-08-4 [2]"], ["240-235-8 [1] 222-102-6 [2]"])])
        self.assertEqual(c, [{"cas": ["16083-14-0"], "ec": ["240-235-8"], "name": "Nickel(II) trifluoroacetate"},
                             {"cas": ["3349-08-4"], "ec": ["222-102-6"], "name": "Nickel(II) propionate"}])

    def test_eu_ii_1151_index_in_cas_only_uses_rows(self):
        # CAS hucresinde [n] var, EC'de yok; her bilesen ayri satirda
        rows = [(["dipentylester, branched and linear [1]"], None, ["84777-06-0 [1]"], ["284-032-2"]),
                (["n-Pentyl-isopentylphthalate [2]"], None, ["-[2]"], [""]),
                (["di-n-Pentyl phthalate [3]"], None, ["131-18-0 [3]"], ["205-017-9"])]
        c = comps(rows)
        self.assertEqual([x["cas"] for x in c], [["84777-06-0"], [], ["131-18-0"]])
        self.assertEqual([x["ec"] for x in c], [["284-032-2"], [], ["205-017-9"]])

    def test_eu_ii_1728_inci_tag_does_not_hide_name(self):
        name = ["Gold (nano) [INCI] ( 11 ), Colloidal Gold (nano) [INCI] [1] ( 11 ) "
                "Gold Thioethylamino Hyaluronic Acid (nano) [INCI] [2] ( 11 ) "
                "Acetyl heptapeptide-9 Colloidal gold (nano) [INCI] [3] ( 11 )"]
        c = comps([(name, None, ["7440-57-5 [1] 1360157-34-1 [2] — [3]"], ["231-165-9 [1] — [2] — [3]"])])
        self.assertEqual(len(c), 3)
        self.assertEqual(c[2]["name"], "Acetyl heptapeptide-9 Colloidal gold (nano)")
        self.assertEqual(c[1]["ec"], [])


class TrWordRows(unittest.TestCase):
    def test_tr_ii_1151_merged_name_cell_uses_row_index(self):
        # Word: ad hucresi dikey birlesik, her satirda tum '[n]' adlari; CAS satira ozgu tek '[n]'
        name = ["1,2-Benzendikarboksilik asit, dipentilester, dallı ve düz zincirli [1] n-Pentil-izopentilftalat [2]",
                "di-n-Pentil ftalat [3]", "Diizopentilftalat [4]"]
        rows = [(name, None, ["84777-06-0 [1]"], ["284-032-2"]), (name, None, ["- [2]"], []),
                (name, None, ["131-18-0 [3]"], ["205-017-9"])]
        c = comps(rows, wrap_merge=True)
        self.assertEqual([x.get("name") for x in c],
                         ["1,2-Benzendikarboksilik asit, dipentilester, dallı ve düz zincirli",
                          "n-Pentil-izopentilftalat", "di-n-Pentil ftalat"])
        self.assertEqual(c[1]["cas"], [])

    def test_tr_iii_6_number_wrapped_across_rows(self):
        # Word: "7775-09-" + sonraki satirda "9"
        rows = [(["Alkali metal"], ["Sodium chlorate"], ["7775-09-"], ["231-887-"]),
                ([], [], ["9"], ["4"]),
                (["kloratları"], [], [], []),
                ([], ["Potassium chlorate"], ["3811-04-", "9"], ["223-289-", "7"])]
        c = comps(rows, wrap_merge=True)
        self.assertEqual([x["cas"] for x in c], [["7775-09-9"], ["3811-04-9"]])
        self.assertEqual([x["ec"] for x in c], [["231-887-4"], ["223-289-7"]])

    def test_tr_iv_126_wrapped_in_cell(self):
        rows = [(["Karbon siyahı"], None, ["1333-86-4,", "7440-44-0"], ["215-609-9, 231-", "153-3,"]),
                ([], None, [], ["931-328-0,"]), ([], None, [], ["931-334-3"])]
        c = comps(rows, wrap_merge=True)
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["ec"], ["215-609-9", "231-153-3", "931-328-0", "931-334-3"])

    def test_tr_iii_306_inci_wrap_is_not_a_new_component(self):
        rows = [([], ["Potassium"], ["61789-"], ["263-069-"]),
                ([], ["Peanutate"], ["56-8"], ["8"])]
        c = comps(rows, wrap_merge=True)
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["cas"], ["61789-56-8"])
        self.assertEqual(c[0]["inci"], "Potassium Peanutate")

    def test_tr_repeated_merged_rows_deduplicated(self):
        row = (["Potasyum veya sodyum hidroksit (20)"], ["Potassium hydroxide/ sodium hydroxide"],
               ["1310-58-", "3/ 1310-", "73-2"], ["215-181-", "3/ 215-", "185-5"])
        c = comps([row, row, row], wrap_merge=True)
        self.assertEqual([x["cas"] for x in c], [["1310-58-3"], ["1310-73-2"]])


class InciSplit(unittest.TestCase):
    def rule(self, inci):
        return {"substance": {"name": "x", "inci": inci, "cas": [], "ec": []}}

    def test_split_only_when_letters_identical(self):
        r = C.split_inci(self.rule(["Citral Geranial Neral"]), [["Citral", "Geranial", "Neral"]])
        self.assertEqual(r["substance"]["inci"], ["Citral", "Geranial", "Neral"])

    def test_no_split_when_content_differs(self):
        # TR-III-157 "(Damascone)" vs AB "(Damascenone)": icerik farkli -> bolme yok
        r = C.split_inci(self.rule(["Rose ketone 4 (Damascone) Rose ketone 3"]),
                         [["Rose ketone 4 (Damascenone)", "Rose ketone 3"]])
        self.assertEqual(r["substance"]["inci"], ["Rose ketone 4 (Damascone) Rose ketone 3"])


class FootnoteDates(unittest.TestCase):
    def test_from_placed_from_made_available(self):
        t = ("From 23 August 2019 cosmetic products containing that substance shall not be placed on the "
             "Union market. From 23 August 2021 cosmetic products containing that substance shall not be "
             "made available on the Union market.")
        self.assertEqual(D.footnote_dates(t), ("2019-08-23", "2021-08-23"))

    def test_until_means_next_day(self):
        # 2023/1545 (*1): 'until 31 July 2026' -> yasagin ilk gunu 2026-08-01 (DECISIONS 2026-11-19)
        t = ("Cosmetic products containing that substance that do not comply with the restrictions may be "
             "placed on the Union market until 31 July 2026 and made available on the Union market until 31 July 2028.")
        self.assertEqual(D.footnote_dates(t), ("2026-08-01", "2028-08-01"))

    def test_reference_date_not_taken(self):
        # "applicable on 15 August 2023" bir referans tarihidir, yasak tarihi degil
        t = ("Cosmetic products containing that substance that do not comply with the restrictions may, provided "
             "that they comply with the restrictions applicable on 15 August 2023, be placed on the Union market "
             "until 31 July 2026 and made available on the Union market until 31 July 2028.")
        self.assertEqual(D.footnote_dates(t), ("2026-08-01", "2028-08-01"))

    def test_cross_reference_has_no_dates(self):
        self.assertIsNone(D.footnote_dates("For use as a preservative, see Annex V, entry 32."))

    def test_tr_itibaren(self):
        t = ("(37) (Ek:RG-5/3/2024-32480) 31 Temmuz 2026 tarihinden itibaren, bu maddeyi içeren ve belirtilen "
             "koşullara uygun olmayan ürünler piyasaya arz edilemez. 31 Temmuz 2028 tarihinden itibaren bu maddeyi "
             "içeren ve belirtilen koşullara uygun olmayan maddeler piyasada bulundurulamaz.")
        self.assertEqual(D.tr_footnote_dates(t), ("2026-07-31", "2028-07-31"))

    def test_tr_reference_date_not_taken(self):
        t = ("(38) Bu maddeyi içeren ve kısıtlamalara uymayan kozmetik ürünler, 15 Ağustos 2023 tarihinde geçerli "
             "olan kısıtlamalara uymak kaydıyla 31 Temmuz 2026 tarihinden itibaren piyasaya arz edilemez. "
             "31 Temmuz 2028 tarihinden itibaren bu maddeyi içeren ve belirtilen koşullara uymayan maddeler "
             "piyasada bulundurulamaz.")
        self.assertEqual(D.tr_footnote_dates(t), ("2026-07-31", "2028-07-31"))


class AmendmentIndex(unittest.TestCase):
    TEXT = ("Amended by: Official Journal No page date ►M38 COMMISSION REGULATION (EU) 2020/1683 of 12 November 2020 "
            "L 379 31 13.11.2020 ►M50 COMMISSION REGULATION (EU) 2024/858 of 14 March 2024 L 858 1 15.3.2024 "
            "Corrected by: ►C8 Corrigendum, OJ L 397, 26.11.2020, p. 30 (2020/1683) "
            "►C11 Corrigendum, OJ L 90467, 31.7.2024, p. 1 ((EU) 2024/8582024/858) ▼B REGULATION")

    def test_corrigendum_maps_to_corrected_act(self):
        idx = amendments.load_index(self.TEXT)
        self.assertEqual(amendments.base_marker("C8", idx), "M38")
        self.assertTrue(amendments.introduced_by("C8", idx).startswith("Commission Regulation (EU) 2020/1683 (M38)"))

    def test_doubled_number_in_source(self):
        # Kaynakta numara iki kez yazilmis: "(EU) 2024/8582024/858"
        idx = amendments.load_index(self.TEXT)
        self.assertEqual(amendments.base_marker("C11", idx), "M50")


if __name__ == "__main__":
    unittest.main()
