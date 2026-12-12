"""Aşama 3b — Çakışma yönetimi ve işlev bağımlı ek seçimi (Madde 17).

Motor mantığı (kütüphaneden gelmez):

* Ek II yasakları ve Ek III'ün amaçtan bağımsız kısıtları her zaman birincildir.
* Ek III'te "koruyucu dışı amaç" (purpose_not_preservative) kaydı olan madde:
    - beyan edilen işlev Koruyucu ise Ek V kaydı uygulanır, Ek III kaydı atlanır;
    - başka belirli bir işlev beyan edilmişse Ek III kaydı uygulanır, Ek V kaydı atlanır;
    - işlev belirsizse ('Diger' / boş) ikisi de değerlendirilir; Ek V ikincil
      tutulur (ihlali kesin hükme değil uzman incelemesine dönüşür): islev_belirsiz.
* Ek IV/V/VI kaydı, beyan edilen işlev o eke karşılık geliyorsa birincildir.
  Karşılık gelmiyorsa Madde 17 gereği madde yine o ekin koşullarına tabidir:
    - başka bir pozitif liste işlevi beyan edilmişse (ör. TiO2: Boyar madde) diğer
      ek ikincildir: ihlal -> uzman incelemesi (ek_capismasi);
    - hiçbir pozitif liste işlevi beyan edilmemişse birincildir (beyana körü körüne
      güvenilmez).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from kozmetik.dsl.models import KuralKaydi
from kozmetik.girdi.normalize import metin_anahtari

CAKISMA_TURLERI = (
    "islev_belirsiz", "ek_capismasi", "yetki_alani_ayrismasi", "tarih_gecisi", "veri_eksik",
    "kural_dogrulanmamis", "eslesme_celiskisi", "kapsam_disi_mevzuat",
)

ISLEV_EK = {"koruyucu": "V", "uv filtresi": "VI", "boyar madde": "IV"}
BELIRSIZ_ISLEVLER = {"", "diger", "bilinmiyor"}


def islev_ekleri(islevler: list[str]) -> set[str]:
    return {ISLEV_EK[metin_anahtari(i)] for i in islevler if metin_anahtari(i) in ISLEV_EK}


def islev_belirsiz_mi(islevler: list[str]) -> bool:
    anahtarlar = {metin_anahtari(i) for i in islevler}
    return not anahtarlar or anahtarlar <= BELIRSIZ_ISLEVLER


def koruyucu_disi_amac(k: KuralKaydi) -> bool:
    return any(g.tip == "purpose_not_preservative" for g in k.gereklilikler)


@dataclass
class EkSecimi:
    birincil: list[KuralKaydi] = field(default_factory=list)
    ikincil: list[KuralKaydi] = field(default_factory=list)
    atlanan: list[tuple[KuralKaydi, str]] = field(default_factory=list)
    cakismalar: list[dict] = field(default_factory=list)


def ek_secimi(kurallar: list[KuralKaydi], islevler: list[str], inci: str) -> EkSecimi:
    s = EkSecimi()
    beyan = islev_ekleri(islevler)
    belirsiz = islev_belirsiz_mi(islevler)
    alternatif_iii = [k for k in kurallar if k.ek == "III" and koruyucu_disi_amac(k)]
    pozitif_ekler = {k.ek for k in kurallar if k.ek in ("IV", "V", "VI")}

    for k in kurallar:
        if k.ek == "II":
            s.birincil.append(k)
        elif k.ek == "III":
            if koruyucu_disi_amac(k) and "V" in beyan:
                s.atlanan.append((k, "koruyucu amaçla kullanıldığından Ek V hükmü uygulanır"))
            else:
                s.birincil.append(k)
        else:
            if k.ek in beyan:
                s.birincil.append(k)
            elif k.ek == "V" and alternatif_iii and not belirsiz and "V" not in beyan:
                s.atlanan.append((k, f"koruyucu dışı amaçla beyan edildi ({', '.join(islevler)}); "
                                     f"{', '.join(a.kural_id for a in alternatif_iii)} uygulanır"))
            elif k.ek == "V" and alternatif_iii and belirsiz:
                s.ikincil.append(k)
                s.cakismalar.append({
                    "tur": "islev_belirsiz", "inci": inci, "engelleyici": False,
                    "aciklama": f"{inci}: işlev belirsiz ({', '.join(islevler) or 'boş'}); hem "
                                f"{k.kural_id} (koruyucu) hem {', '.join(a.kural_id for a in alternatif_iii)} "
                                f"(koruyucu dışı) değerlendirildi",
                })
            elif beyan:
                s.ikincil.append(k)
                s.cakismalar.append({
                    "tur": "ek_capismasi", "inci": inci, "engelleyici": False,
                    "aciklama": f"{inci}: beyan edilen işlev Ek {'/'.join(sorted(beyan))}; Madde 17 gereği "
                                f"{k.kural_id} (Ek {k.ek}) koşulları da kontrol edildi",
                })
            else:
                s.birincil.append(k)
    if len(pozitif_ekler) > 1 and not beyan:
        s.cakismalar.append({
            "tur": "ek_capismasi", "inci": inci, "engelleyici": False,
            "aciklama": f"{inci} birden çok pozitif listede ({', '.join(sorted(pozitif_ekler))}); "
                        f"işlev beyanı bunlardan birine karşılık gelmiyor, hepsi uygulandı (Madde 17)",
        })
    return s
