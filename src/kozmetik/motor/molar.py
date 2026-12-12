"""Tuz -> asit / element eşdeğeri molar dönüşüm katsayıları.

Bu tablo MEVZUAT DEĞERİ DEĞİLDİR: sınır değerleri kütüphaneden (rules/) gelir.
Burada yalnız kimyasal sabitler (molekül kütleleri, g/mol; PubChem) vardır;
"% 0,6 (asit olarak)" gibi bir sınırla karşılaştırmadan önce tuz
konsantrasyonunu asit eşdeğerine çevirmek için gerekir. Tabloda olmayan madde
için katsayı None döner ve motor kesin karar vermez (uzman incelemesi).

katsayi = n × M(hedef) / M(tuz)   (n: tuzdaki hedef birim sayısı)
"""
from __future__ import annotations

from decimal import Decimal

from kozmetik.girdi.normalize import inci_anahtari

D = Decimal

# hedef_adi -> {inci_anahtari: (M_tuz, n)}; hedefin kendisi (n=1, M=M_hedef) da listede
_ASITLER: dict[str, tuple[Decimal, dict[str, tuple[Decimal, int]]]] = {
    "benzoic acid": (D("122.12"), {
        "benzoic acid": (D("122.12"), 1), "sodium benzoate": (D("144.11"), 1),
        "potassium benzoate": (D("160.21"), 1), "calcium benzoate": (D("282.31"), 2),
        "magnesium benzoate": (D("266.53"), 2), "ammonium benzoate": (D("139.15"), 1),
    }),
    "sorbic acid": (D("112.128"), {
        "sorbic acid": (D("112.128"), 1), "potassium sorbate": (D("150.218"), 1),
        "sodium sorbate": (D("134.11"), 1), "calcium sorbate": (D("262.31"), 2),
    }),
    "salicylic acid": (D("138.12"), {
        "salicylic acid": (D("138.12"), 1), "sodium salicylate": (D("160.10"), 1),
        "potassium salicylate": (D("176.21"), 1), "calcium salicylate": (D("314.31"), 2),
        "magnesium salicylate": (D("298.53"), 2), "tea-salicylate": (D("287.31"), 1),
        "mea-salicylate": (D("199.20"), 1),
    }),
    "propionic acid": (D("74.08"), {
        "propionic acid": (D("74.08"), 1), "sodium propionate": (D("96.06"), 1),
        "calcium propionate": (D("186.22"), 2), "potassium propionate": (D("112.17"), 1),
        "magnesium propionate": (D("170.45"), 2),
    }),
    "4-hydroxybenzoic acid": (D("138.12"), {
        "4-hydroxybenzoic acid": (D("138.12"), 1), "methylparaben": (D("152.15"), 1),
        "ethylparaben": (D("166.17"), 1), "propylparaben": (D("180.20"), 1),
        "butylparaben": (D("194.23"), 1), "sodium methylparaben": (D("174.13"), 1),
        "sodium ethylparaben": (D("188.16"), 1), "sodium propylparaben": (D("202.18"), 1),
        "sodium butylparaben": (D("216.21"), 1), "potassium methylparaben": (D("190.24"), 1),
        "potassium ethylparaben": (D("204.27"), 1), "potassium propylparaben": (D("218.29"), 1),
        "potassium butylparaben": (D("232.32"), 1), "sodium paraben": (D("160.10"), 1),
        "potassium paraben": (D("176.21"), 1), "calcium paraben": (D("314.31"), 2),
    }),
    "dehydroacetic acid": (D("168.15"), {
        "dehydroacetic acid": (D("168.15"), 1), "sodium dehydroacetate": (D("190.13"), 1),
    }),
    "formic acid": (D("46.03"), {
        "formic acid": (D("46.03"), 1), "sodium formate": (D("68.01"), 1),
    }),
    "phenylbenzimidazole sulfonic acid": (D("274.30"), {
        "phenylbenzimidazole sulfonic acid": (D("274.30"), 1),
        "sodium phenylbenzimidazole sulfonate": (D("296.28"), 1),
    }),
    "benzophenone-4": (D("308.31"), {
        "benzophenone-4": (D("308.31"), 1), "benzophenone-5": (D("330.29"), 1),
    }),
    "thioglycolic acid": (D("92.12"), {
        "thioglycolic acid": (D("92.12"), 1), "ammonium thioglycolate": (D("109.15"), 1),
        "sodium thioglycolate": (D("114.10"), 1), "potassium thioglycolate": (D("130.21"), 1),
    }),
}

# element eşdeğeri: hedef sembol -> {inci: (M_bileşik, n_atom)}
_ELEMENTLER: dict[str, tuple[Decimal, dict[str, tuple[Decimal, int]]]] = {
    "f": (D("18.998"), {
        "sodium fluoride": (D("41.988"), 1), "sodium monofluorophosphate": (D("143.95"), 1),
        "stannous fluoride": (D("156.71"), 2), "potassium fluoride": (D("58.097"), 1),
    }),
}

_RETINOL = (D("286.45"), {
    "retinol": (D("286.45"), 1), "retinyl palmitate": (D("524.86"), 1),
    "retinyl acetate": (D("328.49"), 1), "retinyl propionate": (D("342.52"), 1),
})


def _bul(tablo, inci: str) -> tuple[str, Decimal] | None:
    a = inci_anahtari(inci)
    for hedef, (m_hedef, uyeler) in tablo.items():
        if a in uyeler:
            m_tuz, n = uyeler[a]
            return hedef, (D(n) * m_hedef / m_tuz)
    return None


def katsayi(inci: str, hesaplama_bazi: str, esdeger_hedef: str | None = None) -> tuple[Decimal | None, str]:
    """(katsayı, açıklama). Katsayı None ise dönüşüm bilinmiyor."""
    if hesaplama_bazi in ("dogrudan", None):
        return D(1), "doğrudan"
    if hesaplama_bazi == "asit_esdegeri":
        r = _bul(_ASITLER, inci)
        if r is None:
            return None, f"'{inci}' için asit eşdeğeri katsayısı tabloda yok"
        hedef, k = r
        return k, f"asit eşdeğeri ({hedef}) × {k.quantize(D('0.000001'))}"
    if hesaplama_bazi == "element_esdegeri":
        hedef = (esdeger_hedef or "").strip().casefold()
        if hedef in _ELEMENTLER:
            m_h, uyeler = _ELEMENTLER[hedef]
            a = inci_anahtari(inci)
            if a in uyeler:
                m, n = uyeler[a]
                k = D(n) * m_h / m
                return k, f"{esdeger_hedef} eşdeğeri × {k.quantize(D('0.000001'))}"
        # Eşdeğer hedefi bileşenin kendisiyse (ör. 'serbest baz' = madde), katsayı belirsiz
        return None, f"'{inci}' için '{esdeger_hedef}' eşdeğeri katsayısı tabloda yok"
    if hesaplama_bazi == "retinol_esdegeri":
        a = inci_anahtari(inci)
        m_h, uyeler = _RETINOL
        if a in uyeler:
            m, n = uyeler[a]
            k = D(n) * m_h / m
            return k, f"retinol eşdeğeri × {k.quantize(D('0.000001'))}"
        return None, f"'{inci}' için retinol eşdeğeri katsayısı tabloda yok"
    return None, f"bilinmeyen hesaplama bazı: {hesaplama_bazi}"
