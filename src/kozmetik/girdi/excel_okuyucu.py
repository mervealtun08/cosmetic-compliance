"""Şablon v1.1 vaka dosyası okuyucu.

Satır numarası SABİTLENMEZ: bloklar başlıklarından ("1 - URUN BILGILERI",
"2 - FORMUL", "3 - HAM MADDE ICERIKLERI") bulunur; sütunlar başlık adından
eşlenir (konumdan değil). Ondalık ayırıcı ',' ya da '.' olabilir. Türkçe
karakterli başlık/değerler de kabul edilir (ASCII katlanarak karşılaştırılır).

Bu modül YALNIZ verilen vaka dosyasını okur.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import openpyxl

from kozmetik.dsl.ayristir import ondalik
from kozmetik.girdi.modeller import Formulasyon, HamMadde, IcerikSatiri, UrunBilgisi
from kozmetik.girdi.normalize import cas_listesi, ec_normalize, evet_hayir, metin_anahtari

BLOK_BASLIKLARI = {
    1: "1 - urun bilgileri",
    2: "2 - formul",
    3: "3 - ham madde icerikleri",
}

URUN_ALANLARI = {
    "urun kodu": "urun_kodu",
    "urun adi": "urun_adi",
    "yetki alani": "yetki_alani",
    "urun kategorisi": "urun_kategorisi",
    "durulanan urun mu?": "durulanan",
    "durulanan urun mu": "durulanan",
    "uygulama bolgesi": "uygulama_bolgesi",
    "hedef yas grubu": "hedef_yas_grubu",
    "urun formu": "urun_formu",
    "degerlendirme tarihi": "degerlendirme_tarihi",
    "piyasaya arz durumu": "piyasaya_arz_durumu",
    "ilk piyasaya arz tarihi": "ilk_piyasaya_arz_tarihi",
    "kimyasal reaksiyon var mi?": "kimyasal_reaksiyon",
    "kimyasal reaksiyon var mi": "kimyasal_reaksiyon",
    "sablon surumu": "sablon_surumu",
}
FORMUL_ALANLARI = {
    "faz": "faz",
    "ham madde kodu": "kod",
    "ticari ad": "ticari_ad",
    "tedarikci": "tedarikci",
    "formuldeki yuzde (%)": "h",
    "formuldeki yuzde": "h",
    "beyan edilen islev": "islev",
    "dogal kompleks madde mi?": "dogal",
    "dogal kompleks madde mi": "dogal",
    "bilesim durumu": "bilesim_durumu",
    "aciklama": "aciklama",
}
ICERIK_ALANLARI = {
    "ham madde kodu": "kod",
    "inci adi": "inci",
    "cas no": "cas",
    "ec no": "ec",
    "ham madde icindeki yuzde (%)": "b_min",
    "ham madde icindeki yuzde": "b_min",
    "ham madde icindeki yuzde - max (%)": "b_max",
    "ham madde icindeki yuzde - max": "b_max",
    "kaynak tipi": "kaynak_tipi",
    "satir tipi": "satir_tipi",
    "nano form mu?": "nano",
    "nano form mu": "nano",
    "aciklama": "aciklama",
}

QS_RE = re.compile(r"^\s*q\.?\s*s\.?", re.I)
BOS = {"", "-", "--", "n/a", "na", "?"}
# Bloklardan sonra gelen serbest açıklama satırları ("KAYNAK:", "NOT:", "TEST KATEGORISI:",
# "BEKLENEN KARAR:" ...). Motor bunları OKUMAZ: içerikleri senaryo/karar ipucu taşıyabilir
# (sızıntı önleme; bkz. KARARLAR.md K-02). Ham madde kodu ':' ile biten etiket olamaz.
ACIKLAMA_SATIRI_RE = re.compile(r"^\s*[A-Za-zÇĞİÖŞÜçğıöşü ]{2,40}:\s*$")


def _metin(v: Any) -> str | None:
    if v is None:
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    return None if s.casefold() in BOS else s


def tarih_ayristir(v: Any) -> date | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v).strip()
    if s.casefold() in BOS:
        return None
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d", "%d.%m.%y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _yuzde(v: Any) -> Decimal | None:
    if v is None:
        return None
    if isinstance(v, str) and v.strip().casefold() in BOS:
        return None
    return ondalik(v)


def _satirlar(dosya: Path) -> list[tuple[int, list[Any]]]:
    wb = openpyxl.load_workbook(dosya, data_only=True, read_only=True)
    ad = next((n for n in wb.sheetnames if metin_anahtari(n) == "formulasyon"), None)
    ws = wb[ad] if ad else wb.worksheets[0]
    out = []
    for i, row in enumerate(ws.iter_rows(values_only=True), start=1):
        out.append((i, list(row)))
    wb.close()
    return out


def _blok_bul(satirlar: list[tuple[int, list[Any]]]) -> dict[int, int]:
    yer: dict[int, int] = {}
    for idx, (_, row) in enumerate(satirlar):
        ilk = metin_anahtari(_metin(row[0]) if row else None)
        ilk = re.sub(r"\s+", " ", ilk)
        for no, bas in BLOK_BASLIKLARI.items():
            if ilk.startswith(bas) and no not in yer:
                yer[no] = idx
    return yer


def _baslik_esle(row: list[Any], sozluk: dict[str, str]) -> dict[str, int]:
    esleme: dict[str, int] = {}
    for j, h in enumerate(row):
        k = metin_anahtari(_metin(h))
        if k in sozluk and sozluk[k] not in esleme:
            esleme[sozluk[k]] = j
    return esleme


def aciklama_satiri_mi(row: list[Any]) -> bool:
    ilk = row[0] if row else None
    return isinstance(ilk, str) and bool(ACIKLAMA_SATIRI_RE.match(ilk))


def _veri_satirlari(satirlar, bas_idx: int, bit_idx: int):
    """Başlık satırından sonraki boş olmayan satırlar (blok sonuna kadar).

    İlk açıklama satırında ("KAYNAK:" vb.) blok biter; o satır ve sonrası
    okunmaz, içeriği hiçbir yere taşınmaz.
    """
    for idx in range(bas_idx + 1, bit_idx):
        no, row = satirlar[idx]
        if aciklama_satiri_mi(row):
            return
        if any(_metin(v) is not None for v in row):
            yield no, row


def oku(dosya: str | Path) -> Formulasyon:
    dosya = Path(dosya)
    satirlar = _satirlar(dosya)
    uyarilar: list[str] = []
    yer = _blok_bul(satirlar)
    eksik = [n for n in (1, 2, 3) if n not in yer]
    if eksik:
        raise ValueError(f"Şablon blok başlıkları bulunamadı: {eksik} ({dosya.name})")
    sinirlar = sorted(yer.values()) + [len(satirlar)]

    def blok_sonu(baslangic: int) -> int:
        return next(s for s in sinirlar if s > baslangic)

    def baslik_satiri(blok_idx: int, sozluk) -> tuple[int, dict[str, int]]:
        for idx in range(blok_idx + 1, blok_sonu(blok_idx)):
            esleme = _baslik_esle(satirlar[idx][1], sozluk)
            if len(esleme) >= 3:
                return idx, esleme
        raise ValueError(f"Blok başlık satırı bulunamadı ({dosya.name})")

    # --- Blok 1 ---
    b1, e1 = baslik_satiri(yer[1], URUN_ALANLARI)
    urun_satirlari = list(_veri_satirlari(satirlar, b1, blok_sonu(yer[1])))
    if not urun_satirlari:
        raise ValueError("Ürün bilgisi satırı yok")
    if len(urun_satirlari) > 1:
        uyarilar.append("Blok 1'de birden fazla ürün satırı var; yalnız ilki okundu.")
    _, r1 = urun_satirlari[0]

    def al(row, esleme, ad):
        j = esleme.get(ad)
        return row[j] if j is not None and j < len(row) else None

    ham1 = {ad: al(r1, e1, ad) for ad in set(URUN_ALANLARI.values())}
    tarih_ham = ham1.get("degerlendirme_tarihi")
    deg_tarih = tarih_ayristir(tarih_ham)
    if tarih_ham not in (None, "") and deg_tarih is None:
        uyarilar.append(f"Değerlendirme tarihi okunamadı: {tarih_ham!r}")
    urun = UrunBilgisi(
        urun_kodu=_metin(ham1["urun_kodu"]),
        urun_adi=_metin(ham1["urun_adi"]),
        yetki_alani=_metin(ham1["yetki_alani"]),
        urun_kategorisi=_metin(ham1["urun_kategorisi"]),
        durulanan=evet_hayir(_metin(ham1["durulanan"])),
        uygulama_bolgesi=_metin(ham1["uygulama_bolgesi"]),
        hedef_yas_grubu=_metin(ham1["hedef_yas_grubu"]),
        urun_formu=_metin(ham1["urun_formu"]),
        degerlendirme_tarihi=deg_tarih,
        piyasaya_arz_durumu=_metin(ham1["piyasaya_arz_durumu"]),
        ilk_piyasaya_arz_tarihi=tarih_ayristir(ham1["ilk_piyasaya_arz_tarihi"]),
        kimyasal_reaksiyon=evet_hayir(_metin(ham1["kimyasal_reaksiyon"])),
        sablon_surumu=_metin(ham1["sablon_surumu"]),
        ham={k: (str(v) if v is not None else None) for k, v in ham1.items()},
    )

    # --- Blok 2 ---
    b2, e2 = baslik_satiri(yer[2], FORMUL_ALANLARI)
    hm_listesi: list[HamMadde] = []
    for no, row in _veri_satirlari(satirlar, b2, blok_sonu(yer[2])):
        kod = _metin(al(row, e2, "kod"))
        h_ham = al(row, e2, "h")
        if kod is None and _metin(al(row, e2, "ticari_ad")) is None:
            continue
        qs = isinstance(h_ham, str) and bool(QS_RE.match(h_ham))
        h = None if qs else _yuzde(h_ham)
        if h_ham not in (None, "") and h is None and not qs:
            uyarilar.append(f"Satır {no}: formül yüzdesi okunamadı ({h_ham!r}).")
        hm_listesi.append(
            HamMadde(
                satir_no=no,
                faz=_metin(al(row, e2, "faz")),
                kod=kod or f"(kodsuz satır {no})",
                ticari_ad=_metin(al(row, e2, "ticari_ad")),
                tedarikci=_metin(al(row, e2, "tedarikci")),
                h=h,
                qs=qs,
                beyan_edilen_islev=_metin(al(row, e2, "islev")),
                dogal_kompleks=evet_hayir(_metin(al(row, e2, "dogal"))),
                bilesim_durumu=(metin_anahtari(_metin(al(row, e2, "bilesim_durumu"))) or None),
                aciklama=_metin(al(row, e2, "aciklama")),
            )
        )
        if kod is None:
            uyarilar.append(f"Satır {no}: ham madde kodu boş.")

    # q.s. tamamlaması (test.py'den devralındı)
    qs_list = [hm for hm in hm_listesi if hm.qs]
    bilinen = sum((hm.h for hm in hm_listesi if hm.h is not None), Decimal(0))
    if len(qs_list) == 1:
        kalan = Decimal(100) - bilinen
        if kalan < 0:
            uyarilar.append(f"q.s. öncesi formül toplamı %100'ü aşıyor (%{bilinen}).")
            qs_list[0].h = Decimal(0)
        else:
            qs_list[0].h = kalan
    elif len(qs_list) > 1:
        # dağılım bilinmiyor: her q.s. ham maddesi [0, kalan] aralığında (en kötü durum)
        kalan = max(Decimal(0), Decimal(100) - bilinen)
        for hm in qs_list:
            hm.h = Decimal(0)
            hm.h_ust = kalan
        qs_belirsiz = [f"{hm.kod} ({hm.ticari_ad or '-'})" for hm in qs_list]
        if bilinen > 100:
            uyarilar.append(f"q.s. öncesi formül toplamı %100'ü aşıyor (%{bilinen}).")
    if len(qs_list) <= 1:
        qs_belirsiz = []

    # --- Blok 3 ---
    b3, e3 = baslik_satiri(yer[3], ICERIK_ALANLARI)
    kod_harita = {hm.kod: hm for hm in hm_listesi}
    sahipsiz: list[IcerikSatiri] = []
    for no, row in _veri_satirlari(satirlar, b3, blok_sonu(yer[3])):
        kod = _metin(al(row, e3, "kod"))
        inci = _metin(al(row, e3, "inci"))
        if kod is None and inci is None:
            continue
        cas_ham = _metin(al(row, e3, "cas"))
        b_min = _yuzde(al(row, e3, "b_min"))
        b_max = _yuzde(al(row, e3, "b_max"))
        satir = IcerikSatiri(
            satir_no=no,
            ham_madde_kodu=kod or "",
            inci=inci,
            cas=cas_listesi(cas_ham),
            ec=ec_normalize(_metin(al(row, e3, "ec"))),
            b_min=b_min,
            b_max=b_max,
            kaynak_tipi=(metin_anahtari(_metin(al(row, e3, "kaynak_tipi"))) or None),
            satir_tipi=(metin_anahtari(_metin(al(row, e3, "satir_tipi"))) or None),
            nano=evet_hayir(_metin(al(row, e3, "nano"))),
            aciklama=_metin(al(row, e3, "aciklama")),
            ham_cas=cas_ham,
        )
        hm = kod_harita.get(kod or "")
        if hm is None:
            sahipsiz.append(satir)
            uyarilar.append(f"Satır {no}: blok 3'teki '{kod}' kodu blok 2'de yok.")
        else:
            hm.icerikler.append(satir)

    return Formulasyon(
        urun=urun,
        ham_maddeler=hm_listesi,
        okuma_uyarilari=uyarilar,
        qs_belirsiz=qs_belirsiz,
        sahipsiz_icerikler=sahipsiz,
        kaynak_dosya=str(dosya),
    )
