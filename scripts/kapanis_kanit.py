"""Kapanış turu kanıt betiği: yedek rules/ ile güncel rules/ arasındaki farkı ALAN YOLU düzeyinde sayar.

Her görevden sonra çalıştırılır: "verification dışındaki alanlar beklendiği gibi mi?"
  * kayıt (dosya) kümesi aynı mı,
  * hangi alan yolları değişti (yol kalıbı: liste dizinleri [] ile), kaç kayıtta, örnek kayıt,
  * --izin ile verilen kalıpların DIŞINDA değişen yol varsa çıkış kodu 1.
verification her zaman ayrı sayılır (statü kütüphane değişince değişebilir; beklenen).

Kalıp: yolun başı (ör. "requirements" -> requirements altındaki her şey; "structuring.scope").
Kullanım: py scripts/kapanis_kanit.py --yedek rules_yedek_X [--izin requirements --izin structuring] [--rapor x.md]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def yollar(o, n, p=""):
    out = []
    if isinstance(o, dict) and isinstance(n, dict):
        for k in list(o) + [k for k in n if k not in o]:
            q = f"{p}.{k}" if p else k
            if k not in o:
                out.append(("+", q))
            elif k not in n:
                out.append(("-", q))
            else:
                out += yollar(o[k], n[k], q)
    elif isinstance(o, list) and isinstance(n, list) and len(o) == len(n):
        for x, y in zip(o, n):
            out += yollar(x, y, f"{p}[]")
    elif isinstance(o, list) and isinstance(n, list):
        out.append(("#", p))  # liste uzunluğu değişti
    elif o != n:
        out.append(("~", p))
    return out


def karsilastir(yedek: Path, guncel: Path):
    fa = {f.relative_to(yedek).as_posix() for f in yedek.glob("*/*.json")}
    fb = {f.relative_to(guncel).as_posix() for f in guncel.glob("*/*.json")}
    sayac, ornek, kayitlar = Counter(), {}, defaultdict(set)
    for f in sorted(fa & fb):
        for t, p in yollar(json.loads((yedek / f).read_bytes()), json.loads((guncel / f).read_bytes())):
            k = (t, re.sub(r"\[\]", "[]", p))
            sayac[k] += 1
            ornek.setdefault(k, Path(f).stem)
            kayitlar[k].add(Path(f).stem)
    return sorted(fa - fb), sorted(fb - fa), sayac, ornek, kayitlar


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--yedek", required=True, type=Path)
    ap.add_argument("--guncel", default=KOK / "rules", type=Path)
    ap.add_argument("--izin", action="append", default=[])
    ap.add_argument("--rapor", type=Path, default=None)
    a = ap.parse_args(argv)
    silinen, eklenen, sayac, ornek, kayitlar = karsilastir(a.yedek, a.guncel)
    izinli = lambda p: p == "verification" or p.startswith("verification.") or any(
        p == z or p.startswith(z + ".") or p.startswith(z + "[") for z in a.izin)
    satirlar = [f"# Kanıt: {a.yedek.name} → {a.guncel.name}", "",
                f"- Silinen kayıt: {len(silinen)} {silinen[:10]}", f"- Eklenen kayıt: {len(eklenen)} {eklenen[:10]}",
                f"- İzinli yollar: verification, {', '.join(a.izin) or '-'}", "",
                "| İşlem | Alan yolu | Kayıt | Örnek | İzinli |", "|---|---|---|---|---|"]
    disarida = 0
    for (t, p), n in sorted(sayac.items(), key=lambda x: (-len(kayitlar[x[0]]), x[0])):
        ok = izinli(p)
        disarida += 0 if ok else 1
        satirlar.append(f"| {t} | `{p}` | {len(kayitlar[(t, p)])} | {ornek[(t, p)]} | {'evet' if ok else 'HAYIR'} |")
    degisen_kayit = set().union(*kayitlar.values()) if kayitlar else set()
    dis_kayit = set().union(*(v for k, v in kayitlar.items() if not izinli(k[1]))) if disarida else set()
    satirlar += ["", f"- Değişen kayıt: {len(degisen_kayit)}; izin dışı yol: {disarida}; "
                     f"izin dışı değişen kayıt: {len(dis_kayit)} {sorted(dis_kayit)[:20]}"]
    metin = "\n".join(satirlar) + "\n"
    if a.rapor:
        a.rapor.parent.mkdir(parents=True, exist_ok=True)
        a.rapor.write_text(metin, encoding="utf-8")
    print(metin)
    return 1 if (disarida or silinen or eklenen) else 0


if __name__ == "__main__":
    raise SystemExit(main())
