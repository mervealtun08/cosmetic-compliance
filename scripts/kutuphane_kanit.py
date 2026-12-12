"""Kütüphane yazma kanıtı: yedek ↔ güncel rules/ karşılaştırması.

Kanıtlananlar:
  * kayıt (dosya) sayısı değişmedi (yeni kayıt yalnız --izin yeni_kayit ile),
  * şema ihlali 0,
  * izin verilen yollar DIŞINDAKİ her alan birebir aynı,
  * yalnız 'verification' izni varsa: bayt düzeyinde de aynı (eklenen blok çıkarılınca özgün dosya).

Kullanım: py scripts/kutuphane_kanit.py --yedek rules_yedek_X --izin verification [--izin scope.covers_salts ...]
          --rapor rapor/<ad>.md
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))


def _sil(d: dict, yol: str, eski: dict | None) -> None:
    """İzinli yolu kaldırır. 'limits.applies_to' yalnız yedekte unmapped_scope olan öğelerde izinlidir."""
    if yol == "verification":
        d.pop("verification", None)
    elif yol == "scope.covers_salts":
        (d.get("scope") or {}).pop("covers_salts", None)
    elif yol == "scope.product_types":
        if eski is not None and "unmapped_scope" in ((eski.get("scope") or {}).get("product_types") or []):
            (d.get("scope") or {}).pop("product_types", None)
    elif yol == "structuring.unmapped" and eski is not None:
        # yalnız yedekte unmapped_scope sınırı olan kayıtlarda, o bentten kaynaklanan işaretler
        if any(l.get("applies_to") == "unmapped_scope" for l in eski.get("limits") or []):
            st = d.get("structuring") or {}
            st.pop("limits", None)
            st.pop("unparsed", None)
    elif yol == "limits.applies_to" and eski is not None:
        for i, lim in enumerate(d.get("limits") or []):
            el = (eski.get("limits") or [])[i] if i < len(eski.get("limits") or []) else {}
            if el.get("applies_to") == "unmapped_scope":
                lim.pop("applies_to", None)
                lim.pop("applies_to_all_of", None)
                lim.pop("except_product_types", None)


def karsilastir(yedek: Path, guncel: Path, izinler: list[str]) -> dict:
    from kozmetik.dsl.validate import dogrula
    a = {p.relative_to(yedek).as_posix(): p for p in yedek.glob("*/*.json")}
    b = {p.relative_to(guncel).as_posix(): p for p in guncel.glob("*/*.json")}
    sonuc = {"yedek_kayit": len(a), "guncel_kayit": len(b), "eksilen": sorted(set(a) - set(b)),
             "yeni": sorted(set(b) - set(a)), "izin_disi_degisiklik": [], "bayt_farki": [],
             "degisen": 0, "sema_ihlali": 0, "alan_degisimi": Counter()}
    tam_kayit = {i[6:] for i in izinler if i.startswith("kayit:")}
    sonuc["kayit_degisiklikleri"] = {}
    for ad in sorted(set(a) & set(b)):
        ham_a, ham_b = a[ad].read_bytes(), b[ad].read_bytes()
        if ham_a == ham_b:
            continue
        sonuc["degisen"] += 1
        da, db = json.loads(ham_a), json.loads(ham_b)
        if da.get("rule_id") in tam_kayit:
            sonuc["kayit_degisiklikleri"][da["rule_id"]] = _alan_farki(da, db)
            continue
        for izin in izinler:
            if json.dumps(_al(da, izin), sort_keys=True) != json.dumps(_al(db, izin), sort_keys=True):
                sonuc["alan_degisimi"][izin] += 1
        ka, kb = copy.deepcopy(da), copy.deepcopy(db)
        for izin in izinler:
            _sil(ka, izin, da)
            _sil(kb, izin, da)
        if ka != kb:
            sonuc["izin_disi_degisiklik"].append(ad)
        if izinler == ["verification"]:
            from kutuphane_yaz import verification_kaldir
            if verification_kaldir(ham_b) != verification_kaldir(ham_a):
                sonuc["bayt_farki"].append(ad)
    for ad, p in b.items():
        if dogrula(json.loads(p.read_bytes())):
            sonuc["sema_ihlali"] += 1
    return sonuc


def _alan_farki(a, b, yol: str = "") -> list[str]:
    """İki JSON değeri arasındaki farklı yolların listesi (kanıt raporu için)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += _alan_farki(a.get(k), b.get(k), f"{yol}.{k}" if yol else k)
        return out
    return [] if a == b else [yol]


def _al(d: dict, yol: str):
    if yol == "verification":
        return d.get("verification")
    if yol.startswith("scope."):
        return (d.get("scope") or {}).get(yol[6:])
    if yol == "structuring.unmapped":
        return [(d.get("structuring") or {}).get("limits"), (d.get("structuring") or {}).get("unparsed")]
    if yol == "limits.applies_to":
        return [(l.get("applies_to"), l.get("applies_to_all_of"), l.get("except_product_types"))
                for l in d.get("limits") or []]
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yedek", required=True)
    ap.add_argument("--izin", action="append", required=True)
    ap.add_argument("--rapor", required=True)
    ap.add_argument("--yeni-kayit-izni", action="store_true")
    a = ap.parse_args(argv)
    yedek = Path(a.yedek) if Path(a.yedek).is_absolute() else KOK / a.yedek
    s = karsilastir(yedek, KOK / "rules", a.izin)
    ok = (not s["eksilen"] and (a.yeni_kayit_izni or not s["yeni"]) and not s["izin_disi_degisiklik"]
          and not s["bayt_farki"] and s["sema_ihlali"] == 0)
    md = [f"# Kütüphane yazma kanıtı — {', '.join(a.izin)}", "",
          f"Yedek: `{yedek.name}/` ↔ güncel `rules/`. Betik: `scripts/kutuphane_kanit.py`.", "",
          "| Kontrol | Sonuç |", "|---|---|",
          f"| Kayıt sayısı (yedek → güncel) | {s['yedek_kayit']} → {s['guncel_kayit']} |",
          f"| Silinen kayıt | {len(s['eksilen'])} |",
          f"| Yeni kayıt | {len(s['yeni'])}{' (izinli)' if a.yeni_kayit_izni else ''} |",
          f"| Değişen dosya | {s['degisen']} |",
          f"| İzinli alan değişimi | {dict(s['alan_degisimi'])} |",
          f"| İzin DIŞI alan değişikliği olan dosya | **{len(s['izin_disi_degisiklik'])}** |",
          f"| Bayt düzeyi fark (yalnız verification adımında) | **{len(s['bayt_farki'])}** |",
          f"| Şema ihlali (güncel) | **{s['sema_ihlali']}** |",
          "", f"**Sonuç: {'GEÇTİ' if ok else 'BAŞARISIZ'}**", ""]
    if s.get("kayit_degisiklikleri"):
        md += ["## Tamamı izinli kayıtlar — değişen alanlar", ""]
        for rid, yollar in s["kayit_degisiklikleri"].items():
            md.append(f"- **{rid}**: " + ", ".join(f"`{y}`" for y in yollar))
        md.append("")
    for baslik, liste in (("İzin dışı değişiklik", s["izin_disi_degisiklik"]), ("Bayt farkı", s["bayt_farki"]),
                          ("Silinen", s["eksilen"]), ("Yeni", s["yeni"])):
        if liste:
            md += [f"## {baslik}", ""] + [f"- {x}" for x in liste[:200]] + [""]
    rp = KOK / a.rapor
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text("\n".join(md), encoding="utf-8")
    print(f"kanıt: {'GEÇTİ' if ok else 'BAŞARISIZ'} -> {a.rapor}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
