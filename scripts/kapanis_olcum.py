"""Kapanış turu ölçümleri: her görevin "öncesi/sonrası" sayısı AYNI tanımla, verilen rules klasöründe ölçülür.

Kullanım: py scripts/kapanis_olcum.py [--rules rules] [--json çıktı.json] [--ayrinti G11]
Tanımlar her ölçüt fonksiyonunun belgesinde; rapor/kapanis_turu.md bu tanımları aynen kullanır.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "scripts"))


def yukle(rules: Path) -> dict[str, dict]:
    return {json.loads(p.read_bytes())["rule_id"]: json.loads(p.read_bytes()) for p in sorted(rules.glob("*/*.json"))}


# ------------------------------------------------------------------ G1.1
def g11(kayitlar: dict) -> dict:
    """Ek II adında kullanım/istisna koşulu (tetikleyici: when used / except / exception / other than / excluding /
    kullanıldığında / hariç / haricindeki / dışında / istisna olmak üzere / provided / shall / koşuluyla / olmalıdır).
    Ürün tipine çevrilip scope'a yazılmış "when used / kullanıldığında" (scope != all) sayılmaz.
    Yansımamış = requirements yok VE structuring.unparsed yok (koşul hiçbir alanda görünmüyor)."""
    import enrich_conditions as EC
    sinif, yansimamis, yap, isaret, ornek = Counter(), [], [], [], {}
    for rid, d in kayitlar.items():
        if d["annex"] != "II":
            continue
        ad = d["substance"].get("name") or ""
        scoped = (d.get("scope") or {}).get("product_types") not in (["all"], None)
        tet = [t.group(0).lower() for t in EC.ANNEX_II_TRIGGER.finditer(ad)
               if not (scoped and EC.ANNEX_II_SCOPE_TRIGGER.fullmatch(t.group(0)))]
        if not tet:
            continue
        if re.search(r"fragrance ingredient|koku bileşeni", ad, re.I):
            k = "koku"
        elif re.search(r"refining history|rafine edilme", ad, re.I) and not re.search(
                r"\bwith the exception of\b|\bexcept (?!if the full)|hariç(?!.*rafine)", ad, re.I):
            continue  # D1 rafinasyon geçmişi istisnası (önceki turda yapılandırıldı; bu ölçütün konusu değil)
        elif any(t in ("when used", "kullanıldığında") for t in tet) and not any(
                t in ("except", "exception", "hariç", "dışında", "istisna olmak üzere") for t in tet):
            k = "kullanildiginda"
        else:
            k = "istisna"
        sinif[k] += 1
        st = d.get("structuring") or {}
        if not d.get("requirements") and not st.get("unparsed"):
            yansimamis.append(rid)
        elif st.get("other_conditions") == "complete":
            yap.append(rid)
        else:
            isaret.append(rid)
    return {"kosullu": dict(sinif), "kosullu_toplam": sum(sinif.values()), "yansimamis": len(yansimamis),
            "yapilandirilan": len(yap), "isaretlenen": len(isaret), "_yansimamis": sorted(yansimamis),
            "_isaretlenen": sorted(isaret)}


# ------------------------------------------------------------------ G1.2
def g12(kayitlar: dict) -> dict:
    """Ek III-VI: f sütununda (raw_columns.product_type_body_parts) etiketli alt bent var ama limits[]'te o bendin
    (üst bent harfiyle) karşılığı yok. complete_ama_eksik: bunlardan structuring.limits == complete olanlar."""
    from subparts import split_subparts, base_label
    eksik, complete = [], []
    for rid, d in kayitlar.items():
        if d["annex"] == "II":
            continue
        F = {base_label(x) for labels, _ in split_subparts((d.get("raw_columns") or {}).get("product_type_body_parts", ""))
             for x in labels}
        if not F:
            continue
        L = {base_label(l["subpart"]) for l in d.get("limits") or [] if l.get("subpart")}
        if not L and d.get("limits"):
            # elle modellenmis (etiketsiz) sinirlar (korunan pilot EU-III-376): bendin g degeri sinirlarda varsa karsilik var
            vals = {l.get("max_percent") for l in d["limits"]}
            for labels, seg in split_subparts((d.get("raw_columns") or {}).get("max_concentration", "")):
                m = re.search(r"(\d+(?:[.,]\d+)?)\s*%|%\s*(\d+(?:[.,]\d+)?)", seg)
                if labels and m and float((m.group(1) or m.group(2)).replace(",", ".")) in vals:
                    L |= {base_label(x) for x in labels}
        if F - L:
            eksik.append(rid)
            if (d.get("structuring") or {}).get("limits") == "complete":
                complete.append(rid)
    return {"f_bent_limits_yok": len(eksik), "complete_ama_eksik": len(complete), "_eksik": sorted(eksik),
            "_complete_ama_eksik": sorted(complete)}


# ------------------------------------------------------------------ G2.1
def g21(kayitlar: dict) -> dict:
    """scope.product_types ya da limits[].applies_to içinde unmapped_scope olan kayıtlar; taslak_olmayan: bunlardan
    verification.status != taslak olanlar (0 olmalı: eşlenemeyen kapsam kesin karar üretemez)."""
    um = [rid for rid, d in kayitlar.items()
          if "unmapped_scope" in (d["scope"].get("product_types") or [])
          or any(l.get("applies_to") == "unmapped_scope" for l in d.get("limits") or [])]
    taslak_degil = [rid for rid in um if (kayitlar[rid].get("verification") or {}).get("status") != "taslak"]
    return {"unmapped_scope": len(um), "taslak_olmayan": len(taslak_degil), "_kayitlar": sorted(um),
            "_taslak_olmayan": taslak_degil}


# ------------------------------------------------------------------ G2.2 / G2.3
def g22(kayitlar: dict) -> dict:
    """Ek III-VI kayıtlarında structuring.scope dağılımı; scope boyutu eksik kayıt sayısı (0 olmalı)."""
    from collections import Counter
    c, eksik = Counter(), []
    for rid, d in kayitlar.items():
        if d["annex"] == "II":
            continue
        v = (d.get("structuring") or {}).get("scope")
        if v is None:
            eksik.append(rid)
        else:
            c[v] += 1
    return {"scope_dagilim": dict(c), "scope_yok": len(eksik)}


PILOTLAR = ("EU-III-328", "TR-III-328", "EU-III-376", "EU-IV-49", "TR-IV-49", "EU-V-12", "TR-V-12", "EU-V-3", "TR-V-3",
            "EU-VI-27a", "TR-VI-27a")


def g23(kayitlar: dict) -> dict:
    """protected-pilots-lag.md'deki 11 korunan pilottan structuring'i olmayanlar."""
    yok = [r for r in PILOTLAR if "structuring" not in kayitlar[r]]
    durum = {r: (kayitlar[r].get("verification") or {}).get("status") for r in PILOTLAR}
    return {"structuring_yok": len(yok), "_yok": yok, "_statu": durum}


# ------------------------------------------------------------------ G3.1 / G3.2
def g31(kayitlar: dict) -> dict:
    """max_impurity_content gereklerinden concentration_in (ölçüm tabanı) olmayanlar."""
    from collections import Counter
    toplam, c, yok = 0, Counter(), []
    for rid, d in kayitlar.items():
        for q in d.get("requirements") or []:
            if q["type"] == "max_impurity_content":
                toplam += 1
                if q.get("concentration_in"):
                    c[q["concentration_in"]] += 1
                else:
                    yok.append(rid)
    return {"max_impurity_content": toplam, "taban_var": dict(c), "taban_yok": len(yok), "_taban_yok": yok}


def g32(kayitlar: dict) -> dict:
    """EU/TR-IV-126 ve 126a'da min_purity var mı (AB-TR simetrisi)."""
    out = {}
    for rid in ("EU-IV-126", "EU-IV-126a", "TR-IV-126", "TR-IV-126a"):
        out[rid] = [(q.get("value"), q.get("operator")) for q in kayitlar[rid].get("requirements") or []
                    if q["type"] == "min_purity"]
    return {"min_purity": out, "eksik": sum(1 for v in out.values() if not v)}


# ------------------------------------------------------------------ G4.1 / G4.2
def g41(kayitlar: dict) -> dict:
    """notes'ta içe aktarıcı sürüm ibaresi ("<betik>.py v0.2") olan ve provenance'ı olmayan kayıtlar."""
    surum = [r for r, d in kayitlar.items() if re.search(r"\.py v\d+\.\d+", d.get("notes") or "")]
    prov = [r for r, d in kayitlar.items() if not d.get("provenance")]
    return {"notes_surum_ibaresi": len(surum), "provenance_yok": len(prov)}


QUOTES = "‘’“”\"'"
PAIRS = {"‘": "’", "“": "”"}


def _tirnak_nedeni(t: str) -> str:
    o = t[:1]
    if o not in PAIRS:
        return f"metin kapanış tırnağıyla başlıyor ('{o}'): açılış eşi yok"
    c = PAIRS[o]
    if t.count(o) != t.count(c):
        return f"tırnaklar dengesiz ({o}{t.count(o)} / {c}{t.count(c)}); eksik tırnak tahmin edilmez"
    other = [q for q in "‘’“”" if q not in (o, c) and q in t]
    depth = 0
    for i, ch in enumerate(t):
        depth += (ch == o) - (ch == c)
        if depth == 0:
            rest = t[i + 1:].strip(" ")
            if rest in ("", "."):
                return "dış tırnak çifti metnin tamamını sarıyor (atılabilir; ayrıştırıcı başka bir nedenle atlamış)"
            if any(q in rest for q in QUOTES):
                return "iki ayrı tırnaklı blok: dış tırnak tek değil"
            return "dış tırnak çifti belli (atılabilir)"
    return "açılış tırnağının eşi yok"


def g42(kayitlar: dict) -> dict:
    """label_warning metni tırnakla başlayan uyarılar (G4.2) ve mekanik nedenleri."""
    out = []
    for rid, d in sorted(kayitlar.items()):
        for i, q in enumerate(d.get("requirements") or []):
            t = (q.get("text") or "").lstrip()
            if q["type"] == "label_warning" and t[:1] in QUOTES:
                out.append({"rule_id": rid, "i": i, "subparts": q.get("subparts"), "neden": _tirnak_nedeni(t),
                            "bas": t[:90], "son": t[-90:]})
    return {"tirnakla_baslayan": len(out), "TR": sum(o["rule_id"].startswith("TR") for o in out), "_liste": out}


def tirnak_raporu(liste: list, yol: Path) -> None:
    satir = ["# Tırnakla başlayan etiket uyarıları — elle karar listesi (kapanış turu G4.2)", "",
             "Üreten: `scripts/kapanis_olcum.py --tirnak-raporu`. Kural (DECISIONS 121 + kapanış turu): dış tırnak "
             "yalnız açılış tırnağının AYNI türden eşi iç içe sayımla bulunuyorsa, bütün tırnaklar dengeliyse ve "
             "kapanıştan sonra kalan metinde tırnak yoksa atılır (`enrich_conditions.unquote_block`). Aşağıdakiler bu "
             "ölçütü sağlamadığı için metne DOKUNULMADI; eksik/fazla tırnak tahmin edilmez. Karar elle verilecek.", "",
             "| Kural | Uyarı | Alt bent | Neden | Başı | Sonu |", "|---|---|---|---|---|---|"]
    for o in liste:
        esc = lambda x: x.replace("|", "\\|")
        satir.append(f"| {o['rule_id']} | requirements[{o['i']}] | {','.join(o['subparts'] or []) or '-'} | {o['neden']} | "
                     f"{esc(o['bas'])} | {esc(o['son'])} |")
    satir += ["", "TR-III-8c: tırnak yapısı uygun olsa da metnin içinde ', Aşağıdakiler etikette belirtilmelidir:' "
                  "başlığı var (DECISIONS 121); tırnağı atmak geçerli bir uyarı metni üretmez, elle karar."]
    yol.write_text("\n".join(satir) + "\n", encoding="utf-8")


OLCUTLER = {"G1.1": g11, "G1.2": g12, "G2.1": g21, "G2.2": g22, "G2.3": g23, "G3.1": g31, "G3.2": g32,
            "G4.1": g41, "G4.2": g42}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", type=Path, default=KOK / "rules")
    ap.add_argument("--json", type=Path, default=None)
    ap.add_argument("--ayrinti", action="store_true")
    ap.add_argument("--tirnak-raporu", type=Path, default=None)
    a = ap.parse_args(argv)
    kayitlar = yukle(a.rules)
    sonuc = {ad: fn(kayitlar) for ad, fn in OLCUTLER.items()}
    for ad, s in sonuc.items():
        print(ad, {k: v for k, v in s.items() if a.ayrinti or not k.startswith("_")})
    if a.tirnak_raporu:
        tirnak_raporu(sonuc["G4.2"]["_liste"], a.tirnak_raporu)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
