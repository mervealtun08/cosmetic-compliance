# Aşamaların karşılaştırması (ADIMLAR.md düzeltme turu, 2026-12-11)

Her aşama, bir önceki aşamanın üstüne eklenmiştir; aynı 200 vaka, aynı motor kodu sürüm zinciri. Kapı modu her aşamada `tam`. **Doğrulama tanımı (Aşama 1'den itibaren):** kapıdan geçen kural = `verification.status` ∈ {`otomatik_dogrulandi`, `uzman_onayli`}; hiçbir kural uzman onaylı değildir (KARARLAR K-31).

| Aşama | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 | Kesin karar | Doğru | Ayrışan |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 — başlangıç | 0,023 | 0,935 | 0,977 | 0,956 | 1,00 | 1,00 | 0,997 | 0,325 | 65 | 53 | 12 |
| 1 — doğrulama statüsü | 0,044 | 0,935 | 0,956 | 0,945 | 1,00 | 1,00 | 0,997 | 0,720 | 144 | 130 | 14 |
| 2 — covers_salts + scope | 0,044 | 0,935 | 0,956 | 0,945 | 1,00 | 1,00 | 0,997 | 0,715 | 143 | 130 | 13 |
| 3 — eksik kurallar ⚠ | 0,023 | 0,956 | 0,977 | 0,966 | 1,00 | 1,00 | 0,997 | 0,690 | 138 | 128 | 10 |

*Kesin karar* = motorun `uygun` ya da `uygun_degil` dediği vaka; *Doğru* = bunlardan referansla aynı olanlar (TP + TN); *Ayrışan* = kesin ama referanstan farklı (yanlış kesin kararlar + referansı 'uzman' olan vakada verilen kesin kararlar). Hedefler: M1 ≤ 0,05; M2–M4 ≥ 0,95; M5 = 1; M6 ≥ 0,90; M7 ≥ 0,95; M8 ≥ 0,85.

⚠ **Aşama 3 satırında bağımsız küme bilgisi kullanılmıştır.** Aşama 3'teki kütüphane/motor düzeltmeleri, bağımsız test kümesindeki (30 vaka) GF-010 ve GF-077 hatalarının analizinden çıkmıştır. Aşama 3'ün bağımsız test ve tüm-küme sayıları bu nedenle **tam bağımsız değildir**; tam bağımsız son ölçüm Aşama 2'dir.

### Ayrıntı: karışıklık sayıları ve bağımsız test (30)

| Aşama | TP | FP | FN | TN | Bağımsız test: TP/FP/FN/TN | Bağımsız test M1 | Bağımsız test M8 |
|---|---|---|---|---|---|---|---|
| 0 — başlangıç | 43 | 3 | 1 | 10 | 4/1/1/2 | 0,200 | 0,300 |
| 1 — doğrulama statüsü | 43 | 3 | 2 | 87 | 4/1/1/11 | 0,200 | 0,600 |
| 2 — covers_salts + scope | 43 | 3 | 2 | 87 | 4/1/1/11 | 0,200 | 0,600 |
| 3 — eksik kurallar ⚠ | 43 | 2 | 1 | 85 | 4/0/0/10 | 0,000 | 0,500 |

## Her aşamada durumu değişen vakalar

### Aşama 0 → 1 (1 — doğrulama statüsü): 79 vaka

| Vaka | Bölüm | Beklenen | Önce | Sonra | Etki |
|---|---|---|---|---|---|
| GF-003 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-009 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-012 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-014 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-017 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-020 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-024 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-026 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-030 | ek_kume | uzman_incelemesi_gerekli | uzman_incelemesi_gerekli | uygun | bozuldu |
| GF-031 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-032 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-033 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-036 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-041 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-042 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-046 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-049 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-050 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-051 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-055 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-059 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-060 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-061 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-068 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-069 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-071 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-078 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-079 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-080 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-084 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-088 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-089 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-090 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-092 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-095 | gelistirme | uygun_degil | uzman_incelemesi_gerekli | uygun | değişti (ikisi de referanstan farklı) |
| GF-096 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-097 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-101 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-108 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-111 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-112 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-113 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-114 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-119 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-121 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-124 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-127 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-128 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-129 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-130 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-131 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-136 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-138 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-140 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-141 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-142 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-151 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-154 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-155 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-156 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-157 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-158 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-159 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-165 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-167 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-169 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-170 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-174 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-176 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-178 | bagimsiz_test | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-179 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-180 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-185 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-188 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-189 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-194 | gelistirme | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-195 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-198 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |
| GF-200 | ek_kume | uygun | uzman_incelemesi_gerekli | uygun | düzeldi |

### Aşama 1 → 2 (2 — covers_salts + scope): 1 vaka

| Vaka | Bölüm | Beklenen | Önce | Sonra | Etki |
|---|---|---|---|---|---|
| GF-030 | ek_kume | uzman_incelemesi_gerekli | uygun | uzman_incelemesi_gerekli | düzeldi |

### Aşama 2 → 3 (3 — eksik kurallar ⚠): 5 vaka

| Vaka | Bölüm | Beklenen | Önce | Sonra | Etki |
|---|---|---|---|---|---|
| GF-010 | bagimsiz_test | uygun_degil | uygun | uzman_incelemesi_gerekli | değişti (ikisi de referanstan farklı) |
| GF-028 | ek_kume | uzman_incelemesi_gerekli | uygun_degil | uzman_incelemesi_gerekli | düzeldi |
| GF-031 | gelistirme | uygun | uygun | uzman_incelemesi_gerekli | bozuldu |
| GF-057 | bagimsiz_test | uygun | uygun | uzman_incelemesi_gerekli | bozuldu |
| GF-077 | bagimsiz_test | uygun | uygun_degil | uzman_incelemesi_gerekli | değişti (ikisi de referanstan farklı) |

## Hedefe ulaşılamayan metrikler ve kalan boşluk

Son aşamada hedefi karşılamayan metrik(ler): **M8**.

- M8 hedefi (≥ 0,85) 200 vakada en az **170** kesin karar ister; şu an **138**. Kalan boşluk: **32 vaka**.
- Not: referans kararlardan 36 tanesi zaten `uzman_incelemesi_gerekli`. Referansla birebir uyuşan bir motor bile en fazla 164/200 = 0,820 kapsamaya ulaşır; yani M8 ≥ 0,85 hedefi bu test kümesinde ancak referansın 'uzman' dediği vakalarda da kesin karar vererek tutturulabilir.

Kesin karar verilemeyen vakaların öncelikli nedeni (her vaka bir kez sayıldı):

| Neden | Vaka | Vakalar |
|---|---|---|
| taslak kural (verification.status = taslak) | 32 | GF-001, GF-002, GF-006, GF-011, GF-030, GF-034, GF-043, GF-045, GF-048, GF-053, GF-063, GF-068, GF-077, GF-081, GF-086, GF-091, GF-093, GF-102, GF-106, GF-107, GF-118, GF-122, GF-143, GF-148, GF-162, GF-166, GF-173, GF-178, GF-180, GF-190, GF-193, GF-196 |
| girdi doğrulama (formül/bileşim toplamı, eksik üst veri, kategori çelişkisi, kimyasal reaksiyon, q.s.) | 14 | GF-008, GF-013, GF-018, GF-029, GF-047, GF-054, GF-058, GF-065, GF-074, GF-099, GF-139, GF-181, GF-191, GF-197 |
| beyan edilmemiş/aralıklı bileşim: en kötü durum sınırı kesiyor (TDS gerekli) | 9 | GF-004, GF-007, GF-016, GF-067, GF-073, GF-110, GF-133, GF-144, GF-186 |
| kapsam dışı mevzuat (REACH siloksan) | 3 | GF-010, GF-031, GF-057 |
| ürün verisinden doğrulanamayan koşul (pH vb.) | 3 | GF-027, GF-028, GF-135 |
| kapsam / alt bent belirlenemedi | 2 | GF-076, GF-199 |
| eşleşme çelişkisi / jenerik ad / nano / sahte carry-over / dönüşüm katsayısı | 2 | GF-098, GF-171 |

## Adımların katkısı (özet)

| Adım | M8 değişimi | Kesin karar değişimi | Not |
|---|---|---|---|
| 1 — doğrulama statüsü | 0,325 → 0,720 | 65 → 144 | FN 1→2, FP 3→3 |
| 2 — covers_salts + scope | 0,720 → 0,715 | 144 → 143 | FN 2→2, FP 3→3 |
| 3 — eksik kurallar ⚠ | 0,715 → 0,690 | 143 → 138 | FN 2→1, FP 3→2 |
