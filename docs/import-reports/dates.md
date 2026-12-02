# Tarih zenginleştirme raporu (AB ve TR)

## AB kuralları

Üreten: `scripts/enrich_dates.py`. Tablo: `sources/eu_amendment_dates.json` (45 tüzük).

- Değişiklik tüzüğüne bağlı AB kuralı: 793
- Geçiş tarihi (placing/availability) dolu olan: 115
- Maddeye özgü tüzük hükmü uygulanan: 54
- Satır dipnotundan geçiş tarihi alınan: 103
- applies_from hâlâ boş: 0

## Tüzük başına kural sayısı

| İşaret | Tüzük | Kural | applies_from | placing | availability |
|---|---|---|---|---|---|
| M1 | COMMISSION REGULATION (EU) No 344/2013 | 178 | 2013-07-11 | — | — |
| M2 | COMMISSION REGULATION (EU) No 483/2013 | 1 | 2014-04-01 | — | — |
| M3 | COMMISSION REGULATION (EU) No 658/2013 | 25 | 2013-09-01 | — | — |
| M4 | COMMISSION REGULATION (EU) No 1197/2013 | 29 | 2013-07-11 | — | — |
| M5 | COMMISSION REGULATION (EU) No 358/2014 | 5 | 2014-04-30 | 2014-10-30 | 2015-07-30 |
| M6 | COMMISSION REGULATION (EU) No 866/2014 | 5 | 2014-08-29 | — | — |
| M7 | COMMISSION REGULATION (EU) No 1003/2014 | 1 | 2015-07-16 | 2015-07-16 | 2016-04-16 |
| M8 | COMMISSION REGULATION (EU) No 1004/2014 | 2 | 2015-04-16 | 2015-04-16 | 2015-10-16 |
| M9 | COMMISSION REGULATION (EU) 2015/1190 | 9 | 2015-08-10 | — | — |
| M10 | COMMISSION REGULATION (EU) 2015/1298 | 1 | 2015-08-18 | 2016-02-18 | 2016-02-18 |
| M11 | COMMISSION REGULATION (EU) 2016/314 | 1 | 2016-03-25 | 2017-03-25 | 2017-03-25 |
| M12 | COMMISSION REGULATION (EU) 2016/621 | 2 | 2016-05-12 | — | — |
| M13 | COMMISSION REGULATION (EU) 2016/622 | 2 | 2016-05-12 | — | — |
| M14 | COMMISSION REGULATION (EU) 2016/1120 | 2 | 2016-08-01 | — | — |
| M18 | COMMISSION REGULATION (EU) 2017/237 | 16 | 2017-03-03 | — | — |
| M22 | COMMISSION REGULATION (EU) 2017/1224 | 1 | 2017-07-27 | 2018-01-27 | 2018-04-27 |
| M23 | COMMISSION REGULATION (EU) 2017/1410 | 3 | 2017-08-23 | 2019-08-23 | 2021-08-23 |
| M24 | COMMISSION REGULATION (EU) 2017/1413 | 1 | 2017-08-24 | 2018-02-24 | 2018-05-24 |
| M25 | COMMISSION REGULATION (EU) 2017/2228 | 2 | 2017-12-25 | 2018-09-25 | 2018-12-25 |
| M26 | COMMISSION REGULATION (EU) 2018/885 | 2 | 2018-07-11 | — | — |
| M27 | COMMISSION REGULATION (EU) 2018/978 | 3 | 2018-08-01 | 2019-05-01 | 2019-08-01 |
| M29 | COMMISSION REGULATION (EU) 2019/680 | 1 | 2019-05-22 | — | — |
| M30 | COMMISSION REGULATION (EU) 2019/681 | 1 | 2019-05-22 | 2019-11-22 | 2020-02-22 |
| M31 | COMMISSION REGULATION (EU) 2019/698 | 2 | 2019-05-27 | 2019-11-27 | 2020-02-27 |
| M32 | COMMISSION REGULATION (EU) 2019/831 | 222 | 2019-06-12 | — | — |
| M34 | COMMISSION REGULATION (EU) 2019/1857 | 1 | 2019-11-27 | — | — |
| M35 | COMMISSION REGULATION (EU) 2019/1858 | 1 | 2019-11-27 | — | — |
| M36 | COMMISSION REGULATION (EU) 2019/1966 | 36 | 2020-05-01 | — | — |
| M37 | COMMISSION REGULATION (EU) 2020/1682 | 2 | 2020-12-03 | — | — |
| M38 | COMMISSION REGULATION (EU) 2020/1683 | 10 | 2020-12-03 | — | — |
| M39 | COMMISSION REGULATION (EU) 2020/1684 | 1 | 2020-12-03 | — | — |
| M40 | COMMISSION REGULATION (EU) 2021/850 | 16 | 2021-10-01 | — | — |
| M41 | COMMISSION REGULATION (EU) 2021/1099 | 2 | 2021-07-26 | — | — |
| M42 | COMMISSION REGULATION (EU) 2021/1902 | 22 | 2022-03-01 | — | — |
| M43 | COMMISSION REGULATION (EU) 2022/135 | 1 | 2022-02-21 | — | — |
| M44 | COMMISSION REGULATION (EU) 2022/1176 | 2 | 2022-07-28 | — | — |
| M46 | COMMISSION REGULATION (EU) 2022/1531 | 15 | 2022-12-17 | — | — |
| M47 | COMMISSION REGULATION (EU) 2022/2195 | 5 | 2022-12-01 | — | — |
| M48 | COMMISSION REGULATION (EU) 2023/1490 | 31 | 2023-12-01 | — | — |
| M49 | COMMISSION REGULATION (EU) 2023/1545 | 61 | 2023-08-16 | — | — |
| M50 | COMMISSION REGULATION (EU) 2024/858 | 5 | 2024-04-04 | — | — |
| M51 | COMMISSION REGULATION (EU) 2024/996 | 9 | 2024-04-24 | — | — |
| M52 | COMMISSION REGULATION (EU) 2025/877 | 22 | 2025-09-01 | — | — |
| M53 | COMMISSION REGULATION (EU) 2026/78 | 21 | 2026-05-01 | — | — |
| M54 | COMMISSION REGULATION (EU) 2026/909 | 13 | 2026-05-18 | — | — |

## Çakışmalar (dosyadaki değer korunmuştur)

Yok.

## Tabloda bulunamayan işaretler

Yok.

## applies_from hâlâ boş

Yok.

## Satır içinde 'As from' tarihi olan kurallar (elle kontrol)

Bu tarihler sütun metninin içinde (ör. 'As from 3 September 2017: 0,5 %'); dates alanına aktarılmadı.

- EU-III-200: 2018-03-03
- EU-III-206: 2018-03-03
- EU-III-211: 2018-03-03
- EU-III-243: 2018-03-03
- EU-III-272: 2018-03-03
- EU-III-298: 2017-09-03
- EU-III-299: 2017-09-03, 2018-03-03
- EU-III-300: 2017-09-03, 2018-03-03
- EU-III-301: 2017-09-03, 2018-03-03
- EU-III-302: 2017-09-03, 2018-03-03
- EU-III-303: 2017-09-03, 2018-03-03
- EU-III-304: 2017-09-03
- EU-III-305: 2017-09-03, 2018-03-03
- EU-III-315: 2021-06-03, 2021-12-03
- EU-III-316: 2021-06-03, 2021-12-03
- EU-III-317: 2021-06-03
- EU-III-318: 2021-06-03
- EU-III-319: 2021-06-03, 2021-12-03
- EU-III-320: 2021-06-03
- EU-III-8c: 2017-09-03, 2018-03-03
- EU-III-9a: 2018-03-03
- EU-III-9b: 2017-09-03, 2018-03-03

# TR kuralları: geçiş tarihleri (Word dipnotları)

TR'de applies_from içe aktarıcıda üretilir (asıl metin 2023-11-08; RG 32480 satırları 2024-03-05, RG 05.03.2024/32480 Madde 6: 'yayımı tarihinde yürürlüğe girer'). Burada yalnız satıra bağlı dipnotlardaki piyasaya arz / piyasada bulundurma tarihleri doldurulur.

- Satır dipnotunda geçiş tarihi olan TR kuralı: 66

| Ek | Dipnot | Tarihler | Kural sayısı |
|---|---|---|---|
| III | (33) | arz 2022-08-21, bulundurma 2022-11-21 | 1 |
| III | (34) | arz 2023-07-01, bulundurma 2024-01-01 | 1 |
| III | (35) | arz 2023-07-01, bulundurma 2024-01-01 | 1 |
| III | (37) | arz 2026-07-31, bulundurma 2028-07-31 | 2 |
| III | (38) | arz 2026-07-31, bulundurma 2028-07-31 | 13 |
| III | (40) | arz 2026-07-31, bulundurma 2028-07-31 | 45 |
| VI | (6) | arz 2023-01-28, bulundurma 2023-07-28 | 2 |
| VI | (8) | arz 2025-01-01, bulundurma 2025-07-01 | 1 |

## Çakışmalar (dosyadaki değer korunmuştur)

Yok.
