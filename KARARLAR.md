# KARARLAR — uygunluk motoru tasarım kararları ve gerekçeleri

Her karar: ne yapıldı, neden, alternatif. Görev metni (CLAUDE_CODE_PROMPT_v5) ile
çeliştiği ya da onun açık bırakdığı yerler özellikle işaretlidir.

## Girdiler ve sızıntı

**K-01 Test kümesi bütünlüğü.** Değerlendirme, `MANIFEST_SHA256.csv` ile 214 dosyanın
(200 vaka, indeks, gerekçe tablosu, üretim kodu) boyut + SHA-256 denetiminden geçmeden
başlamaz (`degerlendirme/indeks.py::butunluk_dogrula`). İlk koşuda 0 hata.

**K-02 Vaka dosyalarındaki açıklama satırları (TEST KÜMESİ BULGUSU).** İndeks "vaka
dosyalarında kategori/karar yoktur" diyor. Ancak:
- 53 dosyada blok 3'ün altında `TEST KATEGORISI:` ve `BEKLENEN KARAR:` satırları var;
  22'sinde kategori metni, GF-197'de beklenen karar dolu.
- 100 dosyada senaryoyu anlatan `NOT:` / `KAYNAK:` satırları var.

Okuyucu, ilk `ETİKET:` biçimli satırda bloğu bitirir ve sonrasını hiç okumaz. Bu davranış
`tests/motor/test_sizinti.py` ile sınanıyor.

**Güncelleme (2026-12-12):** Satırlar temizlendi ve MANIFEST yeniden üretildi (K-39).

**K-03 İndeks erişimi mimari olarak ayrı.**
- İndeks yolu yalnız `kozmetik.degerlendirme.indeks` içinde tanımlı.
- `motor`, `girdi`, `dsl`, `kurallar`, `aciklama` ve `web` paketleri `degerlendirme`'yi içe
  aktarmaz; test bunu statik olarak denetler.
- Çalışma anında `open`, `openpyxl.load_workbook` ve `Path.read_bytes` izlenir; indeks
  açılırsa test kırılır.
- `kurallar/esleme.py` test kimliklerini parametre olarak alır, indeksi kendisi okumaz.

**K-04 Ayar yalnız geliştirme bölümünde yapıldı.** Motor hataları yalnız çekirdek
geliştirme (70) vakalarına bakılarak düzeltildi. Bağımsız test (30) ve ek küme (100) ayarda
kullanılmadı. Bu kümelerde kalan hatalar düzeltilmeden raporlandı; düzeltilseler bu kümeler
artık bağımsız olmazdı (bkz. `rapor/hata_analizi.md`).

## Kural kütüphanesi (İP1)

**K-05 Şema.** `schema/rule.schema.json` (Draft 2020-12, v1.9) mevcut olduğu için yeniden
tanımlanmadı; `dsl/schema.py` onu yükler. Gerçek dosyalardan ayrıca bir şema çıkarılıp
karşılaştırıldı (`rapor/sema_veri_farki.md`). 4639 kaydın hiçbirinde ihlal yok.

**K-06 Yetki alanı eşanlamlıları** (`dsl/loader.py::YETKI_ESANLAM`):

| Kaynak değer | Kanonik |
|---|---|
| TR, TUR, TURKIYE, TÜRKİYE, TURKEY | TR |
| AB, EU, EC, EEC, AVRUPA BİRLİĞİ | AB |

Klasör (`rules/eu`, `rules/tr`) yedek kaynaktır. İki kütüphane birleştirilmez.

**K-07 Doğrulama durumu eşlemesi.** draft → `taslak`, auto_checked → `otomatik_cikarim`,
human_verified / verified → `uzman_onayli`, öteki → `bilinmiyor`.

**K-08 Kanonik model alt sınırları liste olarak tutar.** Görevdeki tekil `limit_degeri`
korundu; tek alt sınır varsa dolu, birden çoksa `None`. Ayrıntı `limitler: list[AltLimit]`
içinde. Gerekçe: Ek V s.1 benzoik asit gibi alt kırılımlı sınırlar (madde 1) tek değerle
ifade edilemez.

## Güvenilirlik kapısı

**K-09 Kapının uygulanma biçimi.** Görev: doğrulanmamış kural "tek başına kesin *uygun*
kararı üretemez; sonuç en fazla uzman incelemesi olur". Bu birebir uygulandı.
- Doğrulanmamış bir kural ihlal bulursa (`uygun_degil`) bu korunur. Kapı yalnız kesin
  "uygun"u engeller ve yanlış negatifi artırmaz.
- Güvenilmezlik nedenleri dört tane:
  1. `taslak`, `otomatik_cikarim` ya da `bilinmiyor` durumu;
  2. `structuring.*` değerinin `partial` ya da `none` olması, veya `structuring.unparsed` dolu olması;
  3. `unmapped_scope`;
  4. şema ihlali ya da ayrıştırılamayan sınır.
- Kütüphanedeki 4639 kaydın **0**'ı uzman onaylı. Bu yüzden Ek III–VI maddesi içeren ve
  ihlal bulunmayan her vaka `uzman_incelemesi_gerekli` çıkar ve M8 düşüktür. Bu bir hata değil,
  başvuru formunun açık hükmü.

**K-10 Kapı modları.**
- `tam`: varsayılan ve zorunlu mod.
- `dogrulama_haric`: yalnız "taslak" nedeni yok sayılır. **Yalnız duyarlılık analizi**
  içindir; paket bunu "kesin karar olarak kullanılamaz" diye yazar.
- `kapali`: yalnız hata ayıklama içindir.

Duyarlılık analizi uzman onayı tamamlandığında motor mantığının ne vereceğini gösterir.
Ana sonuç yerine geçmez.

**K-11 Yalnız etiket doğuran kurallar kapıya girmez.** Ör. Ek III s.84 linalool: yalnız
`ingredient_list_declaration` içerir. Bu kurallar uygunluk kararı üretmez, etiket
yükümlülüğü üretir; yükümlülüğe `dogrulama_durumu` yazılır. Aksi halde parfüm içeren her
ürün kural doğrulanmadı diye uzmana düşerdi; oysa alerjen beyanı formülün uygunluğunu
değil etiketi ilgilendirir.

## Hesaplama (Aşama 2)

**K-12 Dönüşüm toleransı (görev örneğiyle uyum).**
- Görev "potasyum sorbat %0,8039 → sorbik asit %0,6000 → uygun" istiyor.
- Gerçekte 0,8039 × 112,128/150,218 = 0,600061 > 0,6.
- Neden: tam sınıra denk gelen 0,80382 değeri yukarı yuvarlanınca 0,8039 olmuş.
- Karar: yalnız dönüşüm uygulanan (asit/element/retinol eşdeğeri) karşılaştırmalarda,
  girdinin son basamağının dönüşümdeki etkisi kadar tolerans tanınır:
  Σ katsayı × min(son basamak, 0,0001) × B/100.
- Doğrudan karşılaştırmalarda tolerans 1e-9'dur; C == sınır uygundur, C > sınır uygun değildir.

**K-13 Molar katsayı tablosu (`motor/molar.py`).** Kütüphane "asit olarak" bazını taşır ama
molekül kütlelerini taşımaz. Tablo yalnız kimyasal sabitleri içerir (PubChem molekül
kütleleri); hiçbir mevzuat değeri içermez. Tabloda olmayan tuzda iki durum var:
- Dönüştürülmemiş C_max zaten sınırın altındaysa sonuç uygun. Gerekçe: asit/element/retinol
  eşdeğeri her zaman bileşik kütlesinden küçüktür.
- Değilse sonuç uzman incelemesi.

**K-14 Birden çok q.s.**
- Tek q.s. ham madde kalanı alır (`test.py`'den devralındı).
- Birden çok q.s. varsa her biri [0, kalan] aralığında en kötü durumla hesaplanır. Aralık
  sınırı keserse sonuç zaten uzman incelemesidir.
- q.s. dışı toplam 100'e ulaşmışsa (pay kalmıyorsa) çözücü / pH ayarlayıcı dışındaki q.s. bir
  engeldir.

**K-15 Alerjen eşiği hesabı.** Aynı ham maddede aynı INCI hem bileşim hem `alerjen_beyani`
satırında geçiyorsa ham madde başına büyük olan alınır (çift sayım yok). Alerjen beyanı
bileşim toplamına girmez.

## Koşullu değerlendirme (Aşama 3)

**K-16 Ürün kategorisi → kütüphane ürün tipi.**
- Tablo `test.py`'deki `CATEGORY_TO_DSL_TYPES`'tan devralındı ve kütüphane sözlüğüne
  (`product_type_kinds.json`) göre düzeltildi.
- Hiyerarşi `definitions/product_type_hierarchy.json`'dan gelir. Kip kesişim kuralı
  `product_forms.json`'dan gelir.
- Kesin olmayan yakınlıklarda (ör. yüz serumu ~ "face cream") karar uzman incelemesidir;
  kesin yasak verilmez.

**K-17 Madde 14(1)(b) / kural 7.** Ek III–VI maddesi, kaydın listelediği ürün tiplerinin
dışında kullanılıyorsa uygun değildir. İki istisna var:
- Aynı maddenin bu üründe geçerli başka bir kaydı varsa (ör. CI 19140: Ek III saç boyası
  kaydı kapsam dışı ama Ek IV boyar madde kaydı geçerli), o kayıt uygulanır.
- Kayıt adı maddenin belirli bir fiziksel formunu niteliyorsa (ör. III-321 "toz TiO2"), form
  bilgisi girdide olmadığından sonuç uzman incelemesidir.

**K-18 İşlev bağımlı ek seçimi ve Madde 17** (`motor/cakisma.py`).
- Koruyucu dışı amaç kaydı varsa (Ek III `purpose_not_preservative`):
  - Koruyucu beyan edilmişse Ek V uygulanır.
  - Başka belirli bir işlev beyan edilmişse Ek III uygulanır.
  - İşlev belirsizse ("Diger" / boş) ikisi birden uygulanır; Ek V ikincil olur ve ihlali
    uzman incelemesine dönüşür.
- Ek IV/V/VI kaydı, beyan işlevine karşılık gelmese de Madde 17 gereği kontrol edilir:
  - Başka bir pozitif liste işlevi beyan edilmişse ikincil olur (ihlal uzman incelemesine
    döner).
  - Beyan edilmemişse birincil olur.

**K-19 Ek V pozitif liste denetimi uyarıdır.**
- "Koruyucu" beyan edilen ham maddede hiçbir Ek V maddesi bulunmazsa uyarı verilir.
  Gerekçe: Ek V dışı koruyucu güçlendiriciler (propanediol, ethylhexylglycerin) yasal olarak
  koruyucu sayılmaz ve yaygındır.
- Ek IV/VI'da (boyar madde, UV filtresi) eşleşmeme kesin karara engeldir.

**K-20 Ek II.**
- Ürün tipine bağlı yasaklar (ör. "saç boyası ürünlerinde madde olarak kullanıldığında")
  kapsamla sınırlıdır.
- Koşullu yasaklar (`prohibited_if_content_above`, rafine geçmişi istisnası) uzman
  incelemesine gider ve analiz/sertifika talebi doğurur.
- Yalnız `safsizlik_kalinti` olarak bulunan Ek II maddesi uzman incelemesine gider (Madde 20).

**K-21 Yürürlük.**
- Kayıtlarda yalnız GÜNCEL hüküm ve geçiş tarihleri var.
- Henüz arz edilmemiş ürün `placing_prohibited_from` tarihine tabidir. Bu tarihten önce arz
  edilmiş ürün ise `availability_prohibited_from` tarihine tabidir.
- Güncel hüküm henüz bağlayıcı değilken:
  - ürün güncel hükme uyuyorsa uygun (uyarıyla);
  - uymuyorsa uzman incelemesi (`tarih_gecisi`), çünkü önceki hüküm kütüphanede yok ve
    uydurulmaz.
- Yürürlüğe girmemiş Ek II yasağı uygulanmaz (uyarı verilir).

**K-22 Kimyasal reaksiyon beyanı.** Bu beyan bir engeldir: tek başına kesin "uygun"
engellenir. Kesin ihlali (Ek II vb.) ise ortadan kaldırmaz; görevdeki birleştirme sırası 1–3
önce gelir. (Şablonun yardım sayfası "sistem kesin karar vermez" diyor. İhlal kesin olduğunda
"uygun değil" demek, yanlış negatif hedefiyle tutarlı.)

**K-23 Alerjen beyanı eksik parfüm / doğal kompleks madde.** Bu durum uyarı ve eksik veri
olarak raporlanır; engel değildir. Gerekçe: alerjen bileşimi etiket yükümlülüğünü etkiler,
formül uygunluğunu değil. İlk denemede engel yapılınca gerçek formüllerin büyük kısmı gereksiz
yere uzmana düştü.

**K-24 "Her ikisi" için tek karar.** `yetki_alani_sonuclari` iki sonucu ayrı tutar. Üst
düzey `karar` alanı en kısıtlayıcı sonuçtur (uygun_degil > uzman > uygun). Gerekçe: ürün
her iki pazara çıkacaksa ikisine de uymalı. Sonuçlar farklıysa `yetki_alani_ayrismasi`
çakışması yazılır.

**K-25 Çakışma türleri.** Görevdeki altı türe `eslesme_celiskisi` eklendi: CAS/EC ile INCI
adı farklı kayıtlara gidiyorsa kullanılır. Her çakışma `engelleyici` bayrağı taşır.

## Açıklama (İP4)

**K-26 LLM sağlayıcısı.**
- Varsayılan yerel Ollama'dır. Özel bulut seçeneği OpenAI uyumlu uç noktadır (ör. vLLM).
- Erişilemezse şablon açıklamaya düşülür.
- Harici servise yalnız anonim yük gider (INCI, C, sınır, kural atfı). Ticari ad, tedarikçi
  ve ürün kodu/adı maskelenir.
- Bu ortamda Ollama kurulu değildi. Bu yüzden yalnız-LLM karşılaştırması çalıştırılmadı
  ve sonucu uydurulmadı.

**K-27 Atıf doğrulama kuralları.** Bir atfın doğrulanması için üç koşul gerekir:
1. Kütüphanede kayıt var.
2. Cümledeki yüzdeler, kaydın sınır/eşik değerleriyle ya da paketteki C değerleriyle uyuşuyor.
3. Cümlede anılan INCI için motorun uyguladığı kayıtlardan biri.

Madde atıfları yalnız motorun dayandığı genel hükümlerse kabul edilir (5, 14, 16, 17, 19,
20, 22).

## Ortam

**K-28 Python ve görev çalıştırıcı.** `make` ve Docker bu Windows makinesinde kurulu
değildi. Makefile ve Dockerfile yazıldı ama burada çalıştırılamadı. Aynı hedefler
`python gorev.py <hedef>` ile çalışır ve doğrulama bununla yapıldı. Sanal ortam Python 3.12
ile kuruldu (`.venv`). Sistemdeki 3.7, görevin ≥3.11 koşulunu sağlamıyor.

## Devralınanlar (test.py, İP3 v1.2)

**K-29 test.py'den devralınanlar.**
- Blok başlığı ile ayrıştırma ve q.s. tamamlaması.
- TiO2, ZnO, demir oksit ve mequinol eşanlamlı sözlüğü.
- Kategori → ürün tipi tablosu.
- Yürürlük mantığı (arz / piyasada bulundurma ayrımı).
- Ek II varlık = uygun değil kuralı.

**K-30 test.py'den değiştirilenler.**
- Konuma bağlı sütun okuma yerine başlık adıyla eşleme.
- float yerine Decimal.
- `as_acid`'de "hep uzman" yerine molar dönüşüm.
- Kapsam dışı Ek III'ü sessizce atlamak yerine Madde 14(1)(b).
- Kaynak tipi `safsizlik_kalinti` için Madde 20.
- Sahte carry-over.
- Güvenilirlik kapısı: `--allow-draft` yok.

## Düzeltme turu (ADIMLAR.md, 2026-12-11)

**K-31 Doğrulama statüsü alanı ve otomatik doğrulamanın kesin kararda kullanılması (METODOLOJİK KARAR).**
- Her kural kaydına `verification` = {status, checks, failed_checks, date, by} eklendi.
  Şemada da tanımlı (v2.0). Mevcut hiçbir alan değişmedi; kanıt:
  `rapor/verification_ekleme_dogrulama.md`.
- Statüler:
  - `taslak`: beş otomatik ölçütten en az biri sağlanmıyor.
  - `otomatik_dogrulandi`: beşi de sağlanıyor.
  - `uzman_onayli`: yalnız insan verir; bu turda HİÇBİR kayda verilmedi, `by` her kayıtta null.
- Ölçütler `src/kozmetik/kurallar/statu.py` içinde:
  1. şema;
  2. kaynak ek/sıraya çözülüyor;
  3. kısıt tipi belirli;
  4. kapsam çözülmüş, serbest metin koşul yok;
  5. AB–TR çelişkisi yok.
- Motor kapısı artık `verification.status` okur: `otomatik_dogrulandi` ve `uzman_onayli`
  geçer, `taslak` geçmez. Eski `status` (draft/auto_checked/human_verified) İP1 hattının iş
  akışı alanıdır; kapıda kullanılmaz.
- **Gerekçe:** Başvuru formu s.12, *"Aday kurallar, kaynak mevzuatla ve otomatik
  alan/tutarlılık kontrolleriyle karşılaştırılacak; doğrulaması tamamlanmayan kurallar
  otomatik kesin uygunluk kararında kullanılmayacaktır"* diyor. Bu ifade otomatik kontrolleri
  doğrulama sürecinin parçası sayar. Bu nedenle otomatik ölçütlerin hepsini geçen kural kesin
  karar üretebilir.
- **Sınırı:** "Otomatik doğrulandı", kaydın İÇ TUTARLILIĞINI ve yapılandırılmışlığını gösterir;
  kaynak metinle anlamsal eşdeğerliği göstermez. Değerlendirme raporu bunu açıkça yazar.

**K-32 Ölçüt yorumları.**
- **Ölçüt 3:** `limits[]` öğesinde değer = `max_percent`. Operatör (≤) ve birim (%) şemada
  alan adının kendisinde tanımlıdır; ayrıca `basis` dolu olmalı. `requirements[]` içinde
  `value` taşıyan öğede `operator` ve `unit` dolu olmalı. Boyutsuz büyüklüklerde (pH, atom
  oranı, oranlar toplamı) birim aranmaz. Ek II yasak kaydında sınır beklenmez.
- **Ölçüt 5:** "Çelişki bayrağı" iki durumda konur ve çiftin iki kaydına da yazılır:
  - AB ile TR karşılığının CAS kümesi farklıysa;
  - `scripts/check_symmetry.py` yapılandırma asimetrisi `gercek_fark` dışında bir sınıftaysa
    (`tr_kaynak_kusuru`, `elle`, açıklanmamış).

  Açıklanmış gerçek mevzuat farkı (`gercek_fark`) çelişki değildir; iki metin gerçekten farklıdır.

**K-33 Kütüphaneye yazma yöntemi.**
- Yazma işi yalnız `scripts/kutuphane_yaz.py` (İP1 hattı) ile yapılır. Uygunluk motoru
  (`src/kozmetik`) salt okunur kalır.
- Yazmadan önce `rules_yedek_<tarih>_<adım>/` yedeği alınır.
- Alan METİN DÜZEYİNDE eklenir. Elle düzenlenmiş 13 dosya kanonik JSON biçiminde olmadığından
  yeniden serileştirme baytları değiştirirdi.
- `scripts/kutuphane_kanit.py` şunları doğrular: kayıt sayısı aynı; şema ihlali 0; izin
  verilen yollar dışında alan farkı yok; `verification` adımında bayt düzeyinde fark yok.
- İlk denemede satır sonu olmayan 13 dosya yüzünden betik yarıda durdu. Kütüphane yedekten
  geri yüklendi ve git'e göre değişiklik olmadığı doğrulandı. Hata giderilip adım baştan
  çalıştırıldı.

**K-34 covers_salts (ADIMLAR 2a).**
- Hedef küme: başlığı (`substance.name`) bir asit formu ya da tuz ifadesi içeren kayıtlar.
  Görevdeki "≈451" sayısı veriden yeniden üretilemedi (asit adı geçen 287, asit ya da tuz
  geçen 835 kayıt). Kümenin tanımı burada açıkça yazılıdır.
- Değer YALNIZ başlık metninden çıkarılır (`src/kozmetik/kurallar/tuzlar.py`):
  - `true`: "and its salts", "ve tuzları", "salts of X", "X salts, e.g." gibi genel ifade.
  - `false`: yalnız asit ya da belirli tuzlar sayılmış ("…and its sodium salt", "…HCl salt",
    "sodyum tuzu").
  - `null`: tuzların yalnız bir alt kümesi ("alkali salts", "normal salts", "insoluble …
    lakes, salts") ya da çözülemeyen ifade. Bu kayıtlar `taslak` kalır.
- Sonuç: 555 true / 239 false / 28 null. Dipnottan gelen 32 mevcut değere dokunulmadı.
- Motor: `covers_salts=true` olan kuralın asit adından anyon kökü türetilir ("salicylic
  acid" → "salicylate"). Hiçbir doğrudan yol (CAS/EC/INCI/CI/eşanlamlı) eşleşmediğinde,
  "<katyon> <anyon>" biçimli INCI bu kurala bağlanır (eşleşme yolu `tuz`).
- Kök yalnız bağımsız sözcük olan asit adlarından alınır. "…azo]salicylic acid" gibi bileşik
  boyar madde adları kök üretmez; ilk denemede bu hata çinko salisilatı bir Ek II boyar madde
  kaydına bağlıyordu, düzeltildi.

**K-35 unmapped_scope (ADIMLAR 2b).**
- Yalnız kaynak metni kütüphane ürün tipi sözlüğüyle BİREBİR ifade edilebilen 6 kayıt
  eşlendi (`scripts/kutuphane_yaz.py::KAPSAM_DUZELTME`). Kaynak metin karşılaştırılır;
  uyuşmazsa uygulanmaz:
  - EU/TR-III-99 (c) → `applies_to_all_of` [self_tanning_products, face_products];
  - EU-III-70 (h) → rinse_off_products, oral_products hariç;
  - EU-III-75 (b) → rinse_off_products, oral_products ve bath_shower_products hariç;
  - EU/TR-III-59 kapsam → all.
- Öteki eşlenemeyen bentlerin sözlükte karşılığı yok: tüy dökücü, nasır yumuşatıcı,
  "eser olarak", denatüran, toz fondöten, "hand wash"/göz makyajı istisnalı bentler vb.
  Bunlar `taslak` kaldı.
- EU-III-70 ve EU-III-75'in başka eşlenemeyen bentleri kaldığı için statüleri ve motor
  kararları değişmedi.
- **Yorum:** Bir kayıtta başka eşlenemeyen bent kalmadıysa ve `structuring.unparsed` yalnız
  "applies_to=unmapped_scope" notundan ibaretse, bu not kaldırılıp `structuring.limits`
  partial → complete yapıldı (yalnız EU/TR-III-99). Bu işaretler tam olarak eşlenemeyen
  bendi anlatıyordu; kapsam düzeltilip bırakılsalardı kayıt kendi içinde çelişirdi. Kanıt
  betiği bu değişikliğe yalnız yedekte unmapped_scope sınırı olan kayıtlarda izin verir.

**K-36 REACH Ek XVII (D4/D5/D6) kütüphaneye eklenmedi; "kapsam dışı mevzuat" işareti eklendi (ADIMLAR 3).**
- Kural kütüphanesi 1223/2009 ve TR Kozmetik Ürünler Yönetmeliği'nin Ek II–VI'sıdır. REACH ayrı
  bir mevzuattır, kapsam dışıdır.
- Kısıtlamanın koşul metni (eşik, ürün tipi, tarihler) EUR-Lex'ten (HTTP 202 boş yanıt) ve
  ECHA'dan (403) otomatik alınamadı. Bu yüzden hiçbir değer yazılmadı.
- `definitions/kapsam_disi_mevzuat.json` işareti eklendi. Kaynağı Komisyon'un "List of
  Amendments Annex XVII – November 2026" belgesi; Tüzük 2018/35 ve 2024/1328 başlıkları
  alıntılı.
- İşaret yalnız madde kimliği (kimyasal ad, INCI, CAS) ve hukuki atıf taşır. Motor bu maddeleri
  görünce AB'de kesin karar vermez: `kapsam_disi=true`, engelleyici `kapsam_disi_mevzuat`.
- REG-2024/1328 için "kütüphanede kayıt yok" bulgusu da aynı nedene dayanır: o tüzük kozmetik
  tüzüğünü değil REACH Ek XVII'yi değiştirir.
- **Bedel:** D5 içeren ve referansı "uygun" olan iki vaka (GF-031 geliştirme, GF-057 bağımsız
  test) artık uzman incelemesine gidiyor.
- **Ortaya çıkaran vaka:** GF-010 (bağımsız test). Bu yüzden Aşama 3 sayıları "tam bağımsız
  değil" olarak etiketlidir.

**K-37 III-15a ve sayısal sınırı olmayan bentler (ADIMLAR 3).**
- Kayıt düzeltmesi:
  - EU/TR-III-15a kapsamı f sütunundaki "(d) Other uses as pH adjuster" bendi nedeniyle
    `all` yapıldı.
  - EU-III-15a'nın yapılandırılmamış g sütunundan (a) %5, (b)(i) %2, (b)(ii) %4,5 (NaOH olarak)
    sınırları eklendi. (b)(i)/(ii) ayrımı AB metninde kayıp; sıra ve i sütunu ile TR metni aynı
    yapıyı verir.
  - Kanıt: `rapor/asama3_yazma_dogrulama.md`.
- Motor (`motor/kosul.py::sinirsiz_bentler`): sayısal sınırı olmayan ama karar etkili koşul
  taşıyan bent varsa (pH, solunum/sprey yasağı, ürün tipi ya da yaş yasağı), hiçbir sınıra uymayan
  ürün "izinsiz kullanım" (kural 7) sayılmaz; o bentlerin koşulları uygulanır.
- İç içe etiket artıkları ("a" ↔ "a(i)") ve yalnız etiket/belge koşulu taşıyan bentler bu kurala
  girmez. Böylece kural yalnız EU/TR-III-15c, III-321 (c), EU-III-381 (q) ve TR-III-15a'yı etkiler.
- Bu bir genel motor kuralıdır; vakaya göre ayar değildir. Ama GF-077 analizinden çıktığı için
  Aşama 3'e sayılır.

**K-38 İP1 doğrulayıcısının iki kuralı genişletildi (`scripts/validate_rules.py`).**
1. `covers_salts=true`'nun dayanağı artık başlıktaki genel tuz ifadesi de olabilir (K-34).
   Dayanaksız `true` yine hatadır.
2. "f sütunu doluyken kapsam `all` olamaz" kuralının "(b) Diğer ürünler" istisnasına
   "Other uses as pH adjuster / Diğer pH ayarlayıcısı olarak kullanımlar" eklendi (III-15a).

Bir İP1 testindeki kesişim sınırı sayacı 24'ten 26'ya güncellendi (III-99 (c), K-35).

## Test kümesi sızıntı temizliği (2026-12-12)

**K-39 Vaka dosyalarındaki açıklama satırları temizlendi (`scripts/vaka_sizinti_temizle.py`).**
Kapsam: ilk hücresi `KAYNAK:`, `NOT:`, `TEST KATEGORISI:` veya `BEKLENEN KARAR:` ile başlayan
satırlar. Sonuç: 100 dosyada 292 satır, 425 hücre boşaltıldı. Satır silinmedi.
- Yöntem: dosyalar openpyxl ile yeniden kaydedilmedi. Yalnız sayfa XML'inde hedef hücreler boş
  biçimli hücreye çevrildi; stil numarası korundu. Diğer zip üyeleri bayt bayt aynı kaldı.
- Yedek: `veri/test_kumesi/vakalar_yedek_2026-12-12/`. Eski manifest de bu klasörde.
- Kanıt (`rapor/vaka_sizinti_kanit.json`):
  - zip içindeki bütün `.xml` dosyalarında aranan dört dizeden kalan 0;
  - hedef dışı hücre farkı 0; stil farkı 0;
  - üç blok başlığı 200 dosyada da yerinde;
  - okuyucu çıktısı 200 dosyada aynı.
- MANIFEST 214 dosya için yeniden üretildi; yalnız 100 vaka dosyasının özeti değişti.
- Metrikler (M1–M8) ve 200 vakanın kararları temizlik öncesiyle birebir aynı. Karar
  paketlerinde yalnız `veri_surumu` (girdi dosyası özeti) değişti.
- Satırları yazan kod depoda yok: 100 dosya eski setten `shutil.copy` ile kopyalanmış
  (`uretim_kodu/v4.py`, `yeniden_numara.py`). Yeni vakaları yazan `sablon11` bu satırları
  yazmıyor; `yeni_vakalar.py` yalnız veri içeriyor. Bu yüzden üretim kodu değiştirilmedi.
  Bunun yerine `test_sizinti.py`'ye bir test eklendi: herhangi bir vaka dosyasının zip
  içeriğinde bu dizeler yeniden belirirse test kırılır.

**K-40 İndeksteki beş kural numarası düzeltildi (yalnız belge hatası, `scripts/indeks_kural_atfi_duzelt.py`).**
`00_INDEKS_v4.0.xlsx` → Cekirdek_100 → "Ilgili Mevzuat / Kural ID" sütunu, 6 hücre:

| Eski | Yeni | Madde | Vaka |
|---|---|---|---|
| ANNEX-VI-8 | ANNEX-VI-21 | Ethylhexyl Dimethyl PABA | GF-031 |
| ANNEX-III-378 | ANNEX-III-375 | Kojic Acid | GF-039, GF-170 |
| ANNEX-II-1727 | ANNEX-II-1730 | 4-Methylbenzylidene Camphor | GF-062 |
| ANNEX-II-1730 | ANNEX-II-1731 | Trimethylbenzoyl Diphenylphosphine Oxide | GF-035 |
| ANNEX-II-1595 | ANNEX-II-1386 | Quaternium-15 | GF-007 |

- **Kaynak doğrulaması:** beş numara kaynak metinle karşılaştırılarak düzeltildi. Dördü AB
  konsolide metninden (CELEX 02009R1223-20260518) birebir doğrulandı. Quaternium-15 (II-1386)
  kural kütüphanesinden alındı; kaynak metinden ayrıca doğrulanmadı.
- **Yöntem:** değiştirme tek geçişte ve eşzamanlı yapıldı (1727→1730 ile 1730→1731 zincirlenmedi).
  Dosya yeniden kaydedilmedi; yalnız ilgili sayfa XML'i değişti. Hücre karşılaştırmasında
  yalnız bu 6 hücre farklı. Yedek: `veri/test_kumesi/indeks_yedek_2026-12-12/`.
- **Değiştirilmeyenler:**
  - Ek_Kume_100'deki üç `ANNEX-VI-8` atfı (GF-085, GF-114, GF-138) Butyl Methoxydibenzoylmethane
    vakalarıdır. AB Ek VI sıra 8 avobenzon olduğu için bu atıflar doğrudur.
  - Gerekçe metinlerindeki eski numaralar ("Ek VI sira 8", "Ek II sira 1730") ve Kural_Envanteri
    sayfası bu düzeltmenin kapsamı dışında bırakıldı.
- **Sonrası:** MANIFEST yeniden üretildi (yalnız indeksin özeti değişti). Metrikler ve kararlar
  birebir aynı; motor bu sütunu okumuyor.
- **Atıf denetimi (`scripts/check_testset_kural_atiflari.py`):**
  - Ölçütler sırasıyla: parantezdeki madde adı; kuralın CAS/INCI/adının vakanın formülünde
    geçmesi; kuralın koşul metni; vaka metni.
  - Düzeltme öncesi 13 eşleşmeyen atıf vardı. Düzeltme sonrası 7 kaldı.
  - Kalan 7 atıf, bu düzeltmenin dışında, üç vakada:
    - GF-072 (V-32 / V-60 / III-54): formülde climbazole, hydroxyethoxyphenyl butanone ya da
      phenoxyisopropanol yok. Gerekçe, Sensiva SC80 bileşenlerini anlatıyor.
    - GF-124 (V-1 / V-4): formülde benzoat/sorbat yok; koruyucular benzil alkol ve chlorphenesin.
    - GF-142 (V-1 / V-4): formülde benzoat/sorbat yok; koruyucu phenoxyethanol.
  - Doğru numaralar kaynakla teyit edilmeden yazılmadı; karar İP2 ekibine bırakıldı.

**K-41 Üç vakanın referans gerekçesi düzeltildi (2026-12-14, `scripts/indeks_gerekce_duzelt.py`).**
K-40'taki atıf denetiminde kalan 7 eşleşmeyen atıf numara hatası değil, gerekçe hatasıydı:
indeksteki açıklama, formüldeki üründen başka bir ürünü anlatıyordu.
Değişiklik yalnız Cekirdek_100 sayfasında, T (Kural ID) ve U (gerekçe) sütunlarında 6 hücre.

| Vaka | Kural ID (eski → yeni) | Formüldeki madde (H) | Sınır |
|---|---|---|---|
| GF-072 | V-32 / V-60 / III-54 → NO-RESTRICTED-SUBSTANCE | Caprylhydroxamic Acid, Caprylyl Glycol, Propanediol (Sensiva SC80 %1,00) | Ek II–VI'da yok |
| GF-124 | V-1 / V-4 → V-34 / V-50 | Benzyl Alcohol %0,40; Chlorphenesin %0,30 | V-34 %1,0; V-50 %0,3 (tam sınır, dahil) |
| GF-142 | V-1 / V-4 → V-29 | Phenoxyethanol %0,90 | V-29 %1,0 |

- **Doğrulama:**
  - Kural kimlikleri ve gerekçeler kaynak kütüphaneden doğrulandı. Sınırlar EU-/TR-V-29, V-34
    ve V-50 kayıtlarında aynı. Yüzdeler vaka formüllerinden okundu (saf ham madde, tam bileşim).
  - GF-072'nin üç maddesi kütüphanede CAS ve INCI ile aranınca hiçbir ekte bulunmadı.
  - `NO-RESTRICTED-SUBSTANCE` notasyonu indekste zaten kullanılıyor (GF-103).
- **Beklenen kararlar** değişmedi; üçü de `uygun`.
- **Yöntem:** K-40'taki gibi. Yalnız sayfa XML'i değişti; hücre karşılaştırmasında yalnız bu
  6 hücre farklı. Yedek: `veri/test_kumesi/indeks_yedek_2026-12-14/`.
- **Sonrası:**
  - `check_testset_kural_atiflari.py`: 170 atıf, eşleşmeyen 0.
  - MANIFEST yeniden üretildi; yalnız indeksin özeti değişti.
  - Metrikler ve kararlar birebir aynı.
- **Kapsam dışı:** indeksin Kural_Envanteri sayfası bu düzeltmenin kapsamı dışında bırakıldı.
  O sayfa hâlâ eski kimlikleri ve vaka listelerini gösteriyor.

## Kural kütüphanesi kapanış turu (2026-12-14)

**K-42 Kütüphane kapanış turu (şema v2.4).** Ayrıntı `rapor/kapanis_turu.md`, kütüphane kararları `docs/DECISIONS.md`
(2026-12-14 satırları).
- Kural dosyaları değiştiği için metrikler değişti: M1 0,0227 (aynı), M2 0,956 (aynı), M8 0,690 → 0,675.
- M8 düşüşünün tamamı korunan pilotlara (EU/TR-V-3, EU-III-376) mekanik `structuring` eklenmesinden: bu kayıtlar
  eskiden yalnız alan yokluğu yüzünden otomatik doğrulanmış görünüyordu.
- Motor değişiklikleri: Ek II istisna/amaç değerlendirmesi, `no_maximum` bent, kısmen eşlenmiş kapsam, yetki alanına
  göre madde atıfları (AB Article 17 / 14(1)(b), TR Madde 20 / 17(1)(b)).
- Bağımsız test kümesi sonuçları "kapanış turu sonrası" etiketiyle ayrı raporlandı (M8 0,500 → 0,433).

