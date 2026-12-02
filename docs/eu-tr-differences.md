# AB–TR Sapma Tablosu (pilot)

## Mevzuat farkları

| Kural | Sapma tipi | AB | TR | Durum |
|---|---|---|---|---|
| Ek II 1394–1397 (bor bileşikleri) | AB'de var, TR'de yok | Yasak (2019/831, M32) | TR Ek II'de yok (1393'ten 1400'e atlıyor) | Taranmış RG ile teyit edilecek |
| Ek II 1725–1767 (43 madde) | AB'de var, TR'de yok | Yasak (2024/858, 2024/996, 2025/877, 2026/78, 2026/909) | TR'nin son değişikliği Mart 2024 | Liste: import-reports/eu-tr-annex-ii-comparison.md |
| Ek II 1580 Simoksanil | CAS farkı | 57966-95-7 ve 166900-80-7 | Yalnızca 57966-95-7 | Kontrol edilecek |
| 2023/1545 alerjen satırları (III-328 Amyl Salicylate ve 58 satır daha; liste: import-reports/dates.md) | Tarih, sistematik 1 gün | "may be placed … until 31 July 2026 / made available until 31 July 2028" → yasağın ilk günü 2026-08-01 / 2028-08-01 | "31 Temmuz 2026 tarihinden itibaren piyasaya arz edilemez … 31 Temmuz 2028 tarihinden itibaren piyasada bulundurulamaz" → 2026-07-31 / 2028-07-31 | Uzmana sorulacak (çeviri farkı olabilir; TR metni AB'den 1 gün önce yasaklıyor) |
| III-376 Retinol | AB'de var, TR'de yok | Sınır + uyarı (M51, 2024/996) | TR konsolide eklerde bulunamadı | Teyit edilecek |
| IV-142 Gümüş (boyar madde) | Kapsam ve sınır farklı | Yalnız dudak ürünleri ve far, %0,2; toz, 100 nm-1 mm (2026/78, M53) | Her üründe, sınırsız | Uzmana sorulacak |
| V-7 o-Fenilfenol | Kapsam ve koşul farklı | Sodyum tuzu eklendi (132-27-4), birlikte kullanımda toplam sınır, solunum yasağı (2026/78, M53) | Yalnız asit hali, bu koşullar yok | Uzmana sorulacak |
| V-23 Triklokarban | Koşul farklı | Ağız gargarası hariç; 6 yaş altı diş macununda yasak + etiket uyarısı (2024/996, M51) | Bu koşullar yok | Uzmana sorulacak |
| V-25 Triklosan | Koşul farklı | Yalnız (a) listesi %0,3; ağız gargarası satırı kaldırıldı; 3 yaş altı diş macununda yasak + etiket uyarısı (2024/996, M51) | (b) %0,2 satırı duruyor; çocuk koşulu ve uyarı yok | Uzmana sorulacak |
| V-61 Gümüş çinko zeolit | AB'de izinli, TR'de yok | Yeni izinli koruyucu (2026/909, M54) | Ek V'te yok | Teyit edilecek |
| VI-18 4-Metilbenziliden kafur | AB'de yasak, TR'de izinli | Ek VI'dan çıkarıldı, Ek II 1730'da yasak (2024/996, M51) | Ek VI'da %4'e kadar izinli UV filtresi | En önemli bulgu |
| VI-28 DHHB | Koşul farklı | DnHexP safsızlığı ≤ 10 ppm (2026/909, M54) | Safsızlık sınırı yok | Uzmana sorulacak |
| III-1a Borik asit, boratlar | AB'de yasak, TR'de izinli | Ek III/1a silinmiş; borik asit (10043-35-3) Ek II 1395'te yasak (2019/831, M32) | Ek III/1a'da talk %5, ağız bakım %0,1, diğer %3 (borik asit olarak) sınırlarıyla izinli | En önemli bulgulardan; Ek II 1394–1397 eksikliğiyle birlikte değerlendirilmeli |
| III-311 TPO (75980-60-8) | AB'de yasak, TR'de izinli | Ek III/311 silinmiş; Ek II 1731'de yasak (2025/877, M52) | Ek III/311'de yapay tırnak sistemlerinde %5,0, yalnız profesyonel kullanım | En önemli bulgulardan |
| III-24 Suda çözünen çinko tuzları, III-75, VI-28 DHHB | Geçiş tarihi yalnız AB'de | 2026/909 (M54) ile değişti; uyumsuz ürün 2027-01-01'den arz, 2028-07-01'den bulundurma yasak | Bu değişiklik TR'de yok | VI-28 satırı yukarıda; geçiş tarihleri dates.md'de |
| III-70 Citral | Metin ve tarih farklı | 2026/909 (M54) ile yeniden değişti; arz yasağı 2027-01-01, bulundurma 2028-08-01 | 2023/1545 sürümü (RG 32480); arz yasağı 2026-07-31, bulundurma 2028-07-31 | Uzmana sorulacak |
| Ek V ön açıklaması: formaldehit salan maddeler | Etiket metni ve tarih farklı | Uyarı metni "releases formaldehyde" (formaldehit salar); uyumsuz ürün 2024-08-01'den arz, 2026-08-01'den bulundurma yasak | Uyarı metni "formaldehit içerir"; 2024-07-31 / 2026-07-31 | Uzmana sorulacak (anlam farkı: "salar" ≠ "içerir"); definitions/preamble.json |

## Kaynak veri kalitesi bulguları (otomatik aktarımda yakalanan)

| Kural | Sorun | AB'de | TR'de | Not |
|---|---|---|---|---|
| II-1137 İzobutil nitrit | CAS kontrol hanesi hatalı | 542-56-2 (hatalı) | 542-56-3 (doğru) | Hata AB konsolide metninde |
| III-157 Rose ketone | CAS kontrol hanesi hatalı | 23726-92-3 (doğru) | 23726-92-2 (hatalı) | Hata TR konsolide eklerinde |
| III-298, III-305 | Word'de INCI ve CAS aynı hücrede, sütunlar kaymış | - | Var | import_annex_iii.py ile otomatik hizalanıyor (2026-11-25) |
| III-306 Yer fıstığı yağı | İçe aktarıcı CAS/EC kaybetmişti | - | Word'de 61789-57-9 ve 277-298-6 var, kuralda yoktu | import_annex_iii.py düzeltildi (2026-11-25), kural yeniden üretildi |
| III-157 Rose ketone 4 | INCI yazımı farklı | Rose ketone 4 (Damascenone) | Rose ketone 4 (Damascone) | TR metin hatası olabilir; taranmış RG ile kontrol edilecek |
| AB Ek II madde adları (~100) | PDF okumasında alt simge rakamlar kaymış | "Alkanes, C , monochloro 10-13"; EU-II-1047'ye komşu satırın rakamları yapışmış | - | Adlar konsolide HTML'den alınarak düzeltildi (2026-11-26) |
| III-306 Yer fıstığı yağı | TR INCI yazımı | Peanutamide MEA | Peanutamid MEA, "Sodium Peanutamphoacet ate" | TR metin hatası; TR INCI listesi bu yüzden AB yazımıyla bölünemedi |
| II-1712 Fluopikolit | CAS ve EC sütunları yer değiştirmiş | Var | Var | TR, AB'den aynen devralmış |
| II-331, 725, 736, 740, 755, 760, 761, 762, 1019, 1020, 1021, 1084, 1091, 1103, 1198 | EC sütununda CLP indeks numarası | Var | Var | TR, AB'den aynen devralmış |
| II-1368, 1369 | TR metninde "saç boyalarında" ifadesi düşmüş | Saç boyasında yasak | "...N32kullanıldığında" | TR .docx aktarım hatası olabilir, taranmış RG ile kontrol edilecek |
| II-1114, 1122, 1133 | Word tablosunda bozuk hücre düzeni | - | Var | Yalnızca TR .docx |
| III-21 Kinin | TR Word hücresi "(b) %0,2 (kinin" ile bitiyor | (b) 0,2 % (as quinine base) | Esas ifadesi eksik | (b) sınırı TR'de yapılandırılamadı (check_symmetry KNOWN) |
| III-96 | TR metninde (a), (b) etiketleri yok | (a) … (b) … (c) | "%1,0 saf kokularda %0,4 tuvalet sularında (c) …" | Sonraki etiket (c) olduğu için parçalar (a), (b) sayıldı |
| III-88 | TR hücresinde cümle iki kez yazılmış | - | "Peroksit değeri 20 mmol/L’den az (15)" yinelenmiş | Yinelenen koşul bir kez yazılır |
| III-222 | AB metninde birim yazım hatası | "50 μg m/kg" | 50 μg/kg | μg/kg olarak okundu |
| V-7 | AB metninde kapanmayan parantez | "(a) 0,2 % (as phenol" | - | "(as phenol)" olarak okundu |
| III-2a, III-15a | İç içe (i)/(ii) bentleri | III-15a'da (b)(i)/(ii) etiketleri g sütununda kayıp | III-2a'da (i)/(ii) etiketsiz | İki dilde de elle yapılandırılmalı (check_symmetry KNOWN) |
| V-23 Triklokarban | TR Word hücresinde kelime içi satır sonu | 3,3',4,4'-Tetrachloroazoxybenzene < 1 ppm | "3,3',4,4'-Tetrak loroazoksibenzen <1 ppm" | Yapılandırılmış metinde birleştirildi (definitions/text_fixes.json); kaynak alanları aynen |
| V-39 / V-57, III-15a/15d | Dipnot numaraları ve konumları iki metinde farklı olabilir | AB dipnotu satır bağlantısıyla | TR dipnotu satırdaki "(N)" işaretiyle | Her dil kendi dipnot listesinden okunur; anlam karşılaştırması check_symmetry ile |
| IV-59 | TR metninde "Mukoz membrana" ifadesi düşmüş | Mukoz membranda kullanılmaz | "uygulanan ürünlerde kullanılmamalıdır." | TR .docx aktarım hatası olabilir, taranmış RG ile kontrol edilecek |

## Geri çekilen bulgular

| Kural | İlk iddia | Neden geri çekildi | Tarih |
|---|---|---|---|
| V-3 Salisilik asit | TR'de ağız/solunum yasağı ve tuzlarda şampuan istisnası yok | Word satırının yalnızca ilk alt satırı okunmuştu; tam satırda hepsi var | 2026-11-24 |
| VI-27a TiO2 nano | TR i sütunu (etiket uyarısı) boş | Aynı neden; TR i sütununda dudak uyarısı var | 2026-11-24 |
| III-44 | TR metninde (a)/(b) alt bent etiketleri yok; aerosol yasağı ve pH < 4 tüm satıra uygulanmış | Etiketler TR Word dosyasında Word otomatik numaralandırması olarak duruyor; betik bunları okumuyordu (kullanıcı elle doğrulamada buldu). scripts/docx_text.py ile düzeltildi; TR metni AB ile aynı | 2026-11-25 |
