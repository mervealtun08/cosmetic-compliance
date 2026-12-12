"""Aşama 2 — Konsantrasyon hesaplama.

    C(i) = Σ_j [ H(j) × B(i,j) / 100 ]

* Bütün aritmetik Decimal ile; float eşitliği yok.
* Satir tipi = alerjen_beyani satırları bileşim toplamına GİRMEZ, alerjen eşiği
  hesabına girer (iki ayrı toplam: c_* ve c_alerjen).
* B_max verilmişse en iyi (C_min) ve en kötü (C_max) durum ayrı hesaplanır.
* Bileşim durumu kismi / beyan_edilmemis ise beyan edilmeyen payın tamamı ilgili
  madde olabilir (en kötü durum) ve TDS talebi üretilir.
* Aynı ham maddede tekrarlanan INCI satırı TOPLANMAZ (sahte carry-over),
  uzman incelemesi işareti konur.
* Sınır karşılaştırması tek fonksiyonda: `sinir_karsilastir` (<=, azami DAHİL).
* Birim dönüşümleri tek fonksiyonda: `birim_cevir`.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from decimal import Decimal, getcontext

from kozmetik.girdi.modeller import Formulasyon, HamMadde
from kozmetik.motor.eslestirme import kanonik_kimlik

getcontext().prec = 28
D = Decimal
SIFIR = D(0)
YUZ = D(100)
TOLERANS = D("1e-9")

BIRIM_KATSAYI = {"yuzde": D(1), "ppm": D("0.0001"), "ppb": D("0.0000001")}  # -> yüzde


def birim_cevir(deger: Decimal, kaynak: str, hedef: str) -> Decimal:
    """yuzde <-> ppm <-> ppb. 1 % = 10 000 ppm = 10 000 000 ppb."""
    if kaynak not in BIRIM_KATSAYI or hedef not in BIRIM_KATSAYI:
        raise ValueError(f"Bilinmeyen birim: {kaynak} -> {hedef}")
    return deger * BIRIM_KATSAYI[kaynak] / BIRIM_KATSAYI[hedef]


def sinir_karsilastir(c_min: Decimal, c_max: Decimal, sinir: Decimal, tolerans: Decimal = TOLERANS) -> str:
    """Azami değer DAHİLDİR (<=).

    C_max <= sınır           -> uygun
    C_min  > sınır           -> uygun_degil
    C_min <= sınır < C_max   -> uzman_incelemesi_gerekli (belirsizlik sınırı kesiyor)
    """
    if c_max <= sinir + tolerans:
        return "uygun"
    if c_min > sinir + tolerans:
        return "uygun_degil"
    return "uzman_incelemesi_gerekli"


def basamak(d: Decimal | None) -> Decimal:
    """Girdinin son yazılı basamağının birimi (0.8039 -> 0.0001)."""
    if d is None:
        return SIFIR
    exp = d.as_tuple().exponent
    return D(1).scaleb(exp) if isinstance(exp, int) and exp < 0 else D(1)


SABLON_COZUNURLUGU = D("0.0001")   # şablonda yüzdeler en çok 4 ondalıkla yazılır


def h_cozunurluk(hm) -> Decimal:
    """H(j)'nin girdi çözünürlüğü: min(son basamak, 0,0001); q.s. aralığında 0."""
    if hm.h is None or hm.h_ust is not None:
        return SIFIR
    return min(basamak(hm.h), SABLON_COZUNURLUGU)


def fmt(d: Decimal | None, n: int = 6) -> str:
    if d is None:
        return "?"
    q = d.quantize(D(1).scaleb(-n)).normalize()
    s = format(q, "f")
    return s


@dataclass
class Katki:
    hm_kodu: str
    ticari_ad: str | None
    satir_no: int
    h: Decimal | None
    b_min: Decimal | None
    b_max: Decimal | None
    c_min: Decimal
    c_max: Decimal
    mod: str                    # kesin | aralik | en_kotu_durum | hesaplanamadi
    satir_tipi: str
    kaynak_tipi: str | None
    nano: bool | None
    islev: str | None
    h_basamak: Decimal = SIFIR
    h_ust: Decimal | None = None

    def adim(self) -> str:
        if self.mod == "hesaplanamadi":
            return f"{self.hm_kodu}: formül yüzdesi bilinmiyor -> hesaplanamadı"
        h_txt = fmt(self.h) if self.h_ust in (None, self.h) else f"[{fmt(self.h)}–{fmt(self.h_ust)}] (q.s.)"
        if self.c_min == self.c_max:
            return f"{self.hm_kodu}: {h_txt} × {fmt(self.b_max)}/100 = {fmt(self.c_max)}"
        return (f"{self.hm_kodu}: {h_txt} × [{fmt(self.b_min)}–{fmt(self.b_max)}]/100 = "
                f"[{fmt(self.c_min)}–{fmt(self.c_max)}]" + (" (en kötü durum)" if self.mod == "en_kotu_durum" else ""))


@dataclass
class Maruziyet:
    anahtar: str
    inci: str
    cas: list[str] = field(default_factory=list)
    ec: list[str] = field(default_factory=list)
    katkilar: list[Katki] = field(default_factory=list)            # bilesim satırları
    alerjen_katkilari: list[Katki] = field(default_factory=list)    # alerjen eşiği için (HM başına en büyük)
    c_min: Decimal = SIFIR
    c_max: Decimal = SIFIR
    c_alerjen_min: Decimal = SIFIR
    c_alerjen_max: Decimal = SIFIR
    sahte_carryover: list[str] = field(default_factory=list)
    hesaplanamadi: list[str] = field(default_factory=list)
    tds_talepleri: list[str] = field(default_factory=list)
    yalniz_alerjen_beyani: bool = False

    @property
    def belirsiz(self) -> bool:
        return self.c_min != self.c_max or bool(self.hesaplanamadi)

    @property
    def nano(self) -> bool | None:
        degerler = [k.nano for k in self.katkilar + self.alerjen_katkilari]
        if any(v is True for v in degerler):
            return True
        if any(v is None for v in degerler):
            return None
        return False

    @property
    def islevler(self) -> list[str]:
        out: list[str] = []
        for k in self.katkilar + self.alerjen_katkilari:
            if k.islev and k.islev not in out:
                out.append(k.islev)
        return out

    @property
    def kaynak_tipleri(self) -> list[str]:
        out: list[str] = []
        for k in self.katkilar + self.alerjen_katkilari:
            if k.kaynak_tipi and k.kaynak_tipi not in out:
                out.append(k.kaynak_tipi)
        return out

    @property
    def hm_kodlari(self) -> list[str]:
        out: list[str] = []
        for k in self.katkilar + self.alerjen_katkilari:
            if k.hm_kodu not in out:
                out.append(k.hm_kodu)
        return out

    def hesap_adimlari(self) -> list[str]:
        adimlar = [k.adim() for k in self.katkilar]
        if len(self.katkilar) > 1:
            adimlar.append(f"Toplam C({self.inci}) = [{fmt(self.c_min)}–{fmt(self.c_max)}]"
                           if self.c_min != self.c_max else f"Toplam C({self.inci}) = {fmt(self.c_max)}")
        return adimlar

    def donusum_toleransi(self, katsayi: Decimal) -> Decimal:
        """Dönüşüm uygulanan değerler için girdi çözünürlüğü toleransı (KARARLAR.md K-09)."""
        t = SIFIR
        for k in self.katkilar:
            if k.h is not None and k.b_max is not None:
                t += k.h_basamak * k.b_max / YUZ
        return t * katsayi


def _hm_icerik_sinirlari(hm: HamMadde) -> dict[int, tuple[Decimal, Decimal, str]]:
    """HM içindeki her bileşim satırı için (B_alt, B_üst, mod)."""
    bilesim = [s for s in hm.icerikler if (s.satir_tipi or "bilesim") == "bilesim"]
    durum = hm.bilesim_durumu or "tam"
    tam = durum == "tam"
    alt_toplam = sum((s.b_min or SIFIR) for s in bilesim)
    out: dict[int, tuple[Decimal, Decimal, str]] = {}
    for s in bilesim:
        alt = s.b_min if s.b_min is not None else SIFIR
        digerleri = alt_toplam - alt
        serbest = max(SIFIR, YUZ - digerleri)
        if tam and s.b_min is not None:
            ust = s.b_max if s.b_max is not None else s.b_min
            mod = "kesin" if ust == alt else "aralik"
        elif tam:  # tam ama yüzde boş: bilinmiyor -> en kötü durum
            ust = min(s.b_max, serbest) if s.b_max is not None else serbest
            mod = "en_kotu_durum"
        else:      # kismi / beyan_edilmemis: beyan edilmeyen payın tamamı bu madde olabilir
            ust = serbest
            if s.b_max is not None and durum == "kismi" and s.b_max > ust:
                ust = s.b_max
            mod = "en_kotu_durum"
        out[s.satir_no] = (alt, min(ust, YUZ), mod)
    return out


def hesapla(f: Formulasyon) -> "OrderedDict[str, Maruziyet]":
    maruz: OrderedDict[str, Maruziyet] = OrderedDict()

    def kayit(anahtar: str, inci: str) -> Maruziyet:
        if anahtar not in maruz:
            maruz[anahtar] = Maruziyet(anahtar=anahtar, inci=inci)
        return maruz[anahtar]

    for hm in f.ham_maddeler:
        sinirlar = _hm_icerik_sinirlari(hm)
        durum = hm.bilesim_durumu or "tam"
        gorulen: dict[str, int] = {}
        alerjen_hm: dict[str, Katki] = {}
        for s in hm.icerikler:
            satir_tipi = s.satir_tipi or "bilesim"
            anahtar, gosterim = kanonik_kimlik(s.inci, s.cas)
            if anahtar is None:
                anahtar = f"satir:{hm.kod}:{s.satir_no}"
                gosterim = f"(INCI adı yok, {hm.kod} satır {s.satir_no})"
            m = kayit(anahtar, gosterim)
            for c in s.cas:
                if c not in m.cas:
                    m.cas.append(c)
            if s.ec and s.ec not in m.ec:
                m.ec.append(s.ec)

            if hm.h is None:
                k = Katki(hm.kod, hm.ticari_ad, s.satir_no, None, s.b_min, s.b_max, SIFIR, SIFIR,
                          "hesaplanamadi", satir_tipi, s.kaynak_tipi, s.nano, hm.beyan_edilen_islev)
                m.hesaplanamadi.append(f"{hm.kod}: formüldeki yüzde (H) bilinmiyor")
                (m.katkilar if satir_tipi == "bilesim" else m.alerjen_katkilari).append(k)
                continue

            if satir_tipi == "bilesim":
                alt, ust, mod = sinirlar[s.satir_no]
                h_alt, h_ust = hm.h, hm.h_ust_deger
                if hm.h_ust is not None:
                    mod = "en_kotu_durum"
                if anahtar in gorulen:
                    # sahte carry-over: aynı HM'de tekrarlanan satır toplanmaz
                    m.sahte_carryover.append(
                        f"{hm.kod}: '{gosterim}' satır {gorulen[anahtar]} ve {s.satir_no}'de tekrarlanıyor; toplanmadı"
                    )
                    onceki = next(k for k in m.katkilar if k.hm_kodu == hm.kod and k.satir_no == gorulen[anahtar])
                    yeni_ust = h_ust * ust / YUZ
                    if yeni_ust > onceki.c_max:
                        m.c_max += yeni_ust - onceki.c_max
                        onceki.c_max = yeni_ust
                        onceki.b_max = ust
                        onceki.mod = "aralik"
                    continue
                gorulen[anahtar] = s.satir_no
                k = Katki(hm.kod, hm.ticari_ad, s.satir_no, h_alt, alt, ust, h_alt * alt / YUZ, h_ust * ust / YUZ,
                          mod, "bilesim", s.kaynak_tipi, s.nano, hm.beyan_edilen_islev, h_cozunurluk(hm))
                k.h_ust = h_ust
                m.katkilar.append(k)
                m.c_min += k.c_min
                m.c_max += k.c_max
                if mod == "en_kotu_durum":
                    m.tds_talepleri.append(
                        f"{hm.kod} ({hm.ticari_ad or '-'}): bileşim durumu '{durum}'; '{gosterim}' payı için TDS/bileşim belgesi gerekli"
                    )
                ak = alerjen_hm.get(anahtar)
                if ak is None or k.c_max > ak.c_max:
                    alerjen_hm[anahtar] = k
            else:
                b_alt = s.b_min if s.b_min is not None else SIFIR
                b_ust = s.b_max if s.b_max is not None else (s.b_min if s.b_min is not None else YUZ)
                k = Katki(hm.kod, hm.ticari_ad, s.satir_no, hm.h, b_alt, b_ust, hm.h * b_alt / YUZ,
                          hm.h_ust_deger * b_ust / YUZ, "kesin" if b_alt == b_ust else "aralik", satir_tipi,
                          s.kaynak_tipi, s.nano, hm.beyan_edilen_islev, h_cozunurluk(hm))
                k.h_ust = hm.h_ust_deger
                if s.b_min is None and s.b_max is None:
                    k.mod = "en_kotu_durum"
                    m.tds_talepleri.append(f"{hm.kod}: alerjen beyanında '{gosterim}' yüzdesi yok")
                ak = alerjen_hm.get(anahtar)
                if ak is None or k.c_max > ak.c_max:
                    alerjen_hm[anahtar] = k
        for anahtar, k in alerjen_hm.items():
            m = maruz[anahtar]
            m.alerjen_katkilari.append(k)
            m.c_alerjen_min += k.c_min
            m.c_alerjen_max += k.c_max
        if durum in ("kismi", "beyan_edilmemis") and hm.h:
            # listede hiç olmayan maddeler için de TDS talebi (bilinmeyen içerik)
            pass

    for m in maruz.values():
        m.yalniz_alerjen_beyani = not m.katkilar and bool(m.alerjen_katkilari)
        m.tds_talepleri = sorted(set(m.tds_talepleri))
    return maruz
