# Eski (test.py v1.2) ↔ yeni motor karşılaştırması

Ortak vaka: 27 (C:\Users\Hp\Downloads\testvaka); yetki alanı bazında karşılaştırma: 54. Eski motor `--allow-draft` ile çalışmıştı (taslak kuralları kesin kararda kullandı).

- Yeni motor (kapı: tam) ile aynı karar: **42/54**
- Yeni motor (kapı: dogrulama_haric, eski motorla aynı varsayım) ile aynı karar: **36/54**

Ayrışmaların genel nedenleri:
1. Güvenilirlik kapısı: eski motor taslak kurallarla kesin 'uygun' veriyordu; yeni motor görev §2.1c gereği vermez.
2. Beyan edilmemiş bileşim: eski motor C_max'ı H(j) alıp aynı kuralı uyguluyordu; yeni motor en kötü durum aralığı sınırı keserse uzman incelemesi verir (C_min ≤ sınır < C_max).
3. Tuz→asit dönüşümü: eski motor 'as_acid' sınırlarında her zaman uzman incelemesi veriyordu; yeni motor molar katsayıyla karşılaştırır.
4. Ek II kapsamı: yeni motor 'saç boyası ürünlerinde kullanıldığında' türü ürün tipine bağlı Ek II yasaklarını ürün tipiyle sınırlar.
5. Pozitif liste (Ek V) eşleşmeyen 'koruyucu' ham madde: eski motor uzman incelemesi veriyordu; yeni motor uyarı verir (Ek V dışı koruyucu güçlendiriciler yasal olarak koruyucu sayılmaz).

## Vaka bazında ayrışmalar

| Vaka | Yetki | Eski | Yeni (tam) | Yeni (doğrulama hariç) | Yeni motorun gerekçesi (doğrulama hariç) |
|---|---|---|---|---|---|
| GF-01 | AB | uygun_degil | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | EU-VI-10 (OCTOCRYLENE): güvenilirlik kapısı: ayrıştırılamamış koşul metni var (structuring.unparsed); koşul serbest metin olarak kaldı (structuring.footnotes=partial); INPUT-VALIDATION-SUM-100: Formül yüzdeleri toplamı %100 değil: %97; kural_dogrulanmamis: EU-VI-10: doğrulanmamış kural kesin 'uygun' |
| GF-01 | TR | uygun_degil | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | TR-VI-10 (OCTOCRYLENE): güvenilirlik kapısı: ayrıştırılamamış koşul metni var (structuring.unparsed); koşul serbest metin olarak kaldı (structuring.footnotes=partial); INPUT-VALIDATION-SUM-100: Formül yüzdeleri toplamı %100 değil: %97; kural_dogrulanmamis: TR-VI-10: doğrulanmamış kural kesin 'uygun' |
| GF-02 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-02 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-05 | AB | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-05 | TR | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-06 | AB | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-06 | TR | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-09 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-09 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-10 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-10 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-11 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-11 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-12 | AB | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-12 | TR | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-15 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-15 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-17 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-17 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-19 | AB | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-19 | TR | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-20 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-20 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-23 | AB | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-23 | TR | uygun | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-24 | AB | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
| GF-24 | TR | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | Tetiklenen hiçbir kural ihlal ya da belirsizlik üretmedi |
