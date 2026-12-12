"""Web prototipi.

Sayfalar:
  GET  /                   formülasyon girişi (şablon v1.1'in üç bloğu) + .xlsx yükleme
  POST /degerlendir        formdan değerlendirme
  POST /yukle              .xlsx yükleyip değerlendirme
  GET  /sonuc/{id}         üç durumlu karar (renk), kurallar, mevzuat dayanakları, INCI eşleştirme, açıklama
  POST /sonuc/{id}/onay    INCI eşleştirme ekranında kullanıcı onayı (CAS düzeltmesi) -> yeniden değerlendirme
  GET  /sonuc/{id}.json | .pdf   indirilebilir rapor

Sonuçlar yalnız bellekte tutulur (prototip); sunucu kapanınca silinir.
"""
from __future__ import annotations

import copy
import tempfile
import uuid
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from kozmetik.aciklama.llm import aciklama_uret
from kozmetik.dsl.ayristir import ondalik
from kozmetik.girdi.excel_okuyucu import QS_RE, oku, tarih_ayristir
from kozmetik.girdi.modeller import Formulasyon, HamMadde, IcerikSatiri, UrunBilgisi
from kozmetik.girdi.normalize import cas_listesi, ec_normalize, evet_hayir, metin_anahtari
from kozmetik.kurallar.kutuphane import varsayilan
from kozmetik.motor.eslestirme import aday_oner
from kozmetik.motor.karar import degerlendir
from kozmetik.web.rapor import json_rapor, pdf_rapor

BURASI = Path(__file__).resolve().parent
app = FastAPI(title="Kozmetik Mevzuat Uygunluk Motoru")
sablonlar = Jinja2Templates(directory=str(BURASI / "templates"))
SONUCLAR: dict[str, dict] = {}

LISTELER = {
    "yetki": ["Her ikisi", "TR", "AB"],
    "kategori": ["Yuz bakim kremi", "Goz cevresi urunu", "Vucut losyonu", "Serum", "Sampuan", "Sac kremi",
                 "Sac boyasi", "Dus jeli", "Sabun / sabun bari", "Gunes urunu", "Makyaj urunu", "Dudak urunu",
                 "Agiz bakim urunu", "Dis beyazlatici", "Tirnak urunu", "Deodorant", "Parfum", "Tuy dokucu"],
    "bolge": ["Yuz", "Goz cevresi", "Vucut", "Sac", "Dudak", "Agiz mukozasi", "Dis", "Tirnak", "Koltuk alti", "Kirpik"],
    "yas": ["Genel", "3 yas alti", "3-12 yas", "12-16 yas", "16 yas ustu", "18 yas ustu"],
    "form": ["Krem", "Losyon", "Jel", "Serum", "Sivi", "Kati bar", "Bant / serit", "Sprey (pompali)", "Aerosol",
             "Pudra", "Yag", "Stick", "Kopuk", "Macun"],
    "arz": ["Henuz arz edilmedi (gelistirme)", "Piyasaya arz edildi"],
    "islev": ["Koruyucu", "UV filtresi", "Boyar madde", "Parfum / aroma", "Antioksidan", "Emulgator", "Yuzey aktif",
              "Nemlendirici", "Kivam artirici", "Cozucu", "Dolgu", "pH ayarlayici", "Aktif bilesen",
              "Agartici / oksidan", "Diger"],
    "durum": ["tam", "kismi", "beyan_edilmemis"],
    "kaynak": ["kasitli_bilesen", "parfum_aroma_karisimi", "dogal_kompleks_madde", "safsizlik_kalinti"],
    "satir": ["bilesim", "alerjen_beyani"],
}


def _bos(v):
    v = (v or "").strip()
    return v or None


def form_formulasyon(form) -> Formulasyon:
    """Web formu (blok 1-3, şablonla birebir aynı alanlar) -> Formulasyon."""
    g = form.get
    urun = UrunBilgisi(
        urun_kodu=_bos(g("urun_kodu")), urun_adi=_bos(g("urun_adi")), yetki_alani=_bos(g("yetki_alani")),
        urun_kategorisi=_bos(g("urun_kategorisi")), durulanan=evet_hayir(g("durulanan")),
        uygulama_bolgesi=_bos(g("uygulama_bolgesi")), hedef_yas_grubu=_bos(g("hedef_yas_grubu")),
        urun_formu=_bos(g("urun_formu")), degerlendirme_tarihi=tarih_ayristir(_bos(g("degerlendirme_tarihi"))),
        piyasaya_arz_durumu=_bos(g("piyasaya_arz_durumu")),
        ilk_piyasaya_arz_tarihi=tarih_ayristir(_bos(g("ilk_piyasaya_arz_tarihi"))),
        kimyasal_reaksiyon=evet_hayir(g("kimyasal_reaksiyon")), sablon_surumu="1.1 (web)",
    )
    L = form.getlist
    hm_list: list[HamMadde] = []
    for i, kod in enumerate(L("hm_kod")):
        if not (kod or "").strip():
            continue
        h_ham = (L("hm_h")[i] or "").strip()
        qs = bool(QS_RE.match(h_ham))
        hm_list.append(HamMadde(
            satir_no=i + 1, faz=_bos(L("hm_faz")[i]), kod=kod.strip(), ticari_ad=_bos(L("hm_ticari_ad")[i]),
            tedarikci=_bos(L("hm_tedarikci")[i]), h=None if qs else ondalik(h_ham), qs=qs,
            beyan_edilen_islev=_bos(L("hm_islev")[i]), dogal_kompleks=evet_hayir(L("hm_dogal")[i]),
            bilesim_durumu=metin_anahtari(L("hm_durum")[i]) or None, aciklama=None))
    if sum(1 for h in hm_list if h.qs) == 1:
        q = next(h for h in hm_list if h.qs)
        q.h = Decimal(100) - sum((h.h for h in hm_list if h.h is not None), Decimal(0))
    harita = {h.kod: h for h in hm_list}
    sahipsiz = []
    for i, kod in enumerate(L("ic_kod")):
        if not (kod or "").strip() and not (L("ic_inci")[i] or "").strip():
            continue
        s = IcerikSatiri(
            satir_no=100 + i, ham_madde_kodu=kod.strip(), inci=_bos(L("ic_inci")[i]),
            cas=cas_listesi(_bos(L("ic_cas")[i])), ec=ec_normalize(_bos(L("ic_ec")[i])),
            b_min=ondalik(_bos(L("ic_b")[i])), b_max=ondalik(_bos(L("ic_bmax")[i])),
            kaynak_tipi=metin_anahtari(L("ic_kaynak")[i]) or None, satir_tipi=metin_anahtari(L("ic_satir")[i]) or None,
            nano=evet_hayir(L("ic_nano")[i]), aciklama=None)
        (harita[s.ham_madde_kodu].icerikler.append(s) if s.ham_madde_kodu in harita else sahipsiz.append(s))
    uyarilar = [f"Blok 3'teki '{s.ham_madde_kodu}' kodu blok 2'de yok." for s in sahipsiz]
    return Formulasyon(urun=urun, ham_maddeler=hm_list, okuma_uyarilari=uyarilar, sahipsiz_icerikler=sahipsiz)


def _kaydet(f: Formulasyon, dosya: Path | None = None) -> str:
    kutuphane = varsayilan()
    paket = degerlendir(f, kutuphane, vaka_dosyasi=dosya)
    a = aciklama_uret(paket, kutuphane, f)
    aciklama = {"metin": a.metin, "kaynak": a.kaynak, "model": a.model, "notlar": a.notlar,
                "atiflar": [asdict(x) for x in a.atiflar]}
    adaylar = {}
    for m in paket["maddeler"]:
        if all(not e["kurallar"] for e in m["eslesme"].values()):
            adaylar[m["inci"]] = aday_oner(m["inci"], kutuphane["AB"])
    sid = uuid.uuid4().hex[:12]
    SONUCLAR[sid] = {"paket": paket, "aciklama": aciklama, "formulasyon": f, "adaylar": adaylar}
    return sid


@app.get("/", response_class=HTMLResponse)
def giris(request: Request):
    return sablonlar.TemplateResponse(request, "giris.html", {"L": LISTELER})


@app.post("/degerlendir")
async def form_degerlendir(request: Request):
    f = form_formulasyon(await request.form())
    return RedirectResponse(f"/sonuc/{_kaydet(f)}", status_code=303)


@app.post("/yukle")
async def yukle(dosya: UploadFile = File(...)):
    if not dosya.filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "Yalnız şablon v1.1 .xlsx dosyası yüklenebilir")
    with tempfile.TemporaryDirectory() as td:
        yol = Path(td) / "vaka.xlsx"
        yol.write_bytes(await dosya.read())
        try:
            f = oku(yol)
        except ValueError as e:
            raise HTTPException(400, f"Dosya okunamadı: {e}")
        f.kaynak_dosya = None
        sid = _kaydet(f, yol)
    return RedirectResponse(f"/sonuc/{sid}", status_code=303)


def _sonuc(sid: str) -> dict:
    if sid not in SONUCLAR:
        raise HTTPException(404, "Sonuç bulunamadı (sunucu yeniden başlatılmış olabilir)")
    return SONUCLAR[sid]


@app.get("/sonuc/{sid}.json")
def indir_json(sid: str):
    s = _sonuc(sid)
    return Response(json_rapor({**s["paket"], "aciklama": s["aciklama"]}), media_type="application/json",
                    headers={"Content-Disposition": f"attachment; filename=karar_{sid}.json"})


@app.get("/sonuc/{sid}.pdf")
def indir_pdf(sid: str):
    s = _sonuc(sid)
    return Response(pdf_rapor(s["paket"], s["aciklama"]), media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=karar_{sid}.pdf"})


@app.get("/sonuc/{sid}", response_class=HTMLResponse)
def sonuc(request: Request, sid: str):
    s = _sonuc(sid)
    return sablonlar.TemplateResponse(request, "sonuc.html", {"sid": sid, "p": s["paket"], "a": s["aciklama"],
                                                              "adaylar": s["adaylar"]})


@app.post("/sonuc/{sid}/onay")
async def onay(request: Request, sid: str):
    """INCI eşleştirme ekranı: kullanıcının onayladığı CAS numaraları ile yeniden değerlendirme."""
    s = _sonuc(sid)
    form = await request.form()
    f = copy.deepcopy(s["formulasyon"])
    duzeltme = {k[4:]: v.strip() for k, v in form.items() if k.startswith("cas_") and v.strip()}
    for hm in f.ham_maddeler:
        for ic in hm.icerikler:
            if ic.inci and ic.inci.upper() in duzeltme:
                ic.cas = cas_listesi(duzeltme[ic.inci.upper()])
    return RedirectResponse(f"/sonuc/{_kaydet(f)}", status_code=303)
