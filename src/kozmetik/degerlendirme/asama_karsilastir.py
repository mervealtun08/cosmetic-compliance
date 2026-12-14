"""ADIMLAR.md Adım 4 — aşamaların karşılaştırmalı raporu.

Girdi: rapor/asama{0..3}_metrikler.json (her biri `kozmetik.cli degerlendir --asama N` çıktısı),
       rapor/kararlar/ (son aşamanın karar paketleri; kalan açığın nedenleri için).
Çıktı: rapor/asama_karsilastirma.md ve degerlendirme_raporu.md'ye "Bağımsız küme hata analizinden
       kaynaklanan kütüphane düzeltmeleri" bölümü.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from kozmetik.yollar import RAPOR

ASAMA_ADLARI = {0: "0 — başlangıç", 1: "1 — doğrulama statüsü", 2: "2 — covers_salts + scope",
                3: "3 — eksik kurallar ⚠"}
BOLUM_BASLIGI = "## Bağımsız küme hata analizinden kaynaklanan kütüphane düzeltmeleri"


def _f(x, n=3):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def _yukle(n: int, rapor: Path) -> dict | None:
    p = rapor / f"asama{n}_metrikler.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _satir(m: dict) -> dict:
    t = m["ana"]["tum_vakalar"]
    kesin = t["TP"] + t["FP"] + t["FN"] + t["TN"] + t["referans_uzman_iken_kesin_karar"]
    dogru = t["TP"] + t["TN"]
    return {"M1": t["M1_FNR"], "M2": t["M2_kesinlik"], "M3": t["M3_duyarlilik"], "M4": t["M4_F1"],
            "M5": m["M5"]["M5"], "M6": m["M6_M7"]["M6_dogru_atif_orani"],
            "M7": m["M6_M7"]["M7_hatali_atif_tespit_orani"], "M8": t["M8_kapsama"],
            "kesin": kesin, "dogru": dogru, "ayrisan": kesin - dogru, "n": t["n_toplam"],
            "TP": t["TP"], "FP": t["FP"], "FN": t["FN"], "TN": t["TN"]}


def _bagimsiz(m: dict) -> dict:
    return m["ana"]["cekirdek_bagimsiz_test_30"]


NEDEN_KALIPLARI = [
    ("taslak kural (verification.status = taslak)", r"güvenilirlik kapısı|kural_dogrulanmamis"),
    ("kapsam dışı mevzuat (REACH siloksan)", r"kapsam_disi_mevzuat"),
    ("beyan edilmemiş/aralıklı bileşim: en kötü durum sınırı kesiyor (TDS gerekli)", r"belirsizlik aralığı"),
    ("ürün verisinden doğrulanamayan koşul (pH vb.)", r"ürün verisinden doğrulanamayan"),
    ("girdi doğrulama (formül/bileşim toplamı, eksik üst veri, kategori çelişkisi, kimyasal reaksiyon, q.s.)",
     r"INPUT-"),
    ("geçiş dönemi: önceki hüküm kütüphanede yok", r"tarih_gecisi|geçiş dönemi"),
    ("kapsam / alt bent belirlenemedi", r"kapsam belirlenemedi|alt sınır seçilemedi|form bilgisi girdide yok"),
    ("işlev / ek çakışması (Madde 17)", r"ek_capismasi|islev_belirsiz"),
    ("eşleşme çelişkisi / jenerik ad / nano / sahte carry-over / dönüşüm katsayısı", r"veri_eksik|eslesme_celiskisi|dönüşüm yapılamadı|Madde 20|Article 17|koşula bağlı"),
]


def kalan_acik(kararlar: Path, son: dict) -> tuple[Counter, dict[str, list[str]]]:
    """Kesin karar verilemeyen vakaların İLK (öncelikli) nedenine göre dağılımı."""
    sayac: Counter = Counter()
    vakalar: dict[str, list[str]] = {}
    for p in sorted(kararlar.glob("GF-*.json")):
        paket = json.loads(p.read_text(encoding="utf-8"))
        if paket["karar"] != "uzman_incelemesi_gerekli":
            continue
        metin = " ".join(x for g in paket["karar_gerekcesi"].values() for x in g)
        neden = next((ad for ad, rx in NEDEN_KALIPLARI if re.search(rx, metin)), "diğer")
        sayac[neden] += 1
        vakalar.setdefault(neden, []).append(p.stem)
    return sayac, vakalar


def raporla(rapor: Path = RAPOR) -> Path:
    asamalar = {n: _yukle(n, rapor) for n in range(4)}
    asamalar = {n: m for n, m in asamalar.items() if m}
    satirlar = {n: _satir(m) for n, m in asamalar.items()}
    md = ["# Aşamaların karşılaştırması (ADIMLAR.md düzeltme turu, 2026-12-11)", "",
          "Her aşama, bir önceki aşamanın üstüne eklenmiştir; aynı 200 vaka, aynı motor kodu sürüm zinciri. "
          "Kapı modu her aşamada `tam`. **Doğrulama tanımı (Aşama 1'den itibaren):** kapıdan geçen kural = "
          "`verification.status` ∈ {`otomatik_dogrulandi`, `uzman_onayli`}; hiçbir kural uzman onaylı değildir "
          "(KARARLAR K-31).", "",
          "| Aşama | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | Kesin karar | Doğru | Ayrışan |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, s in satirlar.items():
        md.append(f"| {ASAMA_ADLARI[n]} | {_f(s['M1'])} | {_f(s['M2'])} | {_f(s['M3'])} | {_f(s['M4'])} | "
                  f"{_f(s['M5'], 2)} | {_f(s['M6'], 2)} | {_f(s['M7'])} | {_f(s['M8'])} | {s['kesin']} | "
                  f"{s['dogru']} | {s['ayrisan']} |")
    md += ["",
           "*Kesin karar* = motorun `uygun` ya da `uygun_degil` dediği vaka; *Doğru* = bunlardan referansla aynı "
           "olanlar (TP + TN); *Ayrışan* = kesin ama referanstan farklı (yanlış kesin kararlar + referansı "
           "'uzman' olan vakada verilen kesin kararlar). Hedefler: M1 ≤ 0,05; M2–M4 ≥ 0,95; M5 = 1; M6 ≥ 0,90; "
           "M7 ≥ 0,95; M8 ≥ 0,85.", "",
           "⚠ **Aşama 3 satırında bağımsız küme bilgisi kullanılmıştır.** Aşama 3'teki kütüphane/motor düzeltmeleri, "
           "bağımsız test kümesindeki (30 vaka) GF-010 ve GF-077 hatalarının analizinden çıkmıştır. Aşama 3'ün "
           "bağımsız test ve tüm-küme sayıları bu nedenle **tam bağımsız değildir**; tam bağımsız son ölçüm "
           "Aşama 2'dir.", "",
           "### Ayrıntı: karışıklık sayıları ve bağımsız test (30)", "",
           "| Aşama | TP | FP | FN | TN | Bağımsız test: TP/FP/FN/TN | Bağımsız test M1 | Bağımsız test M8 |",
           "|---|---|---|---|---|---|---|---|"]
    for n, m in asamalar.items():
        s, b = satirlar[n], _bagimsiz(m)
        md.append(f"| {ASAMA_ADLARI[n]} | {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | "
                  f"{b['TP']}/{b['FP']}/{b['FN']}/{b['TN']} | {_f(b['M1_FNR'])} | {_f(b['M8_kapsama'])} |")

    md += ["", "## Her aşamada durumu değişen vakalar", ""]
    onceki = None
    for n, m in asamalar.items():
        vk = m.get("vaka_kararlari") or {}
        if onceki is None:
            onceki = vk
            continue
        degisen = [(k, onceki[k], vk[k]) for k in sorted(vk) if k in onceki and onceki[k]["karar"] != vk[k]["karar"]]
        md += [f"### Aşama {n - 1} → {n} ({ASAMA_ADLARI[n]}): {len(degisen)} vaka", ""]
        if degisen:
            md += ["| Vaka | Bölüm | Beklenen | Önce | Sonra | Etki |", "|---|---|---|---|---|---|"]
            for k, a, b in degisen:
                once_dogru, sonra_dogru = a["karar"] == a["beklenen"], b["karar"] == b["beklenen"]
                etki = ("düzeldi" if sonra_dogru and not once_dogru else "bozuldu" if once_dogru and not sonra_dogru
                        else "değişti (ikisi de referanstan farklı)" if not sonra_dogru else "—")
                md.append(f"| {k} | {a['bolum']} | {a['beklenen']} | {a['karar']} | {b['karar']} | {etki} |")
        md.append("")
        onceki = vk

    son_n = max(asamalar)
    son = satirlar[son_n]
    hedef_kesin = int(0.85 * son["n"] + 0.9999)
    acik = max(0, hedef_kesin - son["kesin"])
    sayac, vakalar = kalan_acik(rapor / "kararlar", asamalar[son_n])
    ref_uzman = sum(1 for v in asamalar[son_n]["vaka_kararlari"].values()
                    if v["beklenen"] == "uzman_incelemesi_gerekli")
    md += ["## Hedefe ulaşılamayan metrikler ve kalan boşluk", ""]
    eksikler = [k for k, (yon, h) in {"M1": ("<=", .05), "M2": (">=", .95), "M3": (">=", .95), "M4": (">=", .95),
                                       "M5": (">=", 1.0), "M6": (">=", .90), "M7": (">=", .95),
                                       "M8": (">=", .85)}.items()
                if son[k] is not None and not (son[k] <= h if yon == "<=" else son[k] >= h)]
    md.append(f"Son aşamada hedefi karşılamayan metrik(ler): **{', '.join(eksikler) or 'yok'}**.")
    if "M8" in eksikler:
        md += ["", f"- M8 hedefi (≥ 0,85) {son['n']} vakada en az **{hedef_kesin}** kesin karar ister; şu an "
                   f"**{son['kesin']}**. Kalan boşluk: **{acik} vaka**.",
               f"- Not: referans kararlardan {ref_uzman} tanesi zaten `uzman_incelemesi_gerekli`. Referansla birebir "
               f"uyuşan bir motor bile en fazla {son['n'] - ref_uzman}/{son['n']} = "
               f"{_f((son['n'] - ref_uzman) / son['n'])} kapsamaya ulaşır; yani M8 ≥ 0,85 hedefi bu test kümesinde "
               f"ancak referansın 'uzman' dediği vakalarda da kesin karar vererek tutturulabilir.",
               "", "Kesin karar verilemeyen vakaların öncelikli nedeni (her vaka bir kez sayıldı):", "",
               "| Neden | Vaka | Vakalar |", "|---|---|---|"]
        for neden, n in sayac.most_common():
            md.append(f"| {neden} | {n} | {', '.join(vakalar[neden])} |")
    for k in eksikler:
        if k != "M8":
            md.append(f"- {k}: {_f(son[k])} (bkz. `rapor/degerlendirme_raporu.md` hata analizi).")
    md += ["", "## Adımların katkısı (özet)", "",
           "| Adım | M8 değişimi | Kesin karar değişimi | Not |", "|---|---|---|---|"]
    for n in range(1, son_n + 1):
        if n in satirlar and n - 1 in satirlar:
            a, b = satirlar[n - 1], satirlar[n]
            md.append(f"| {ASAMA_ADLARI[n]} | {_f(a['M8'])} → {_f(b['M8'])} | {a['kesin']} → {b['kesin']} | "
                      f"FN {a['FN']}→{b['FN']}, FP {a['FP']}→{b['FP']} |")
    yol = rapor / "asama_karsilastirma.md"
    yol.write_text("\n".join(md) + "\n", encoding="utf-8")
    _bolum_ekle(rapor, asamalar)
    return yol


def _bolum_ekle(rapor: Path, asamalar: dict) -> None:
    """degerlendirme_raporu.md'ye bağımsız-küme kaynaklı düzeltmeler bölümünü ekler (önce/sonra)."""
    p = rapor / "degerlendirme_raporu.md"
    if not p.exists() or 2 not in asamalar or 3 not in asamalar:
        return
    metin = p.read_text(encoding="utf-8")
    if BOLUM_BASLIGI in metin:
        metin = metin[:metin.index(BOLUM_BASLIGI)].rstrip() + "\n"
    once, sonra = _satir(asamalar[2]), _satir(asamalar[3])
    bo, bs = _bagimsiz(asamalar[2]), _bagimsiz(asamalar[3])
    bolum = [
        "", BOLUM_BASLIGI, "",
        "Bu bölümdeki düzeltmeler **bağımsız test kümesindeki hatalara bakılarak bulunmuştur**. Motor vakaya göre "
        "ayarlanmamış, kaynak mevzuata göre eksik olan bilgi eklenmiştir; ancak bu, bağımsız kümenin "
        "bağımsızlığını zayıflatır. Bu yüzden düzeltme sonrası sayılar **'tam bağımsız değil'** olarak etiketlidir.",
        "",
        "| Vaka (bağımsız test) | Ortaya çıkardığı eksik | Yapılan |", "|---|---|---|",
        "| GF-010 | D5 (siklopentasiloksan) kısıtlaması REACH Ek XVII'den (Tüzük 2018/35, 2024/1328) geliyor; "
        "kozmetik kural kütüphanesinde yok | REACH kozmetik kütüphanesinin kapsamı DIŞINDA bırakıldı; "
        "`definitions/kapsam_disi_mevzuat.json` işareti eklendi (kural değil, koşul/eşik/tarih taşımaz; "
        "Komisyon Ek XVII değişiklik listesinden alıntılı). Motor bu maddeleri görünce AB'de kesin karar vermez "
        "(`kapsam_disi=true`). |",
        "| GF-077 | NaOH kaydının (Ek III s.15a) kapsamı eksik: f sütunundaki \"(d) Other uses as pH adjuster\" "
        "bendi kayıtta yoktu; AB kaydında (a)/(b) sınırları yapılandırılmamıştı | EU/TR-III-15a kapsamı `all`; "
        "EU-III-15a sınırları kendi g sütunundan eklendi (kanıt: `rapor/asama3_yazma_dogrulama.md`). Motor: "
        "sayısal sınırı olmayan ama karar etkili koşul taşıyan bentler (III-15a/15c (c)(d), III-321 (c), "
        "III-381 (q)) 'izinsiz kullanım' sayılmaz, o bentlerin koşulları uygulanır. |",
        "| (REG-2024/1328) | Kütüphanede bu tüzükle gelen kayıt yok | Bu tüzük kozmetik tüzüğünü değil REACH Ek "
        "XVII'yi değiştirir (Komisyon listesi, alıntı yukarıda); GF-010 ile aynı karar: kapsam dışı işaret. |",
        "",
        "| Ölçüm | Düzeltme öncesi (Aşama 2, tam bağımsız) | Düzeltme sonrası (Aşama 3, **tam bağımsız değil**) |",
        "|---|---|---|",
        f"| Tüm vakalar M1 / M2 / M3 / M4 | {_f(once['M1'])} / {_f(once['M2'])} / {_f(once['M3'])} / {_f(once['M4'])} "
        f"| {_f(sonra['M1'])} / {_f(sonra['M2'])} / {_f(sonra['M3'])} / {_f(sonra['M4'])} |",
        f"| Tüm vakalar M8 | {_f(once['M8'])} | {_f(sonra['M8'])} |",
        f"| Tüm vakalar TP/FP/FN/TN | {once['TP']}/{once['FP']}/{once['FN']}/{once['TN']} | "
        f"{sonra['TP']}/{sonra['FP']}/{sonra['FN']}/{sonra['TN']} |",
        f"| Bağımsız test (30) TP/FP/FN/TN | {bo['TP']}/{bo['FP']}/{bo['FN']}/{bo['TN']} | "
        f"{bs['TP']}/{bs['FP']}/{bs['FN']}/{bs['TN']} |",
        f"| Bağımsız test (30) M1 / M8 | {_f(bo['M1_FNR'])} / {_f(bo['M8_kapsama'])} | "
        f"{_f(bs['M1_FNR'])} / {_f(bs['M8_kapsama'])} |",
        "", "Aşamaların tamamı: `rapor/asama_karsilastirma.md`.", ""]
    p.write_text(metin + "\n".join(bolum), encoding="utf-8")


if __name__ == "__main__":
    print(raporla())
