"""Aşama 3a — Koşullu değerlendirme: ürün profili, kapsam, alt sınır seçimi,
mutlak yasak koşulları ve yürürlük tarihleri.

Kapsam/kip birleşim kuralları kütüphanenin kendi tanımından
(definitions/product_forms.json combination_rule 1-7) uygulanır:
  * scope.product_form ∩ product_type_forms[T] ∩ limits[].product_form (kesişim)
  * other_products = aynı kuraldaki öteki bentlerle eşleşmeyen ürün
  * Ek III-VI: kapsamdaki ürüne hiçbir sınır uymuyorsa madde o üründe izinli değil (kural 7)

Şablon kategorisi -> DSL ürün tipi tablosu test.py (CATEGORY_TO_DSL_TYPES)
tablosundan devralınıp kütüphane sözlüğüne (product_type_kinds) göre genişletildi.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from kozmetik.dsl.models import AltLimit, KuralKaydi, YasakKosulu
from kozmetik.girdi.modeller import UrunBilgisi
from kozmetik.girdi.normalize import inci_anahtari, metin_anahtari

KATEGORI_TIPLERI: dict[str, list[str]] = {
    "yuz bakim kremi": ["face_products", "face_cream", "leave_on_products"],
    "goz cevresi urunu": ["eye_products", "face_products", "leave_on_products"],
    "vucut losyonu": ["body_products", "body_lotion", "leave_on_products"],
    "serum": ["leave_on_products"],
    "sampuan": ["shampoo", "hair_products", "rinse_off_products"],
    "sac kremi": ["hair_products"],
    "sac boyasi": ["hair_dye_products", "hair_products"],
    "dus jeli": ["bath_shower_products", "body_products", "rinse_off_products"],
    "sabun / sabun bari": ["soap", "rinse_off_products"],
    "gunes urunu": ["sunscreen_products", "leave_on_products"],
    "makyaj urunu": ["leave_on_products"],
    "dudak urunu": ["lip_products", "leave_on_products"],
    "agiz bakim urunu": ["oral_products"],
    "dis beyazlatici": ["oral_products"],
    "tirnak urunu": ["nail_products"],
    "deodorant": ["deodorants_antiperspirants", "leave_on_products"],
    "parfum": ["fine_fragrance", "leave_on_products"],
    "tuy dokucu": ["depilatory_products"],  # v2.1 (G2.1)
}
BOLGE_TIPLERI: dict[str, list[str]] = {
    "yuz": ["face_products"],
    "vucut": ["body_products"],
    "sac": ["hair_products"],
    "goz cevresi": ["eye_products", "face_products"],
    "kirpik": ["eye_products"],
    "agiz mukozasi": ["oral_products", "mucous_membrane_products"],
    "dis": ["oral_products"],
    "dudak": ["lip_products"],
    "tirnak": ["nail_products"],
    "koltuk alti": [],
    "el": ["hand_products"],
    "ayak": ["foot_products"],
    "genital bolge": ["mucous_membrane_products"],
}
FORM_DURUMU: dict[str, tuple[str, bool]] = {
    # form -> (kip durumu, solunum maruziyeti)
    "aerosol": ("aerosol", True),
    "sprey (aerosol)": ("aerosol", True),
    "sprey (pompali)": ("pump_spray", True),
    "sprey": ("pump_spray", True),
    "pudra": ("not_sprayed", True),
    "krem": ("not_sprayed", False), "losyon": ("not_sprayed", False), "jel": ("not_sprayed", False),
    "serum": ("not_sprayed", False), "sivi": ("not_sprayed", False), "kati bar": ("not_sprayed", False),
    "yag": ("not_sprayed", False), "stick": ("not_sprayed", False), "kopuk": ("not_sprayed", False),
    "macun": ("not_sprayed", False), "bant / serit": ("not_sprayed", False),
}
KIP_KABUL = {
    "spray": {"pump_spray", "aerosol"},
    "aerosol": {"aerosol"},
    "non_spray": {"not_sprayed"},
    "non_aerosol": {"not_sprayed", "pump_spray"},
}


@dataclass
class UrunProfili:
    tipler: set[str]
    kip: str | None                    # not_sprayed | pump_spray | aerosol | None (bilinmiyor)
    solunum: bool | None
    yas_alt: float | None              # hedef yaş grubunun alt sınırı (yıl); None = genel / bilinmiyor
    yas_ust: float | None
    yas_bilinmiyor: bool
    durulanan: bool | None
    bolge: str | None
    belirsizlikler: list[str] = field(default_factory=list)
    olasi_tipler: set[str] = field(default_factory=set)   # kategoriye yakın ama kesin olmayan tipler

    @property
    def kategori_kesin(self) -> bool:
        return not self.belirsizlikler


def _yas(metin: str | None) -> tuple[float | None, float | None, bool]:
    k = metin_anahtari(metin)
    if not k:
        return None, None, True
    if k in ("genel", "yetiskin", "genel populasyon"):
        return None, None, False
    m = re.match(r"(\d+)\s*-\s*(\d+)", k)
    if m:
        return float(m.group(1)), float(m.group(2)), False
    m = re.match(r"(\d+)\s*yas\s*alti", k)
    if m:
        return 0.0, float(m.group(1)), False
    m = re.match(r"(\d+)\s*yas\s*ustu", k)
    if m:
        return float(m.group(1)), None, False
    return None, None, True


def urun_profili(u: UrunBilgisi, kutuphane) -> UrunProfili:
    belirsiz: list[str] = []
    tipler: set[str] = set()
    kat = metin_anahtari(u.urun_kategorisi)
    if not kat:
        belirsiz.append("ürün kategorisi boş")
    elif kat in KATEGORI_TIPLERI:
        tipler.update(KATEGORI_TIPLERI[kat])
        if kat == "tuy dokucu":
            belirsiz.append("'Tuy dokucu' kütüphanede karşılığı olan bir ürün tipi değil")
    else:
        belirsiz.append(f"ürün kategorisi sözlükte yok: {u.urun_kategorisi!r}")

    bolge = metin_anahtari(u.uygulama_bolgesi) or None
    if bolge:
        if bolge in BOLGE_TIPLERI:
            tipler.update(BOLGE_TIPLERI[bolge])
        else:
            belirsiz.append(f"uygulama bölgesi sözlükte yok: {u.uygulama_bolgesi!r}")
    if kat == "agiz bakim urunu":
        form = metin_anahtari(u.urun_formu)
        if form == "macun":
            tipler.add("toothpaste")
        elif form == "sivi":
            tipler.add("mouthwash")
    if kat in ("deodorant",) or bolge == "koltuk alti":
        tipler.add("deodorants_antiperspirants")

    # durulanan / durulanmayan
    if u.durulanan is True:
        tipler.add("rinse_off_products")
        tipler.discard("leave_on_products")
    elif u.durulanan is False:
        tipler.add("leave_on_products")
        tipler.discard("rinse_off_products")
    elif not ({"rinse_off_products", "leave_on_products"} & tipler):
        belirsiz.append("durulanan/durulanmayan bilgisi yok")
    if "rinse_off_products" in tipler and "leave_on_products" in tipler:
        belirsiz.append("ürün hem durulanan hem durulanmayan görünüyor")

    yas_alt, yas_ust, yas_bilinmiyor = _yas(u.hedef_yas_grubu)
    if yas_alt is not None and yas_ust is not None and yas_ust <= 3:
        tipler.add("children_under_3_products")
    if "toothpaste" in tipler and yas_ust is not None and yas_ust <= 16:
        tipler.add("toothpaste_children")

    form = metin_anahtari(u.urun_formu)
    kip, solunum = None, None
    if form in FORM_DURUMU:
        kip, solunum = FORM_DURUMU[form]
    elif form:
        belirsiz.append(f"ürün formu sözlükte yok: {u.urun_formu!r}")
    if solunum:
        tipler.add("inhalation_exposure_products")

    # Kategori ile kütüphane tipi arasında kesin olmayan yakınlıklar (ör. yüz serumu ~ 'face cream').
    # Bu tiplere bağlı bir kapsam/sınır kesin uygulanmaz da dışlanmaz da: belirsiz -> uzman incelemesi.
    olasi: set[str] = set()
    if kat in ("serum", "gunes urunu", "makyaj urunu"):
        if bolge == "yuz":
            olasi.add("face_cream")
        elif bolge == "vucut":
            olasi.update({"body_lotion", "body_cream"})
    if kat == "vucut losyonu":
        olasi.add("body_cream")
    # v2.1 (G2.1): kaynakta kendi adiyla sayilan ama girdi kategorisinde olmayan urunler: kesin degil -> uzman
    if kat == "sac kremi" or (kat is None and bolge == "sac"):
        olasi.update({"hair_straightening_products", "hair_waving_products"})
    if bolge == "kirpik":
        olasi.add("eyelash_waving_products")
    if bolge == "ayak":
        olasi.add("callus_softener_products")
    olasi -= tipler

    # hiyerarşi: üst tipler eklenir
    for t in list(tipler):
        tipler.update(kutuphane.ust_tipler(t))
    return UrunProfili(tipler, kip, solunum, yas_alt, yas_ust, yas_bilinmiyor, u.durulanan, bolge, belirsiz,
                       olasi)


# ---------------------------------------------------------------- kip / kapsam

def kip_uyar(kip_kosulu: str | None, profil: UrunProfili) -> bool | None:
    if not kip_kosulu:
        return True
    if profil.kip is None:
        return None
    kabul = KIP_KABUL.get(kip_kosulu)
    if kabul is None:
        return None
    return profil.kip in kabul


def tip_uyar(tip: str, profil: UrunProfili) -> bool:
    return tip == "all" or tip in profil.tipler


def _kapsam_kopya(k: KuralKaydi, tipler: list[str]) -> KuralKaydi:
    """Kapsam tipleri değiştirilmiş sığ kopya (yalnız kapsam_kontrol için)."""
    import dataclasses
    return dataclasses.replace(k, kapsam=dataclasses.replace(k.kapsam, urun_kategorisi=tipler))


def kapsam_kontrol(k: KuralKaydi, profil: UrunProfili) -> tuple[bool | None, str]:
    """Ürün kuralın kapsamında mı? (True / False / None=belirlenemedi)."""
    tipler = k.kapsam.urun_kategorisi or ["all"]
    eslenmemis = "unmapped_scope" in tipler
    tipler = [t for t in tipler if t != "unmapped_scope"]
    if eslenmemis and not tipler:
        return None, "kuralın ürün kapsamı kütüphanede eşlenmemiş"
    if eslenmemis:
        # v2.1 (kapanış turu G1.2): kapsamın bir bölümü eşlenmiş. Ürün eşlenen tipe giriyorsa değerlendirilir;
        # girmiyorsa "kapsam dışı" DENMEZ (eşlenmemiş bent onu kapsayabilir) -> belirlenemedi.
        r, neden = kapsam_kontrol(_kapsam_kopya(k, tipler), profil)
        if r is False:
            return None, f"ürün eşlenen kapsam tiplerine ({', '.join(tipler)}) girmiyor; kuralın eşlenmemiş bendi kapsıyor olabilir"
        return r, neden
    kip_ok = kip_uyar(k.kapsam.urun_formu, profil)
    tip_formlari = k.kapsam.tip_formlari or {}
    tip_sonuc = False
    for t in tipler:
        if tip_uyar(t, profil):
            ok = kip_uyar(tip_formlari.get(t), profil)
            if ok is True:
                tip_sonuc = True
                break
            if ok is None:
                tip_sonuc = None
    if tip_sonuc is False:
        if profil.belirsizlikler:
            return None, "ürün tipi belirsiz: " + "; ".join(profil.belirsizlikler)
        yakin = [t for t in tipler if t in profil.olasi_tipler]
        if yakin:
            return None, (f"ürünün kapsamdaki '{', '.join(yakin)}' tipine girip girmediği kategoriden "
                          f"kesin çıkarılamıyor")
        return False, f"ürün tipi kapsam dışı (kapsam: {', '.join(tipler)})"
    if kip_ok is False:
        return False, f"ürün formu kapsam dışı (izinli kip: {k.kapsam.urun_formu})"
    if kip_ok is None or tip_sonuc is None:
        return None, "ürün formu bilinmiyor; kip koşulu değerlendirilemedi"
    return True, "kapsamda"


def _limit_eslesir(lim: AltLimit, profil: UrunProfili) -> bool | None:
    if lim.hepsi_birlikte:
        tip_ok = all(tip_uyar(t, profil) for t in lim.uygulanir)
    else:
        tip_ok = any(tip_uyar(t, profil) for t in lim.uygulanir)
    if not tip_ok:
        return False
    if any(t in profil.tipler for t in lim.haric_tipler):
        return False
    return kip_uyar(lim.urun_formu, profil)


def uygulanan_limitler(k: KuralKaydi, profil: UrunProfili) -> tuple[list[AltLimit], str | None]:
    """(uygulanan alt sınırlar, durum). durum: None | 'izinli_degil' | 'belirsiz:<neden>'."""
    if not k.limitler:
        return [], None
    belirsiz: list[str] = []
    eslesen: list[AltLimit] = []
    diger: list[AltLimit] = []
    for lim in k.limitler:
        if "unmapped_scope" in lim.uygulanir:
            belirsiz.append(f"alt bent ({lim.alt_bent}) kapsamı eşlenmemiş: {lim.urun_metni}")
            continue
        if "other_products" in lim.uygulanir:
            diger.append(lim)
            continue
        r = _limit_eslesir(lim, profil)
        if r is True:
            eslesen.append(lim)
        elif r is None:
            belirsiz.append(f"alt bent ({lim.alt_bent}) için ürün formu bilinmiyor")
        elif any(t in profil.olasi_tipler for t in lim.uygulanir):
            belirsiz.append(f"alt bent ({lim.alt_bent}) '{', '.join(lim.uygulanir)}' tipine ürünün girip "
                            f"girmediği kesin değil")
    if not eslesen and diger and not belirsiz:
        for lim in diger:
            if kip_uyar(lim.urun_formu, profil) is True:
                eslesen.append(lim)
    if belirsiz and not eslesen:
        return [], "belirsiz:" + "; ".join(belirsiz)
    if belirsiz and eslesen:
        # başka bir alt bent de uygulanabilir olabilir; en kısıtlayıcıyı seçmek yetmez -> belirsiz
        return eslesen, "belirsiz:" + "; ".join(belirsiz)
    if not eslesen:
        if profil.belirsizlikler:
            return [], "belirsiz:ürün tipi belirsiz: " + "; ".join(profil.belirsizlikler)
        sinirsiz = sinirsiz_bentler(k)
        if sinirsiz:
            # kuralın sayısal sınırı OLMAYAN bentleri var (ör. III-15a (c)(d) "pH ayarlayıcı" kullanımları):
            # ürün o bentlere girebilir -> izinsiz sayılmaz, o bentlerin koşulları uygulanır
            return [], "sinirsiz:" + ",".join(sinirsiz)
        return [], "izinli_degil"
    return eslesen, None


# Sınırsız bendi gerçek kılan, karar etkili koşul tipleri (etiket / belge / bilgi tipleri sayılmaz)
SINIRSIZ_BENT_KOSULLARI = {"ph_max", "ph_min", "ph_range", "no_inhalation_exposure", "no_aerosol_spray",
                           "excluded_product_types", "not_for_children_under_age"}


def _bent_kok(b: str) -> str:
    return b.split("(")[0]


def sinirsiz_bentler(k: KuralKaydi) -> list[str]:
    """Sayısal sınırı OLMAYAN ama karar etkili koşul taşıyan alt bentler (ör. III-15a (c)(d) pH ayarlayıcı,
    III-321 (c) solunum yasağı). İç içe etiket artıkları ('a' ↔ 'a(i)') ve yalnız etiket/belge koşulu
    taşıyan bentler sayılmaz."""
    limit_bentleri = {l.alt_bent for l in k.limitler if l.alt_bent}
    if not limit_bentleri:
        return []
    kokler = {_bent_kok(b) for b in limit_bentleri}
    aday: set[str] = set()
    for g in k.gereklilikler:
        if g.tip in SINIRSIZ_BENT_KOSULLARI:
            aday.update(g.ham.get("subparts") or [])
    return sorted(b for b in aday if b and b not in limit_bentleri and _bent_kok(b) not in kokler)


# ---------------------------------------------------------------- yasak koşulları

def _madde_kapsaminda(y: YasakKosulu, inci: str) -> bool:
    if not y.madde_kapsami:
        return True
    a = inci_anahtari(inci)
    return any(inci_anahtari(x) == a for x in y.madde_kapsami)


def _alt_bent_uygun(y: YasakKosulu, aktif_bentler: set[str] | None) -> bool:
    if not y.alt_bentler or not aktif_bentler:
        return True
    return bool(set(y.alt_bentler) & aktif_bentler)


def yasak_kontrol(k: KuralKaydi, profil: UrunProfili, inci: str,
                  aktif_bentler: set[str] | None) -> tuple[list[str], list[str]]:
    """(ihlaller, belirsizlikler) — mutlak yasak koşulları (yaş, ürün tipi/formu, solunum)."""
    ihlal: list[str] = []
    belirsiz: list[str] = []
    for y in k.yasak_kosullari:
        if not _madde_kapsaminda(y, inci) or not _alt_bent_uygun(y, aktif_bentler):
            continue
        istisna = bool(y.istisna_tipler) and any(t in profil.tipler for t in y.istisna_tipler)
        if y.alan == "urun_tipi":
            if y.deger in profil.tipler:
                ihlal.append(f"'{y.deger}' ürünlerinde kullanılamaz ({y.kaynak_metin})")
        elif y.alan == "yas_grubu":
            if y.deger == "children_under_3":
                if "children_under_3_products" in profil.tipler and not istisna:
                    ihlal.append("3 yaş altı çocuklar için ürünlerde kullanılamaz")
                elif profil.yas_bilinmiyor:
                    belirsiz.append("hedef yaş grubu bilinmiyor (3 yaş altı yasağı değerlendirilemedi)")
        elif y.alan == "yas_alti":
            sinir = float(y.deger) if y.deger is not None else None
            if sinir is None:
                belirsiz.append(f"yaş sınırı okunamadı: {y.kaynak_metin}")
            elif profil.yas_bilinmiyor:
                belirsiz.append(f"hedef yaş grubu bilinmiyor ({int(sinir)} yaş altı yasağı değerlendirilemedi)")
            elif profil.yas_alt is not None and profil.yas_alt < sinir and not istisna:
                ihlal.append(f"{int(sinir)} yaş altı çocuklara yönelik üründe kullanılamaz ({y.kaynak_metin})")
        elif y.alan == "solunum":
            if profil.solunum is True:
                ihlal.append(f"solunum yoluyla maruziyete yol açabilecek uygulamada kullanılamaz ({y.kaynak_metin})")
            elif profil.solunum is None:
                belirsiz.append("ürün formu bilinmiyor (solunum maruziyeti yasağı değerlendirilemedi)")
        elif y.alan == "aerosol":
            if profil.kip == "aerosol":
                ihlal.append(f"aerosol (sprey) dağıtıcıda kullanılamaz ({y.kaynak_metin})")
            elif profil.kip is None:
                belirsiz.append("ürün formu bilinmiyor (aerosol yasağı değerlendirilemedi)")
        elif y.alan == "urun_formu_izinli":
            ok = kip_uyar(y.deger, profil)
            if ok is False:
                ihlal.append(f"yalnız '{y.deger}' kipinde izinli; ürün formu: {profil.kip}")
            elif ok is None:
                belirsiz.append(f"ürün formu bilinmiyor ('{y.deger}' koşulu değerlendirilemedi)")
        elif y.alan == "uygulama_bolgesi":
            belirsiz.append(f"uygulama bölgesi koşulu ({y.deger}) elle kontrol edilmeli")
    return ihlal, belirsiz


# ---------------------------------------------------------------- yürürlük

def _tarih(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


@dataclass
class YururlukDurumu:
    durum: str           # yururlukte | henuz_degil | gecis_donemi
    aciklama: str


def yururluk_durumu(k: KuralKaydi, u: UrunBilgisi) -> YururlukDurumu:
    """Değerlendirme tarihine göre kuralın güncel metninin bağlayıcı olup olmadığı.

    * placing_prohibited_from (arz_son) / availability_prohibited_from (piyasada
      bulundurma) varsa: henüz arz edilmemiş ürün arz tarihine, daha önce arz
      edilmiş ürün piyasada bulundurma tarihine tabidir.
    * Yalnız applies_from varsa: tarih öncesinde kural (bu metniyle) yürürlükte değil.
    """
    t = u.degerlendirme_tarihi
    bas = _tarih(k.yururluk.baslangic)
    arz = _tarih(k.yururluk.gecis.arz_son)
    bul = _tarih(k.yururluk.gecis.piyasada_bulundurma_son)
    if t is None:
        return YururlukDurumu("yururlukte", "değerlendirme tarihi yok; güncel metin esas alındı")
    if arz or bul:
        arz_edildi = "arz edildi" in metin_anahtari(u.piyasaya_arz_durumu)
        ilk = u.ilk_piyasaya_arz_tarihi
        once_arz = arz_edildi and (ilk is None or arz is None or ilk < arz)
        sinir = bul if (once_arz and bul) else (arz or bul)
        etiket = "piyasada bulundurma" if (once_arz and bul) else "piyasaya arz"
        if t >= sinir:
            return YururlukDurumu("yururlukte", f"{etiket} hükmü {sinir.isoformat()} tarihinden beri geçerli")
        return YururlukDurumu("gecis_donemi", f"{etiket} hükmü {sinir.isoformat()} tarihinde başlıyor "
                                              f"(değerlendirme {t.isoformat()})")
    if bas and t < bas:
        return YururlukDurumu("henuz_degil", f"kuralın bu metni {bas.isoformat()} tarihinde uygulanmaya başlıyor")
    return YururlukDurumu("yururlukte", f"{bas.isoformat() if bas else '?'} tarihinden beri uygulanıyor")
