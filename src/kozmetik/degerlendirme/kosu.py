"""İP5 değerlendirme koşusu: 200 vaka -> metrikler + raporlar.

Akış (sızıntısız):
  1. MANIFEST ile bütünlük doğrulaması (bozuksa DUR).
  2. Motor 200 vakayı indeksi GÖRMEDEN değerlendirir; paketler rapor/kararlar/ altına yazılır.
  3. M5: aynı girdi + aynı kural sürümü + aynı tarihle 5 tekrar, paket özetleri karşılaştırılır.
  4. Ancak bundan SONRA indeks açılır; M1–M4, M8 hesaplanır (bölüm/küme/köken/kategori kırılımı).
  5. M6/M7: atıf doğrulayıcı ölçümü (bozma üreteci).
  6. Yalnız-LLM temel yaklaşım (LLM erişilebilirse) + McNemar.
  7. Duyarlılık analizi (kapı 'dogrulama_haric'): AYRI raporlanır, ana sonuç değildir.
"""
from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from kozmetik.degerlendirme import bozma, metrikler
from kozmetik.degerlendirme.indeks import INDEKS_DOSYASI, butunluk_dogrula
from kozmetik.degerlendirme.istatistik import mcnemar
from kozmetik.girdi.excel_okuyucu import oku as vaka_oku
from kozmetik.kurallar.kutuphane import varsayilan
from kozmetik.motor.karar import degerlendir
from kozmetik.surum import kod_surumu, kural_surumu
from kozmetik.yollar import RAPOR, VAKALAR

TEKRAR = 5


def _ozet(paket: dict) -> str:
    return hashlib.sha256(json.dumps(paket, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def motor_kosusu(vakalar: list[Path], kapi: str = "tam") -> dict[str, dict]:
    kutuphane = varsayilan()
    paketler = {}
    for p in vakalar:
        paketler[p.stem] = degerlendir(vaka_oku(p), kutuphane, kapi=kapi, vaka_dosyasi=p)
    return paketler


def tekrarlanabilirlik(vakalar: list[Path], ilk: dict[str, dict], tekrar: int = TEKRAR) -> dict:
    kutuphane = varsayilan()
    eslesen = karsilastirilan = 0
    farkli = []
    for _ in range(tekrar - 1):
        for p in vakalar:
            paket = degerlendir(vaka_oku(p), kutuphane, vaka_dosyasi=p)
            karsilastirilan += 1
            if _ozet(paket) == _ozet(ilk[p.stem]) and paket["karar"] == ilk[p.stem]["karar"]:
                eslesen += 1
            else:
                farkli.append(p.stem)
    return {"tekrar": tekrar, "karsilastirilan": karsilastirilan, "eslesen": eslesen,
            "M5": None if not karsilastirilan else eslesen / karsilastirilan, "farkli_vakalar": sorted(set(farkli))}


def _satirlar(paketler, indeks, filtre=lambda b: True):
    return [metrikler.Satir(k, indeks[k].beklenen_karar, p["karar"])
            for k, p in sorted(paketler.items()) if k in indeks and filtre(indeks[k])]


def _kirilimlar(paketler, indeks) -> dict:
    gruplar = {
        "tum_vakalar": lambda b: True,
        "cekirdek_100": lambda b: b.kume == "cekirdek",
        "cekirdek_gelistirme_70": lambda b: b.bolum == "gelistirme",
        "cekirdek_bagimsiz_test_30": lambda b: b.bolum == "bagimsiz_test",
        "ek_kume_100": lambda b: b.kume == "ek",
        "gercek": lambda b: b.koken == "gercek",
        "sentetik": lambda b: b.koken == "sentetik",
    }
    out = {ad: metrikler.siniflandirma(_satirlar(paketler, indeks, f)) for ad, f in gruplar.items()}
    kat = defaultdict(list)
    for k, p in paketler.items():
        if k in indeks:
            kat[indeks[k].kategori.split("-")[0]].append(metrikler.Satir(k, indeks[k].beklenen_karar, p["karar"]))
    out["kategori"] = {h: metrikler.siniflandirma(s) for h, s in sorted(kat.items())}
    return out


def _yaz_karisiklik(yol: Path, satirlar) -> None:
    km = metrikler.karisiklik(satirlar)
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["beklenen \\ motor"] + list(metrikler.KARARLAR) + ["toplam"])
        for b in metrikler.KARARLAR:
            satir = [km[(b, t)] for t in metrikler.KARARLAR]
            w.writerow([b] + satir + [sum(satir)])
        w.writerow(["toplam"] + [sum(km[(b, t)] for b in metrikler.KARARLAR) for t in metrikler.KARARLAR]
                   + [len(satirlar)])


def _baseline(vakalar: list[Path], paketler, indeks) -> dict:
    from kozmetik.degerlendirme import baseline_llm
    ok, bilgi = baseline_llm.kullanilabilir()
    if not ok:
        return {"calistirildi": False, "neden": bilgi}
    sonuc = {}
    for p in vakalar:
        k, _ = baseline_llm.karar_ver(vaka_oku(p))
        sonuc[p.stem] = k or "uzman_incelemesi_gerekli"
    test = [k for k in sonuc if k in indeks and indeks[k].bolum == "bagimsiz_test"]
    hepsi = [k for k in sonuc if k in indeks]
    out = {"calistirildi": True, "model": bilgi, "kararlar": sonuc}
    for ad, kume in (("bagimsiz_test_30", test), ("tum_vakalar", hepsi)):
        llm_s = [metrikler.Satir(k, indeks[k].beklenen_karar, sonuc[k]) for k in kume]
        out[ad] = metrikler.siniflandirma(llm_s)
        b = c = 0
        for k in kume:
            beklenen = indeks[k].beklenen_karar
            hd, ld = paketler[k]["karar"] == beklenen, sonuc[k] == beklenen
            b += int(hd and not ld)
            c += int(ld and not hd)
        out[ad]["mcnemar_hibrit_vs_llm"] = mcnemar(b, c)
    return out


def _f(x, n=3):
    return "tanımsız" if x is None else (f"{x:.{n}f}" if isinstance(x, float) else str(x))


def _ga(x):
    return "" if not x else f" (%95 GA {x[0]:.3f}–{x[1]:.3f})"


def _rapor_md(m: dict, kunye: dict) -> str:
    ana = m["ana"]["tum_vakalar"]
    out = ["# Değerlendirme raporu (İP5)", "",
           f"Koşu: {kunye['baslangic']} · kural sürümü `{kunye['kural_surumu']}` · kod `{kunye['kod_surumu']}`", "",
           "> **Doğrulama tanımı.** Ana sonuçlar güvenilirlik kapısıyla (`tam`) üretilmiştir. Kapıdan geçen "
           "kural: `verification.status` ∈ {`otomatik_dogrulandi`, `uzman_onayli`}. `otomatik_dogrulandi`, beş "
           "otomatik alan/tutarlılık ölçütünün (şema, kaynak, kısıt tipi, kapsam, AB–TR tutarlılığı) hepsini "
           "geçmiş kuraldır; başvuru formu s.12 otomatik kontrolleri doğrulama sürecinin parçası saydığı için "
           "kesin kararda kullanılır (KARARLAR K-31). Bu koşuda statü dağılımı: "
           f"{kunye.get('dogrulama_statusu')}. **Hiçbir kural uzman onaylı değildir**; sonuçlar 'otomatik "
           "doğrulanmış kütüphane' ile elde edilmiştir. Hipotezi desteklemeyen sonuçlar olduğu gibi "
           "raporlanmıştır; eşik oynatılmamıştır.", "",
           "## Tablo 3 — sekiz metrik (tüm 200 vaka, kapı: tam)", "",
           "| No | Metrik | Değer | Hedef | Durum |", "|---|---|---|---|---|"]
    satirlar = [
        ("M1", "Yanlış negatif oranı FN/(TP+FN)", ana["M1_FNR"], "≤ 0,05", _ga(ana["M1_GA95"])),
        ("M2", "Kesinlik TP/(TP+FP)", ana["M2_kesinlik"], "≥ 0,95", _ga(ana["M2_GA95"])),
        ("M3", "Duyarlılık TP/(TP+FN)", ana["M3_duyarlilik"], "≥ 0,95", _ga(ana["M3_GA95"])),
        ("M4", "F1", ana["M4_F1"], "≥ 0,95", ""),
        ("M5", "Karar tekrarlanabilirliği", m["M5"]["M5"], "1,00",
         f" ({m['M5']['eslesen']}/{m['M5']['karsilastirilan']})"),
        ("M6", "Doğru atıf oranı", m["M6_M7"]["M6_dogru_atif_orani"], "≥ 0,90",
         f" ({m['M6_M7']['M6_pay_payda'][0]}/{m['M6_M7']['M6_pay_payda'][1]})"),
        ("M7", "Hatalı atıf tespit oranı", m["M6_M7"]["M7_hatali_atif_tespit_orani"], "≥ 0,95",
         f" ({m['M6_M7']['M7_pay_payda'][0]}/{m['M6_M7']['M7_pay_payda'][1]})"),
        ("M8", "Otomatik karar kapsaması", ana["M8_kapsama"], "≥ 0,85", _ga(ana["M8_GA95"])),
    ]
    for no, ad, v, h, ek in satirlar:
        out.append(f"| {no} | {ad} | {_f(v)}{ek} | {h} | {metrikler.hedef_durumu(no, v)} |")
    out += ["", f"M1–M4 paydası: referansı güvenli (uygun/uygun_degil) ve motorun kesin karar verdiği "
                f"{ana['n_m1_m4_degerlendirilen']} vaka (TP={ana['TP']}, FP={ana['FP']}, FN={ana['FN']}, "
                f"TN={ana['TN']}). Referansı güvenli olup motorun çekimser kaldığı vaka: "
                f"{ana['cekimser_referansi_guvenli']}. Referansı 'uzman' olup motorun kesin karar verdiği vaka: "
                f"{ana['referans_uzman_iken_kesin_karar']}.", "",
            "## Kırılımlar (kapı: tam)", "",
            "| Küme | n | kesin | TP | FP | FN | TN | M1 | M2 | M3 | M8 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for ad, s in m["ana"].items():
        if ad == "kategori":
            continue
        out.append(f"| {ad} | {s['n_toplam']} | {s['TP'] + s['FP'] + s['FN'] + s['TN'] + (s['referans_uzman_iken_kesin_karar'])} "
                   f"| {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | {_f(s['M1_FNR'])} | {_f(s['M2_kesinlik'])} "
                   f"| {_f(s['M3_duyarlilik'])} | {_f(s['M8_kapsama'])} |")
    out += ["", "Gerçek (tedarikçi rehberi) ve sentetik vakalar yukarıda ayrı satırlardadır. Ek küme (100) "
                "70/30 bölmeye dahil değildir ve ayrı raporlanmıştır.", "",
            "### Kategori (A–J) kırılımı", "",
            "| Kategori | n | TP | FP | FN | TN | çekimser (ref. güvenli) | M8 |", "|---|---|---|---|---|---|---|---|"]
    for h, s in m["ana"]["kategori"].items():
        out.append(f"| {h} | {s['n_toplam']} | {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | "
                   f"{s['cekimser_referansi_guvenli']} | {_f(s['M8_kapsama'])} |")
    d = m["duyarlilik"]["tum_vakalar"]
    dt = m["duyarlilik"]["cekirdek_bagimsiz_test_30"]
    out += ["", "## Duyarlılık analizi — yalnız 'taslak' durumu yok sayılırsa (ana sonuç DEĞİLDİR)", "",
            "Kapı modu `dogrulama_haric`: kuralların uzman onayı tamamlanmış varsayılır; serbest metin kalan, "
            "kapsamı eşlenemeyen veya şema dışı kurallar yine kesin 'uygun' üretemez. Bu analiz motor "
            "MANTIĞININ doğruluğunu gösterir; başvuru formunun hükmü gereği kesin karar olarak kullanılamaz.", "",
            "| Küme | n | TP | FP | FN | TN | M1 | M2 | M3 | M4 | M8 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for ad in ("tum_vakalar", "cekirdek_gelistirme_70", "cekirdek_bagimsiz_test_30", "ek_kume_100", "gercek", "sentetik"):
        s = m["duyarlilik"][ad]
        out.append(f"| {ad} | {s['n_toplam']} | {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | {_f(s['M1_FNR'])} | "
                   f"{_f(s['M2_kesinlik'])} | {_f(s['M3_duyarlilik'])} | {_f(s['M4_F1'])} | {_f(s['M8_kapsama'])} |")
    out += ["", f"Bağımsız test (30) duyarlılık sonucu: M1={_f(dt['M1_FNR'])}, M8={_f(dt['M8_kapsama'])}; "
                f"tüm vakalar: M1={_f(d['M1_FNR'])}, M8={_f(d['M8_kapsama'])}.", "",
            "## Hata analizi — kesin ama referansla uyuşmayan kararlar", ""]
    for ad, liste in (("kapı: tam", m["hatalar"]["ana"]), ("duyarlılık", m["hatalar"]["duyarlilik"])):
        out.append(f"**{ad}:** " + ("yok" if not liste else ""))
        for h in liste:
            out.append(f"- {h['vaka']} [{h['kategori']}, {h['bolum']}] beklenen `{h['beklenen']}`, motor "
                       f"`{h['tahmin']}` — {h['motor_gerekcesi'][:240]}")
        out.append("")
    b = m["baseline"]
    out += ["## Yalnız-LLM temel yaklaşım ve McNemar", ""]
    if not b.get("calistirildi"):
        out.append(f"Çalıştırılmadı: {b.get('neden')}. Sonuç uydurulmadı; LLM erişilebilir olduğunda "
                   f"`make degerlendir` yeniden çalıştırılmalı.")
    else:
        for ad in ("bagimsiz_test_30", "tum_vakalar"):
            s = b[ad]
            mc = s["mcnemar_hibrit_vs_llm"]
            out.append(f"- {ad}: LLM M1={_f(s['M1_FNR'])}, M2={_f(s['M2_kesinlik'])}, M8={_f(s['M8_kapsama'])}; "
                       f"McNemar b={mc['b']}, c={mc['c']}, p={_f(mc['p'], 4)} ({mc['not']})")
    out += ["", "## Test kümesiyle ilgili bulgular", ""] + [f"- {x}" for x in m["test_kumesi_bulgulari"]]
    return "\n".join(out) + "\n"


def kos(vaka_klasoru: Path = VAKALAR, rapor: Path = RAPOR, tekrar: int = TEKRAR, llm: bool = True) -> dict:
    rapor.mkdir(parents=True, exist_ok=True)
    baslangic = datetime.now().isoformat(timespec="seconds")
    t0 = time.time()
    hatalar = butunluk_dogrula()
    if hatalar:
        raise SystemExit("Test kümesi bütünlük doğrulaması başarısız; değerlendirme yapılmadı:\n" + "\n".join(hatalar[:20]))
    vakalar = sorted(vaka_klasoru.glob("GF-*.xlsx"))

    # 2) motor — indeks henüz açılmadı
    paketler = motor_kosusu(vakalar, "tam")
    (rapor / "kararlar").mkdir(exist_ok=True)
    for k, p in paketler.items():
        (rapor / "kararlar" / f"{k}.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    duyarlilik = motor_kosusu(vakalar, "dogrulama_haric")
    m5 = tekrarlanabilirlik(vakalar, paketler, tekrar)

    # 4) indeks ancak şimdi açılır
    from kozmetik.degerlendirme.indeks import oku as indeks_oku
    indeks = indeks_oku()
    ana = _kirilimlar(paketler, indeks)
    duy = _kirilimlar(duyarlilik, indeks)

    def hatali(pk):
        out = []
        for k, p in sorted(pk.items()):
            b = indeks.get(k)
            if b and p["karar"] in metrikler.KESIN and b.beklenen_karar in metrikler.KESIN and p["karar"] != b.beklenen_karar:
                g = "; ".join(x for y in p["karar_gerekcesi"].values() for x in y[:2])
                out.append({"vaka": k, "kategori": b.kategori, "bolum": b.bolum, "beklenen": b.beklenen_karar,
                            "tahmin": p["karar"], "motor_gerekcesi": g})
        return out

    kutuphane = varsayilan()
    m67 = bozma.olc(paketler, kutuphane)
    baseline = _baseline(vakalar, paketler, indeks) if llm else {"calistirildi": False, "neden": "--llm-yok"}
    tum = _satirlar(paketler, indeks)
    _yaz_karisiklik(rapor / "karisiklik_matrisi.csv", tum)
    _yaz_karisiklik(rapor / "karisiklik_matrisi_duyarlilik.csv", _satirlar(duyarlilik, indeks))

    bulgular = [
        "Vaka dosyalarındaki 'KAYNAK:' / 'NOT:' / 'TEST KATEGORISI:' / 'BEKLENEN KARAR:' satırları "
        "(100 dosyada 292 satır; GF-168 ve GF-197'de beklenen karar açıkça yazıyordu) 2026-12-12'de "
        "temizlendi, MANIFEST yeniden üretildi. Motor bu satırları zaten okumuyordu; metrikler temizlik "
        "öncesiyle birebir aynı (KARARLAR K-39, tests/motor/test_sizinti.py).",
        "GF-011 gerekçesi Benzophenone-3 için 'yüz %2,2 / vücut %6,0' diyor; kütüphane (EU-VI-4, TR-VI-4) ve "
        "Tüzük 2022/1176 'yüz/el/dudak %6,0 / vücut %2,2' diyor. Motor kütüphaneyi esas alır.",
        "Bazı 'Gercek' vakalarda koruyucu karışımlar 'beyan_edilmemis' bileşimle verilmiş; görev §2.4 gereği "
        "en kötü durum (beyan edilmeyen payın tamamı) uygulandığından bu vakalar uzman incelemesine düşer.",
    ]
    vaka_kararlari = {k: {"karar": p["karar"], "yetki": p["yetki_alani_sonuclari"],
                          "beklenen": indeks[k].beklenen_karar if k in indeks else None,
                          "bolum": indeks[k].bolum if k in indeks else None}
                      for k, p in sorted(paketler.items())}
    m = {"ana": ana, "duyarlilik": duy, "M5": m5, "M6_M7": m67, "baseline": baseline,
         "vaka_kararlari": vaka_kararlari,
         "hatalar": {"ana": hatali(paketler), "duyarlilik": hatali(duyarlilik)},
         "test_kumesi_bulgulari": bulgular}
    kunye = {
        "baslangic": baslangic, "sure_sn": round(time.time() - t0, 1),
        "kural_surumu": kural_surumu(), "kod_surumu": kod_surumu(),
        "test_kumesi": {"indeks": INDEKS_DOSYASI.name,
                        "indeks_sha256": hashlib.sha256(INDEKS_DOSYASI.read_bytes()).hexdigest(),
                        "vaka_sayisi": len(vakalar), "butunluk": "MANIFEST_SHA256.csv ile doğrulandı (0 hata)",
                        "bolme": "çekirdek 100 = 70 geliştirme + 30 bağımsız test (kural bazlı, indeksten); ek küme 100 bölme dışı",
                        "duzeltmeler": [
                            "2026-12-12 sızıntı temizliği: vaka dosyalarındaki KAYNAK:/NOT:/TEST KATEGORISI:/"
                            "BEKLENEN KARAR: satırları boşaltıldı (100 dosya, 292 satır); metrikler değişmedi (K-39).",
                            "2026-12-12 indeks belge düzeltmesi: Cekirdek_100 'Ilgili Mevzuat / Kural ID' sütununda beş "
                            "kural numarası kaynak metinle karşılaştırılarak düzeltildi (VI-8->VI-21, III-378->III-375, "
                            "II-1727->II-1730, II-1730->II-1731, II-1595->II-1386). Dördü AB konsolide metninden "
                            "(CELEX 02009R1223-20260518) birebir doğrulandı; Quaternium-15 (II-1386) kural "
                            "kütüphanesinden alındı, kaynak metinden ayrıca doğrulanmadı. Beklenen kararlar ve "
                            "metrikler değişmedi (K-40).",
                            "2026-12-14 indeks gerekçe düzeltmesi: GF-072, GF-124, GF-142'nin referans gerekçesi "
                            "formüldeki bileşenlerle örtüşmüyordu; kural kimlikleri ve gerekçeler kaynak kütüphaneden "
                            "doğrulanarak düzeltildi. Beklenen kararlar (uygun) ve metrikler değişmedi (K-41)."]},
        "kural_kutuphanesi_turlari": [
            "2026-12-14 kural kütüphanesi kapanış turu (şema v2.4, KARARLAR K-42, rapor/kapanis_turu.md): Ek II adındaki "
            "kullanım amacı/istisna koşulları, sayısal sınırı olmayan alt bentler (no_maximum), structuring.scope, "
            "korunan pilotlara mekanik structuring, safsızlık eşiği tabanı, provenance. Kural dosyaları değiştiği için "
            "metrikler değişti; bu turdan sonraki sonuçlar 'kapanış turu sonrası' olarak etiketlidir. Motor ayarı "
            "için bağımsız test (30) ve ek küme (100) kullanılmadı."],
        "ayar_kullanimi": "Motor ayarı yalnız çekirdek-geliştirme (70) vakalarındaki hatalara bakılarak yapıldı; "
                          "bağımsız test (30) ve ek küme (100) ayarda kullanılmadı.",
        "degerlendirme_tarihleri": sorted({p["surumler"]["degerlendirme_tarihi"] for p in paketler.values()
                                           if p["surumler"]["degerlendirme_tarihi"]}),
        "rastgele_tohum": bozma.TOHUM,
        "tekrar_sayisi_M5": tekrar,
        "guvenilirlik_kapisi": "tam (ana sonuç); dogrulama_haric (yalnız duyarlılık analizi)",
        "llm": baseline.get("model") if baseline.get("calistirildi") else f"kullanılmadı ({baseline.get('neden')})",
        "ortam": {"python": sys.version.split()[0], "platform": platform.platform(), "makine": platform.machine()},
    }
    ozet = {
        "kapi": "tam",
        "M1_FNR": ana["tum_vakalar"]["M1_FNR"], "M2_kesinlik": ana["tum_vakalar"]["M2_kesinlik"],
        "M3_duyarlilik": ana["tum_vakalar"]["M3_duyarlilik"], "M4_F1": ana["tum_vakalar"]["M4_F1"],
        "M5": m5["M5"], "M6": m67["M6_dogru_atif_orani"], "M7": m67["M7_hatali_atif_tespit_orani"],
        "M8_kapsama": ana["tum_vakalar"]["M8_kapsama"],
    }
    from kozmetik.degerlendirme import statu_rapor
    statu = statu_rapor.dogrulama_statusu_raporu(kutuphane, rapor)
    statu["uzman_listesi_kural"] = statu_rapor.uzman_inceleme_listesi(kutuphane, rapor / "kararlar", rapor)
    kunye["dogrulama_statusu"] = statu["toplam"]
    kunye["dogrulama_tanimi"] = ("Kapıdan geçen kural = verification.status ∈ {otomatik_dogrulandi, uzman_onayli}. "
                                 "otomatik_dogrulandi: beş otomatik alan/tutarlılık ölçütünün hepsi sağlandı "
                                 "(başvuru formu s.12; KARARLAR K-31). uzman_onayli: insan onayı (bu koşuda 0).")
    m["dogrulama_statusu"] = statu
    (rapor / "metrikler.json").write_text(json.dumps({"ozet": ozet, **m}, ensure_ascii=False, indent=1, default=str),
                                          encoding="utf-8")
    (rapor / "kosu_kunyesi.json").write_text(json.dumps(kunye, ensure_ascii=False, indent=1), encoding="utf-8")
    (rapor / "degerlendirme_raporu.md").write_text(_rapor_md(m, kunye), encoding="utf-8")
    return {"ozet": ozet, "kunye": kunye}
