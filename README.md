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
py scripts/enrich_conditions.py     # Ek III–VI: limits (alt bentli), requirements (koşul + etiket), satır dipnotları,
                                    # structuring; grup üyeleri definitions/substance_groups.json, metin düzeltmeleri
                                    # definitions/text_fixes.json
py scripts/check_symmetry.py        # AB–TR structuring simetrisi; açıklanmamış asimetri varsa 1 ile çıkar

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

## Elle doğrulama (örneklem)

Kuralların hepsi değil, tabakalı rastgele bir örneklem (~87 kural) elle kontrol edilir:

```
py scripts/build_review.py                              # review/review.html: kaynak (yeniden okunmuş) ve JSON yan yana
# review.html'i tarayıcıda açın, her kartı ✓/✗ işaretleyin, "Sonuçları indir" -> review/review-results.json
py scripts/apply_review.py review/review-results.json --report-only   # önce yalnız rapor (dosyalara dokunmaz)
# bulgular betikte düzeltilir, zincir yeniden çalıştırılır, sonra:
py scripts/build_review.py --recheck                    # review/recheck.html: ✗ olanlar + düzeltmeyle değişenler
py scripts/apply_review.py review/review-results.json review/recheck-results.json --report-only
# 2. turdan sonra yeni düzeltmeler yapıldıysa 3. tur (kalan ✗ + değişenler + her simetri grubundan 1 temsilci):
py scripts/build_review.py --recheck --round 3          # review/recheck-3.html -> review/recheck-3-results.json
py scripts/apply_review.py review/review-results.json review/recheck-results.json review/corrections.json review/recheck-3-results.json --report-only
# 3. turdaki bulgular sistemikse 4. tur (kalan ✗ + değişenler + her sistemik düzeltme grubundan 1 temsilci):
py scripts/build_review.py --recheck --round 4          # review/recheck-4.html -> review/recheck-4-results.json
py scripts/apply_review.py review/review-results.json review/recheck-results.json review/corrections.json review/recheck-3-results.json review/recheck-4-results.json
```

Onay (`human_verified`) yalnız son turdan sonra ve `--report-only` olmadan yazılır: bir kural onaylandıktan sonra
içe aktarıcılar o dosyayı yeniden üretmez, bu yüzden aynı hatanın sistemik düzeltmesi önce yapılmalıdır.

`review/corrections.json`, kart dışında (sohbette) verilen teyitleri kaydeder; sonra gelen dosya öncekini ezer.
Düzeltme sonrası turlardaki oranlar aynı örneklemde ölçüldüğü için iyimserdir; bağımsız tahmin için yeni tohumla
yeni örneklem gerekir. Örneklemin kaçırdığı sistematik hataları `check_symmetry.py` yakalar: aynı maddenin AB ve TR
kuralında yapılandırma durumu farklıysa ya ayrıştırıcı bir dildeki kalıbı tanımıyordur ya da gerçek bir metin farkı
vardır (gerçek farklar betikteki `KNOWN` listesinde gerekçeleriyle tutulur).

Örneklemde hiç hata yoksa gerçek hata oranı %95 güvenle en fazla ~3/n'dir (87 kural için ≈ %3,4).
Bulunan her hata kök nedeninde (betikte) düzeltilir.

Raporlar `docs/import-reports/` altındadır; kararlar `docs/DECISIONS.md`, AB–TR farkları `docs/eu-tr-differences.md`.
