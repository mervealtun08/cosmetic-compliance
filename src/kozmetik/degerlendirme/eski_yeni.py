"""Eski motor (test.py, İP3 v1.2) ile yeni motorun 27 ortak vakada karşılaştırması.

Eski kararlar `compliance_results.json` dosyasından okunur (eski motor yeniden
çalıştırılmaz; dosyaya dokunulmaz). Yeni motor aynı 27 vaka dosyası üzerinde koşar.
Eski vaka dosyalarının klasörü parametre ile verilir (varsayılan: testcases/).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from kozmetik.girdi.excel_okuyucu import oku
from kozmetik.kurallar.kutuphane import varsayilan
from kozmetik.motor.karar import degerlendir
from kozmetik.yollar import KOK, RAPOR

YETKI = {"EU": "AB", "TR": "TR"}


def _kod(dosya: Path) -> str:
    m = re.match(r"(GF-\d+)", dosya.stem)
    return m.group(1) if m else dosya.stem


def karsilastir(eski_klasor: Path, eski_sonuclar: Path = KOK / "compliance_results.json",
                rapor: Path = RAPOR) -> dict:
    eski = {d["product_code"]: {YETKI.get(y, y): r["final_verdict"] for y, r in d["results"].items()}
            for d in json.loads(eski_sonuclar.read_text(encoding="utf-8"))}
    dosyalar = {_kod(p): p for p in sorted(eski_klasor.glob("*.xlsx")) if not p.name.startswith("~$")}
    kutuphane = varsayilan()
    satirlar = []
    for kod in sorted(set(eski) & set(dosyalar)):
        paket = degerlendir(oku(dosyalar[kod]), kutuphane, vaka_dosyasi=dosyalar[kod])
        paket_d = degerlendir(oku(dosyalar[kod]), kutuphane, kapi="dogrulama_haric", vaka_dosyasi=dosyalar[kod])
        for y in sorted(set(eski[kod]) | set(paket["yetki_alani_sonuclari"])):
            satirlar.append({
                "vaka": kod, "yetki": y, "eski": eski[kod].get(y), "yeni": paket["yetki_alani_sonuclari"].get(y),
                "yeni_dogrulama_haric": paket_d["yetki_alani_sonuclari"].get(y),
                "yeni_gerekce": "; ".join(paket["karar_gerekcesi"].get(y, [])[:3]),
                "yeni_d_gerekce": "; ".join(paket_d["karar_gerekcesi"].get(y, [])[:3]),
            })
    ayni = sum(1 for s in satirlar if s["eski"] == s["yeni"])
    ayni_d = sum(1 for s in satirlar if s["eski"] == s["yeni_dogrulama_haric"])
    md = ["# Eski (test.py v1.2) ↔ yeni motor karşılaştırması", "",
          f"Ortak vaka: {len({s['vaka'] for s in satirlar})} ({eski_klasor}); yetki alanı bazında karşılaştırma: "
          f"{len(satirlar)}. Eski motor `--allow-draft` ile çalışmıştı (taslak kuralları kesin kararda kullandı).", "",
          f"- Yeni motor (kapı: tam) ile aynı karar: **{ayni}/{len(satirlar)}**",
          f"- Yeni motor (kapı: dogrulama_haric, eski motorla aynı varsayım) ile aynı karar: **{ayni_d}/{len(satirlar)}**",
          "",
          "Ayrışmaların genel nedenleri:",
          "1. Güvenilirlik kapısı: eski motor taslak kurallarla kesin 'uygun' veriyordu; yeni motor görev §2.1c "
          "gereği vermez.",
          "2. Beyan edilmemiş bileşim: eski motor C_max'ı H(j) alıp aynı kuralı uyguluyordu; yeni motor en kötü "
          "durum aralığı sınırı keserse uzman incelemesi verir (C_min ≤ sınır < C_max).",
          "3. Tuz→asit dönüşümü: eski motor 'as_acid' sınırlarında her zaman uzman incelemesi veriyordu; yeni motor "
          "molar katsayıyla karşılaştırır.",
          "4. Ek II kapsamı: yeni motor 'saç boyası ürünlerinde kullanıldığında' türü ürün tipine bağlı Ek II "
          "yasaklarını ürün tipiyle sınırlar.",
          "5. Pozitif liste (Ek V) eşleşmeyen 'koruyucu' ham madde: eski motor uzman incelemesi veriyordu; yeni "
          "motor uyarı verir (Ek V dışı koruyucu güçlendiriciler yasal olarak koruyucu sayılmaz).",
          "", "## Vaka bazında ayrışmalar", "",
          "| Vaka | Yetki | Eski | Yeni (tam) | Yeni (doğrulama hariç) | Yeni motorun gerekçesi (doğrulama hariç) |",
          "|---|---|---|---|---|---|"]
    for s in satirlar:
        if s["eski"] != s["yeni_dogrulama_haric"] or s["eski"] != s["yeni"]:
            md.append(f"| {s['vaka']} | {s['yetki']} | {s['eski']} | {s['yeni']} | {s['yeni_dogrulama_haric']} | "
                      f"{s['yeni_d_gerekce'][:300].replace('|', '/')} |")
    rapor.mkdir(parents=True, exist_ok=True)
    (rapor / "eski_yeni_karsilastirma.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"karsilastirma": len(satirlar), "ayni_tam": ayni, "ayni_dogrulama_haric": ayni_d}
