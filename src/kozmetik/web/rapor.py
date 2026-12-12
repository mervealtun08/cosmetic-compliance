"""İndirilebilir rapor: PDF (hesap izlenebilirlik belgesi) ve JSON.

PDF her C(i) için adım adım H(j) × B(i,j) / 100 hesabını, tetiklenen kuralları,
mevzuat atıflarını ve açıklamayı içerir. Türkçe karakter için sistemdeki bir
TrueType yazı tipi aranır (DejaVu / Arial); bulunamazsa metin ASCII'ye katlanır.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

from kozmetik.girdi.normalize import ascii_katla

YAZI_TIPLERI = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/Library/Fonts/Arial.ttf",
]
KARAR_RENK = {"uygun": colors.HexColor("#1b7f3b"), "uygun_degil": colors.HexColor("#b3261e"),
              "uzman_incelemesi_gerekli": colors.HexColor("#b07d00")}


def _yazi_tipi() -> tuple[str, bool]:
    for p in YAZI_TIPLERI:
        if Path(p).exists():
            try:
                pdfmetrics.registerFont(TTFont("TRFont", p))
                return "TRFont", True
            except Exception:
                continue
    return "Helvetica", False


def json_rapor(paket: dict) -> bytes:
    return json.dumps(paket, ensure_ascii=False, indent=2).encode("utf-8")


def pdf_rapor(paket: dict, aciklama: dict | None = None) -> bytes:
    font, unicode_ok = _yazi_tipi()

    def t(s) -> str:
        s = "" if s is None else str(s)
        return escape(s if unicode_ok else ascii_katla(s))

    ss = getSampleStyleSheet()
    normal = ParagraphStyle("n", parent=ss["Normal"], fontName=font, fontSize=8.5, leading=11)
    baslik = ParagraphStyle("b", parent=ss["Heading2"], fontName=font, fontSize=12)
    buyuk = ParagraphStyle("k", parent=ss["Title"], fontName=font, fontSize=16,
                           textColor=KARAR_RENK.get(paket["karar"], colors.black))
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title=f"Uygunluk raporu {paket.get('vaka_kodu') or ''}")
    s = [Paragraph(t(f"Kozmetik mevzuat uygunluk raporu — {paket.get('vaka_kodu') or ''}"), baslik),
         Paragraph(t(f"KARAR: {paket['karar']}"), buyuk),
         Paragraph(t("Yetki alanı sonuçları: " + ", ".join(f"{y}: {k}" for y, k in
                                                          paket["yetki_alani_sonuclari"].items())), normal),
         Paragraph(t(f"Sürümler: {paket['surumler']} · güvenilirlik kapısı: {paket['guvenilirlik_kapisi']}"), normal),
         Spacer(1, 8)]

    def tablo(veri, genislik):
        tb = Table([[Paragraph(t(h), normal) for h in r] for r in veri], colWidths=genislik, repeatRows=1)
        tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return tb

    s.append(Paragraph(t("Karar gerekçesi"), baslik))
    for y, g in paket["karar_gerekcesi"].items():
        for x in g:
            s.append(Paragraph(t(f"[{y}] {x}"), normal))
    s.append(Paragraph(t("Hesap izlenebilirliği — C(i) = Σ H(j) × B(i,j) / 100"), baslik))
    veri = [["INCI", "CAS", "C_min %", "C_max %", "Adımlar"]]
    for m in paket["maddeler"]:
        veri.append([m["inci"], ", ".join(m["cas"]), m["C_min"], m["C_max"], "\n".join(m["hesap_adimlari"])])
    s.append(tablo(veri, [4 * cm, 2.6 * cm, 1.6 * cm, 1.6 * cm, 8.2 * cm]))
    s.append(Paragraph(t("Tetiklenen kurallar ve mevzuat dayanakları"), baslik))
    veri = [["Kural", "INCI", "C % / sınır %", "Sonuç", "Gerekçe / atıf"]]
    for k in paket["tetiklenen_kurallar"]:
        a = k["mevzuat_atfi"]
        veri.append([f"{k['kural_id']} ({k['dogrulama_durumu']})", k.get("inci"),
                     f"{k.get('C_min')}–{k.get('C_max')} / {k.get('sinir')}", k["sonuc"],
                     f"{k['gerekce']}\n{a['mevzuat']} Ek {a['ek']} s.{a['sira']} · {a['metin_surumu']} · "
                     f"yürürlük {k.get('yururluk_tarihi')}\n“{(a.get('alinti') or '')[:300]}”"])
    s.append(tablo(veri, [3 * cm, 3 * cm, 2.4 * cm, 2.4 * cm, 7.2 * cm]))
    if paket["etiket_yukumlulukleri"]:
        s.append(Paragraph(t("Etiket yükümlülükleri"), baslik))
        veri = [["INCI", "C %", "Eşik %", "Yükümlülük", "Gerekçe"]]
        for e in paket["etiket_yukumlulukleri"]:
            veri.append([e["inci"], e.get("C"), e.get("esik"), e.get("metin"), e.get("gerekce")])
        s.append(tablo(veri, [3.5 * cm, 1.6 * cm, 1.6 * cm, 4.8 * cm, 6.5 * cm]))
    for ad, alan in (("Çakışmalar", "cakismalar"), ("Eksik veriler", "eksik_veriler"), ("Uyarılar", "uyarilar")):
        if paket.get(alan):
            s.append(Paragraph(t(ad), baslik))
            for x in paket[alan]:
                s.append(Paragraph(t(x if isinstance(x, str) else f"{x.get('tur')}: {x.get('aciklama')}"), normal))
    if aciklama:
        s.append(Paragraph(t(f"Açıklama ({aciklama.get('kaynak')})"), baslik))
        for satir in aciklama["metin"].split("\n"):
            s.append(Paragraph(t(satir), normal))
        for a in aciklama.get("atiflar", []):
            s.append(Paragraph(t(f"[{'doğrulandı' if a['durum'] == 'dogrulandi' else 'DOĞRULANAMADI'}] "
                                 f"{a['metin']} — {a['neden']}"), normal))
    doc.build(s)
    return buf.getvalue()
