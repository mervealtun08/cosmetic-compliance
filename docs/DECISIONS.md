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