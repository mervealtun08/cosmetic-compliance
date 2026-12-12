"""Kural kütüphanesi envanteri ve şema raporları (görev §2.1).

Üretilen dosyalar (yalnız rapor/ altına yazar; rules/ salt okunur):
  rapor/kural_envanteri.md, rapor/sema_ihlalleri.csv, rapor/sema_veri_farki.md,
  rapor/eslenemeyen_alanlar.md, rapor/eu_tr_farklari.csv
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from kozmetik.dsl.loader import KULLANILAN_YOLLAR
from kozmetik.dsl.schema import sema, sema_cikar, sema_farki
from kozmetik.dsl.validate import dogrula
from kozmetik.kurallar.kutuphane import KLASOR_YETKI, Kutuphane
from kozmetik.yollar import KAYNAKLAR, KURALLAR, RAPOR

KATEGORIK_YOLLAR = [
    "jurisdiction", "annex", "rule_type", "status", "scope.product_types", "scope.excluded_product_types",
    "scope.product_form", "scope.nanomaterial_covered", "scope.nanomaterial_basis", "limits.applies_to",
    "limits.basis", "limits.equivalent_to", "limits.concentration_in", "limits.product_form",
    "requirements.type", "requirements.operator", "requirements.unit", "structuring.limits",
    "structuring.other_conditions", "structuring.label_warnings", "structuring.footnotes",
    "footnotes.kind", "footnotes.effect", "substance.is_group", "substance.form", "substance.matching",
]


def _yollar(obj: Any, onek: str = "") -> list[tuple[str, Any]]:
    """Nesneyi (yol, değer) çiftlerine açar; dizilerin öğeleri aynı yola düşer."""
    out: list[tuple[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            yol = f"{onek}.{k}" if onek else k
            out.append((yol, v))
            out.extend(_yollar(v, yol))
    elif isinstance(obj, list):
        for o in obj:
            if isinstance(o, (dict, list)):
                out.extend(_yollar(o, onek))
    return out


def _tip(v: Any) -> str:
    if v is None:
        return "null"
    return {bool: "boolean", int: "integer", float: "number", str: "string", list: "array",
            dict: "object"}.get(type(v), type(v).__name__)


def _dolu(v: Any) -> bool:
    return v not in (None, "", [], {})


def ham_kayitlar() -> dict[str, list[tuple[Path, dict]]]:
    out: dict[str, list[tuple[Path, dict]]] = {}
    for klasor in KLASOR_YETKI:
        liste = []
        for p in sorted((KURALLAR / klasor).glob("*.json")):
            with open(p, encoding="utf-8") as f:
                liste.append((p, json.load(f)))
        out[klasor] = liste
    return out


def alan_istatistigi(kayitlar: list[dict]) -> dict[str, dict]:
    ist: dict[str, dict] = defaultdict(lambda: {"dolu_kayit": 0, "tipler": Counter(), "ornekler": []})
    for kayit in kayitlar:
        gorulen: set[str] = set()
        for yol, v in _yollar(kayit):
            s = ist[yol]
            s["tipler"][_tip(v)] += 1
            if _dolu(v) and yol not in gorulen:
                s["dolu_kayit"] += 1
                gorulen.add(yol)
            if _dolu(v) and not isinstance(v, (dict, list)) and len(s["ornekler"]) < 3:
                o = str(v)[:60]
                if o not in s["ornekler"]:
                    s["ornekler"].append(o)
            elif isinstance(v, list) and v and not isinstance(v[0], (dict, list)) and len(s["ornekler"]) < 3:
                o = str(v[:3])[:60]
                if o not in s["ornekler"]:
                    s["ornekler"].append(o)
    return ist


def kategorik_degerler(kayitlar: list[dict]) -> dict[str, Counter]:
    out: dict[str, Counter] = {y: Counter() for y in KATEGORIK_YOLLAR}
    for kayit in kayitlar:
        for yol, v in _yollar(kayit):
            if yol in out:
                if isinstance(v, list):
                    for x in v:
                        if not isinstance(x, (dict, list)):
                            out[yol][str(x)] += 1
                elif not isinstance(v, dict):
                    out[yol][str(v)] += 1
    return out


def eu_tr_farklari(kutuphane: Kutuphane) -> list[dict]:
    """TR kaydı ile karşılığı olan AB kaydının (eu_counterpart, yoksa aynı ek/sıra) sınır/koşul farkları."""
    satirlar = []
    ab, tr = kutuphane["AB"], kutuphane["TR"]
    for k in tr.kurallar.values():
        karsi_id = k.ham_kayit.get("eu_counterpart") or f"EU-{k.ek}-{k.sira}"
        a = ab.kurallar.get(karsi_id)
        if a is None:
            satirlar.append({"tr_kural": k.kural_id, "ab_kural": "", "cas": ";".join(k.bilesen.cas[:3]),
                             "fark_turu": "AB karşılığı yok", "tr_deger": "", "ab_deger": ""})
            continue
        if set(k.bilesen.cas) != set(a.bilesen.cas) and k.bilesen.cas and a.bilesen.cas:
            satirlar.append({"tr_kural": k.kural_id, "ab_kural": a.kural_id, "cas": ";".join(k.bilesen.cas[:3]),
                             "fark_turu": "CAS farklı", "tr_deger": ";".join(k.bilesen.cas),
                             "ab_deger": ";".join(a.bilesen.cas)})
        tl = sorted((str(l.limit_degeri), l.hesaplama_bazi, ",".join(l.uygulanir)) for l in k.limitler)
        al = sorted((str(l.limit_degeri), l.hesaplama_bazi, ",".join(l.uygulanir)) for l in a.limitler)
        if tl != al:
            satirlar.append({"tr_kural": k.kural_id, "ab_kural": a.kural_id, "cas": ";".join(k.bilesen.cas[:3]),
                             "fark_turu": "sınır değeri/kapsamı farklı",
                             "tr_deger": " | ".join(" ".join(x) for x in tl),
                             "ab_deger": " | ".join(" ".join(x) for x in al)})
        td = (k.yururluk.baslangic, k.yururluk.gecis.arz_son, k.yururluk.gecis.piyasada_bulundurma_son)
        ad = (a.yururluk.baslangic, a.yururluk.gecis.arz_son, a.yururluk.gecis.piyasada_bulundurma_son)
        if td[1:] != ad[1:]:
            satirlar.append({"tr_kural": k.kural_id, "ab_kural": a.kural_id, "cas": ";".join(k.bilesen.cas[:3]),
                             "fark_turu": "geçiş tarihleri farklı", "tr_deger": str(td), "ab_deger": str(ad)})
        ty = sorted((y.alan, str(y.deger)) for y in k.yasak_kosullari)
        ay = sorted((y.alan, str(y.deger)) for y in a.yasak_kosullari)
        if ty != ay:
            satirlar.append({"tr_kural": k.kural_id, "ab_kural": a.kural_id, "cas": ";".join(k.bilesen.cas[:3]),
                             "fark_turu": "yasak koşulları farklı", "tr_deger": str(ty), "ab_deger": str(ay)})
    tr_karsilik = {k.ham_kayit.get("eu_counterpart") or f"EU-{k.ek}-{k.sira}" for k in tr.kurallar.values()}
    for a in ab.kurallar.values():
        if a.kural_id not in tr_karsilik:
            satirlar.append({"tr_kural": "", "ab_kural": a.kural_id, "cas": ";".join(a.bilesen.cas[:3]),
                             "fark_turu": "TR karşılığı yok", "tr_deger": "", "ab_deger": ""})
    return satirlar


def _tablo(basliklar: list[str], satirlar: list[list[Any]]) -> str:
    def h(x):
        return str(x).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
    out += ["| " + " | ".join(h(c) for c in r) + " |" for r in satirlar]
    return "\n".join(out)


def raporla(kutuphane: Kutuphane, rapor: Path = RAPOR) -> dict[str, Any]:
    rapor.mkdir(parents=True, exist_ok=True)
    ham = ham_kayitlar()
    ozet: dict[str, Any] = {}
    md: list[str] = ["# Kural kütüphanesi envanteri", "",
                     "Otomatik üretildi (`make kural-yukle`). Kaynak: `rules/eu`, `rules/tr` (salt okunur).", ""]

    # --- şema ihlalleri ---
    ihlaller = []
    for klasor, liste in ham.items():
        for p, d in liste:
            ihlaller += dogrula(d, p.relative_to(KURALLAR.parent).as_posix())
    with open(rapor / "sema_ihlalleri.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kural_id", "dosya", "yol", "mesaj", "dogrulama_durumu", "guvenilir"])
        for i in ihlaller:
            k = kutuphane.kural(i.kural_id)
            w.writerow([i.kural_id, i.dosya, i.yol, i.mesaj, k.dogrulama_durumu if k else "bilinmiyor", "hayir"])

    for klasor, liste in ham.items():
        yetki = KLASOR_YETKI[klasor]
        kayitlar = [d for _, d in liste]
        ist = alan_istatistigi(kayitlar)
        kat = kategorik_degerler(kayitlar)
        idler = Counter(d.get("rule_id") for d in kayitlar)
        cift = [i for i, n in idler.items() if n > 1]
        ek_sira = Counter((d.get("annex"), d.get("entry")) for d in kayitlar)
        cift_ek = [f"{a}-{e}" for (a, e), n in ek_sira.items() if n > 1]
        ek_dagilim = Counter(d.get("annex") for d in kayitlar)
        yk = kutuphane[yetki]
        cas_ekleri: dict[str, set] = defaultdict(set)
        for k in yk.kurallar.values():
            for c in k.bilesen.cas:
                cas_ekleri[c].add(k.ek)
        coklu_ek = {c: e for c, e in cas_ekleri.items() if len(e) > 1}
        capraz = sum(1 for k in yk.kurallar.values() if k.capraz_atif)
        guvenilir = sum(1 for k in yk.kurallar.values() if k.guvenilir)
        ozet[yetki] = {"dosya": len(liste), "kayit": len(kayitlar), "guvenilir": guvenilir,
                       "kisit_tipleri": dict(Counter(k.kisit_tip for k in yk.kurallar.values()))}

        md += [f"## {yetki} kütüphanesi (`rules/{klasor}`)", "",
               f"- Dosya sayısı: **{len(liste)}**, toplam kayıt: **{len(kayitlar)}** "
               f"(her dosya tek kayıt; dosya başına kayıt dağılımı: 1 → {len(liste)} dosya)",
               f"- Ek dağılımı: " + ", ".join(f"Ek {a}: {n}" for a, n in sorted(ek_dagilim.items())),
               f"- Kimlik alanı: `rule_id` (biçim `{yetki == 'AB' and 'EU' or 'TR'}-<ek>-<sıra>`); "
               f"yinelenen kimlik: {len(cift)} {cift[:5] if cift else ''}; yinelenen (ek, sıra): {len(cift_ek)}",
               "- Ek/sıra bilgisi: `annex` (\"II\"…\"VI\", metin) + `entry` (\"29\", \"12a\" — metin). "
               "Test kümesi `ANNEX-V-29` notasyonu bu iki alandan kurulur.",
               "- Sınır değeri: `limits[].max_percent` (sayı, birim daima %), `limits[].basis` "
               "(as_is/as_acid/as_equivalent/retinol_equivalent), ham metin `limits[].source_text` "
               "(ör. \"2,5 % (acid)\"); grup toplamları `requirements[type=group_total_max].value`.",
               f"- Koşulların yapılandırılma durumu (`structuring.*`): bkz. aşağıdaki değer kümeleri; "
               f"serbest metin kalan koşul içeren kayıt (partial/none/unparsed): "
               f"{sum(1 for d in kayitlar if any(v in ('partial', 'none') for v in (d.get('structuring') or {}).values() if isinstance(v, str)) or (d.get('structuring') or {}).get('unparsed'))}",
               f"- Çapraz atıf taşıyan kayıt: {capraz}; aynı CAS'ın birden çok ekte geçtiği madde: {len(coklu_ek)} "
               f"(ör. {', '.join(f'{c}→{sorted(e)}' for c, e in list(coklu_ek.items())[:4])})",
               f"- Doğrulama durumu: {dict(Counter(d.get('status') for d in kayitlar))} → kanonik "
               f"`uzman_onayli` kayıt: **{guvenilir}** (güvenilirlik kapısından geçebilen kural sayısı)",
               "", "### Alanlar (iç içe yollar nokta ile)", ""]
        satirlar = []
        for yol in sorted(ist):
            s = ist[yol]
            satirlar.append([f"`{yol}`", s["dolu_kayit"], ", ".join(f"{t}:{n}" for t, n in s["tipler"].most_common()),
                             "; ".join(s["ornekler"])])
        md += [_tablo(["yol", "dolu kayıt", "tipler (öğe sayısı)", "örnek değerler"], satirlar), "",
               "### Kategorik alanların değer kümeleri", ""]
        for yol, c in kat.items():
            if c:
                md.append(f"- `{yol}`: " + ", ".join(f"{v} ({n})" for v, n in c.most_common(40)))
        md.append("")

    # --- sources/*.json ---
    md += ["## `sources/` yapılandırılmış veri", ""]
    for p in sorted(KAYNAKLAR.glob("*.json")):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, list) and d and isinstance(d[0], dict):
            alanlar = sorted({k for x in d for k in x})
            md.append(f"- `{p.name}`: {len(d)} kayıt; alanlar: {', '.join(alanlar)}")
            if "applies_from" in alanlar:
                md.append(f"  - değişiklik tüzüklerinin yürürlük tarihleri; `per_entry` dolu kayıt: "
                          f"{sum(1 for x in d if x.get('per_entry'))}")
        else:
            md.append(f"- `{p.name}`: {type(d).__name__}")
    md += ["", "Not: Kütüphane kayıtları yalnız GÜNCEL metni ve geçiş tarihlerini (`dates.*`) taşır; "
               "bir değişiklikten ÖNCEKİ sınır değeri hiçbir kayıtta yok. Bu nedenle geçiş dönemindeki "
               "ihlaller kesinleştirilemez (bkz. kapsam_raporu.md madde 8).", ""]
    (rapor / "kural_envanteri.md").write_text("\n".join(md), encoding="utf-8")

    # --- şema-veri farkı ---
    tum = [d for liste in ham.values() for _, d in liste]
    cikarilan = sema_cikar(tum)
    farklar = sema_farki(sema(), cikarilan)
    (rapor / "cikarilan_sema.json").write_text(json.dumps(cikarilan, ensure_ascii=False, indent=1), encoding="utf-8")
    smd = ["# Şema ↔ veri farkı", "",
           "Projede `schema/rule.schema.json` (Draft 2020-12, v1.9) mevcut; şema yeniden tanımlanmadı, "
           "`kozmetik.dsl.schema` onu yükler. Gerçek dosyalardan ayrıca bir şema çıkarıldı "
           "(`rapor/cikarilan_sema.json`) ve karşılaştırıldı.", "",
           f"- Şemaya karşı doğrulanan kayıt: {len(tum)}; ihlal: **{len(ihlaller)}** (`rapor/sema_ihlalleri.csv`)", ""]
    smd += [f"- {x}" for x in farklar] or ["- Fark yok: veride görülen her alan şemada tanımlı."]
    (rapor / "sema_veri_farki.md").write_text("\n".join(smd) + "\n", encoding="utf-8")

    # --- eşlenemeyen alanlar ---
    tum_yollar: Counter = Counter()
    for d in tum:
        for yol in {y for y, _ in _yollar(d)}:
            tum_yollar[yol] += 1
    eslenmeyen = sorted((y, n) for y, n in tum_yollar.items() if y not in KULLANILAN_YOLLAR
                        and not any(y.startswith(u + ".") for u in ("raw_columns", "structuring.unparsed")))
    emd = ["# Kanonik modelde karşılığı olmayan alanlar", "",
           "Bu alanlar kanonik `KuralKaydi` alanlarına eşlenmedi; bilgi kaybı yok — her kaydın orijinali "
           "`KuralKaydi.ham_kayit` içinde saklanır ve karar paketindeki `mevzuat_atfi.alinti` `source.verbatim`'dan gelir.", "",
           _tablo(["JSON yolu", "geçtiği kayıt"], [[f"`{y}`", n] for y, n in eslenmeyen])]
    (rapor / "eslenemeyen_alanlar.md").write_text("\n".join(emd) + "\n", encoding="utf-8")

    # --- EU-TR farkları ---
    farklar_eu_tr = eu_tr_farklari(kutuphane)
    with open(rapor / "eu_tr_farklari.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["tr_kural", "ab_kural", "cas", "fark_turu", "tr_deger", "ab_deger"])
        w.writeheader()
        w.writerows(farklar_eu_tr)
    ozet["sema_ihlali"] = len(ihlaller)
    ozet["eu_tr_fark"] = dict(Counter(r["fark_turu"] for r in farklar_eu_tr))
    ozet["eslenemeyen_alan"] = len(eslenmeyen)
    return ozet
