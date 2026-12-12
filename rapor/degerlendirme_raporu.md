# Değerlendirme raporu (İP5)

Koşu: 2026-12-12T14:18:49 · kural sürümü `kural-5c19d2f9cd616754` · kod `0.1.0+78844ec58c0ff8f1.git-6e6c1e98`

> **Doğrulama tanımı.** Ana sonuçlar güvenilirlik kapısıyla (`tam`) üretilmiştir. Kapıdan geçen kural: `verification.status` ∈ {`otomatik_dogrulandi`, `uzman_onayli`}. `otomatik_dogrulandi`, beş otomatik alan/tutarlılık ölçütünün (şema, kaynak, kısıt tipi, kapsam, AB–TR tutarlılığı) hepsini geçmiş kuraldır; başvuru formu s.12 otomatik kontrolleri doğrulama sürecinin parçası saydığı için kesin kararda kullanılır (KARARLAR K-31). Bu koşuda statü dağılımı: {'otomatik_dogrulandi': 4495, 'taslak': 144, 'uzman_onayli': 0}. **Hiçbir kural uzman onaylı değildir**; sonuçlar 'otomatik doğrulanmış kütüphane' ile elde edilmiştir. Hipotezi desteklemeyen sonuçlar olduğu gibi raporlanmıştır; eşik oynatılmamıştır.

## Tablo 3 — sekiz metrik (tüm 200 vaka, kapı: tam)

| No | Metrik | Değer | Hedef | Durum |
|---|---|---|---|---|
| M1 | Yanlış negatif oranı FN/(TP+FN) | 0.023 (%95 GA 0.004–0.118) | ≤ 0,05 | karşılandı |
| M2 | Kesinlik TP/(TP+FP) | 0.956 (%95 GA 0.852–0.988) | ≥ 0,95 | karşılandı |
| M3 | Duyarlılık TP/(TP+FN) | 0.977 (%95 GA 0.882–0.996) | ≥ 0,95 | karşılandı |
| M4 | F1 | 0.966 | ≥ 0,95 | karşılandı |
| M5 | Karar tekrarlanabilirliği | 1.000 (800/800) | 1,00 | karşılandı |
| M6 | Doğru atıf oranı | 1.000 (1398/1398) | ≥ 0,90 | karşılandı |
| M7 | Hatalı atıf tespit oranı | 0.997 (2324/2330) | ≥ 0,95 | karşılandı |
| M8 | Otomatik karar kapsaması | 0.690 (%95 GA 0.623–0.750) | ≥ 0,85 | karşılanmadı |

M1–M4 paydası: referansı güvenli (uygun/uygun_degil) ve motorun kesin karar verdiği 131 vaka (TP=43, FP=2, FN=1, TN=85). Referansı güvenli olup motorun çekimser kaldığı vaka: 33. Referansı 'uzman' olup motorun kesin karar verdiği vaka: 7.

## Kırılımlar (kapı: tam)

| Küme | n | kesin | TP | FP | FN | TN | M1 | M2 | M3 | M8 |
|---|---|---|---|---|---|---|---|---|---|---|
| tum_vakalar | 200 | 138 | 43 | 2 | 1 | 85 | 0.023 | 0.956 | 0.977 | 0.690 |
| cekirdek_100 | 100 | 56 | 16 | 0 | 1 | 37 | 0.059 | 1.000 | 0.941 | 0.560 |
| cekirdek_gelistirme_70 | 70 | 41 | 12 | 0 | 1 | 27 | 0.077 | 1.000 | 0.923 | 0.586 |
| cekirdek_bagimsiz_test_30 | 30 | 15 | 4 | 0 | 0 | 10 | 0.000 | 1.000 | 1.000 | 0.500 |
| ek_kume_100 | 100 | 82 | 27 | 2 | 0 | 48 | 0.000 | 0.931 | 1.000 | 0.820 |
| gercek | 57 | 27 | 0 | 0 | 0 | 25 | tanımsız | tanımsız | tanımsız | 0.474 |
| sentetik | 143 | 111 | 43 | 2 | 1 | 60 | 0.023 | 0.956 | 0.977 | 0.776 |

Gerçek (tedarikçi rehberi) ve sentetik vakalar yukarıda ayrı satırlardadır. Ek küme (100) 70/30 bölmeye dahil değildir ve ayrı raporlanmıştır.

### Kategori (A–J) kırılımı

| Kategori | n | TP | FP | FN | TN | çekimser (ref. güvenli) | M8 |
|---|---|---|---|---|---|---|---|
| A | 90 | 22 | 2 | 0 | 54 | 8 | 0.867 |
| B | 15 | 0 | 0 | 0 | 9 | 4 | 0.600 |
| C | 22 | 2 | 0 | 0 | 3 | 8 | 0.318 |
| D | 11 | 2 | 0 | 0 | 0 | 5 | 0.182 |
| E | 10 | 5 | 0 | 0 | 0 | 5 | 0.500 |
| F | 10 | 5 | 0 | 0 | 2 | 1 | 0.700 |
| G | 10 | 0 | 0 | 1 | 8 | 1 | 0.900 |
| H | 8 | 0 | 0 | 0 | 0 | 0 | 0.375 |
| I | 1 | 1 | 0 | 0 | 0 | 0 | 1.000 |
| J | 23 | 6 | 0 | 0 | 9 | 1 | 0.739 |

## Duyarlılık analizi — yalnız 'taslak' durumu yok sayılırsa (ana sonuç DEĞİLDİR)

Kapı modu `dogrulama_haric`: kuralların uzman onayı tamamlanmış varsayılır; serbest metin kalan, kapsamı eşlenemeyen veya şema dışı kurallar yine kesin 'uygun' üretemez. Bu analiz motor MANTIĞININ doğruluğunu gösterir; başvuru formunun hükmü gereği kesin karar olarak kullanılamaz.

| Küme | n | TP | FP | FN | TN | M1 | M2 | M3 | M4 | M8 |
|---|---|---|---|---|---|---|---|---|---|---|
| tum_vakalar | 200 | 43 | 2 | 1 | 90 | 0.023 | 0.956 | 0.977 | 0.966 | 0.720 |
| cekirdek_gelistirme_70 | 70 | 12 | 0 | 1 | 31 | 0.077 | 1.000 | 0.923 | 0.960 | 0.643 |
| cekirdek_bagimsiz_test_30 | 30 | 4 | 0 | 0 | 10 | 0.000 | 1.000 | 1.000 | 1.000 | 0.500 |
| ek_kume_100 | 100 | 27 | 2 | 0 | 49 | 0.000 | 0.931 | 1.000 | 0.964 | 0.840 |
| gercek | 57 | 0 | 0 | 0 | 25 | tanımsız | tanımsız | tanımsız | tanımsız | 0.474 |
| sentetik | 143 | 43 | 2 | 1 | 65 | 0.023 | 0.956 | 0.977 | 0.966 | 0.818 |

Bağımsız test (30) duyarlılık sonucu: M1=0.000, M8=0.500; tüm vakalar: M1=0.023, M8=0.720.

## Hata analizi — kesin ama referansla uyuşmayan kararlar

**kapı: tam:** 
- GF-095 [G-02, gelistirme] beklenen `uygun_degil`, motor `uygun` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi
- GF-164 [A-ek-52, ek_kume] beklenen `uygun`, motor `uygun_degil` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; EU-II-1730 (4-METHYLBENZYLIDENE CAMPHOR): Ek II yasaklı madde formülde bulunuyor (C = %3.6–%3.6)
- GF-184 [A-ek-53, ek_kume] beklenen `uygun`, motor `uygun_degil` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; EU-II-1730 (4-METHYLBENZYLIDENE CAMPHOR): Ek II yasaklı madde formülde bulunuyor (C = %4–%4)

**duyarlılık:** 
- GF-095 [G-02, gelistirme] beklenen `uygun_degil`, motor `uygun` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi
- GF-164 [A-ek-52, ek_kume] beklenen `uygun`, motor `uygun_degil` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; EU-II-1730 (4-METHYLBENZYLIDENE CAMPHOR): Ek II yasaklı madde formülde bulunuyor (C = %3.6–%3.6)
- GF-184 [A-ek-53, ek_kume] beklenen `uygun`, motor `uygun_degil` — Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi; EU-II-1730 (4-METHYLBENZYLIDENE CAMPHOR): Ek II yasaklı madde formülde bulunuyor (C = %4–%4)

## Yalnız-LLM temel yaklaşım ve McNemar

Çalıştırılmadı: KOZMETIK_LLM=yok. Sonuç uydurulmadı; LLM erişilebilir olduğunda `make degerlendir` yeniden çalıştırılmalı.

## Test kümesiyle ilgili bulgular

- Vaka dosyalarındaki 'KAYNAK:' / 'NOT:' / 'TEST KATEGORISI:' / 'BEKLENEN KARAR:' satırları (100 dosyada 292 satır; GF-168 ve GF-197'de beklenen karar açıkça yazıyordu) 2026-12-12'de temizlendi, MANIFEST yeniden üretildi. Motor bu satırları zaten okumuyordu; metrikler temizlik öncesiyle birebir aynı (KARARLAR K-39, tests/motor/test_sizinti.py).
- GF-011 gerekçesi Benzophenone-3 için 'yüz %2,2 / vücut %6,0' diyor; kütüphane (EU-VI-4, TR-VI-4) ve Tüzük 2022/1176 'yüz/el/dudak %6,0 / vücut %2,2' diyor. Motor kütüphaneyi esas alır.
- Bazı 'Gercek' vakalarda koruyucu karışımlar 'beyan_edilmemis' bileşimle verilmiş; görev §2.4 gereği en kötü durum (beyan edilmeyen payın tamamı) uygulandığından bu vakalar uzman incelemesine düşer.

## Bağımsız küme hata analizinden kaynaklanan kütüphane düzeltmeleri

Bu bölümdeki düzeltmeler **bağımsız test kümesindeki hatalara bakılarak bulunmuştur**. Motor vakaya göre ayarlanmamış, kaynak mevzuata göre eksik olan bilgi eklenmiştir; ancak bu, bağımsız kümenin bağımsızlığını zayıflatır. Bu yüzden düzeltme sonrası sayılar **'tam bağımsız değil'** olarak etiketlidir.

| Vaka (bağımsız test) | Ortaya çıkardığı eksik | Yapılan |
|---|---|---|
| GF-010 | D5 (siklopentasiloksan) kısıtlaması REACH Ek XVII'den (Tüzük 2018/35, 2024/1328) geliyor; kozmetik kural kütüphanesinde yok | REACH kozmetik kütüphanesinin kapsamı DIŞINDA bırakıldı; `definitions/kapsam_disi_mevzuat.json` işareti eklendi (kural değil, koşul/eşik/tarih taşımaz; Komisyon Ek XVII değişiklik listesinden alıntılı). Motor bu maddeleri görünce AB'de kesin karar vermez (`kapsam_disi=true`). |
| GF-077 | NaOH kaydının (Ek III s.15a) kapsamı eksik: f sütunundaki "(d) Other uses as pH adjuster" bendi kayıtta yoktu; AB kaydında (a)/(b) sınırları yapılandırılmamıştı | EU/TR-III-15a kapsamı `all`; EU-III-15a sınırları kendi g sütunundan eklendi (kanıt: `rapor/asama3_yazma_dogrulama.md`). Motor: sayısal sınırı olmayan ama karar etkili koşul taşıyan bentler (III-15a/15c (c)(d), III-321 (c), III-381 (q)) 'izinsiz kullanım' sayılmaz, o bentlerin koşulları uygulanır. |
| (REG-2024/1328) | Kütüphanede bu tüzükle gelen kayıt yok | Bu tüzük kozmetik tüzüğünü değil REACH Ek XVII'yi değiştirir (Komisyon listesi, alıntı yukarıda); GF-010 ile aynı karar: kapsam dışı işaret. |

| Ölçüm | Düzeltme öncesi (Aşama 2, tam bağımsız) | Düzeltme sonrası (Aşama 3, **tam bağımsız değil**) |
|---|---|---|
| Tüm vakalar M1 / M2 / M3 / M4 | 0,044 / 0,935 / 0,956 / 0,945 | 0,023 / 0,956 / 0,977 / 0,966 |
| Tüm vakalar M8 | 0,715 | 0,690 |
| Tüm vakalar TP/FP/FN/TN | 43/3/2/87 | 43/2/1/85 |
| Bağımsız test (30) TP/FP/FN/TN | 4/1/1/11 | 4/0/0/10 |
| Bağımsız test (30) M1 / M8 | 0,200 / 0,600 | 0,000 / 0,500 |

Aşamaların tamamı: `rapor/asama_karsilastirma.md`.
