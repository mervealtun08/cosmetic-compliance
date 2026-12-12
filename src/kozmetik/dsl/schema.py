"""Kural kayıtlarının JSON Schema'sı (Draft 2020-12).

Projede `schema/rule.schema.json` mevcut olduğundan şema YENİDEN TANIMLANMAZ,
oradan okunur (görev §3b). Bu modül:
  * mevcut şemayı yükler ve sürümünü doğrular,
  * gerçek dosyalardan şema ÇIKARIR (çıkarılmış şema, envanter ile karşılaştırma
    için; bkz. rapor/sema_veri_farki.md),
  * ikisini karşılaştırır.
"""
from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from typing import Any, Iterable

from kozmetik.yollar import SEMA_DOSYASI

DRAFT = "https://json-schema.org/draft/2020-12/schema"


@lru_cache(maxsize=1)
def sema() -> dict[str, Any]:
    with open(SEMA_DOSYASI, encoding="utf-8") as f:
        s = json.load(f)
    if s.get("$schema") != DRAFT:
        raise ValueError(f"Beklenen şema taslağı {DRAFT}, bulunan {s.get('$schema')}")
    return s


def _tip_adi(v: Any) -> str:
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, int):
        return "integer"
    if isinstance(v, float):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "array"
    return "object"


def sema_cikar(kayitlar: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Gerçek kayıtlardan asgari Draft 2020-12 şeması çıkarır (alan + tip + zorunluluk)."""
    kayitlar = list(kayitlar)

    def cikar(degerler: list[Any]) -> dict[str, Any]:
        tipler = sorted({_tip_adi(v) for v in degerler})
        out: dict[str, Any] = {"type": tipler[0] if len(tipler) == 1 else tipler}
        nesneler = [v for v in degerler if isinstance(v, dict)]
        if nesneler:
            alanlar: dict[str, list[Any]] = defaultdict(list)
            for n in nesneler:
                for k, v in n.items():
                    alanlar[k].append(v)
            out["properties"] = {k: cikar(v) for k, v in sorted(alanlar.items())}
            out["required"] = sorted(k for k, v in alanlar.items() if len(v) == len(nesneler))
        diziler = [v for v in degerler if isinstance(v, list)]
        ogeler = [o for d in diziler for o in d]
        if ogeler:
            out["items"] = cikar(ogeler)
        return out

    s = cikar(kayitlar)
    s["$schema"] = DRAFT
    s["title"] = "Gerçek kural dosyalarından çıkarılmış şema (yalnız karşılaştırma için)"
    return s


def sema_farki(mevcut: dict[str, Any], cikarilan: dict[str, Any], yol: str = "") -> list[str]:
    """Mevcut şemada tanımlı olmayan ama veride görülen alanlar (ve tersi, yalnız üst düzeyde)."""
    farklar: list[str] = []
    m_props = mevcut.get("properties", {}) if isinstance(mevcut, dict) else {}
    c_props = cikarilan.get("properties", {})
    for k, alt in c_props.items():
        if k not in m_props:
            if mevcut.get("additionalProperties") is not False or "$ref" in mevcut:
                continue
            farklar.append(f"veride var, şemada yok: {yol}{k}")
            continue
        m_alt = m_props[k]
        if isinstance(m_alt, dict) and "properties" in m_alt and "properties" in alt:
            farklar.extend(sema_farki(m_alt, alt, f"{yol}{k}."))
    if not yol:
        for k in m_props:
            if k not in c_props:
                farklar.append(f"şemada tanımlı, hiçbir kayıtta yok: {k}")
    return farklar
