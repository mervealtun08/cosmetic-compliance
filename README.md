# cosmetic-compliance
TÜBİTAK 1002-A kozmetik formülasyon mevzuat uygunluk prototipi

## Kural kütüphanesini üretme

Kaynak dosyalar `sources/raw/` altında durur (repoya girmez; liste ve sha256 değerleri `sources/manifest.json`'da).
Betikler proje kökünden, sırasıyla çalıştırılır (`PYTHONIOENCODING=utf-8` önerilir):

```
# 1. İçe aktarma (elle düzeltilmiş dosyalar scripts/rule_protection.py ile korunur)
py scripts/import_eu_annex_ii.py
py scripts/import_tr_annex_ii.py
py scripts/import_annex_iii.py
py scripts/import_annex_iv.py
py scripts/import_eu_annex_v_vi.py
py scripts/import_tr_annex_v_vi.py

# 2. AB–TR karşılaştırma (TR dosyalarına eu_counterpart ekler)
py scripts/compare_annex_ii.py
py scripts/compare_annexes.py III IV V VI

# 3. Zenginleştirme (yalnız kendi alanlarını yazar; tekrar çalıştırılınca sonuç değişmez)
py scripts/enrich_components.py     # substance.components, birleşik INCI'nin bölünmesi
py scripts/enrich_dates.py          # dates (AB: sources/eu_amendment_dates.json; TR: Word dipnotları)
py scripts/enrich_conditions.py     # Ek III–VI: limits (alt bentli), requirements (koşul + etiket), structuring

# 4. Doğrulama ve testler (hata 0 olmadan commit yapılmaz)
py scripts/validate_rules.py
py -m unittest discover -s tests
```

Eklerin ön açıklamaları (ürün sınıfı tanımları, nano kuralı, Ek IV tuz/lak, Ek V tuz/ester ve formaldehit etiketi)
kaynaktan birebir `definitions/preamble.json` dosyasına çıkarılır:

```
py scripts/build_preamble.py
```

Bir kuralın `structuring` alanı, koşul sütunlarının ne kadarının yapılandırıldığını söyler. `partial` veya `none`
ise `structuring.unparsed` içindeki parçalar yalnız `raw_columns`'ta durur ve elle kontrol gerektirir.

AB değişiklik tüzüklerinin metinleri bir kez indirilir ve tarih tablosu onlardan üretilir:

```
py scripts/fetch_amendments.py        # sources/raw/amendments/ + manifest.json
py scripts/build_amendment_dates.py   # sources/eu_amendment_dates.json
```

Raporlar `docs/import-reports/` altındadır; kararlar `docs/DECISIONS.md`, AB–TR farkları `docs/eu-tr-differences.md`.
