# cosmetic-compliance
TÜBİTAK 1002-A kozmetik formülasyon mevzuat uygunluk prototipi

Depo iki parçadan oluşur:
- **İP1 kural kütüphanesi** (`rules/`, `scripts/`, aşağıda "Kural kütüphanesini üretme").
- **Uygunluk motoru** (`src/kozmetik/`): İP3 deterministik motor, İP4 açıklama ve web, İP5
  değerlendirme.

Motor kütüphaneyi **salt okunur girdi** olarak kullanır. Kararı daima deterministik motor
verir; LLM yalnız gerekçeyi yazar ve kararı değiştiremez.

## Uygunluk motoru — hızlı başlangıç

`make` yoksa (Windows) her hedef `python gorev.py <hedef>` ile aynı işi yapar.

```bash
make kur              # .venv + bağımlılıklar (Python >= 3.11)
make kural-yukle      # JSON'ları doğrula, envanterle, kanonik modele eşle -> rapor/*.md, *.csv
make test             # pytest: tests/ (kütüphane testleri + tests/motor/)
make calistir VAKA=veri/test_kumesi/vakalar/GF-042.xlsx   # tek vaka -> karar paketi JSON
make degerlendir      # 200 vaka -> rapor/metrikler.json + degerlendirme_raporu.md
docker compose up     # web prototipi: http://localhost:8000
```

LLM yapılandırması ortam değişkenleriyle yapılır:
- `KOZMETIK_LLM`: `ollama` (varsayılan, yerel), `openai_uyumlu` (özel bulut) ya da `yok`.
- `KOZMETIK_LLM_URL`, `KOZMETIK_LLM_MODEL`.

LLM erişilemezse açıklama şablona düşer. `make degerlendir` LLM olmadan M1–M8'i üretir; yalnız
LLM'e dayalı karşılaştırma (baseline) atlanır.

### Mimari

```
vaka.xlsx / web formu
      │  girdi/excel_okuyucu.py  (blok başlıklarıyla; satır sabitlenmez; ',' '.' ondalık;
      │                          açıklama/karar satırları OKUNMAZ)
      ▼
Formulasyon ──► girdi/dogrulama.py  (toplam %100, bileşim toplamı, eksik üst veri, CAS, q.s., çelişki)
      │
      │   AŞAMA 1  motor/eslestirme.py   CAS → EC → normalize INCI (+CI) → eşanlamlı; çelişki/jenerik ad → uzman
      │   AŞAMA 2  motor/hesaplama.py    C(i)=Σ H(j)·B(i,j)/100 · C_min/C_max · alerjen ayrı toplam
      │                                  · sahte carry-over · en kötü durum · birim_cevir · sinir_karsilastir(<=)
      │   AŞAMA 3  motor/kosul.py        ürün profili, kapsam/kip kesişimi, alt sınır seçimi, yaş/form yasakları,
      │                                  yürürlük (arz / piyasada bulundurma)
      │            motor/cakisma.py      işlev bağımlı ek seçimi, Madde 17, çakışma türleri
      │            motor/karar.py        Ek II → mutlak yasak → azami aşım → belirsizlik → uygun;
      │                                  güvenilirlik kapısı; grup toplamları; alerjen etiketleri
      ▼
KARAR PAKETİ (JSON) ──► aciklama/ (sablon | llm → atif_dogrulama, anonimlestir)  ──► web/ (HTML, PDF, JSON)
      │
      └──► degerlendirme/ (indeks YALNIZ burada açılır) → M1–M8, McNemar, raporlar

Kural kütüphanesi: rules/eu, rules/tr  ──► dsl/loader.py (JSON → kanonik KuralKaydi, ham_kayit saklanır)
                                       ──► kurallar/kutuphane.py (AB ve TR ayrı dizinler)
```

### İzlenebilirlik: başvuru gereklilikleri → modül / test

| Gereklilik | Modül | Test / çıktı |
|---|---|---|
| İP1 DSL alanları, şema doğrulaması | `dsl/schema.py`, `dsl/validate.py`, `dsl/models.py`, `dsl/loader.py` | `rapor/sema_ihlalleri.csv`, `sema_veri_farki.md`, `eslenemeyen_alanlar.md` |
| İP1 envanter, kapsam, test eşlemesi | `kurallar/envanter.py`, `kapsam.py`, `esleme.py` | `rapor/kural_envanteri.md`, `kapsam_raporu.md`, `kural_eslemesi.csv`, `eu_tr_farklari.csv`; `test_esleme_metrik.py` |
| Güvenilirlik kapısı (doğrulanmamış kural kesin "uygun" vermez) | `motor/karar.py::kapi_nedenleri_al` | `test_karar.py::test_tam_sinir_ham_uygun_kapi_uzman`, `test_onayli_kural_kesin_uygun_uretir` |
| İP3 Aşama 1 eşleştirme, Türkçe i/ı | `motor/eslestirme.py`, `girdi/normalize.py` | `test_normalize.py`, `test_karar.py::test_negatif_kontrol` |
| İP3 Aşama 2 hesaplama, %/ppm/ppb, sınır `<=` | `motor/hesaplama.py`, `motor/molar.py` | `test_birimler.py`, `test_hesaplama.py` |
| İP3 Aşama 3 koşullar, çakışma, karar | `motor/kosul.py`, `cakisma.py`, `karar.py` | `test_karar.py`, `test_altin.py` (17 altın vaka) |
| Alerjen (eşik, Madde 22(1)(f), grup) | `motor/karar.py` | `test_alerjen.py` |
| Sızıntı önleme | `degerlendirme/indeks.py` (tek erişim noktası) | `test_sizinti.py` |
| Kütüphane salt okunur | — | `test_salt_okunur.py` |
| İP4 açıklama, atıf doğrulama, anonimleştirme | `aciklama/*` | `test_aciklama.py` |
| İP4 web, PDF/JSON rapor | `web/app.py`, `web/rapor.py`, `web/templates/` | `docker compose up` |
| İP5 M1–M4, M8 | `degerlendirme/metrikler.py` | `rapor/metrikler.json`, `karisiklik_matrisi.csv` |
| İP5 M5 (5 tekrar) | `degerlendirme/kosu.py::tekrarlanabilirlik` | `rapor/metrikler.json` |
| İP5 M6 / M7 (bozma üreteci) | `degerlendirme/bozma.py` | `rapor/metrikler.json` (`M6_M7`) |
| İP5 yalnız-LLM + McNemar | `degerlendirme/baseline_llm.py`, `istatistik.py` | `rapor/degerlendirme_raporu.md` |
| Tekrarlanabilirlik künyesi | `degerlendirme/kosu.py` | `rapor/kosu_kunyesi.json` |
| Eski motorla karşılaştırma | `degerlendirme/eski_yeni.py` | `rapor/eski_yeni_karsilastirma.md` |

Tasarım kararlarının gerekçeleri `KARARLAR.md` dosyasında.

### Son koşu sonuçları (2026-12-11, kapı: tam, düzeltme turu sonrası)

Doğrulama tanımı: kapıdan geçen kural = `verification.status` ∈ {`otomatik_dogrulandi`, `uzman_onayli`}
(KARARLAR K-31). 4639 kaydın 4495'i otomatik doğrulandı, 144'ü taslak, 0'ı uzman onaylı.

| Aşama | M1 | M2 | M3 | M4 | M5 | M6 | M7 | M8 |
|---|---|---|---|---|---|---|---|---|
| 0 — başlangıç | 0,023 | 0,935 | 0,977 | 0,956 | 1,00 | 1,00 | 0,997 | 0,325 |
| 2 — doğrulama statüsü + covers_salts/scope (son **tam bağımsız** ölçüm) | 0,044 | 0,935 | 0,956 | 0,945 | 1,00 | 1,00 | 0,997 | 0,715 |
| 3 — eksik kurallar (**bağımsız küme bilgisi kullanıldı**) | 0,023 | 0,956 | 0,977 | 0,966 | 1,00 | 1,00 | 0,997 | 0,690 |

Hedefler: M1 ≤ 0,05; M2–M4 ≥ 0,95; M5 = 1; M6 ≥ 0,90; M7 ≥ 0,95; M8 ≥ 0,85.
- Aşama 3'te M8 dışındaki bütün hedefler karşılanıyor.
- M8 için kalan boşluk 32 vaka.
- Referans kararlardan 36'sı zaten "uzman incelemesi" olduğundan, referansla birebir uyuşan bir
  motor bile en fazla 0,82'ye ulaşır.

Ayrıntılar:
- aşamalar ve değişen vakalar: `rapor/asama_karsilastirma.md`;
- kırılımlar: `rapor/degerlendirme_raporu.md`;
- doğrulama statüsü raporu (M1 teslimi): `rapor/dogrulama_statusu_raporu.md`;
- hata analizi: `rapor/hata_analizi.md`.

### Bilinen sınırlar

- **Uzman doğrulaması bekleyen kütüphane:** 4639 kaydın 0'ı uzman onaylı.
  - Kesin kararlar "otomatik doğrulanmış" kurallarla verilir: beş otomatik alan/tutarlılık
    ölçütü. Bu, kaydın kaynak metinle anlamsal eşdeğerliğini göstermez.
  - Uzman incelemesi için hazırlanan liste: `rapor/uzman_inceleme_listesi.csv`.
  - 144 taslak kayıt (serbest metin koşul, eşlenemeyen kapsam, AB–TR çelişkisi, belirsiz
    `covers_salts`) kesin "uygun" üretemez.
  - Döküm: `rapor/dogrulama_statusu_raporu.md`.
- **Geçiş dönemleri:** Kayıtlar yalnız güncel hükmü taşır. Geçiş dönemindeki bir ürün güncel
  hükme uymuyorsa sonuç uzman incelemesidir.
- **Molekül kütlesi tablosu:** `motor/molar.py` sınırlı sayıda tuzu kapsar.
- **Kütüphane dışı mevzuat:** REACH Ek XVII (D4/D5/D6) kütüphaneye kural olarak eklenmedi.
  "Kapsam dışı mevzuat" işareti bu maddeleri AB'de uzman incelemesine gönderir (K-36). Başka dış
  mevzuat (ör. KKDİK) işaretlenmedi.
- **Kapsam dışı kullanım:** Madde 14(1)(b) çıkarımı, kapsamı eksik yapılandırılmış kayıtlarda
  yanlış pozitif üretebilir. III-15a düzeltildi (K-37); kapsamı eksik başka kayıt olabilir.
- **Etiket uygunluğu:** Ürün etiketi ve INCI listesi girdi değildir. Motor yalnız etiket
  yükümlülüğünü yazar.
- **Yalnız-LLM karşılaştırması:** Bu makinede Ollama olmadığı için çalıştırılmadı.

### Lisans

Kaynak kod MIT lisanslıdır (`LICENSE`). Mevzuat metinleri (`sources/raw/`) ve gerçek
formülasyon / test kümesi verileri (`veri/`) **yeniden lisanslanmaz**.

## Kural kütüphanesini üretme

Kaynak dosyalar `sources/raw/` altında durur (repoya girmez; liste ve sha256 değerleri `sources/manifest.json`'da).
Tek komut: `py scripts/zincir.py` (aşağıdaki sırayı çalıştırır, sonuna `scripts/kutuphane_son.py` ekler; ikinci
çalıştırma hiçbir dosyayı değiştirmez). Tek tek çalıştırmak için betikler proje kökünden, sırasıyla (`PYTHONIOENCODING=utf-8` önerilir):

```
# 1. İçe aktarma (elle düzeltilmiş dosyalar scripts/rule_protection.py ile korunur)
py scripts/import_eu_annex_ii.py
py scripts/import_tr_annex_ii.py
py scripts/import_annex_iii.py
py scripts/import_annex_iv.py
py scripts/import_eu_annex_v_vi.py
py scripts/import_tr_annex_v_vi.py

# 2. AB–TR karşılaştırma (TR dosyalarına eu_counterpart ekler)
py scripts/compare_annex_ii.py
py scripts/compare_annexes.py III IV V VI

# 3. Zenginleştirme (yalnız kendi alanlarını yazar; tekrar çalıştırılınca sonuç değişmez)
py scripts/enrich_components.py     # substance.components, birleşik INCI'nin bölünmesi
py scripts/enrich_dates.py          # dates (AB: sources/eu_amendment_dates.json; TR: Word dipnotları)
py scripts/enrich_conditions.py     # Ek III–VI: limits (alt bentli), requirements (koşul + etiket), satır dipnotları,
                                    # structuring; grup üyeleri definitions/substance_groups.json, metin düzeltmeleri
                                    # definitions/text_fixes.json
py scripts/check_symmetry.py        # AB–TR structuring simetrisi; açıklanmamış asimetri varsa 1 ile çıkar

# 4. Doğrulama ve testler (hata 0 olmadan commit yapılmaz)
py scripts/validate_rules.py
py -m unittest discover -s tests
```

Eklerin ön açıklamaları (ürün sınıfı tanımları, nano kuralı, Ek IV tuz/lak, Ek V tuz/ester ve formaldehit etiketi)
kaynaktan birebir `definitions/preamble.json` dosyasına çıkarılır:

```
py scripts/build_preamble.py
```

Bir kuralın `structuring` alanı, koşul sütunlarının ne kadarının yapılandırıldığını söyler. `partial` veya `none`
ise `structuring.unparsed` içindeki parçalar yalnız `raw_columns`'ta durur ve elle kontrol gerektirir.

AB değişiklik tüzüklerinin metinleri bir kez indirilir ve tarih tablosu onlardan üretilir:

```
py scripts/fetch_amendments.py        # sources/raw/amendments/ + manifest.json
py scripts/build_amendment_dates.py   # sources/eu_amendment_dates.json
```

## Elle doğrulama (örneklem)

Kuralların hepsi değil, tabakalı rastgele bir örneklem (~87 kural) elle kontrol edilir:

```
py scripts/build_review.py                              # review/review.html: kaynak (yeniden okunmuş) ve JSON yan yana
# review.html'i tarayıcıda açın, her kartı ✓/✗ işaretleyin, "Sonuçları indir" -> review/review-results.json
py scripts/apply_review.py review/review-results.json --report-only   # önce yalnız rapor (dosyalara dokunmaz)
# bulgular betikte düzeltilir, zincir yeniden çalıştırılır, sonra:
py scripts/build_review.py --recheck                    # review/recheck.html: ✗ olanlar + düzeltmeyle değişenler
py scripts/apply_review.py review/review-results.json review/recheck-results.json --report-only
# 2. turdan sonra yeni düzeltmeler yapıldıysa 3. tur (kalan ✗ + değişenler + her simetri grubundan 1 temsilci):
py scripts/build_review.py --recheck --round 3          # review/recheck-3.html -> review/recheck-3-results.json
py scripts/apply_review.py review/review-results.json review/recheck-results.json review/corrections.json review/recheck-3-results.json --report-only
# 3. turdaki bulgular sistemikse 4. tur (kalan ✗ + değişenler + her sistemik düzeltme grubundan 1 temsilci):
py scripts/build_review.py --recheck --round 4          # review/recheck-4.html -> review/recheck-4-results.json
py scripts/apply_review.py review/review-results.json review/recheck-results.json review/corrections.json review/recheck-3-results.json review/recheck-4-results.json
```

Onay (`human_verified`) yalnız son turdan sonra ve `--report-only` olmadan yazılır: bir kural onaylandıktan sonra
içe aktarıcılar o dosyayı yeniden üretmez, bu yüzden aynı hatanın sistemik düzeltmesi önce yapılmalıdır.

`review/corrections.json`, kart dışında (sohbette) verilen teyitleri kaydeder; sonra gelen dosya öncekini ezer.
Düzeltme sonrası turlardaki oranlar aynı örneklemde ölçüldüğü için iyimserdir; bağımsız tahmin için yeni tohumla
yeni örneklem gerekir. Örneklemin kaçırdığı sistematik hataları `check_symmetry.py` yakalar: aynı maddenin AB ve TR
kuralında yapılandırma durumu farklıysa ya ayrıştırıcı bir dildeki kalıbı tanımıyordur ya da gerçek bir metin farkı
vardır (gerçek farklar betikteki `KNOWN` listesinde gerekçeleriyle tutulur).

Örneklemde hiç hata yoksa gerçek hata oranı %95 güvenle en fazla ~3/n'dir (87 kural için ≈ %3,4).
Bulunan her hata kök nedeninde (betikte) düzeltilir.

Raporlar `docs/import-reports/` altındadır; kararlar `docs/DECISIONS.md`, AB–TR farkları `docs/eu-tr-differences.md`.
