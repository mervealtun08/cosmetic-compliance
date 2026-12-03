"""
Sema v1.4 tutarlilik isleri: H5 (raw_columns anahtarlari), H7 (yer tutucu metin -> footnote_ref),
H8 (hizasiz cas/ec dizileri). Beklenen degerler kaynak hucre / dipnot metninden turetilmistir; alinti yorumdadir.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_components as C  # noqa: E402
import enrich_conditions as E  # noqa: E402
import footnotes as FN  # noqa: E402
import rawcols as R  # noqa: E402
import rule_protection as P  # noqa: E402
import validate_rules as V  # noqa: E402

SCHEMA = json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))


def schema_errors(rule):
    from jsonschema import Draft202012Validator
    return list(Draft202012Validator(SCHEMA).iter_errors(rule))


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


class H5RawColumns(unittest.TestCase):
    def test_empty_column_is_empty_string_not_missing(self):
        # TR-III-328: f (ürün tipi) ve g (maks. kons.) BOŞ, h dolu: "Konsantrasyonunun — durulanmayan ürünlerde
        # % 0,001 — durulanan ürünlerde % 0,01 oranlarını aşması durumunda ..." -> boş sütun "" ile yazılır, atlanmaz
        h = "Konsantrasyonunun — durulanmayan ürünlerde % 0,001 — durulanan ürünlerde % 0,01 oranlarını aşması durumunda"
        raw = R.raw_columns("", None, h, "")
        self.assertEqual(list(raw), list(R.RAW_KEYS))
        self.assertEqual(raw, {"product_type_body_parts": "", "max_concentration": "", "other": h, "label_warnings": ""})

    def test_schema_requires_four_keys_and_forbids_annex_ii(self):
        r = load("TR-III-328")
        self.assertEqual(schema_errors(r), [])
        del r["raw_columns"]["label_warnings"]
        self.assertTrue(schema_errors(r))  # Ek III'te anahtar atlanamaz
        ii = load("EU-II-1727")
        self.assertEqual(schema_errors(ii), [])
        ii["raw_columns"] = R.raw_columns("", "", "", "")
        self.assertTrue(schema_errors(ii))  # Ek II'de f/g/h/i sütunu yok: raw_columns bulunmaz

    def test_protected_hand_formatted_file_gets_source_columns_in_place(self):
        # Korunan, elle biçimli dosya: raw_columns kaynaktan eklenir (şema gereği, deftere v1.4), diğer satırlar aynen
        tmp = Path(tempfile.mkdtemp())
        text = ('{\n  "rule_id": "EU-III-9",\n  "status": "auto_checked",\n  "notes": "elle",\n'
                '  "scope": {\n    "product_types": ["all"]\n  },\n  "limits": [{"applies_to": "all"}]\n}\n')
        path = tmp / "EU-III-9.json"
        path.write_text(text, encoding="utf-8")
        built = {"raw_columns": R.raw_columns("", "25 % ( 4 )", "Not to be used in sprays", "")}
        g = P.Guard("test", ledger=tmp / "l.json", blocked_path=tmp / "b.json", report=tmp / "r.md")
        self.assertTrue(R.add_missing_raw_columns(path, json.loads(text), built, g))
        out = path.read_text(encoding="utf-8")
        self.assertEqual(json.loads(out)["raw_columns"]["max_concentration"], "25 % ( 4 )")
        self.assertIn('  "limits": [{"applies_to": "all"}]\n', out)  # elle biçim korunur
        self.assertEqual([(a["path"], a["schema_version"]) for a in g.added], [("raw_columns", "v1.4")])
        # var olan değer üzerine yazılmaz: ikinci çağrı hiçbir şey yapmaz
        self.assertFalse(R.add_missing_raw_columns(path, json.loads(out), built, g))


class H7FootnoteRef(unittest.TestCase):
    ZINC = ("( 3 ) In case of combined use of zinc oxide and zinc oxide (nano), the sum shall not exceed the limit "
            "given in column g.")

    def test_group_total_from_footnote_has_ref_not_placeholder(self):
        # EU-VI-30 / VI-30a dipnot (3): "In case of combined use of zinc oxide and zinc oxide (nano), the sum shall
        # not exceed the limit given in column g." -> grup toplamı; metin footnotes[]'ta, requirement'ta yalnız bağ
        raw = {"product_type_body_parts": "", "max_concentration": "25 % ( 3 )", "other": "", "label_warnings": ""}
        r = {"rule_id": "EU-VI-30", "jurisdiction": "EU", "annex": "VI", "entry": "30", "notes": "",
             "substance": {"name": "Zinc oxide", "cas": [], "ec": []}, "source": {"verbatim": ""},
             "scope": {"product_types": ["all"]}, "raw_columns": raw}
        idx = FN.FootnoteIndex(eu={("VI", "30"): [("3", self.ZINC)], ("VI", "30a"): [("3", self.ZINC)]})
        old, E.FOOTNOTES = E.FOOTNOTES, idx
        try:
            new, _ = E.enrich(r)
        finally:
            E.FOOTNOTES = old
        q = [x for x in new["requirements"] if x["type"] == "group_total_max"][0]
        self.assertEqual(q["footnote_ref"], "3")
        self.assertNotIn("text", q)  # "dipnot (3)" yer tutucusu yazılmaz
        self.assertIn("3", {n["no"] for n in new["footnotes"]})  # bağ hedefi kayıtta var

    def test_placeholder_and_language_detectors(self):
        # Yer tutucu kalıbı her iki yargı alanında; Türkçe harf kontrolü yalnız AB kurallarında uygulanır
        self.assertTrue(V.PLACEHOLDER_RE.search("dipnot (16)"))
        self.assertTrue(V.PLACEHOLDER_RE.search("x. ELLE KONTROL: y"))
        # TR mevzuat metni (TR-III-157 dipnot 16): "Bu maddeler kombine olarak kullanıldığında, toplamları ..."
        tr = "Bu maddeler kombine olarak kullanıldığında, toplamları “Kullanıma hazır ürünlerdeki maksimum konsantrasyon”"
        self.assertIsNone(V.PLACEHOLDER_RE.search(tr))  # meşru Türkçe metin yer tutucu değildir
        self.assertTrue(V.TR_LETTERS_RE.search(tr))     # ...ama AB kuralında görünseydi yakalanırdı
        # AB mevzuat metni (EU-III-157 dipnot 16)
        self.assertIsNone(V.TR_LETTERS_RE.search("The sum of those substances used in combination should not exceed "
                                                 "the limits given as 'Maximum concentration in ready for use preparation'"))

    def test_schema_footnote_ref(self):
        from jsonschema import Draft202012Validator
        item = {**SCHEMA["properties"]["requirements"]["items"], "$defs": SCHEMA["$defs"]}
        v = Draft202012Validator(item)
        base = {"type": "group_total_max", "value": 25.0, "operator": "<=", "operator_source": "condition_text",
                "source_text": "x"}
        self.assertEqual(list(v.iter_errors({**base, "footnote_ref": "3"})), [])
        self.assertTrue(list(v.iter_errors({**base, "footnote_ref": "dipnot (3)"})))


class H8CasEcAlignment(unittest.TestCase):
    def test_semicolon_slots_with_empty_slot(self):
        # TR-III-124 kaynak hücreleri: CAS "9005-90-7; 8006-64-2; 8052-14-0" / EC "232-688-5; 232-350-7;"
        # ';' ile 3 yuva; üçüncü yuvada EC yok -> 3 bileşen, sonuncusunun EC'si boş (kaynaktaki açık "karşılığı yok")
        comps = C.slot_components("9005-90-7; 8006-64-2; 8052-14-0", "232-688-5; 232-350-7;")
        self.assertEqual(comps, [{"cas": ["9005-90-7"], "ec": ["232-688-5"]},
                                 {"cas": ["8006-64-2"], "ec": ["232-350-7"]},
                                 {"cas": ["8052-14-0"], "ec": []}])

    def test_slash_slots(self):
        # TR-III-122: CAS "92201-55-3/ 8023-85-6" / EC "295-985-9/" -> '/' ile 2 yuva, ikincinin EC'si yok
        self.assertEqual(C.slot_components("92201-55-3/ 8023-85-6", "295-985-9/"),
                         [{"cas": ["92201-55-3"], "ec": ["295-985-9"]}, {"cas": ["8023-85-6"], "ec": []}])

    def test_no_structure_no_invented_pairing(self):
        # EU-IV-126 karbon siyahı: CAS "1333-86-4, 7440-44-0" / EC "215-609-9, 231-153-3, 931-328-0, 931-334-3"
        # Ayraçlı yuva yapısı yok: hangi CAS'ın hangi EC'ye ait olduğu kaynakta YOK -> None (eşleşme uydurulmaz)
        self.assertIsNone(C.slot_components("1333-86-4, 7440-44-0", "215-609-9, 231-153-3, 931-328-0, 931-334-3"))
        # EU-III-217: CAS "591-27-5 / 51-81-0 / 68239-81-6 /38171-54-9" (4) / EC "209-711-2 / 200-125-2 / 269-475-1" (3)
        # Yuva sayıları farklı ve boş yuva yok -> None
        self.assertIsNone(C.slot_components("591-27-5 / 51-81-0 / 68239-81-6 /38171-54-9",
                                            "209-711-2 / 200-125-2 / 269-475-1"))

    def test_records_after_run(self):
        # Kütüphanede: karbon siyahı düz diziler aynen + cas_ec_pairing; TR-III-124 yuvalardan components
        cb = load("EU-IV-126")["substance"]
        self.assertEqual((cb.get("cas_ec_pairing"), "components" in cb, len(cb["cas"]), len(cb["ec"])),
                         ("not_in_source", False, 2, 4))
        tp = load("TR-III-124")["substance"]
        self.assertNotIn("cas_ec_pairing", tp)
        self.assertEqual(len(tp["components"]), 3)


if __name__ == "__main__":
    unittest.main()
