# AB–TR yapılandırma simetrisi

Üreten: `scripts/check_symmetry.py` (`enrich_conditions.py`'den sonra). Aynı numaralı AB ve TR kuralının `structuring` durumları karşılaştırılır; bir dilde tam, ötekinde yok/kısmi olması çoğu zaman ayrıştırıcının bir kalıbı tanımadığını gösterir.

- Karşılaştırılan çift: **2286**
- Asimetrik çift: **10** (açıklanmamış: **0**)

| No | Alan: AB / TR | Tür | Gerekçe |
|---|---|---|---|
| III-15a | limits: none / partial; other_conditions: complete / partial | elle | Ic ice (b)(i)/(ii) bentleri; AB g metninde (b)(i)/(ii) etiketleri kayip. Iki dilde de elle yapilandirilmali. |
| III-21 | limits: complete / partial | tr_kaynak_kusuru | TR Word hucresi '(b) %0,2 (kinin' ile bitiyor; esas ifadesi eksik. |
| III-2a | other_conditions: partial / complete | elle | Ic ice (a)(i)/(ii) bentleri; AB h metninde (i)/(ii) etiketli, TR'de etiketsiz. Iki dilde de elle yapilandirilmali. |
| III-70 | limits: partial / not_applicable | gercek_fark | AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md). |
| III-75 | limits: partial / not_applicable | gercek_fark | AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md). |
| IV-142 | limits: complete / not_applicable; other_conditions: not_applicable / complete | gercek_fark | AB dudak urunleri/far icin %0,2 sinir getirdi; TR satirinda yalniz 'E 174(*)' saflik olcutu var. |
| V-23 | label_warnings: complete / not_applicable | gercek_fark | AB '6 yas alti cocuklar icin dis macununda kullanilmaz' kosulu ve etiket uyarisi var; TR'de yok. |
| V-25 | limits: complete / partial; other_conditions: complete / not_applicable; label_warnings: complete / not_applicable | gercek_fark | TR eski metin: (b) agiz calkalama suyu %0,2 hala izinli, dis macunu/cocuk kosulu ve etiket yok; TR (a) bendinde urunler noktalamasiz siralandigi icin sinir urun tipine baglanamadi. |
| V-7 | other_conditions: complete / not_applicable | gercek_fark | AB h sutununda birlesik konsantrasyon, inhalasyon ve agiz urunu yasagi var; TR satirinda h bos. |
| VI-28 | other_conditions: complete / not_applicable | gercek_fark | AB DnHexP safsizlik siniri (10 ppm) ekledi; TR'de h bos (docs/eu-tr-differences.md). |
