"""LLM açıklama istemcisi.

Arayüz: `aciklama_uret(paket, kutuphane, formulasyon=None) -> Aciklama`.
Dönüş tipinde karar alanı YOKTUR — LLM kararı değiştiremez; metindeki atıflar
doğrulanır, metnin tamamı doğrulanamazsa şablon açıklamaya düşülür.

Sağlayıcı yapılandırması (ortam değişkenleri):
  KOZMETIK_LLM        ollama (varsayılan, YEREL) | openai_uyumlu (özel bulut, ör. vLLM) | yok
  KOZMETIK_LLM_URL    ollama: http://localhost:11434   openai_uyumlu: https://<sunucu>/v1
  KOZMETIK_LLM_MODEL  ollama: llama3.1:8b             openai_uyumlu: sunucudaki model adı
  KOZMETIK_LLM_ANAHTAR yalnız openai_uyumlu için (Bearer)
Ağ yoksa / sunucu yanıt vermezse çevrimdışı yedek: şablon açıklama.
Harici servise yalnız anonimleştirilmiş yük gider (anonimlestir.py).
"""
from __future__ import annotations

import json
import os

import httpx

from kozmetik.aciklama import Aciklama
from kozmetik.aciklama.anonimlestir import anonimlestir
from kozmetik.aciklama.atif_dogrulama import dogrula
from kozmetik.aciklama.sablon import uret as sablon_uret

SISTEM = (
    "Sen kozmetik mevzuat uyum raporu yazan bir asistansın. Sana deterministik bir kural motorunun "
    "KARARINI ve gerekçe verilerini JSON olarak veriyorum. Görevin bu kararı Türkçe, sade ve kısa bir "
    "metinle açıklamak. KARARI DEĞİŞTİREMEZSİN, yorumlayamaz ya da yeni bir sonuç öneremezsin. "
    "Her mevzuat atfını '<AB|TR> Ek <ek> s.<sıra>' biçiminde yaz (ör. 'AB Ek V s.29'). Yalnız JSON'daki "
    "sayıları kullan; yüzde değerlerini '%0,95' biçiminde yaz. JSON'da olmayan madde, ek veya sayı uydurma."
)


def _ayar() -> dict:
    saglayici = os.environ.get("KOZMETIK_LLM", "ollama").strip().lower()
    url = os.environ.get("KOZMETIK_LLM_URL") or (
        "http://localhost:11434" if saglayici == "ollama" else "")
    model = os.environ.get("KOZMETIK_LLM_MODEL") or ("llama3.1:8b" if saglayici == "ollama" else "")
    return {"saglayici": saglayici, "url": url.rstrip("/"), "model": model,
            "anahtar": os.environ.get("KOZMETIK_LLM_ANAHTAR", ""), "zaman_asimi": float(
                os.environ.get("KOZMETIK_LLM_ZAMAN_ASIMI", "60"))}


def llm_cagir(sistem: str, kullanici: str, ayar: dict | None = None) -> str:
    """Ham LLM çağrısı. Hata durumunda istisna yükseltir (çağıran yedeğe düşer)."""
    a = ayar or _ayar()
    if a["saglayici"] == "yok":
        raise RuntimeError("LLM devre dışı (KOZMETIK_LLM=yok)")
    if a["saglayici"] == "ollama":
        r = httpx.post(f"{a['url']}/api/chat", timeout=a["zaman_asimi"], json={
            "model": a["model"], "stream": False, "options": {"temperature": 0, "seed": 42},
            "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}],
        })
        r.raise_for_status()
        return r.json()["message"]["content"]
    if a["saglayici"] == "openai_uyumlu":
        if not a["url"]:
            raise RuntimeError("KOZMETIK_LLM_URL tanımlı değil")
        r = httpx.post(f"{a['url']}/chat/completions", timeout=a["zaman_asimi"],
                       headers={"Authorization": f"Bearer {a['anahtar']}"} if a["anahtar"] else {},
                       json={"model": a["model"], "temperature": 0, "seed": 42,
                             "messages": [{"role": "system", "content": sistem},
                                          {"role": "user", "content": kullanici}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise RuntimeError(f"Bilinmeyen LLM sağlayıcısı: {a['saglayici']}")


def llm_erisilebilir(ayar: dict | None = None) -> bool:
    a = ayar or _ayar()
    if a["saglayici"] == "yok":
        return False
    try:
        if a["saglayici"] == "ollama":
            return httpx.get(f"{a['url']}/api/tags", timeout=2).status_code == 200
        return bool(a["url"]) and httpx.get(f"{a['url']}/models", timeout=3).status_code < 500
    except Exception:
        return False


def aciklama_uret(paket: dict, kutuphane, formulasyon=None, ayar: dict | None = None) -> Aciklama:
    a = ayar or _ayar()
    sablon = sablon_uret(paket)
    sablon.atiflar = dogrula(sablon.metin, kutuphane, paket)
    if a["saglayici"] == "yok":
        sablon.notlar.append("LLM devre dışı; şablon açıklama kullanıldı")
        return sablon
    yuk = anonimlestir(paket, formulasyon)
    try:
        metin = llm_cagir(SISTEM, "Karar paketi (anonim):\n" + json.dumps(yuk, ensure_ascii=False), a)
    except Exception as e:
        sablon.notlar.append(f"LLM'e ulaşılamadı ({type(e).__name__}); çevrimdışı yedek: şablon açıklama")
        return sablon
    atiflar = dogrula(metin, kutuphane, paket)
    sonuc = Aciklama(metin=metin, kaynak="llm", atiflar=atiflar, model=f"{a['saglayici']}:{a['model']}")
    beklenen_atif = bool(paket.get("tetiklenen_kurallar"))
    if (beklenen_atif and sonuc.dogrulanan == 0) or (atiflar and sonuc.dogrulanamayan == len(atiflar)):
        sablon.notlar.append("LLM metnindeki atıfların hiçbiri doğrulanamadı; şablon açıklamaya düşüldü")
        sablon.notlar.append("Reddedilen LLM metni: " + metin[:500])
        return sablon
    if sonuc.dogrulanamayan:
        sonuc.notlar.append(f"{sonuc.dogrulanamayan} atıf doğrulanamadı; bu ifadeler uygunluk kararı olarak "
                            f"sunulmaz (arayüzde işaretli)")
    return sonuc
