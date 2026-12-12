"""Karşılaştırmalı deney: YALNIZ LLM kullanan temel yaklaşım.

Aynı vakalarda LLM'e ürün bilgisi + INCI bileşimi (hesaplanmış konsantrasyonlar)
verilir ve üç karardan birini seçmesi istenir; kural kütüphanesi verilmez.
Gizlilik: varsayılan sağlayıcı YEREL (Ollama). Uzak sağlayıcıyla (openai_uyumlu)
bileşim göndermek için KOZMETIK_BASELINE_UZAK=1 açıkça verilmelidir; ticari ad,
tedarikçi ve ürün kodu hiçbir durumda gönderilmez.
LLM erişilemezse deney ÇALIŞTIRILMAZ ve raporda böyle yazılır (sonuç uydurulmaz).
"""
from __future__ import annotations

import json
import os
import re

from kozmetik.aciklama.llm import _ayar, llm_cagir, llm_erisilebilir
from kozmetik.girdi.modeller import Formulasyon
from kozmetik.motor.hesaplama import hesapla

SISTEM = (
    "Sen AB 1223/2009 ve Türkiye Kozmetik Ürünler Yönetmeliği konusunda uzman bir değerlendiricisin. "
    "Verilen kozmetik formülasyonun mevzuata uygunluğunu değerlendir. Yalnızca şu JSON ile yanıt ver: "
    '{"karar": "uygun" | "uygun_degil" | "uzman_incelemesi_gerekli", "gerekce": "<kısa>"}'
)
KARAR_RE = re.compile(r'"karar"\s*:\s*"(uygun_degil|uygun|uzman_incelemesi_gerekli)"')


def yuk(f: Formulasyon) -> dict:
    u = f.urun
    maddeler = [{"inci": m.inci, "C_min": float(m.c_min), "C_max": float(m.c_max), "nano": m.nano}
                for m in hesapla(f).values()]
    return {
        "yetki_alani": u.yetki_alani, "urun_kategorisi": u.urun_kategorisi, "durulanan": u.durulanan,
        "uygulama_bolgesi": u.uygulama_bolgesi, "hedef_yas_grubu": u.hedef_yas_grubu,
        "urun_formu": u.urun_formu,
        "degerlendirme_tarihi": u.degerlendirme_tarihi.isoformat() if u.degerlendirme_tarihi else None,
        "piyasaya_arz_durumu": u.piyasaya_arz_durumu, "bilesim_yuzde": maddeler,
    }


def kullanilabilir() -> tuple[bool, str]:
    a = _ayar()
    if a["saglayici"] == "yok":
        return False, "KOZMETIK_LLM=yok"
    if a["saglayici"] != "ollama" and os.environ.get("KOZMETIK_BASELINE_UZAK") != "1":
        return False, "uzak sağlayıcıya bileşim gönderimi için KOZMETIK_BASELINE_UZAK=1 gerekli"
    if not llm_erisilebilir(a):
        return False, f"LLM sunucusuna erişilemedi ({a['saglayici']} {a['url']})"
    return True, f"{a['saglayici']}:{a['model']}"


def karar_ver(f: Formulasyon) -> tuple[str | None, str]:
    try:
        metin = llm_cagir(SISTEM, json.dumps(yuk(f), ensure_ascii=False))
    except Exception as e:
        return None, f"hata: {type(e).__name__}"
    m = KARAR_RE.search(metin)
    if not m:
        return "uzman_incelemesi_gerekli", "yanıt ayrıştırılamadı (çekimser sayıldı): " + metin[:200]
    return m.group(1), metin[:300]
