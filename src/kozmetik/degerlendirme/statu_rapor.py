"""Doğrulama statüsü raporu (başvuru formu M1 teslimi) ve uzman inceleme listesi.

* rapor/dogrulama_statusu_raporu.md — statü dağılımı ve taslak kalanların ölçüt dökümü
* rapor/uzman_inceleme_listesi.csv  — test kümesinde tetiklenen kurallar (en çok vaka etkileyen
  üstte); ONAY / inceleyen / tarih / not sütunları BOŞ (sonraki turda insan dolduracak)
Yalnız kütüphaneyi ve motorun ürettiği karar paketlerini okur; indeksi okumaz.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from kozmetik.kurallar.kutuphane import Kutuphane
from kozmetik.yollar import RAPOR

STATULER = ("otomatik_dogrulandi", "taslak", "uzman_onayli")
OLCUT_ADI = {
    "sema": "1 — şemaya karşı geçerli",
    "kaynak": "2 — kaynak ek/sıra numarasına çözülüyor",
    "kisit_tipi": "3 — kısıt tipi belirli (değer/operatör/birim)",
    "kapsam": "4 — kapsam çözülmüş, serbest metin koşul yok",
    "ab_tr_tutarlilik": "5 — AB–TR çelişki bayrağı yok",
}


def _v(k) -> dict:
    return k.ham_kayit.get("verification") or {}


def dogrulama_statusu_raporu(kutuphane: Kutuphane, rapor: Path = RAPOR) -> dict:
    dagilim = Counter()
    ek_dagilim = Counter()
    olcut = Counter()
    olcut_ayrinti = Counter()
    taslaklar = []
    for k in kutuphane.tum_kurallar():
        st = _v(k).get("status", "(alan yok)")
        dagilim[(k.yetki_alani, st)] += 1
        ek_dagilim[(k.yetki_alani, k.ek, st)] += 1
        for f in _v(k).get("failed_checks") or []:
            ad = f.split(":")[0]
            olcut[ad] += 1
            for parca in f.split(":", 1)[1].split(";"):
                olcut_ayrinti[(ad, parca.strip().split("(")[0].split("[")[0].strip())] += 1
        if st == "taslak":
            taslaklar.append(k)
    yetkiler = sorted({y for y, _ in dagilim})
    md = ["# Doğrulama statüsü raporu (M1 çıktısı)", "",
          "Başvuru formu s.11–12: DSL'de *doğrulama statüsü* alanı yer alır; aday kurallar kaynak mevzuatla ve "
          "**otomatik alan/tutarlılık kontrolleriyle** karşılaştırılır; doğrulaması tamamlanmayan kurallar otomatik "
          "kesin uygunluk kararında kullanılmaz. Bu rapor her kural kaydındaki `verification` alanının özetidir.", "",
          "## Statü tanımları", "",
          "| Statü | Kim verir | Kesin kararda kullanılır mı |", "|---|---|---|",
          "| `taslak` | — (beş otomatik ölçütten en az biri sağlanmıyor) | **Hayır** (en fazla uzman incelemesi) |",
          "| `otomatik_dogrulandi` | Beş otomatik ölçüt (`src/kozmetik/kurallar/statu.py`) | Evet |",
          "| `uzman_onayli` | İnsan, kaynak metinle karşılaştırdıktan sonra (`by` dolu) | Evet |", "",
          "Ölçütler (hepsi sağlanmalı): " + "; ".join(OLCUT_ADI.values()) + ".", "",
          "`uzman_onayli` statüsü bu turda **hiçbir kayda verilmedi**; `by` alanı her kayıtta `null`. "
          "Uzman incelemesi için hazırlık: `rapor/uzman_inceleme_listesi.csv`.", "",
          "## Dağılım", "",
          "| Yetki alanı | " + " | ".join(STATULER) + " | Toplam |", "|---|" + "---|" * (len(STATULER) + 1)]
    for y in yetkiler:
        satir = [dagilim[(y, s)] for s in STATULER]
        md.append(f"| {y} | " + " | ".join(str(x) for x in satir) + f" | {sum(satir)} |")
    toplam = [sum(dagilim[(y, s)] for y in yetkiler) for s in STATULER]
    md.append("| **Toplam** | " + " | ".join(f"**{x}**" for x in toplam) + f" | **{sum(toplam)}** |")
    md += ["", "### Ek bazında (otomatik_dogrulandi / taslak)", "",
           "| Ek | " + " | ".join(yetkiler) + " |", "|---|" + "---|" * len(yetkiler)]
    for ek in ("II", "III", "IV", "V", "VI"):
        md.append(f"| {ek} | " + " | ".join(
            f"{ek_dagilim[(y, ek, 'otomatik_dogrulandi')]} / {ek_dagilim[(y, ek, 'taslak')]}" for y in yetkiler) + " |")
    md += ["", "## Taslak kalanların takıldığı ölçütler", "",
           "Bir kayıt birden çok ölçütte takılabilir.", "",
           "| Ölçüt | Takılan kayıt |", "|---|---|"]
    for ad, n in olcut.most_common():
        md.append(f"| {OLCUT_ADI.get(ad, ad)} | {n} |")
    md += ["", "### Ayrıntı (ölçüt içindeki neden)", "", "| Ölçüt | Neden | Sayı |", "|---|---|---|"]
    for (ad, neden), n in olcut_ayrinti.most_common(40):
        md.append(f"| {ad} | {neden} | {n} |")
    md += ["", "## Taslak kayıtlar", "", "| Kural | Madde | Takıldığı ölçütler |", "|---|---|---|"]
    for k in sorted(taslaklar, key=lambda k: k.kural_id):
        md.append(f"| {k.kural_id} | {k.bilesen.ad[:60].replace('|', '/')} | "
                  f"{'<br>'.join(f.replace('|', '/')[:220] for f in _v(k).get('failed_checks') or [])} |")
    (rapor / "dogrulama_statusu_raporu.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"dagilim": {f"{y}:{s}": n for (y, s), n in dagilim.items()}, "olcut": dict(olcut),
            "toplam": dict(zip(STATULER, toplam))}


def uzman_inceleme_listesi(kutuphane: Kutuphane, kararlar: Path = RAPOR / "kararlar", rapor: Path = RAPOR) -> int:
    vakalar: dict[tuple[str, str], set[str]] = defaultdict(set)
    for p in sorted(kararlar.glob("GF-*.json")):
        paket = json.loads(p.read_text(encoding="utf-8"))
        for t in paket["tetiklenen_kurallar"]:
            vakalar[(t["kural_id"], t.get("inci") or "")].add(p.stem)
    kural_vaka: dict[str, set[str]] = defaultdict(set)
    kural_inci: dict[str, set[str]] = defaultdict(set)
    for (kid, inci), v in vakalar.items():
        kural_vaka[kid] |= v
        if inci:
            kural_inci[kid].add(inci)
    satirlar = []
    for kid, v in kural_vaka.items():
        k = kutuphane.kural(kid)
        if k is None:
            continue
        sinirlar = "; ".join(f"{l.limit_degeri} ({', '.join(l.uygulanir)})" for l in k.limitler
                             if l.limit_degeri is not None)
        satirlar.append({
            "kural_id": kid, "ek": k.ek, "sira": k.sira, "inci": "; ".join(sorted(kural_inci[kid])),
            "sinir_degeri": sinirlar, "birim": "%" if k.limitler else "",
            "operator": "<=" if k.limitler else ("yasak" if k.ek == "II" else ""),
            "kapsam": ", ".join(k.kapsam.urun_kategorisi), "kaynak_alinti": (k.kaynak.alinti or "")[:500],
            "etkilenen_vaka_sayisi": len(v), "mevcut_statu": k.dogrulama_durumu,
            "ONAY (E/H)": "", "inceleyen": "", "tarih": "", "not": "",
        })
    satirlar.sort(key=lambda s: (-s["etkilenen_vaka_sayisi"], s["kural_id"]))
    with open(rapor / "uzman_inceleme_listesi.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()) if satirlar else ["kural_id"])
        w.writeheader()
        w.writerows(satirlar)
    return len(satirlar)
