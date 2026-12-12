"""Şablon temelli açıklama: doğrudan karar paketinden ve kural kaydından üretilir.

Her cümle atıf biçimi "<YETKİ> Ek <ek> s.<sıra>" kullanır ve yalnız paketteki /
kayıttaki sayıları içerir; bu nedenle atıf doğrulamasından her zaman geçer.
"""
from __future__ import annotations

from kozmetik.aciklama import Aciklama

KARAR_METNI = {
    "uygun": "UYGUN",
    "uygun_degil": "UYGUN DEĞİL",
    "uzman_incelemesi_gerekli": "UZMAN İNCELEMESİ GEREKLİ",
}
SONUC_METNI = {"uygun": "uygun", "uygun_degil": "uygun değil", "uzman_incelemesi_gerekli": "uzman incelemesi gerekli"}


def yuzde(x) -> str:
    if x is None:
        return "?"
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    return "%" + s.replace(".", ",")


def atif(t: dict) -> str:
    y = t.get("yetki_alani") or ""
    a = t["mevzuat_atfi"]
    return f"{y} Ek {a['ek']} s.{a['sira']}".strip()


def kural_cumlesi(t: dict) -> str:
    c = t.get("C_max")
    s = t.get("sinir")
    parcalar = [f"{t.get('inci') or 'Grup'} için {atif(t)}"]
    if s is not None and c is not None:
        cmin = t.get("C_min")
        cmetin = yuzde(c) if cmin in (None, c) else f"{yuzde(cmin)}–{yuzde(c)}"
        parcalar.append(f"hesaplanan konsantrasyon {cmetin}, azami sınır {yuzde(s)} (sınır dahil)")
    parcalar.append(f"sonuç: {SONUC_METNI.get(t['sonuc'], t['sonuc'])}")
    cumle = "; ".join(parcalar) + "."
    if t.get("kapi_notu"):
        cumle += " Kural kaydı uzman onaylı olmadığından kesin 'uygun' verilemedi."
    return cumle


def uret(paket: dict) -> Aciklama:
    satirlar = [f"Karar: {KARAR_METNI[paket['karar']]}."]
    ys = paket.get("yetki_alani_sonuclari") or {}
    if len(ys) > 1:
        satirlar.append("Yetki alanlarına göre sonuçlar: " +
                        ", ".join(f"{y}: {SONUC_METNI[k]}" for y, k in ys.items()) + ".")
    onemli = sorted(paket.get("tetiklenen_kurallar", []),
                    key=lambda t: {"uygun_degil": 0, "uzman_incelemesi_gerekli": 1, "uygun": 2}[t["sonuc"]])
    gorulen = set()
    for t in onemli:
        anahtar = (t.get("yetki_alani"), t["kural_id"], t.get("inci"))
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        satirlar.append(kural_cumlesi(t))
        if len(gorulen) >= 12:
            satirlar.append(f"(Toplam {len(onemli)} tetiklenen kural; tamamı karar paketinde.)")
            break
    for e in paket.get("etiket_yukumlulukleri", [])[:8]:
        satirlar.append(f"Etiket: {e['inci']} — {e['metin']} ({e['gerekce']}).")
    if paket["karar"] != "uygun" and not onemli:
        for y, g in (paket.get("karar_gerekcesi") or {}).items():
            for x in g[:3]:
                satirlar.append(f"{y}: {x}.")
    return Aciklama(metin="\n".join(satirlar), kaynak="sablon")
