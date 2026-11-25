# Karar Günlüğü

| Tarih | Karar | Gerekçe | Kim |
|---|---|---|---|
| 2026-11-19 | Proje deposu kuruldu (private, MIT lisans) | Formda MIT taahhüt edildi, yayın 6. ayda | MA |
| 2026-11-19 | Kaynaklar donduruldu: AB CELEX 02009R1223-20260518; TR RG 32184 mük. + RG 32480 (konsolide) | Bu tarihte en güncel sürümler | MA |
| 2026-11-19 | TR ekleri mevzuat.gov.tr konsolide .docx dosyasından ayrıştırılacak, OCR gerekmiyor | Seçilebilir metinli konsolide ekler bulundu | MA |
| 2026-11-19 | Mevzuat dosyaları repoya konmaz, manifestte SHA-256 ile kayıtlı | Yeniden dağıtım yapılmaması | MA |
| 2026-11-19 | Kural kayıtları JSON, her kural ayrı dosya, ad: ÜLKE-EK-SATIRNO.json | Okunabilirlik ve satır bazında takip | MA |
| 2026-11-19 | Tarihler 'yasağın başladığı ilk gün' olarak tutulur (YYYY-AA-GG) | AB 'until' ve TR 'itibaren' ifadelerini karşılaştırılabilir kılmak için | MA |
| 2026-11-19 | Kaynakta olmayan bilgi null, açık soru notes alanına | Uydurma kural üretmeme ilkesi | MA |
| 2026-11-19 | Ek II özel tipleri (çoklu CAS, CAS'sız grup, istisna, sınır değerli) elle pilotlanmadı; şablona ve parser'a doğrudan eklenecek | Tek kişilik ekipte zaman tasarrufu | MA |
| 2026-11-20 | Ek IV için colour_index alanı; hariç tutulan ürünler excluded_product_types | Ek IV kimliği CI numarası | MA |
| 2026-11-20 | Etiket uyarıları warnings alanında kelimesi kelimesine | Etiket kontrolünde birebir karşılaştırma | MA |
| 2026-11-20 | Formülasyondan kontrol edilemeyen koşullar unrepresentable_conditions alanında; motor çekimser kalır | Formdaki çekimser mimari taahhüdü | MA |
| 2026-11-20 | TR karşılığı bulunamayan AB kuralına tr_counterpart: null; "TR'de serbest" denmez, "TR konsolide eklerde bulunamadı" denir | Yokluk iddiasını abartmamak | MA |
| 2026-11-20 | Kural şablonu v0.1 (schema/rule.schema.json, JSON Schema Draft 2020-12) | Formdaki JSON Schema doğrulama taahhüdü; 13 pilot kuraldan çıkarıldı | MA |
| 2026-11-20 | Ürün tipleri, kullanıcı grupları ve hesap bazları kapalı sözlük (enum); yeni değer önce şablona eklenir | Sistemin anlamadığı koşulun sessizce geçmemesi | MA |
| 2026-11-20 | Her kural ekleme/değişikliğinden sonra validate_rules.py çalıştırılır; hata 0 olmadan commit yapılmaz | Kalite kontrolü | MA |
| 2026-11-20 | TR Ek II, import_tr_annex_ii.py ile .docx'ten otomatik aktarıldı (1690 giriş) | Elle aktarım yerine tekrarlanabilir program | MA |
| 2026-11-20 | Şablona hair_dye_products ve eyelash_dye_products ürün tipleri eklendi | Ek II'de ~150 satır yalnızca saç/kirpik boyasında yasak | MA |
| 2026-11-20 | Otomatik aktarılan kurallar status: draft; şüpheliler notes alanında "ELLE KONTROL" ve raporda listeli | Otomatik aktarım ≠ doğrulanmış | MA |
| 2026-11-20 | Otomatik aktarım doğruluğu rastgele örneklemle (seed 2026, n=20) ölçülür | Hakem için tekrarlanabilir doğrulama | MA |
| 2026-11-21 | AB Ek II, import_eu_annex_ii.py ile PDF'ten aktarıldı (pdfplumber, kelime konumuna göre sütun ayırma); HTML'e gerek kalmadı | PDF'te metin katmanı var, sütun konumları sabit | MA |
| 2026-11-21 | AB'de "Moved or deleted" olan 25 giriş için kural dosyası üretilmez, raporda listelenir | Kaldırılmış giriş kural değildir | MA |
| 2026-11-21 | AB–TR Ek II eşleştirmesi numara + CAS örtüşmesiyle yapılır; CAS örtüşmezse bağlantı kurulmaz | Emin olunmayan yerde bağlantı kurmamak | MA |
| 2026-11-21 | Kaynaktaki hatalı CAS kural dosyasında aynen tutulur, notes alanında belirtilir; validate_rules bunu bilgi olarak gösterir | Kaynağa sadakat; düzeltme kaynağı değiştirmek olur | MA |
| 2026-11-24 | Şablon v0.2: raw_columns alanı eklendi; restriction kurallarında limits yalnızca auto_checked/human_verified için zorunlu | Yapılandırılmamış kural taslak kalır, doğrulanmış sayılamaz | MA |
| 2026-11-24 | TR Ek V/VI aktarımında yalnızca basit sınırlar sayıya çevrilir; diğerleri raw_columns'ta kalır | Yanlış yapılandırma riskini önlemek | MA |
| 2026-11-24 | TR-V-3 ve TR-VI-27a düzeltildi; 2B'deki iki AB–TR farkı geri çekildi | Word'de çok satırlı hücrelerin yalnızca ilk satırı okunmuştu | MA |
| 2026-11-24 | AB Ek V-VI, EUR-Lex HTML'inden aktarıldı (aynı 20260518 sürümü, manifestte kayıtlı) | HTML'de tablo hücreleri etiketli; 9 sütunlu tablolarda PDF'ten güvenilir | MA |
| 2026-11-24 | AB-TR Ek V-VI karşılaştırmasında koşul metinleri değil, koşul sütunlarının dolu/boş olması karşılaştırıldı | Metinler farklı dilde; içerik karşılaştırması ayrı adımda | MA |
| 2026-11-24 | Ek IV (AB HTML + TR .docx) tek programla aktarıldı; standart ürün tipi ifadeleri kapalı sözlüğe çevrildi | Ek IV'te ürün tipi sütunu birkaç sabit ifadeden oluşuyor | MA |
| 2026-11-24 | Şablona rinse_off_products ve eye_products ürün tipleri eklendi | Ek IV koşulları | MA |
| 2026-11-25 | Şablona yeni ürün tipleri (leave_on_products, inhalation_exposure_products, nail_products, hair_products, face_products, body_products, hand_products, foot_products, lip_products, deodorants_antiperspirants, sunscreen_products, children_under_3_products, unmapped_scope) ve eşdeğerlik alanları (as_equivalent, equivalent_to) eklendi | Ek III, V ve VI otomatik aktarım kategorilerini, eşdeğerlik bazlı sınırları ve deodorantlara özgü ayrı konsantrasyon limitlerini karşılamak için | MA |
| 2026-11-25 | validate_rules.py anlamsal tutarlılık kontrolleriyle genişletildi; ester bazlı limitler (single_ester, mixture_of_esters) kapsam çelişkisinden muaf tutuldu | Kapsam-limit uyumsuzluklarını, eksik inhalasyon kısıtlarını ve bölünmüş INCI parçalarını otomatik yakalamak için (4643 dosya, 0 hata) | MA |
| 2026-11-25 | scope_parser v0.3: İngilizce istisna kalıpları (with the exception of / except / other than / excluding / no use in), Türkçe ön-ek yapısı (X hariç / X dışında / X'te kullanılmamalıdır), olumlu kapsam yalnız ürün tipi sütunundan, Ek II'de yalnız "when used in / kullanıldığında" bağlamı; 42 regresyon testi (tests/test_scope_parser.py) | Denetimde "…hariç tüm ürünler" ifadelerinin ters çevrildiği (ör. EU-V-23, EU/TR-III-96, TR-IV-3) ve Ek II saç boyası yasaklarının tüm saç ürünlerine genişletildiği bulundu | MA |
| 2026-11-25 | İçe aktarıcılar ortak koruma kuralı kullanır (scripts/rule_protection.py): status ≠ draft, notes "Otomatik aktarım (" ile başlamıyor ya da elle eklenen alan (warnings, unrepresentable_conditions vb.) varsa dosya ezilmez | Eski alt dize kontrolü EU-V-56 ("Otomatik aktarım sonrası…") ve EU-V-12a'yı (elle eklenen uyarılar) ezecekti | MA |
| 2026-11-25 | EUR-Lex ▼B/▼M ve ————— işaretleri hücre içeriğinden temizlenir (scripts/source_text.py); değişiklik tüzüğü satır düzeyinde okunmaya devam eder | INCI eşleştirmesini bozuyordu (ör. "steartrimonium chloride ▼B") | MA |
| 2026-11-25 | Ek III'teki "See 226" / "226'ya bakınız" yönlendirme satırları kural dosyası olarak üretilmez (EU/TR-III-202, 205 kaldırıldı) | Yönlendirme kural değildir | MA |
| 2026-11-25 | validate_rules.py'ye ters kapsam, sütun kayması, ▼ işareti (HATA) ve CAS/EC sayı uyuşmazlığı (BİLGİ) kontrolleri eklendi | Bu hatalar eski doğrulayıcıdan 0 hatayla geçiyordu | MA |
