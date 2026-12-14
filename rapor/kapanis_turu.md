# Kural kütüphanesi kapanış turu (2026-12-14)

Şema v1.9/v2.0 → **v2.4**. Bütün sayılar `scripts/kapanis_olcum.py` ile, aynı tanımla, tur öncesi yedek
(`rules_yedek_2026-12-14_kapanis_oncesi`, git `4cb0a5ba`) ve tur sonrası `rules/` üzerinde ölçüldü
(`rapor/kapanis/olcum_oncesi.json`, `olcum_sonrasi.json`). Alan düzeyindeki farkın kanıtı:
`scripts/kapanis_kanit.py` (`rapor/kapanis/g11_g23_kanit.md`): tur öncesine göre hiçbir alan silinmedi, yalnız
beklenen yollar değişti.

## Altyapı (zincirin idempotent olması)

İlk ölçüm: zincir baştan çalışınca önceki turun zincir dışı yazdığı alanlar kayboluyordu (`verification` 4625,
`covers_salts` 818, K-35'in 6 kapsam düzeltmesi, III-15a). Kapanış turunda:

- `scripts/zincir.py`: bütün zinciri sırayla çalıştırır; sonuna `scripts/kutuphane_son.py` (covers_salts,
  provenance, verification; tarih yalnız içerik değiştiyse güncellenir).
- K-35 kapsam tablosu ve III-15a elle düzeltmesi kök nedenden zincirin içine alındı (aşağıda).
- **Sonuç:** zincir iki kez çalıştırıldı; ikinci çalıştırma `rules/`, `docs/`, `definitions/` altında hiçbir dosyayı
  değiştirmedi.
- Tur sırasında bulunan ve düzeltilen bir zincir hatası: `enrich_conditions` korunan bir dosyayı yeniden yazınca
  `footnotes` anahtarı `verification`'ın arkasına düşüyor, son adım `verification`'ın arkasını kesiyordu (EU-V-56'nın
  3 dipnotu silinmişti). Anahtar sırası sabitlendi, son adım artık kesmek yerine durur.

## Görevler: öncesi / sonrası

| Görev | Ölçüt | Öncesi | Sonrası | Durum |
|---|---|---|---|---|
| 1.1 | Ek II adında koşul var, hiçbir yere yansımamış | 101 | **0** | kapandı (89 yapılandırıldı, 12 `unparsed`) |
| 1.2 | f'de bent var, limits'te karşılığı yok | 50 | 19 | kalan 19 eksikliğini ilan ediyor |
| 1.2 | `complete` dediği hâlde eksik (zorunlu) | 26 | **0** | kapandı |
| 2.1 | `unmapped_scope` olan kayıt | 24 | 20 | açık (sözlükte karşılığı yok); hepsi taslak |
| 2.2 | Ek III–VI'da `structuring.scope` olmayan | 1212 | **0** | kapandı (594 complete, 598 n/a, 15 partial, 5 none) |
| 2.3 | korunan pilotta `structuring` yok | 11 | **0** | kapandı (defterli; 5 tam, 6 eksikliğini ilan ediyor) |
| 3.1 | `max_impurity_content` tabanı yok | 57 | 4 | 53 çözüldü (49 substance, 4 raw_material) |
| 3.2 | IV-126/126a AB `min_purity` eksik | 2 | **0** | kapandı, AB–TR simetrik |
| 4.1 | notes'ta içe aktarıcı sürüm ibaresi | 4625 | **0** | kapandı; 4639 kayıtta `provenance` |
| 4.2 | tırnakla başlayan etiket uyarısı | 14 (TR 12) | 13 (TR 11) | 1 düzeltildi, 13'ü elle karar listesinde |
| 4.3 | `definitions/article_mapping.json` | yok | 3 eşleme | kapandı (bir eşleme düzeltilerek, aşağıda) |

### 1.1 Ek II adındaki koşullar

Ölçüm tanımı: Ek II adında tetikleyici (when used / except / exception / other than / excluding / kullanıldığında /
hariç / haricindeki / dışında / istisna olmak üzere / provided / shall / koşuluyla / olmalıdır); ürün tipine çevrilip
`scope`'a yazılmış "when used in … products" sayılmaz. Sınıflama: koku 64, istisna 35, "kullanıldığında" 2 = 101
(görevdeki 63/29/3 = 95 ile fark sınır vakalarında: II-450 hem koku hem "absolute hariç"; "with the exception of"
kalıbı ilk tetikleyici listesinde yoktu; II-358/360'taki ek cümleler).

- Yapılandırılan (89): `prohibited_only_for_purpose` + `purpose: fragrance_ingredient` (64), `exception_listed_in_annex`
  (`related_entries` ya da `annexes`), `exception_substance` (II-248 sodyum nitrit), `exception_as_impurity_in` (II-1241),
  `exception_natural_essence_content` (II-357/358/360).
- İşaretlenen (12, `structuring.unparsed`): EU/TR-II-1024 (başka yönetmeliğin Ek VI'sına atıf), EU/TR-II-1291 (başka
  maddenin başka maddedeki safsızlığı), EU/TR-II-450 ("absolute hariç"), EU/TR-II-358 ve 360 (ek konsantrasyon
  cümleleri), TR-II-1368/1369 (TR Word hücresi kusurlu: "…N29,N30,N31,N32kullanıldığında", "saç boyasında" yok).
- Motor: istisna kesin uygulanıyorsa (madde atıf yapılan ek girişiyle de eşleşiyor) yasak uygulanmaz; koku amacı
  belirsizse uzman; adda yapılandırılamamış koşul varsa "uygun değil" yerine uzman.

### 1.2 Eksik alt bentler

- Kök neden (i): `scope_parser` f'te eşleşmeyen bendi, başka bentler eşleştiği sürece **sessizce atlıyordu**. Artık
  her bent ayrı denetlenir; eşleşmeyen bent kapsama `unmapped_scope` ekler. g'de değeri olmayan her bent `limits[]`'e
  `no_maximum: true` girdisi olarak yazılır (ör. III-166 "(a) Oral products": önceden diş macununa yanlışlıkla
  "(b) Other products %0,002" uygulanıyordu); işlev bendine `permitted_use_purpose`.
- Kök neden (ii): AB HTML'de bendin değerleri ayrı satırlarda ve etiketsiz. Ayrıştırıcı artık kaynak satırını okur
  (`row_labeled_raw`; `raw_columns` değişmez). EU-III-15a artık TR-III-15a ile birebir aynı (elle düzeltme gereksiz);
  III-15b, III-53, III-57 AB'de de yapılandırıldı. TR'de yalnız gerçek iç içe bent (g ve h'de eşit sayıda hücre) için.
- Açık: kalan 19 kayıt `none`/`partial`/`not_applicable` ile eksikliğini ilan ediyor (ör. III-12, III-156, III-287,
  TR-III-57 kaynakta etiketsiz).

### 2.1 unmapped_scope

Yeni tipler: `depilatory_products`, `callus_softener_products`, `hair_straightening_products`, `hair_waving_products`,
`eyelash_waving_products`. K-35 tablosu zincire alındı. 8 kayıt çözüldü; 1.2'nin görünür kıldığı 4 kayıt eklendi
(III-12 "Skin products", III-15b "(c) …yalnız durulanan ürünler"). Açık kalan 20'nin metni sözlükte karşılıksız
(hidroalkolik parfüm, makyaj, toz fondöten, "eser olarak", denatüran, TR "Talk") — üst tipe genişletilmedi. Motor:
kapsamın bir kısmı eşlenmişse eşlenen tipe giren ürün normal değerlendirilir, girmeyen için "kapsam dışı" denmez.

### 2.3 Korunan pilotlar

Değer pilotun kendi alanları ile kaynak sütunlarının mekanik karşılaştırmasından (`pilot_structuring`), elle değil;
12 defter kaydı (`protected-additions.json`). EU-III-328, EU/TR-IV-49, EU/TR-V-12 tam; EU/TR-V-3 ve TR-III-328
dipnot işareti var ama `footnotes[]` yok, EU-III-376 etiket başlığı karşılanmadı, EU/TR-VI-27a nano koşulları
`unrepresentable_conditions`'ta → taslak.

### 3.1 Safsızlık eşiğinin tabanı

Yalnız kaynak metinden: "Purity criteria / impurity profile / Saflık kriterleri" ve "in the colouring agent / Boya
maddesindeki" → substance; "in the extract/oil / Ekstredeki/yağdaki" → raw_material; "impurity in X" (X kaydın kendi
maddesi; TR yazımı harf dönüşümüyle) → substance. Çözülmeyen 4: EU/TR-V-51 ("in the mixture as placed on the market"
üç değerden birine birebir uymuyor), EU/TR-III-306 (taban yazmıyor) → ilgili boyut `partial`.

### 4.2 Tırnaklı uyarılar

Ölçüt: açılış tırnağının aynı türden eşi iç içe sayımla bulunuyor, tüm tırnaklar dengeli, kalan metinde tırnak yok.
Yalnız TR-III-9a (a) düzeltildi. 13'ü `docs/import-reports/quoted-warnings-manual.md`'de nedenleriyle (görev
listesindeki TR-III-16 artık tırnakla başlamıyor; TR-III-200, 248 listede ek).

### 4.3 Madde eşlemesi — görev metninden sapma

Kaynak metinler doğrulandı: AB **Article 20 "Product claims"**, TR **Madde 23** ürün iddiaları. "Yasaklı madde
kalıntısı" hükmü AB **Article 17** ↔ TR **Madde 20**'dir. Görevdeki "Article 20 ↔ Madde 23 (kalıntı)" eşlemesi
yazılmadı; doğrulanan 17 ↔ 20 yazıldı. Ayrıca TR 22(1)(g), AB 19(1)(g)'nin tamamı değil yalnız "parfum/aroma + Ek III
'Other' sütunu" paragrafının karşılığı; eşleme paragraf düzeyinde. Motor mesajları artık yetki alanına göre atıf
yapar (AB Article 17 / 14(1)(b), TR Madde 20 / 17(1)(b)).

## Bitiriş denetimleri

1. `validate_rules.py`: 4639 dosya, 0 hata.
2. `check_symmetry.py`: 2286 çift, 14 asimetrik, açıklanmamış 0 (yeni KNOWN: II-1597, II-1368, II-1369, III-57,
   III-24, IV-59; çıkan: III-15a, III-2a).
3. Zincir iki kez: ikinci çalıştırma hiçbir dosyayı değiştirmedi.
4. Testler: hepsi geçti (yeni `tests/motor/test_kapanis_turu.py`, 8 test).

## Metrikler — kapanış turu öncesi / sonrası (tüm vakalar, n=200)

| Metrik | Öncesi | Sonrası |
|---|---|---|
| M1 (FNR) | 0,0227 | 0,0227 |
| M2 (kesinlik) | 0,9556 | 0,9556 |
| M3 (duyarlılık) | 0,9773 | 0,9773 |
| M4 (F1) | 0,9663 | 0,9663 |
| M5 / M6 / M7 | 1 / 1 / 0,9974 | 1 / 1 / 0,9974 |
| M8 (kapsama) | 0,690 | **0,675** |
| TP / FP / FN / TN | 43 / 2 / 1 / 85 | 43 / 2 / 1 / 82 |

**Beklenti karşılanmadı:** M2 değişmedi, M8 düştü. M1 artmadı (durma koşulu yok).

- M2: kalan 2 yanlış pozitif (GF-164, GF-184; 4-MBC, AB Ek II 1730) bu turun konusu değil; muhtemel referans hatası
  (hata analizi).
- M8: 3 vaka (GF-068, GF-180 salisilik asit; GF-178 retinil palmitat) "uygun"dan "uzman"a geçti. Nedenin tamamı
  Görev 2.3: EU/TR-V-3 ve EU-III-376 eskiden `structuring` alanı hiç olmadığı için hiçbir bayrağa takılmadan
  `otomatik_dogrulandi` görünüyordu; mekanik karşılaştırma eksikliği (işlenmemiş dipnotlar, karşılanmayan etiket
  başlığı) ortaya çıkardı. Bu bir gerileme değil, ölçümün kapattığı bir deliktir; pilotlar dipnotlarıyla
  tamamlanırsa (elle iş, kullanıcı kararı) üç vaka geri döner.
- Kütüphanede yanlış pozitif üreten iki sınıf (1.1, 1.2) kapandı ama test kümesinde bu sınıfa düşen başka vaka
  yoktu (GF-077 NaOH, K-37'de zaten düzeltilmişti; artık elle düzeltme değil zincir üretiyor).

## Bağımsız test kümesi (30 vaka) — kapanış turu sonrası, ayrı

| Ölçüm | Kapanış turu öncesi | **Kapanış turu sonrası** |
|---|---|---|
| TP / FP / FN / TN | 4 / 0 / 0 / 10 | 4 / 0 / 0 / 8 |
| Çekimser (referansı güvenli) | 13 | 15 |
| M1 / M2 | 0 / 1,0 | 0 / 1,0 |
| M8 | 0,500 | 0,433 |

Bağımsız kümede değişen 2 vaka yukarıdaki pilot nedenine bağlı (V-3). Kütüphane düzeltmeleri bağımsız kümenin
vakalarına bakılarak yapılmadı; ayar için yalnız tur görev listesi kullanıldı.

## Açık kalanlar

- unmapped_scope 20 kayıt (sözlük kararları kullanıcıda: makyaj, hidroalkolik parfüm, cilt ürünleri, toz fondöten).
- Pilotlar: V-3, III-328 TR dipnotları; VI-27a nano koşulları; III-376 etiket başlığı (elle).
- III-306 ve V-51 safsızlık tabanı; 13 tırnaklı uyarı (elle karar listesi).
- "Nail cuticle solvent", "Nail hardening" hâlâ üst tipe (nail_products) eşleniyor; III-98 (c) listesinde "eye shadow →
  eye_products" genişlemesi (bu turdan önce de vardı).
- TR-II-46: TR metninde Ek IV'e ilişkin kısım istisna olarak okunmuyor (AB'de istisna); TR metni belirsiz.
