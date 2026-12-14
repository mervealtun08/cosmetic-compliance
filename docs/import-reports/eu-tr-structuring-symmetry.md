# AB–TR yapılandırma simetrisi

Üreten: `scripts/check_symmetry.py` (`enrich_conditions.py`'den sonra). Aynı numaralı AB ve TR kuralının `structuring` durumları karşılaştırılır; bir dilde tam, ötekinde yok/kısmi olması çoğu zaman ayrıştırıcının bir kalıbı tanımadığını gösterir.

- Karşılaştırılan çift: **2286**
- Asimetrik çift: **14** (açıklanmamış: **0**)

| No | Alan: AB / TR | Tür | Gerekçe |
|---|---|---|---|
| II-1368 | other_conditions: None / none | tr_kaynak_kusuru | TR Word hucresi '... (Direct Blue 86; CI 74180) N29,N30,N31,N32kullanildiginda': 'sac boyasinda madde olarak' ifadesi kaynakta yok; AB'de kapsam hair_dye_products. |
| II-1369 | other_conditions: None / none | tr_kaynak_kusuru | TR Word hucresi '... (Pigment Green 7; CI 74260) N29,N30,N31,N32kullanildiginda': 'sac boyasinda madde olarak' ifadesi kaynakta yok; AB'de kapsam hair_dye_products. |
| II-1597 | other_conditions: complete / None | gercek_fark | AB adi 'with the exception of silver zinc zeolite under ... entry 61 in Annex V'; TR adi yalniz 'Gumus cinko zeolit' ve TR Ek V'te 61. sira yok (TR'de istisna yok). |
| III-21 | limits: complete / partial | tr_kaynak_kusuru | TR Word hucresi '(b) %0,2 (kinin' ile bitiyor; esas ifadesi eksik. |
| III-24 | scope: complete / not_applicable | gercek_fark | AB f sutununda dort bent (yas gruplarina gore dis macunu, agiz gargarasi, diger urunler); TR satirinda f bos, tek sinir tum urunlere. |
| III-57 | limits: complete / none | tr_kaynak_kusuru | TR Word hucresinde (a)/(b) degerleri ayri satirda degil ve etiketsiz ('% 3,5 (stronsiyum olarak) ... % 2,1 ...'); AB HTML'de her deger kendi bent satirinda. Etiketsiz coklu deger bende baglanmaz (DECISIONS 52). |
| III-70 | limits: complete / not_applicable; scope: partial / not_applicable | gercek_fark | AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md). |
| III-75 | limits: complete / not_applicable; scope: partial / not_applicable | gercek_fark | AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md). |
| IV-142 | limits: complete / not_applicable; other_conditions: not_applicable / complete; scope: complete / not_applicable | gercek_fark | AB dudak urunleri/far icin %0,2 sinir getirdi; TR satirinda yalniz 'E 174(*)' saflik olcutu var. |
| IV-59 | scope: complete / none | tr_kaynak_kusuru | TR Word hucresi yalniz 'uygulanan ürünlerde kullanılmamalıdır.' (urun tipi sozcugu kaynakta yok); AB 'Not to be used in products applied on mucous membranes'. |
| V-23 | label_warnings: complete / not_applicable; scope: complete / not_applicable | gercek_fark | AB '6 yas alti cocuklar icin dis macununda kullanilmaz' kosulu ve etiket uyarisi var; TR'de yok. |
| V-25 | other_conditions: complete / not_applicable; label_warnings: complete / not_applicable | gercek_fark | TR eski metin: (b) agiz calkalama suyu %0,2 hala izinli, dis macunu/cocuk kosulu ve etiket yok; TR (a) bendinde urunler noktalamasiz siralandigi icin sinir urun tipine baglanamadi. |
| V-7 | other_conditions: complete / not_applicable | gercek_fark | AB h sutununda birlesik konsantrasyon, inhalasyon ve agiz urunu yasagi var; TR satirinda h bos. |
| VI-28 | other_conditions: complete / not_applicable | gercek_fark | AB DnHexP safsizlik siniri (10 ppm) ekledi; TR'de h bos (docs/eu-tr-differences.md). |
