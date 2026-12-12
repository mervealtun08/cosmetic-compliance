"""Şablon v1.1 okuyucu: blok başlıklarıyla bulma (satır sabitlenmez), ',' ve '.' ondalık, Türkçe karakter."""
from decimal import Decimal as D

import openpyxl
import pytest

from kozmetik.girdi.excel_okuyucu import oku
from kozmetik.yollar import VAKALAR


def _yaz(yol, kaydirma=0, turkce=False):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Formulasyon"
    r = 1 + kaydirma
    ws.cell(r, 1, "Sablon surumu 1.1")
    r += 2
    ws.cell(r, 1, "1 - ÜRÜN BİLGİLERİ" if turkce else "1 - URUN BILGILERI")
    basliklar = ["Ürün kodu" if turkce else "Urun kodu", "Urun adi", "Yetki alani", "Urun kategorisi",
                 "Durulanan urun mu?", "Uygulama bolgesi", "Hedef yas grubu", "Urun formu", "Degerlendirme tarihi",
                 "Piyasaya arz durumu", "Ilk piyasaya arz tarihi", "Kimyasal reaksiyon var mi?", "Sablon surumu"]
    for j, h in enumerate(basliklar, 1):
        ws.cell(r + 1, j, h)
    for j, v in enumerate(["X-1", "Deneme", "AB", "Yüz bakım kremi", "Hayır", "Yüz", "Genel", "Krem", "10.12.2026",
                           "Henuz arz edilmedi (gelistirme)", "-", "Hayir", "1.1"], 1):
        ws.cell(r + 2, j, v)
    r += 5
    ws.cell(r, 1, "2 - FORMUL   (her satir = BIR ham madde.)")
    for j, h in enumerate(["Faz", "Ham madde kodu", "Ticari ad", "Tedarikci", "Formuldeki yuzde (%)",
                           "Beyan edilen islev", "Dogal kompleks madde mi?", "Bilesim durumu", "Aciklama"], 1):
        ws.cell(r + 1, j, h)
    ws.append([])
    satirlar = [["A", "HM-01", "Su", "x", "q.s.", "Cozucu", "Hayir", "tam"],
                ["A", "HM-02", "PE", "y", "0,95", "Koruyucu", "Hayir", "tam"],
                ["A", "HM-03", "Gli", "z", 3.5, "Nemlendirici", "Hayir", "tam"]]
    for i, s in enumerate(satirlar):
        for j, v in enumerate(s, 1):
            ws.cell(r + 2 + i, j, v)
    r += 7
    ws.cell(r, 1, "3 - HAM MADDE ICERIKLERI")
    for j, h in enumerate(["Ham madde kodu", "INCI adi", "CAS No", "EC No", "Ham madde icindeki yuzde (%)",
                           "Ham madde icindeki yuzde - MAX (%)", "Kaynak tipi", "Satir tipi", "Nano form mu?",
                           "Aciklama"], 1):
        ws.cell(r + 1, j, h)
    icerik = [["HM-01", "AQUA", "7732-18-5", "231-791-2", 100, None, "kasitli_bilesen", "bilesim", "Hayir"],
              ["HM-02", "PHENOXYETHANOL", "122-99-6", "204-589-7", "100,0", "", "kasitli_bilesen", "bilesim", "Hayir"],
              ["HM-03", "GLİSERİN", "56-81-5", "200-289-5", "100.0", None, "kasitli_bilesen", "bilesim", ""]]
    for i, s in enumerate(icerik):
        for j, v in enumerate(s, 1):
            ws.cell(r + 2 + i, j, v)
    ws.cell(r + 6, 1, "KAYNAK:")
    ws.cell(r + 6, 2, "bu satır okunmamalı")
    ws.cell(r + 7, 1, "BEKLENEN KARAR:")
    ws.cell(r + 7, 2, "uygun")
    wb.save(yol)


@pytest.mark.parametrize("kaydirma,turkce", [(0, False), (7, False), (3, True)])
def test_blok_basliklariyla_okuma(tmp_path, kaydirma, turkce):
    yol = tmp_path / "v.xlsx"
    _yaz(yol, kaydirma, turkce)
    f = oku(yol)
    assert f.urun.urun_kodu == "X-1" and f.urun.durulanan is False and f.urun.degerlendirme_tarihi.year == 2026
    hm = {h.kod: h for h in f.ham_maddeler}
    assert hm["HM-02"].h == D("0.95") and hm["HM-03"].h == D("3.5")
    assert hm["HM-01"].h == D("95.55") and hm["HM-01"].qs          # q.s. tamamlaması
    assert hm["HM-02"].icerikler[0].b_min == D("100.0") and hm["HM-02"].icerikler[0].b_max is None
    assert hm["HM-03"].icerikler[0].nano is None                   # boş = bilinmiyor
    assert sum(len(h.icerikler) for h in f.ham_maddeler) == 3 and not f.sahipsiz_icerikler


@pytest.mark.skipif(not (VAKALAR / "GF-042.xlsx").exists(), reason="test kümesi yok")
def test_gercek_vaka():
    f = oku(VAKALAR / "GF-042.xlsx")
    assert f.urun.urun_kodu == "GF-042" and len(f.ham_maddeler) == 10
    assert sum(len(h.icerikler) for h in f.ham_maddeler) == 11
