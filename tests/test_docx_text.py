"""
docx_text.py: Word otomatik numaralandirmasi (alt bent etiketleri) metne dahil ediliyor mu?
Gercek TR ekler dosyasini okur; dosya yoksa (sources/raw repoda degil) test atlanir.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
TR_DOCX = ROOT / "sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx"


@unittest.skipUnless(TR_DOCX.exists(), "TR kaynak dosyasi yok")
class TrWordNumbering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import docx
        from docx_text import cell_text
        cls.cell_text = staticmethod(cell_text)
        cls.doc = docx.Document(str(TR_DOCX))

    def row_cells(self, ref):
        for t in range(2, 204):
            for row in self.doc.tables[t].rows:
                if re.match(rf"^{ref}\b", row.cells[0].text.strip()):
                    out, seen = [], []
                    for c in row.cells:
                        if c._tc not in seen:
                            seen.append(c._tc)
                            out.append(re.sub(r"\s+", " ", self.cell_text(c)).strip())
                    return out
        self.fail(f"satir bulunamadi: {ref}")

    def test_tr_iii_44_subpart_labels(self):
        # Word'de (a)/(b) otomatik numara; paragraph.text bunlari vermiyordu (kullanici bulgusu 2026-11-25)
        cells = self.row_cells("44")
        self.assertIn("(a) Saç ürünleri (b) Tırnak ürünleri", cells)
        self.assertIn("(a) % 2 (b) % 2", cells)
        self.assertIn("(a) Aerosol dağıtıcılarda (spreylerde) kullanılmamalıdır. (b) pH < 4", cells)

    def test_plain_text_unchanged_without_numbering(self):
        cells = self.row_cells("44")
        self.assertEqual(cells[0], "44")
        self.assertIn("Dimetilol etilen tiyoüre içerir.", cells)


if __name__ == "__main__":
    unittest.main()
