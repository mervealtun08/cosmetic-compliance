"""Harici servise gönderilecek yükün anonimleştirilmesi.

Ticari sır niteliğindeki tam formülasyon GÖNDERİLMEZ. Gönderilen tek şey karar
paketinden seçilmiş alanlardır: INCI adları, konsantrasyonlar, kural atıfları,
sonuçlar. Ticari adlar, tedarikçiler, ürün kodu ve ürün adı maskelenir.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

from kozmetik.girdi.modeller import Formulasyon

MASKE = "[GİZLİ]"
HM_PARANTEZ_RE = re.compile(r"(HM-\d+)\s*\([^)]*\)")


def _gizliler(f: Formulasyon | None, paket: dict) -> list[str]:
    out = []
    if f is not None:
        for hm in f.ham_maddeler:
            out += [x for x in (hm.ticari_ad, hm.tedarikci) if x and len(x) > 2]
        out += [x for x in (f.urun.urun_adi, f.urun.urun_kodu) if x]
    if paket.get("vaka_kodu"):
        out.append(paket["vaka_kodu"])
    return sorted(set(out), key=len, reverse=True)


def _temizle(s: str, gizliler: list[str]) -> str:
    s = HM_PARANTEZ_RE.sub(r"\1", s)
    for g in gizliler:
        s = s.replace(g, MASKE)
    return s


def anonimlestir(paket: dict, f: Formulasyon | None = None) -> dict[str, Any]:
    gizliler = _gizliler(f, paket)
    takma = "VAKA-" + hashlib.sha256((paket.get("vaka_kodu") or "").encode()).hexdigest()[:8]
    kurallar = []
    for t in paket.get("tetiklenen_kurallar", []):
        kurallar.append({
            "yetki_alani": t.get("yetki_alani"),
            "kural_id": t["kural_id"],
            "ek": t["mevzuat_atfi"]["ek"],
            "sira": t["mevzuat_atfi"]["sira"],
            "inci": t.get("inci"),
            "C_min": t.get("C_min"), "C_max": t.get("C_max"), "sinir": t.get("sinir"),
            "sonuc": t["sonuc"],
            "gerekce": _temizle(t.get("gerekce") or "", gizliler),
        })
    return {
        "vaka": takma,
        "karar": paket["karar"],
        "yetki_alani_sonuclari": paket.get("yetki_alani_sonuclari"),
        "tetiklenen_kurallar": kurallar,
        "etiket_yukumlulukleri": [
            {"inci": e["inci"], "C": e.get("C"), "esik": e.get("esik"), "metin": e.get("metin"),
             "gerekce": e.get("gerekce")} for e in paket.get("etiket_yukumlulukleri", [])
        ],
    }


def sizinti_var_mi(yuk: Any, f: Formulasyon) -> list[str]:
    """Yükte ticari ad / tedarikçi / ürün kodu geçiyor mu? (test ve güvence için)"""
    metin = repr(yuk)
    return [g for g in _gizliler(f, {}) if g and g in metin]
