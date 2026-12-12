# Hata analizi — referansla uyuşmayan kesin kararlar

Bu not, 2026-12-11 koşusunda (`rapor/degerlendirme_raporu.md`) kesin verilip referansla
uyuşmayan kararları açıklıyor. Bağımsız test (30) ve ek küme (100) motor ayarında
kullanılmadı. Buradaki hatalar bilerek **düzeltilmedi**; düzeltilseler bu kümeler artık
bağımsız ölçüm olmazdı (KARARLAR K-04). Önerilen düzeltmeler, bir sonraki geliştirme turunda
yeni bir bağımsız kümeyle sınanmalı.

| Vaka | Küme | Beklenen | Motor | Kök neden | Sınıf |
|---|---|---|---|---|---|
| GF-010 | bağımsız test (E-05) | uygun_degil | uygun | D5 yasağı **REACH Ek XVII madde 70**'ten (Tüzük 2024/1328) geliyor. Bu kayıt kozmetik kural kütüphanesinde yok (`kural_eslemesi.csv`: `eslenemedi`). Motor görev gereği kural uydurmaz. | Kütüphane kapsamı (FN) |
| GF-077 | bağımsız test (B-15) | uygun | uygun_degil | NaOH için EU/TR-III-15a kapsamı yalnız tırnak/saç ürünlerini gösteriyor; mevzuattaki "öteki kullanımlar: pH ayarlayıcı" bendi kayıtta yapılandırılmamış (kayıtta `structuring.limits=none`, `structuring.unparsed` dolu → güvenilmez). Motor kapsam dışı kullanımı Madde 14(1)(b) ihlali saydı. | Kütüphane eksik + motor kuralı (FP) |
| GF-164, GF-184 | ek küme (A-ek) | uygun | uygun_degil | 4-MBC: TR Ek VI s.18 %4 sınırına uygun. Ancak AB'de Tüzük 2024/996 ile Ek II s.1730'a alındı (arz yasağı 2025-05-01). Vaka "Her ikisi" ve değerlendirme tarihi 2026-12; AB sonucu doğru olarak `uygun_degil`. Referans karar AB yasağını hesaba katmamış görünüyor. | Muhtemel referans hatası |
| GF-095 | geliştirme (G-02), yalnız duyarlılıkta | uygun_degil | uygun | Gerekçe: "geraniol bileşen listesinde beyan edilmemiş". Şablon etiket/INCI listesini girdi olarak almıyor; motor yükümlülüğü yazar (etiket_yukumlulukleri) ama etiketin uyduğunu ya da uymadığını bilemez. | Girdi kapsamı dışı |

## Önerilen düzeltmeler (uygulanmadı)

1. **GF-077 türü:** Madde 14(1)(b) "kapsam dışı kullanım = uygun değil" çıkarımı, yalnız
   kaydın kapsamı güvenilirse yapılmalı (`structuring` partial/none ya da `unmapped_scope`
   yoksa). Değilse sonuç uzman incelemesi olmalı. Kapsam listesinin eksik olabileceği
   kayıtlarda yanlış pozitif riskini kaldırır.
2. **GF-010 türü:** REACH Ek XVII kozmetik kısıtları (D4/D5/D6 vb.) İP1 kütüphanesine ayrı
   bir kaynak olarak eklenmeli. Motor tarafında değişiklik gerekmez.
3. **GF-164/184:** İP2 ekibi referans kararı AB Ek II s.1730'a göre gözden geçirmeli.

## Test kümesiyle ilgili öteki gözlemler

- **GF-011** gerekçesi BP-3 için "yüz %2,2 / vücut %6,0" diyor. Kütüphane ve Tüzük 2022/1176
  bunun tersini söylüyor ("yüz/el/dudak %6,0 / vücut %2,2"). Motor bu vakada girdi tutarsızlığı
  (HM-04 bileşim toplamı %99) nedeniyle zaten çekimser kaldı.
- **Sızıntı:** 53 vaka dosyasında `TEST KATEGORISI:` ve `BEKLENEN KARAR:` satırları vardı
  (GF-197'de karar dolu). Motor bu satırları okumuyordu (KARARLAR K-02). 2026-12-12'de
  temizlendi; metrikler değişmedi (K-39).

## Düzeltme turu sonrası durum (2026-12-11, ADIMLAR.md)

- **GF-010:** D5 kozmetik kütüphanesinin kapsamı dışında bırakıldı. "Kapsam dışı mevzuat" işareti
  eklendi; karar artık `uzman_incelemesi_gerekli` (yanlış negatif kalktı, çekimserlik oldu).
  KARARLAR K-36.
- **GF-077:** Öneri 1 yerine kök neden düzeltildi: III-15a kapsamı "(d) Other uses as pH
  adjuster" bendiyle `all` oldu ve sınırsız bent mantığı eklendi. Karar artık uzman incelemesi
  (pH girdide yok). KARARLAR K-37.
- **GF-164/184:** Değişmedi; referans kararın gözden geçirilmesi önerisi duruyor.
- Bu iki düzeltme bağımsız küme hatalarından çıktığı için Aşama 3 sayıları **tam bağımsız değil**.
  Ayrıntılar: `rapor/asama_karsilastirma.md`.
