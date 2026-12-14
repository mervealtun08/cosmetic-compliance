"""Aşama 3c — Karar birleştirme ve karar paketi.

Birleştirme sırası (en kısıtlayıcı önce):
  1. Ek II yasaklı madde varlığı -> uygun_degil
     (istisna: kaynak tipi safsizlik_kalinti -> uzman, Madde 20)
  2. Mutlak yasak koşulu (yaş grubu, ürün formu/tipi, solunum) -> uygun_degil
  3. Azami konsantrasyon aşımı -> uygun_degil
  4. Belirsizlik / eksik veri / çözülemeyen çakışma -> uzman_incelemesi_gerekli
  5. Hiçbiri yoksa -> uygun

Güvenilirlik kapısı (§2.1c): doğrulanmamış / ayrıştırılamamış / şema dışı bir kural
tetiklendiğinde tek başına kesin "uygun" üretemez; sonucu en fazla
uzman_incelemesi_gerekli olur. Kapı modları (KAPI_MODLARI):
  "tam"             varsayılan, görevin zorunlu davranışı — bütün nedenler
  "dogrulama_haric" yalnız DUYARLILIK analizi: 'taslak/otomatik' durumu yok sayılır,
                    serbest metin / eşlenemeyen kapsam / şema ihlali yine kapıdan geçemez
  "kapali"          yalnız hata ayıklama
"tam" dışındaki modlar karar paketine açıkça yazılır ve kesin karar olarak kullanılamaz.

Motor yalnız üç karar üretir: uygun | uygun_degil | uzman_incelemesi_gerekli.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from kozmetik.dsl.models import AltLimit, KuralKaydi
from kozmetik.girdi.dogrulama import GirdiBulgusu, dogrula
from kozmetik.girdi.modeller import Formulasyon
from kozmetik.girdi.normalize import inci_anahtari, metin_anahtari
from kozmetik.kurallar.kutuphane import Kutuphane, varsayilan
from kozmetik.motor import molar
from kozmetik.motor.cakisma import ISLEV_EK, ek_secimi
from kozmetik.motor.eslestirme import EslesmeSonucu, eslestir, kanonik_kimlik
from kozmetik.motor.hesaplama import Maruziyet, fmt, hesapla, sinir_karsilastir
from kozmetik.motor.kosul import (
    UrunProfili,
    kapsam_kontrol,
    urun_profili,
    uygulanan_limitler,
    yasak_kontrol,
    yururluk_durumu,
)
from kozmetik.surum import kod_surumu, kural_surumu, veri_surumu

KARARLAR = ("uygun", "uygun_degil", "uzman_incelemesi_gerekli")
UZMAN = "uzman_incelemesi_gerekli"
SIDDET = {"uygun": 0, UZMAN: 1, "uygun_degil": 2}

# Ürün verisinden doğrulanamayan, karar etkili gereklilikler -> uzman (veri_eksik)
VERI_GEREKEN = {"ph_max", "ph_min", "ph_range", "atom_ratio_range"}
# Ham madde kalite / belge gereklilikleri -> uyarı (tedarikçi belgesi talebi)
BELGE_GEREKEN = {
    "purity_criteria_reference", "min_purity", "max_impurity_content", "max_nitrosamine_content",
    "max_peroxide_value", "max_free_allyl_alcohol_in_ester", "max_secondary_amine_content", "free_from",
    "nitrite_free_container", "no_nitrosating_agents", "avoid_nitrosamine_formation",
    "exception_known_refining_history_non_carcinogen",
}
BILGI_TIPLERI = {"professional_use_only", "general_use", "purpose_apparent_from_presentation",
                 "permitted_use_purpose", "subject_to_entry", "purpose_not_preservative"}
KOSULLU_YASAK = {"prohibited_if_content_above", "exception_known_refining_history_non_carcinogen"}
PARFUM_ADLARI = {"parfum", "aroma", "fragrance", "flavor", "flavour", "parfum (fragrance)", "fragrance (parfum)"}
FORM_NITELIK_RE =re.compile(r"\b(in powder form|powder|particles?|aerodynamic|when used|in the form of|"
                             r"toz halinde|partikül)\b", re.I)
ELEMENT_SEMBOLLERI = {"f", "al", "hg", "zn", "zinc", "sr", "strontium", "ag", "sn", "b", "boron", "s"}


KAPI_MODLARI = ("tam", "dogrulama_haric", "kapali")

# Madde atıfları yetki alanına göre (definitions/article_mapping.json, kapanış turu G4.3; Madde 14(1)(b) <-> 17(1)(b)
# AB-TR numaralandırma farkının devamıdır: TR = AB + 3)
ATIF = {
    "AB": {"kalinti": "Article 17", "kapsam": "Article 14(1)(b)", "guvenlik": "Article 3"},
    "TR": {"kalinti": "Madde 20", "kapsam": "Madde 17(1)(b)", "guvenlik": "Madde 5"},
}


def kapi_modu(kapi) -> str:
    if kapi is True:
        return "tam"
    if kapi is False:
        return "kapali"
    if kapi not in KAPI_MODLARI:
        raise ValueError(f"Bilinmeyen kapı modu: {kapi!r}")
    return kapi


def kapi_nedenleri_al(k: KuralKaydi, mod: str) -> list[str]:
    """Kuralın kesin 'uygun' üretmesini engelleyen nedenler (moda göre)."""
    if mod == "kapali":
        return []
    if mod == "dogrulama_haric":
        return [n for n in k.guvenilmezlik_nedenleri if not n.startswith("doğrulama durumu")]
    return list(k.guvenilmezlik_nedenleri)


def en_kotu(kararlar) -> str:
    kararlar = list(kararlar)
    if not kararlar:
        return "uygun"
    return max(kararlar, key=lambda k: SIDDET[k])


def _f(d: Decimal | None) -> float | None:
    return None if d is None else float(fmt(d, 6))


def _atif(k: KuralKaydi) -> dict[str, Any]:
    return {
        "mevzuat": k.kaynak.mevzuat,
        "ek": k.kaynak.ek,
        "sira": k.kaynak.sira,
        "metin_surumu": k.kaynak.metin_surumu,
        "alinti": (k.kaynak.alinti or "")[:600],
        "konum": k.kaynak.konum,
        "getiren_degisiklik": k.kaynak.getiren_degisiklik,
    }


def _c(m: Maruziyet) -> tuple[Decimal, Decimal]:
    if m.katkilar:
        return m.c_min, m.c_max
    return m.c_alerjen_min, m.c_alerjen_max


class _YetkiDegerlendirme:
    def __init__(self, f: Formulasyon, maruz, profil: UrunProfili, kutuphane: Kutuphane, yetki: str,
                 kapi: str):
        self.f = f
        self.maruz = maruz
        self.profil = profil
        self.kutuphane = kutuphane
        self.yk = kutuphane[yetki]
        self.yetki = yetki
        self.kapi = kapi_modu(kapi)
        self.tetiklenen: list[dict] = []
        self.etiketler: list[dict] = []
        self.uyarilar: list[str] = []
        self.cakismalar: list[dict] = []
        self.eksik: list[str] = []
        self.eslesmeler: dict[str, EslesmeSonucu] = {}
        self.kural_maddeleri: dict[str, list[tuple[Maruziyet, Decimal, Decimal, Decimal | None]]] = defaultdict(list)
        self.alerjen_adaylari: list[dict] = []
        self._mevcut_kurallar: list[KuralKaydi] = []
        self.kapsam_disi = False

    # ------------------------------------------------------------ yardımcılar
    def _cakisma(self, tur: str, aciklama: str, engelleyici: bool, inci: str | None = None) -> None:
        c = {"tur": tur, "aciklama": aciklama, "engelleyici": engelleyici}
        if inci:
            c["inci"] = inci
        if c not in self.cakismalar:
            self.cakismalar.append(c)

    def _kayit(self, k: KuralKaydi, m: Maruziyet | None, sonuc: str, neden: str, kategori: str,
               sinir: Decimal | None = None, c: tuple[Decimal, Decimal] | None = None,
               donusum: str | None = None, rol: str = "birincil", yur: str | None = None) -> dict:
        ham = sonuc
        kapi_notu = None
        kapi_nedenleri = kapi_nedenleri_al(k, self.kapi)
        if sonuc == "uygun" and kapi_nedenleri:
            sonuc = UZMAN
            kapi_notu = "güvenilirlik kapısı: " + "; ".join(kapi_nedenleri)
            self._cakisma("kural_dogrulanmamis",
                          f"{k.kural_id}: doğrulanmamış kural kesin 'uygun' kararı üretemez "
                          f"({k.dogrulama_durumu})", True, m.inci if m else None)
        c_min, c_max = c if c else (_c(m) if m else (None, None))
        kayit = {
            "kural_id": k.kural_id,
            "inci": m.inci if m else None,
            "C_min": _f(c_min), "C_max": _f(c_max),
            "sinir": _f(sinir), "karsilastirma": "<=" if sinir is not None else None,
            "hesaplama_bazi": donusum,
            "sonuc": sonuc,
            "ham_sonuc": ham,
            "kategori": kategori,
            "rol": rol,
            "gerekce": neden,
            "kapi_notu": kapi_notu,
            "hesap_adimlari": m.hesap_adimlari() if m else [],
            "mevzuat_atfi": _atif(k),
            "yururluk_tarihi": k.yururluk.baslangic,
            "yururluk_durumu": yur,
            "dogrulama_durumu": k.dogrulama_durumu,
            "guvenilir": k.guvenilir,
        }
        self.tetiklenen.append(kayit)
        return kayit

    # ------------------------------------------------------------ ana akış
    def calistir(self) -> None:
        for m in self.maruz.values():
            es = eslestir(m.anahtar, m.inci, m.cas, m.ec, self.yk)
            self.eslesmeler[m.anahtar] = es
            self._kapsam_disi_mevzuat(m)
            if es.girdi_belirsiz:
                self._cakisma("veri_eksik", f"girdi_belirsiz: {es.girdi_belirsiz}", True, m.inci)
                continue
            if es.celiski:
                self._cakisma("eslesme_celiskisi", f"{m.inci}: {es.celiski}", True, m.inci)
            kurallar = [self.yk.kurallar[i] for i in es.kural_idleri]
            kurallar = self._nano_suz(m, kurallar)
            if not kurallar:
                continue
            for msj in m.sahte_carryover:
                self._cakisma("veri_eksik", f"sahte carry-over: {msj}", True, m.inci)
            for msj in m.hesaplanamadi:
                self._cakisma("veri_eksik", f"{m.inci}: {msj}", True, m.inci)
            self._mevcut_kurallar = kurallar
            secim = ek_secimi(kurallar, m.islevler, m.inci)
            for c in secim.cakismalar:
                if c not in self.cakismalar:
                    self.cakismalar.append(c)
            for k, neden in secim.atlanan:
                self.uyarilar.append(f"{k.kural_id} ({m.inci}) uygulanmadı: {neden}")
                self._etiket_yukumlulukleri(k, m)
            for k in secim.birincil:
                self._kural(k, m, "birincil")
            for k in secim.ikincil:
                self._kural(k, m, "ikincil")
        self._grup_toplamlari()
        self._karsilikli_dislama()
        self._pozitif_liste()
        self._alerjen_verisi()
        self._alerjen_gruplari()

    def _kapsam_disi_mevzuat(self, m: Maruziyet) -> None:
        """Kütüphane dışı mevzuat işareti (definitions/kapsam_disi_mevzuat.json): kural değildir;
        yalnız bu yetki alanında kesin kararı engeller (KARARLAR K-36)."""
        a = inci_anahtari(m.inci)
        for e in self.kutuphane.dis_mevzuat:
            if self.yetki not in e.get("yetki_alani", []):
                continue
            for md in e.get("maddeler", []):
                if a in {inci_anahtari(x) for x in md.get("inci", []) + [md.get("kimyasal_ad", "")]} or \
                        set(m.cas) & set(md.get("cas", [])):
                    self.kapsam_disi = True
                    self._cakisma("kapsam_disi_mevzuat",
                                  f"{m.inci}: {e['mevzuat']} kapsamında ({', '.join(e.get('degistiren_tuzukler', []))}); "
                                  f"bu mevzuat kozmetik kural kütüphanesinin dışında, koşulları kütüphanede yok — "
                                  f"uzman incelemesi", True, m.inci)

    def _alerjen_kurali_mi(self, inci: str | None, cas: list[str]) -> bool:
        anahtar, _ = kanonik_kimlik(inci, cas)
        es = self.eslesmeler.get(anahtar or "")
        return bool(es) and any(self.yk.kurallar[i].etiketler and any(
            e.esik_durulanmayan is not None for e in self.yk.kurallar[i].etiketler) for i in es.kural_idleri)

    def _alerjen_verisi(self) -> None:
        """Parfüm/aroma karışımı ya da doğal kompleks madde (uçucu yağ vb.) içeren ham maddede
        alerjen bileşimi hiç verilmemişse etiket yükümlülüğü belirlenemez -> eksik veri."""
        for hm in self.f.ham_maddeler:
            tasiyicilar = [s for s in hm.icerikler if (s.satir_tipi or "bilesim") == "bilesim" and (
                inci_anahtari(s.inci) in PARFUM_ADLARI or s.kaynak_tipi == "dogal_kompleks_madde"
                or (hm.dogal_kompleks and s.kaynak_tipi != "kasitli_bilesen"))]
            if hm.dogal_kompleks and not tasiyicilar:
                tasiyicilar = [s for s in hm.icerikler if (s.satir_tipi or "bilesim") == "bilesim"]
            if not tasiyicilar:
                continue
            beyan_var = any(s.satir_tipi == "alerjen_beyani" for s in hm.icerikler) or any(
                self._alerjen_kurali_mi(s.inci, s.cas) for s in hm.icerikler if s not in tasiyicilar)
            if not beyan_var:
                # Etiket yükümlülüğünü etkiler, formül uygunluğunu değil -> engelleyici değil (KARARLAR K-14)
                adlar = ", ".join(sorted({s.inci or "?" for s in tasiyicilar}))
                self._cakisma("veri_eksik", f"{hm.kod} ({hm.ticari_ad or '-'}): {adlar} için alerjen bileşimi "
                                            f"(IFRA/alerjen beyanı) verilmemiş; alerjen etiket yükümlülüğü "
                                            f"belirlenemiyor", False)
                self.eksik.append(f"{hm.kod}: alerjen beyanı (parfüm/doğal kompleks madde) — etiket için gerekli")

    def _nano_suz(self, m: Maruziyet, kurallar: list[KuralKaydi]) -> list[KuralKaydi]:
        nano = m.nano
        nano_kayitlar = [k for k in kurallar if k.bilesen.nano_form]
        if nano is True:
            kalan = [k for k in kurallar if k.bilesen.nano_form or k.kapsam.nano is True]
            dusen = [k for k in kurallar if k not in kalan and k.ek in ("IV", "V", "VI")]
            for ek in sorted({k.ek for k in dusen}):
                if not any(k.ek == ek for k in kalan):
                    self._cakisma("veri_eksik",
                                  f"{m.inci}: nano formda; Ek {ek} kaydı ({', '.join(k.kural_id for k in dusen if k.ek == ek)}) "
                                  f"nanomateryali kapsamıyor ve nano kaydı yok", True, m.inci)
            return kalan
        if nano is None and nano_kayitlar:
            self._cakisma("veri_eksik",
                          f"{m.inci}: 'Nano form mu?' boş; nano kaydı ({', '.join(k.kural_id for k in nano_kayitlar)}) "
                          f"ile normal kayıt arasında seçim yapılamadı", True, m.inci)
            self.eksik.append(f"{m.inci}: nano form bilgisi")
        return [k for k in kurallar if not k.bilesen.nano_form]

    # ------------------------------------------------------------ tek kural
    def _kural(self, k: KuralKaydi, m: Maruziyet, rol: str) -> None:
        urun = self.f.urun
        yur = yururluk_durumu(k, urun)
        c_min, c_max = _c(m)
        if c_max <= 0 and not m.hesaplanamadi:
            return

        if k.ek == "II":
            self._ek_ii(k, m, yur, c_min, c_max)
            return

        # yalnız etiket kuralı: karar üretmez, etiket yükümlülüğü üretir
        if k.kisit_tip == "etiket_yukumlulugu" and not k.limitler and not k.yasak_kosullari:
            self._etiket_yukumlulukleri(k, m)
            return

        sonuclar: list[tuple[str, str, str]] = []   # (sonuc, neden, kategori)
        sinir_kullanilan: Decimal | None = None
        donusum_txt: str | None = None
        c_rapor = (c_min, c_max)

        kapsam, kapsam_neden = kapsam_kontrol(k, self.profil)
        if kapsam is False:
            baska = [k2.kural_id for k2 in self._mevcut_kurallar
                     if k2 is not k and k2.ek != "II" and kapsam_kontrol(k2, self.profil)[0] is True]
            if baska:
                # ör. CI 19140: Ek III saç boyası kaydı kapsam dışı ama Ek IV boyar madde kaydı bu üründe geçerli
                self.uyarilar.append(f"{k.kural_id} ({m.inci}) bu ürün tipine uygulanmaz ({kapsam_neden}); "
                                     f"madde {', '.join(baska)} kapsamında değerlendirildi")
                return
            if k.ek in ("IV", "V", "VI") or not self._form_nitelikli(k):
                # Madde 14(1)(b): Ek III-VI maddesi yalnız listelenen kısıtlarla (ürün tipi dahil) kullanılabilir
                sonuclar.append(("uygun_degil", f"madde bu üründe izinli değil: {kapsam_neden}", "mutlak_yasak"))
            else:
                sonuclar.append((UZMAN, f"{kapsam_neden}; kayıt maddenin belirli bir fiziksel formuna ilişkin "
                                        f"({k.bilesen.ad[:80]}), form bilgisi girdide yok", "belirsizlik"))
        elif kapsam is None:
            sonuclar.append((UZMAN, f"kapsam belirlenemedi: {kapsam_neden}", "belirsizlik"))
        else:
            limitler, ldurum = uygulanan_limitler(k, self.profil)
            aktif = {l.alt_bent for l in limitler if l.alt_bent} or None
            if ldurum == "izinli_degil":
                if self._form_nitelikli(k):
                    sonuclar.append((UZMAN, "kuralın alt bentleri bu ürüne uymuyor ama kayıt maddenin belirli bir "
                                            "fiziksel formuna ilişkin; form bilgisi girdide yok", "belirsizlik"))
                else:
                    sonuclar.append(("uygun_degil", "kuralın hiçbir alt bendi bu ürün tipine/kipine uymuyor; "
                                                    f"madde bu üründe izinli değil (kural 7, {ATIF[self.yetki]['kapsam']})",
                                     "mutlak_yasak"))
            elif ldurum and ldurum.startswith("belirsiz:"):
                sonuclar.append(self._tum_bentler_siniri(k, m, c_min, c_max, ldurum[9:]))
            elif ldurum and ldurum.startswith("sinirsiz:"):
                aktif = set(ldurum[9:].split(","))
                self.uyarilar.append(f"{k.kural_id} ({m.inci}): ürün sayısal sınırı olmayan bent(ler)e "
                                     f"({', '.join(sorted(aktif))}) girebilir; o bentlerin koşulları uygulandı")
            ihlal, bel = yasak_kontrol(k, self.profil, m.inci, aktif)
            for i in ihlal:
                sonuclar.append(("uygun_degil", i, "mutlak_yasak"))
            for b in bel:
                sonuclar.append((UZMAN, b, "belirsizlik"))
            if limitler and not (ldurum and ldurum.startswith("belirsiz:")):
                s, neden, sinir, donusum_txt, c_rapor = self._limit_degerlendir(k, m, limitler, c_min, c_max)
                sinir_kullanilan = sinir
                sonuclar.append((s, neden, "azami_konsantrasyon"))
            self._gereklilikler(k, m, aktif, sonuclar)
            self._etiket_yukumlulukleri(k, m, aktif)

        if not sonuclar:
            sonuclar.append(("uygun", "kapsam ve koşullar sağlandı; sayısal üst sınır yok", "kosullu_izin"))
        sonuc = en_kotu(s for s, _, _ in sonuclar)
        neden = "; ".join(n for s, n, _ in sonuclar if s == sonuc)
        kategori = next(kat for s, _, kat in sonuclar if s == sonuc)

        # yürürlük: güncel metin henüz bağlayıcı değilse ihlal kesinleşmez
        if yur.durum != "yururlukte":
            if sonuc != "uygun":
                self._cakisma("tarih_gecisi", f"{k.kural_id} ({m.inci}): {yur.aciklama}; kütüphanede yalnız "
                                              f"güncel metin var, önceki hüküm bilinmiyor", True, m.inci)
                sonuc, neden = UZMAN, f"{neden} [geçiş dönemi: {yur.aciklama}]"
                kategori = "tarih_gecisi"
            else:
                self.uyarilar.append(f"{k.kural_id} ({m.inci}): {yur.aciklama}; ürün güncel hükme de uygun")
        if rol == "ikincil" and sonuc == "uygun_degil":
            self._cakisma("ek_capismasi", f"{k.kural_id} ({m.inci}): ikincil ek koşulu sağlanmıyor ({neden}); "
                                          f"işlev/ek seçimi uzman kararı gerektirir", True, m.inci)
            sonuc, kategori = UZMAN, "ek_capismasi"
        self._kayit(k, m, sonuc, neden, kategori, sinir_kullanilan, c_rapor, donusum_txt, rol, yur.durum)

    @staticmethod
    def _form_nitelikli(k: KuralKaydi) -> bool:
        """Kayıt maddenin yalnız belirli bir fiziksel formunu/kullanımını mı kapsıyor (ör. III-321 toz TiO2)?"""
        return bool(FORM_NITELIK_RE.search(k.bilesen.ad or ""))

    def _tum_bentler_siniri(self, k: KuralKaydi, m: Maruziyet, c_min, c_max, neden: str):
        """Hangi alt bendin uygulanacağı belirsizse: C bütün alt bentlerin en büyüğünü kesin aşıyorsa
        ihlal hangi bent olursa olsun kesindir; aksi halde uzman incelemesi."""
        degerler = []
        for lim in k.limitler:
            if lim.sinirsiz:
                return (UZMAN, "alt sınır seçilemedi: " + neden, "belirsizlik")  # sınırsız bent aday: aşım kesin değil
            if lim.limit_degeri is None:
                return (UZMAN, "alt sınır seçilemedi: " + neden, "belirsizlik")
            kat, _ = molar.katsayi(m.inci, lim.hesaplama_bazi, lim.esdeger_hedef)
            if kat is None:
                return (UZMAN, "alt sınır seçilemedi: " + neden, "belirsizlik")
            degerler.append((lim.limit_degeri, kat))
        if degerler and all(c_min * kat > sinir for sinir, kat in degerler):
            en_buyuk = max(s for s, _ in degerler)
            return ("uygun_degil", f"alt bent belirsiz ({neden}) ama C %{fmt(c_min)} kuralın bütün alt bent "
                                   f"sınırlarını (en büyüğü %{fmt(en_buyuk)}) aşıyor", "azami_konsantrasyon")
        return (UZMAN, "alt sınır seçilemedi: " + neden, "belirsizlik")

    def _ek_ii(self, k: KuralKaydi, m: Maruziyet, yur, c_min, c_max) -> None:
        kapsam, kapsam_neden = kapsam_kontrol(k, self.profil)
        if kapsam is False:
            return  # ör. "saç boyası ürünlerinde madde olarak kullanıldığında" yasağı, ürün saç boyası değil
        if kapsam is None:
            self._kayit(k, m, UZMAN, f"Ek II yasağının ürün kapsamı belirlenemedi: {kapsam_neden}",
                        "belirsizlik", rol="birincil", yur=yur.durum)
            return
        if yur.durum != "yururlukte":
            self.uyarilar.append(f"{k.kural_id} ({m.inci}) Ek II yasağı: {yur.aciklama}")
            self._cakisma("tarih_gecisi", f"{k.kural_id} ({m.inci}): {yur.aciklama}", False, m.inci)
            return
        kosullu = [g for g in k.gereklilikler if g.tip in KOSULLU_YASAK]
        safsizlik = m.kaynak_tipleri and all(t == "safsizlik_kalinti" for t in m.kaynak_tipleri)
        if safsizlik:
            a = ATIF[self.yetki]
            self._kayit(k, m, UZMAN, "Ek II maddesi yalnız safsızlık/kalıntı olarak bulunuyor; teknik olarak "
                                     f"kaçınılmazsa ve ürün {a['guvenlik']}'e uygunsa izinlidir ({a['kalinti']}) — "
                                     "uzman kararı",
                        "madde_20", rol="birincil", yur=yur.durum)
            self._cakisma("veri_eksik", f"{m.inci}: {a['kalinti']} safsızlık değerlendirmesi gerekli", True, m.inci)
            return
        # v2.1 (kapanış turu G1.1): Ek II adındaki istisna ve kullanım amacı koşulları
        istisna = self._ek_ii_istisna(k, m)
        if istisna:
            self.uyarilar.append(f"{k.kural_id} ({m.inci}) Ek II yasağı uygulanmadı: {istisna}")
            return
        amac = self._ek_ii_amac(k, m)
        if amac is not None:
            sonuc, neden = amac
            if sonuc == "uygulanmaz":
                self.uyarilar.append(f"{k.kural_id} ({m.inci}) Ek II yasağı uygulanmadı: {neden}")
                return
            if sonuc == UZMAN:
                self._kayit(k, m, UZMAN, neden, "belirsizlik", rol="birincil", yur=yur.durum)
                self.eksik.append(f"{m.inci}: {k.kural_id} — kullanım amacı (koku bileşeni mi?)")
                return
        dogal = [g for g in k.gereklilikler if g.tip == "exception_natural_essence_content"]
        if dogal and not any(t == "kasitli_bilesen" for t in m.kaynak_tipleri):
            self._kayit(k, m, UZMAN, f"Ek II yasağının doğal esans istisnası olabilir "
                                     f"({dogal[0].ham.get('source_text')}); maddenin kaynağı doğal esanstaki normal "
                                     f"içerik mi, doğrulanamıyor", "belirsizlik", rol="birincil", yur=yur.durum)
            return
        st = (k.ham_kayit.get("structuring") or {}).get("other_conditions")
        if st in ("partial", "none"):
            # adda yapılandırılamayan koşul var (structuring.unparsed): yasağı kaldıran bir istisna olabilir
            self._kayit(k, m, UZMAN, "Ek II yasağının adında yapılandırılamamış koşul var (structuring.unparsed: "
                                     + "; ".join((k.ham_kayit.get("structuring") or {}).get("unparsed", []))[:300]
                                     + ")", "belirsizlik", rol="birincil", yur=yur.durum)
            return
        if kosullu:
            metin = "; ".join(g.ham.get("source_text", g.tip) for g in kosullu)
            self._kayit(k, m, UZMAN, f"Ek II yasağı koşula bağlı ({metin}); koşulu doğrulayan veri yok",
                        "belirsizlik", rol="birincil", yur=yur.durum)
            self.eksik.append(f"{m.inci}: {k.kural_id} koşulu için analiz/sertifika")
            return
        self._kayit(k, m, "uygun_degil", f"Ek II yasaklı madde formülde bulunuyor "
                                         f"(C = %{fmt(c_min)}–%{fmt(c_max)})", "yasak", rol="birincil",
                    yur=yur.durum)

    def _ek_ii_istisna(self, k: KuralKaydi, m: Maruziyet) -> str | None:
        """Ek II istisnası bu maddeye KESİN uygulanıyorsa açıklama döner (yasak uygulanmaz), aksi halde None.
        exception_listed_in_annex: madde aynı yetki alanında atıf yapılan ek girişinin (ya da ekin) bir kuralıyla da
        eşleşiyorsa yasak o maddeyi kapsamaz; o kural değerlendirilir. exception_substance: maddenin INCI'si istisna
        edilen adla aynıysa (TR kaydında AB karşılığının adı da denenir; INCI adları İngilizcedir)."""
        es = self.eslesmeler.get(m.anahtar)
        diger = [self.yk.kurallar[i] for i in (es.kural_idleri if es else []) if i != k.kural_id]
        for g in k.gereklilikler:
            if g.tip == "exception_listed_in_annex":
                girisler = set(g.ham.get("related_entries") or [])
                ekler = set(g.ham.get("annexes") or [])
                hit = [k2.kural_id for k2 in diger if f"{k2.ek}-{k2.sira}" in girisler or k2.ek in ekler]
                if hit:
                    return f"istisna ({g.ham.get('source_text')}); madde {', '.join(hit)} kapsamında değerlendirildi"
            elif g.tip == "exception_substance":
                adlar = {inci_anahtari(g.ham.get("text"))}
                ab = self.kutuphane.kural(k.ham_kayit.get("eu_counterpart") or "")
                if ab is not None:
                    adlar |= {inci_anahtari(g2.ham.get("text")) for g2 in ab.gereklilikler
                              if g2.tip == "exception_substance"}
                if inci_anahtari(m.inci) in adlar:
                    return f"istisna edilen madde ({g.ham.get('source_text')})"
        return None

    def _ek_ii_amac(self, k: KuralKaydi, m: Maruziyet) -> tuple[str, str] | None:
        """prohibited_only_for_purpose: yasak yalnız bu amaçla kullanımda geçerli. (sonuç, neden) ya da None (koşul yok).
        Koku amacı açık (parfüm/aroma karışımından geliyor ya da hammadde işlevi parfüm/aroma) -> yasak uygulanır (None
        döner, akış devam eder). Bütün katkılar kasıtlı bileşen, işlevleri beyan edilmiş ve hiçbiri koku değil ->
        'uygulanmaz'. Aksi halde (işlev belirsiz, doğal kompleks madde) -> uzman."""
        amac = [g for g in k.gereklilikler if g.tip == "prohibited_only_for_purpose"]
        if not amac:
            return None
        metin = amac[0].ham.get("source_text") or amac[0].ham.get("purpose")
        katkilar = m.katkilar + m.alerjen_katkilari
        islevler = [metin_anahtari(kt.islev) for kt in katkilar]
        koku = any(kt.kaynak_tipi == "parfum_aroma_karisimi" for kt in katkilar) or any(
            re.search(r"parfum|aroma|fragrance|koku|perfum", i or "") for i in islevler)
        if koku:
            return None
        if katkilar and all(kt.kaynak_tipi == "kasitli_bilesen" for kt in katkilar) and all(
                i and i not in ("diger", "bilinmiyor") for i in islevler):
            return "uygulanmaz", (f"yasak yalnız koku bileşeni olarak kullanımda geçerli ({metin}); madde "
                                  f"'{', '.join(sorted({kt.islev for kt in katkilar}))}' işleviyle kasıtlı bileşen")
        return UZMAN, (f"Ek II yasağı yalnız koku bileşeni olarak kullanımda geçerli ({metin}); maddenin kullanım "
                       f"amacı girdiden belirlenemedi")

    def _limit_degerlendir(self, k: KuralKaydi, m: Maruziyet, limitler: list[AltLimit], c_min, c_max):
        """En kısıtlayıcı uygulanabilir alt sınırla karşılaştırır (dönüşüm sonrası)."""
        en_iyi = None
        sayisal = [lim for lim in limitler if not lim.sinirsiz]
        if not sayisal:
            bentler = ", ".join(f"({l.alt_bent}) {l.urun_metni}" for l in limitler)
            return "uygun", f"ürünün girdiği bentte sayısal üst sınır yok: {bentler}", None, None, (c_min, c_max)
        limitler = sayisal
        for lim in limitler:
            if lim.limit_degeri is None:
                return UZMAN, "sınır değeri ayrıştırılamadı", None, None, (c_min, c_max)
            kat, aciklama = molar.katsayi(m.inci, lim.hesaplama_bazi, lim.esdeger_hedef)
            if kat is None:
                ust_sinir_gecerli = lim.hesaplama_bazi in ("asit_esdegeri", "retinol_esdegeri") or (
                    lim.hesaplama_bazi == "element_esdegeri"
                    and (lim.esdeger_hedef or "").strip().casefold() in ELEMENT_SEMBOLLERI)
                if ust_sinir_gecerli and c_max <= lim.limit_degeri:
                    s = "uygun"
                    neden = (f"dönüşüm katsayısı bilinmiyor ({aciklama}) ama dönüştürülmemiş C_max %{fmt(c_max)} "
                             f"zaten sınırın (%{fmt(lim.limit_degeri)}) altında (eşdeğer <= madde kütlesi)")
                    aday = (s, neden, lim.limit_degeri, aciklama, (c_min, c_max))
                else:
                    aday = (UZMAN, f"hesaplama bazı '{lim.hesaplama_bazi}' için dönüşüm yapılamadı: {aciklama}",
                            lim.limit_degeri, aciklama, (c_min, c_max))
            else:
                tol = m.donusum_toleransi(kat) if kat != 1 else Decimal("1e-9")
                cmin_d, cmax_d = c_min * kat, c_max * kat
                s = sinir_karsilastir(cmin_d, cmax_d, lim.limit_degeri, max(tol, Decimal("1e-9")))
                bent = f" [{lim.alt_bent}) {lim.urun_metni or ', '.join(lim.uygulanir)}]" if (lim.alt_bent or lim.urun_metni) else ""
                if s == "uygun":
                    neden = f"C %{fmt(cmax_d)} <= sınır %{fmt(lim.limit_degeri)}{bent}"
                elif s == "uygun_degil":
                    neden = f"C %{fmt(cmin_d)} > sınır %{fmt(lim.limit_degeri)}{bent}"
                else:
                    neden = (f"belirsizlik aralığı sınırı kesiyor: C %{fmt(cmin_d)}–%{fmt(cmax_d)}, "
                             f"sınır %{fmt(lim.limit_degeri)}{bent}; TDS/bileşim belgesi gerekli")
                if kat != 1:
                    neden += f" ({aciklama})"
                aday = (s, neden, lim.limit_degeri, aciklama if kat != 1 else "doğrudan", (cmin_d, cmax_d))
                self.kural_maddeleri[k.kural_id].append((m, cmin_d, cmax_d, lim.limit_degeri))
            if en_iyi is None or SIDDET[aday[0]] > SIDDET[en_iyi[0]] or (
                    aday[0] == en_iyi[0] and aday[2] is not None and en_iyi[2] is not None and aday[2] < en_iyi[2]):
                en_iyi = aday
        if len(limitler) > 1:
            self.uyarilar.append(f"{k.kural_id} ({m.inci}): birden çok alt bent uygulanabilir; "
                                 f"en kısıtlayıcı sonuç esas alındı")
        return en_iyi

    def _gereklilikler(self, k: KuralKaydi, m: Maruziyet, aktif: set[str] | None, sonuclar) -> None:
        for g in k.gereklilikler:
            bentler = g.ham.get("subparts")
            if bentler and aktif and not (set(bentler) & aktif):
                continue
            metin = g.ham.get("source_text") or g.tip
            if g.tip in VERI_GEREKEN:
                sonuclar.append((UZMAN, f"ürün verisinden doğrulanamayan koşul: {metin}", "belirsizlik"))
                self.eksik.append(f"{m.inci}: {k.kural_id} — {metin}")
            elif g.tip in BELGE_GEREKEN:
                taban = {"substance": "maddenin kendisinde", "raw_material": "hammaddede",
                         "ready_for_use_preparation": "kullanıma hazır üründe"}.get(g.ham.get("concentration_in"))
                self.uyarilar.append(f"{k.kural_id} ({m.inci}): ham madde belgesiyle doğrulanmalı — {metin}"
                                     + (f" (eşik {taban} ölçülür)" if taban else ""))
            elif g.tip == "professional_use_only":
                self.uyarilar.append(f"{k.kural_id} ({m.inci}): yalnız profesyonel kullanım — {metin}")
            elif g.tip in BILGI_TIPLERI:
                if g.tip == "purpose_apparent_from_presentation":
                    self.uyarilar.append(f"{k.kural_id} ({m.inci}): amaç ürün sunumundan anlaşılmalı — {metin}")

    def _etiket_yukumlulukleri(self, k: KuralKaydi, m: Maruziyet, aktif: set[str] | None = None) -> None:
        c_alerjen = m.c_alerjen_max if m.alerjen_katkilari else m.c_max
        for e in k.etiketler:
            if e.alt_bentler and aktif and not (set(e.alt_bentler) & aktif):
                continue
            if e.esik_durulanmayan is not None or e.esik_durulanan is not None:
                # alerjen bileşen listesi beyanı
                durulanan = self.profil.durulanan
                if durulanan is None:
                    esik = e.esik_durulanmayan
                    self.uyarilar.append(f"{m.inci}: durulanan bilgisi yok; alerjen eşiği için durulanmayan "
                                         f"(daha düşük) eşik kullanıldı")
                else:
                    esik = e.esik_durulanan if durulanan else e.esik_durulanmayan
                self.alerjen_adaylari.append({
                    "kural": k, "m": m, "C": c_alerjen, "esik": esik, "grup_adi": e.grup_adi,
                    "dogrudan": any(kt.kaynak_tipi == "kasitli_bilesen" and kt.satir_tipi == "bilesim"
                                    for kt in m.katkilar),
                })
            else:
                if e.urun_tipleri and not any(t in self.profil.tipler for t in e.urun_tipleri):
                    continue
                if e.esik is not None and m.c_max <= e.esik:
                    continue
                if e.metin:
                    self.etiketler.append({
                        "inci": m.inci, "C": _f(m.c_max), "esik": _f(e.esik), "tur": "uyari_metni",
                        "metin": e.metin, "gerekce": k.atif_metni(), "kural_id": k.kural_id, "grup_adi": None,
                        "dogrulama_durumu": k.dogrulama_durumu,
                    })

    def _alerjen_gruplari(self) -> None:
        gruplar: dict[str, list[dict]] = defaultdict(list)
        for a in self.alerjen_adaylari:
            if a["grup_adi"]:
                gruplar[a["grup_adi"]].append(a)
        grup_ustu: dict[str, bool] = {}
        for ad, uyeler in gruplar.items():
            toplam = sum((u["C"] for u in {id(u["m"]): u for u in uyeler}.values()), Decimal(0))
            esik = uyeler[0]["esik"]
            grup_ustu[ad] = esik is not None and toplam > esik
            if grup_ustu[ad]:
                self.etiketler.append({
                    "inci": ", ".join(sorted({u["m"].inci for u in uyeler})), "C": _f(toplam), "esik": _f(esik),
                    "tur": "alerjen_grup", "metin": f"Bileşen listesinde '{ad}' grup adı yazılmalı",
                    "gerekce": ", ".join(sorted({u["kural"].atif_metni() for u in uyeler})) + " (grup adı: h sütunu)",
                    "kural_id": ", ".join(sorted({u["kural"].kural_id for u in uyeler})), "grup_adi": ad,
                    "dogrulama_durumu": uyeler[0]["kural"].dogrulama_durumu,
                })
        gorulen = set()
        for a in self.alerjen_adaylari:
            anahtar = (a["kural"].kural_id, a["m"].anahtar)
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            if a["grup_adi"]:
                continue  # grup üyeleri tek tek değil grup adıyla
            esik = a["esik"]
            ust = esik is not None and a["C"] > esik
            if ust or a["dogrudan"]:
                gerekce = a["kural"].atif_metni()
                if not ust:
                    gerekce += " — doğrudan kozmetik bileşen olarak eklendi; konsantrasyondan bağımsız beyan (Madde 22(1)(f))"
                self.etiketler.append({
                    "inci": a["m"].inci, "C": _f(a["C"]), "esik": _f(esik), "tur": "alerjen",
                    "metin": "Bileşen listesinde belirtilmeli", "gerekce": gerekce,
                    "kural_id": a["kural"].kural_id, "grup_adi": None,
                    "dogrulama_durumu": a["kural"].dogrulama_durumu,
                })

    def _grup_toplamlari(self) -> None:
        for kid, uyeler in list(self.kural_maddeleri.items()):
            k = self.yk.kurallar[kid]
            for g in k.gereklilikler:
                if g.tip not in ("group_total_max", "sum_of_ratios_max"):
                    continue
                ilgili = set(g.ham.get("related_entries") or [])
                kayitlar: dict[str, tuple] = {}
                for kid2, liste in self.kural_maddeleri.items():
                    k2 = self.yk.kurallar[kid2]
                    if f"{k2.ek}-{k2.sira}" in ilgili:
                        for (m, cmin, cmax, sinir) in liste:
                            kayitlar[m.anahtar] = (m, cmin, cmax, sinir)
                if g.tip == "group_total_max" and len(kayitlar) < 2:
                    continue
                deger = Decimal(str(g.ham.get("value")))
                if g.tip == "group_total_max":
                    tmin = sum((v[1] for v in kayitlar.values()), Decimal(0))
                    tmax = sum((v[2] for v in kayitlar.values()), Decimal(0))
                else:
                    tmin = sum((v[1] / v[3] for v in kayitlar.values() if v[3]), Decimal(0))
                    tmax = sum((v[2] / v[3] for v in kayitlar.values() if v[3]), Decimal(0))
                s = sinir_karsilastir(tmin, tmax, deger)
                adlar = ", ".join(sorted(v[0].inci for v in kayitlar.values()))
                birim = "oran toplamı" if g.tip == "sum_of_ratios_max" else "grup toplamı %"
                neden = f"{birim} [{fmt(tmin)}–{fmt(tmax)}] ({adlar}) / sınır {fmt(deger)}: {g.ham.get('source_text', '')}"
                anahtar = (kid, g.tip, adlar)
                if any(t.get("_grup") == anahtar for t in self.tetiklenen):
                    continue
                kayit = self._kayit(k, None, s, neden, "azami_konsantrasyon", deger, (tmin, tmax),
                                    "grup_toplami", "birincil", None)
                kayit["inci"] = adlar
                kayit["_grup"] = anahtar

    def _karsilikli_dislama(self) -> None:
        var_olan = {}
        for t in self.tetiklenen:
            k = self.yk.kurallar.get(t["kural_id"])
            if k:
                var_olan[f"{k.ek}-{k.sira}"] = t
        for t in list(self.tetiklenen):
            k = self.yk.kurallar.get(t["kural_id"])
            if not k:
                continue
            for g in k.gereklilikler:
                if g.tip != "mutually_exclusive_with":
                    continue
                for e in g.ham.get("related_entries") or []:
                    if e in var_olan:
                        self._kayit(k, None, "uygun_degil",
                                    f"{k.kural_id} ile {self.yetki}-{e} aynı üründe birlikte kullanılamaz: "
                                    f"{g.ham.get('source_text', '')}", "mutlak_yasak")

    def _pozitif_liste(self) -> None:
        for hm in self.f.ham_maddeler:
            ek = ISLEV_EK.get(metin_anahtari(hm.beyan_edilen_islev))
            if not ek:
                continue
            bilesim = [s for s in hm.icerikler if (s.satir_tipi or "bilesim") == "bilesim"]
            if not bilesim:
                continue
            bulundu = False
            for s in bilesim:
                anahtar, _ = kanonik_kimlik(s.inci, s.cas)
                es = self.eslesmeler.get(anahtar or "")
                if es and any(self.yk.kurallar[i].ek == ek for i in es.kural_idleri):
                    bulundu = True
                    break
            if not bulundu:
                # Ek V dışı "koruyucu güçlendirici"ler (ör. propanediol, ethylhexylglycerin) yasal olarak koruyucu
                # sayılmaz ve yaygındır -> uyarı. Ek IV/VI'da ad eşleşmemesi ise kesin karara engel.
                engel = ek != "V"
                self._cakisma("islev_belirsiz",
                              f"{hm.kod} '{hm.beyan_edilen_islev}' işleviyle beyan edildi ama içindeki hiçbir bileşen "
                              f"{self.yetki} Ek {ek} pozitif listesinde bulunamadı", engel)

    # ------------------------------------------------------------ sonuç
    def karar(self, girdi: list[GirdiBulgusu]) -> tuple[str, list[str]]:
        gerekce: list[str] = []
        kesin_degil = [t for t in self.tetiklenen if t["sonuc"] == "uygun_degil"]
        engeller = [g for g in girdi if g.seviye == "engel"]
        toplam_asim = self._toplam() > 100 and any(g.kod == "INPUT-VALIDATION-SUM-100" for g in engeller)
        if kesin_degil:
            konsantrasyon = [t for t in kesin_degil if t["kategori"] == "azami_konsantrasyon"]
            if toplam_asim and len(konsantrasyon) == len(kesin_degil):
                gerekce.append("Formül toplamı %100'ü aştığından konsantrasyon aşımı kesinleşmedi")
                return UZMAN, gerekce
            for t in kesin_degil:
                gerekce.append(f"{t['kural_id']} ({t['inci']}): {t['gerekce']}")
            return "uygun_degil", gerekce
        uzman_t = [t for t in self.tetiklenen if t["sonuc"] == UZMAN]
        eng_cak = [c for c in self.cakismalar if c.get("engelleyici")]
        if uzman_t or engeller or eng_cak:
            for t in uzman_t:
                gerekce.append(f"{t['kural_id']} ({t['inci']}): {t['kapi_notu'] or t['gerekce']}")
            for g in engeller:
                gerekce.append(f"{g.kod}: {g.mesaj}")
            for c in eng_cak:
                gerekce.append(f"{c['tur']}: {c['aciklama']}")
            return UZMAN, gerekce
        return "uygun", ["Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi"]

    def _toplam(self) -> Decimal:
        return sum((hm.h for hm in self.f.ham_maddeler if hm.h is not None), Decimal(0))


def _hedefler(yetki: str | None) -> list[str]:
    k = metin_anahtari(yetki)
    if k == "tr":
        return ["TR"]
    if k in ("ab", "eu"):
        return ["AB"]
    return ["TR", "AB"]


def degerlendir(f: Formulasyon, kutuphane: Kutuphane | None = None, kapi: str | bool = "tam",
                vaka_dosyasi: str | Path | None = None) -> dict[str, Any]:
    """Motorun tek giriş noktası: formülasyon -> karar paketi (JSON uyumlu sözlük)."""
    kutuphane = kutuphane or varsayilan()
    girdi = dogrula(f)
    maruz = hesapla(f)
    profil = urun_profili(f.urun, kutuphane)
    hedefler = _hedefler(f.urun.yetki_alani)

    sonuclar: dict[str, dict] = {}
    for y in hedefler:
        d = _YetkiDegerlendirme(f, maruz, profil, kutuphane, y, kapi)
        d.calistir()
        karar, gerekce = d.karar(girdi)
        for t in d.tetiklenen:
            t.pop("_grup", None)
        sonuclar[y] = {"karar": karar, "gerekce": gerekce, "d": d}

    kararlar = {y: s["karar"] for y, s in sonuclar.items()}
    genel = en_kotu(kararlar.values())
    assert genel in KARARLAR

    tetiklenen, etiketler, uyarilar, cakismalar, eksik = [], [], [], [], []
    for y, s in sonuclar.items():
        d = s["d"]
        for t in d.tetiklenen:
            tetiklenen.append({"yetki_alani": y, **t})
        for e in d.etiketler:
            etiketler.append({"yetki_alani": y, **e})
        uyarilar += [f"[{y}] {u}" for u in d.uyarilar]
        cakismalar += [{"yetki_alani": y, **c} for c in d.cakismalar]
        eksik += [f"[{y}] {e}" for e in d.eksik]
    if len(set(kararlar.values())) > 1:
        cakismalar.append({
            "tur": "yetki_alani_ayrismasi", "engelleyici": False,
            "aciklama": "AB ve TR sonuçları farklı: " + ", ".join(f"{y}={k}" for y, k in kararlar.items()),
        })
    for g in girdi:
        (eksik if g.seviye == "engel" else uyarilar).append(f"{g.kod}: {g.mesaj}")
    for m in maruz.values():
        eksik += m.tds_talepleri

    def tekil(liste):
        out, gor = [], set()
        for x in liste:
            anahtar = repr(sorted(x.items())) if isinstance(x, dict) else x
            if anahtar not in gor:
                gor.add(anahtar)
                out.append(x)
        return out

    u = f.urun
    paket = {
        "vaka_kodu": u.urun_kodu,
        "karar": genel,
        "yetki_alani_sonuclari": kararlar,
        "karar_gerekcesi": {y: s["gerekce"] for y, s in sonuclar.items()},
        "tetiklenen_kurallar": sorted(tetiklenen, key=lambda t: (t["yetki_alani"], t["kural_id"], t["inci"] or "")),
        "etiket_yukumlulukleri": sorted(tekil(etiketler), key=lambda e: (e["yetki_alani"], e["tur"], e["inci"])),
        "uyarilar": sorted(tekil(uyarilar)),
        "cakismalar": tekil(cakismalar),
        "eksik_veriler": sorted(tekil(eksik)),
        "kapsam_disi": any(s["d"].kapsam_disi for s in sonuclar.values()),
        "urun_profili": {
            "tipler": sorted(profil.tipler), "kip": profil.kip, "solunum": profil.solunum,
            "yas_alt": profil.yas_alt, "durulanan": profil.durulanan, "belirsizlikler": profil.belirsizlikler,
        },
        "maddeler": [
            {
                "inci": m.inci, "cas": m.cas, "C_min": _f(m.c_min), "C_max": _f(m.c_max),
                "C_alerjen_max": _f(m.c_alerjen_max) if m.alerjen_katkilari else None,
                "hesap_adimlari": m.hesap_adimlari(), "ham_maddeler": m.hm_kodlari,
                "eslesme": {
                    y: {"yol": s["d"].eslesmeler[m.anahtar].yol,
                        "kurallar": s["d"].eslesmeler[m.anahtar].kural_idleri,
                        "celiski": s["d"].eslesmeler[m.anahtar].celiski,
                        "girdi_belirsiz": s["d"].eslesmeler[m.anahtar].girdi_belirsiz}
                    for y, s in sonuclar.items() if m.anahtar in s["d"].eslesmeler
                },
            }
            for m in maruz.values()
        ],
        "guvenilirlik_kapisi": kapi_modu(kapi) if kapi_modu(kapi) == "tam" else
            f"{kapi_modu(kapi)} (YALNIZ DUYARLILIK ANALİZİ; kesin karar olarak kullanılamaz)",
        "surumler": {
            "kural_surumu": kural_surumu(),
            "kod_surumu": kod_surumu(),
            "veri_surumu": veri_surumu(Path(vaka_dosyasi) if vaka_dosyasi else
                                       (Path(f.kaynak_dosya) if f.kaynak_dosya else None)),
            "degerlendirme_tarihi": u.degerlendirme_tarihi.isoformat() if u.degerlendirme_tarihi else None,
        },
    }
    return paket


def dosya_degerlendir(yol: str | Path, kutuphane: Kutuphane | None = None, kapi: str | bool = "tam") -> dict[str, Any]:
    from kozmetik.girdi.excel_okuyucu import oku
    return degerlendir(oku(yol), kutuphane, kapi, vaka_dosyasi=yol)
