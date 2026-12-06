"""
Sema v1.8: Ek III sac boyasi uyarilarinda "To be printed on the label:" / "Aşağıdakiler etikette belirtilmelidir:"
bolum basligidir; karisim orani ve tirnakli birebir metin ayri label_warning'lerdir; "As from <tarih>" tarihi
requirements[].effective_from'a gider. Beklenen degerler kaynak metinden; alinti yorumda.
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_conditions as E  # noqa: E402

HEADER = re.compile(r"To be printed on the label|Aşağıdakiler etikette belirtilmelidir", re.I)


def load(rid):
    return json.loads((ROOT / "rules" / rid[:2].lower() / f"{rid}.json").read_text(encoding="utf-8"))


def warnings(rid, subparts="any"):
    return [q for q in load(rid)["requirements"] if q["type"] == "label_warning"
            and (subparts == "any" or q.get("subparts") == subparts)]


class Shapes(unittest.TestCase):
    def test_shape1_mixing_ratio_and_quoted(self):
        # EU-III-200 i "(a) To be printed on the label: The mixing ratio. ‘ Hair colourants can cause severe allergic
        # reactions. ... in the past.’" -> iki uyari; baslik ve tirnaklar metinde yok, source_text tirnakli kalir
        w = warnings("EU-III-200", ["a"])
        self.assertEqual(w[0]["text"], "The mixing ratio.")
        self.assertTrue(w[1]["text"].startswith("Hair colourants can cause severe allergic reactions."))
        self.assertTrue(w[1]["text"].endswith("in the past."))
        self.assertTrue(w[1]["source_text"].startswith("‘ Hair colourants"))

    def test_shape2_quoted_only(self):
        # EU-III-12 i "(f) To be printed on the label: ‘For professional use only. ... Contains hydrogen peroxide’"
        w = warnings("EU-III-12", ["f"])
        self.assertEqual(len(w), 1)
        self.assertTrue(w[0]["text"].startswith("For professional use only."))
        self.assertTrue(w[0]["text"].endswith("Contains hydrogen peroxide"))

    def test_shape3_mixing_ratio_only(self):
        # TR-III-207 i "(a) Aşağıdakiler etikette belirtilmelidir: Karışım oranı." ; AB ikizi "The mixing ratio."
        self.assertEqual([q["text"] for q in warnings("TR-III-207", ["a"])], ["Karışım oranı."])
        self.assertEqual([q["text"] for q in warnings("EU-III-207", ["a"])], ["The mixing ratio."])

    def test_shape4_dated_header(self):
        # EU-III-200 "(c) As from 3 March 2018, to be printed on the label: The mixing ratio. ‘ This product ...’"
        # EU-III-315 "As from 3 December 2021, to be printed on the label: ..."
        for rid, sp, iso in (("EU-III-200", ["c"], "2018-03-03"), ("EU-III-315", None, "2021-12-03")):
            w = warnings(rid, sp)
            self.assertEqual({q.get("effective_from") for q in w}, {iso}, rid)
            self.assertFalse([q for q in w if "As from" in q["text"]], rid)

    def test_shape5_broken_quotes_untouched(self):
        # EU-III-383 (a) "... The mixing ratio. ’Hair colourants ..." (acilis yerine kapanis isareti) -> dokunulmaz
        # TR-III-203 (c) "“Sadece profesyonel kullanım içindir.” “ Bu ürün ...”" (iki blok) -> dokunulmaz
        self.assertTrue(warnings("EU-III-383", ["a"])[1]["text"].startswith("’Hair colourants"))
        self.assertTrue(warnings("TR-III-203", ["c"])[1]["text"].startswith("“Sadece profesyonel kullanım içindir.”"))

    def test_dot_header_tr_iii_8(self):
        # TR-III-8 "(a) Aşağıdakiler etikette belirtilmelidir. Karışım oranı. “ Saç boyaları ..." (noktali baslik)
        self.assertEqual(warnings("TR-III-8", ["a"])[0]["text"], "Karışım oranı.")


class Invariants(unittest.TestCase):
    def test_no_header_left_except_source_artifacts(self):
        # TR-III-8c ('“ , Aşağıdakiler ...') ve TR-III-16 (baslik iki kez yazilmis) kaynak artigi: dokunulmadi
        import glob
        left = set()
        for p in glob.glob(str(ROOT / "rules" / "*" / "*.json")):
            r = json.loads(Path(p).read_text(encoding="utf-8"))
            for q in r.get("requirements") or []:
                if q["type"] == "label_warning" and HEADER.search(q.get("text", "")):
                    left.add(r["rule_id"])
        self.assertEqual(left, {"TR-III-8c", "TR-III-16"})

    def test_headerless_quoted_same_rule(self):
        # EU-III-207 i "(a) (b) ‘ Hair colorants can cause severe allergic reactions. ...’" (baslik yok) -> ayni tirnak
        # kurali; TR-III-215 kaynak kusuru "Saç boyalarışiddetli" (bosluk dusmus) DUZELTILMEZ
        w = warnings("EU-III-207", ["a", "b"])[0]
        self.assertTrue(w["text"].startswith("Hair colorants can cause severe allergic reactions."))
        self.assertTrue(w["source_text"].startswith("‘ Hair colorants"))
        q = [q for q in warnings("TR-III-215") if "boyalarışiddetli" in q["text"]][0]
        self.assertTrue(q["text"].startswith("Saç boyalarışiddetli alerjik"))
        self.assertTrue(q["source_text"].startswith("“ Saç boyalarışiddetli"))
        # TR-III-8c kaynak artigi: tirnak kurali uygulanmaz
        self.assertTrue(warnings("TR-III-8c")[0]["text"].startswith("“ , Aşağıdakiler"))

    def test_unquote_rules(self):
        self.assertEqual(E.unquote_block("‘ A ‘b’ c.’"), ("A ‘b’ c.", True))
        self.assertEqual(E.unquote_block("‘ A c."), ("‘ A c.", False))           # kapanis yok
        self.assertEqual(E.unquote_block("‘ A.” "), ("‘ A.” ", False))           # karisik tur
        self.assertEqual(E.unquote_block("“A.” “B.”"), ("“A.” “B.”", False))     # iki blok
        self.assertEqual(E.split_print_block("As from 3 March 2018, to be printed on the label: The mixing ratio.")[1],
                         "2018-03-03")


if __name__ == "__main__":
    unittest.main()
