"""Proje kökü ve girdi klasörleri. Motorun erişebildiği yollar YALNIZ buradadır.

Bilerek burada OLMAYAN yol: test kümesi indeksi. İndeks yalnız
kozmetik.degerlendirme.indeks içinde tanımlıdır; motor paketi onu bilmez
(sızıntı önleme, bkz. tests/motor/test_sizinti.py).
"""
from __future__ import annotations

import os
from pathlib import Path


def proje_koku() -> Path:
    env = os.environ.get("KOZMETIK_KOK")
    if env:
        return Path(env).resolve()
    # src/kozmetik/yollar.py -> proje kökü iki üstte
    return Path(__file__).resolve().parents[2]


KOK = proje_koku()
KURALLAR = KOK / "rules"            # salt okunur kural kütüphanesi (rules/eu, rules/tr)
TANIMLAR = KOK / "definitions"      # kütüphanenin sözlükleri (ürün tipi hiyerarşisi vb.)
SEMA_DOSYASI = KOK / "schema" / "rule.schema.json"
KAYNAKLAR = KOK / "sources"         # yapılandırılmış değişiklik verisi (*.json)
HAM_KAYNAKLAR = KOK / "sources" / "raw"  # mevzuat metinleri (repoda yok olabilir)
VAKALAR = KOK / "veri" / "test_kumesi" / "vakalar"
RAPOR = KOK / "rapor"
