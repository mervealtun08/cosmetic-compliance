"""Kural kütüphanesi zincirini baştan sona tek komutla çalıştırır (kapanış turu, 2026-12-14).

Sıra README "Kural kütüphanesini üretme" bölümüyle aynıdır; sona scripts/kutuphane_son.py eklenir (önceki
turların zincir dışında yazdığı alanlar: covers_salts, K-35 kapsam tablosu, verification).
Zincir başlamadan rules/ geçici bir klasöre kopyalanır; kutuphane_son verification tarihini yalnız değişen
kayıtlarda yeniler (idempotentlik: ikinci çalıştırma hiçbir dosyayı değiştirmemelidir).

Kullanım: py scripts/zincir.py [--tarih YYYY-AA-GG] [--adimlar enrich_conditions,kutuphane_son]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]

ADIMLAR = [
    ("import_eu_annex_ii", []),
    ("import_tr_annex_ii", []),
    ("import_annex_iii", []),
    ("import_annex_iv", []),
    ("import_eu_annex_v_vi", []),
    ("import_tr_annex_v_vi", []),
    ("compare_annex_ii", []),
    ("compare_annexes", ["III", "IV", "V", "VI"]),
    ("enrich_components", []),
    ("enrich_dates", []),
    ("enrich_conditions", []),
    ("check_symmetry", []),
    ("kutuphane_son", None),  # argümanları aşağıda
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tarih", default=date.today().isoformat())
    ap.add_argument("--adimlar", default=None, help="virgülle ayrılmış adım adları (varsayılan: hepsi)")
    ap.add_argument("--onceki", type=Path, default=None,
                    help="verification tarih kararlılığı için referans rules kopyası (varsayılan: zincir öncesi hâl)")
    a = ap.parse_args(argv)
    secili = set(a.adimlar.split(",")) if a.adimlar else None
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        onceki = a.onceki or Path(tmp) / "rules"
        if a.onceki is None:
            shutil.copytree(KOK / "rules", onceki)
        for ad, args in ADIMLAR:
            if secili and ad not in secili:
                continue
            if args is None:
                args = ["--onceki", str(onceki), "--tarih", a.tarih]
            t = time.time()
            r = subprocess.run([sys.executable, str(KOK / "scripts" / f"{ad}.py"), *args], cwd=KOK, env=env,
                               capture_output=True, text=True, encoding="utf-8")
            son = (r.stdout.strip().splitlines() or [""])[-1]
            print(f"[{ad}] {time.time() - t:.0f} sn, çıkış {r.returncode}: {son[:220]}")
            if r.returncode != 0:
                print(r.stdout[-3000:])
                print(r.stderr[-3000:])
                return r.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
