# Kapsam raporu — kütüphane §2.2 davranışlarını ifade edebiliyor mu?

| # | Davranış | Durum | Karşılayan alan(lar) | Kural sayısı | Not |
|---|---|---|---|---|---|
| 1 | Alt kırılımlı sınırlar (ürün tipine göre farklı değer) | **tam destekleniyor** | `limits[].applies_to` / `applies_to_all_of` / `except_product_types` / `subpart` | AB: 108, TR: 94 | Alt bendi `unmapped_scope` olan kayıtlar ({'AB': 15, 'TR': 10}) için alt sınır seçilemez → uzman incelemesi. |
| 2 | "Asit olarak" hesaplama bazı (tuz→asit molar dönüşüm) | **kismi** | `limits[].basis` = as_acid / as_equivalent (+ `equivalent_to`) / retinol_equivalent | AB: 89, TR: 90 | Baz bilgisi JSON'da tam; molekül kütleleri JSON'da YOK. Motor kimyasal sabit tablosu (`motor/molar.py`, mevzuat değeri değil) as_acid kayıtlarındaki 126 INCI'nin 90'ini kapsıyor. Katsayısı olmayan tuzda, dönüştürülmemiş C_max sınırın altındaysa uygun (eşdeğer ≤ kütle), değilse uzman incelemesi. |
| 3 | Yaş grubu / ürün formu yasakları | **tam destekleniyor** | `conditions[].excluded_user_groups`, `requirements[type=not_for_children_under_age|no_inhalation_exposure|no_aerosol_spray|excluded_product_types]`, `scope.product_form`, `scope.excluded_product_types` | AB: 66, TR: 62 | Ürün formu sözlüğü (`definitions/product_forms.json`) kesişim kuralıyla uygulanır. |
| 4 | İşlev bağımlı ek seçimi (Ek V koruyucu / Ek III başka amaç) | **tam destekleniyor** | `requirements[type=purpose_not_preservative]` + `footnotes[kind=cross_reference]` | AB: 10, TR: 10 | Seçim mantığı motorda (`motor/cakisma.py`); işlev beyanı belirsizse iki ek birlikte değerlendirilir. |
| 5 | Madde 17 çapraz yükümlülük | **motor_kurali** | — (kodda: `motor/cakisma.py::ek_secimi`) | — | Ek IV/V/VI'da listelenen madde başka amaçla beyan edilse de o ekin koşulları kontrol edilir. |
| 6 | Madde 20 yasaklı madde kalıntısı | **motor_kurali** | — (kodda: `motor/karar.py::_ek_ii`, girdi `Kaynak tipi = safsizlik_kalinti`) | — | Ek II maddesi yalnız safsızlık olarak bulunuyorsa uygun_degil değil uzman incelemesi. |
| 7 | Alerjen etiket yükümlülüğü (eşik, grup adı, doğal kompleks madde) | **tam destekleniyor** | `requirements[type=ingredient_list_declaration].leave_on_above_percent / rinse_off_above_percent / declared_as` | AB: 80, TR: 80 | Grup adı (`declared_as`) taşıyan kayıt: {'AB': 17, 'TR': 17}. Madde 22(1)(f) (doğrudan eklenen alerjen konsantrasyondan bağımsız beyan) motor kuralıdır. |
| 7b | Madde 22(1)(f) doğrudan eklenen alerjen | **motor_kurali** | — (kodda: `motor/karar.py::_alerjen_gruplari`) | — | JSON'dan gelmez. |
| 8 | Yürürlük / geçiş tarihleri (arz ve piyasada bulundurma ayrı) | **kismi** | `dates.applies_from`, `dates.placing_prohibited_from`, `dates.availability_prohibited_from` | AB: 115, TR: 66 | Arz ve piyasada bulundurma tarihleri ayrı modellenir. ANCAK kayıtlar yalnız GÜNCEL hükmü taşır; değişiklikten önceki sınır değeri kütüphanede yok. Geçiş dönemindeki bir ürün güncel hükme uymuyorsa önceki hüküm bilinemediği için karar uzman incelemesine düşer (E kategorisi vakalarının bir kısmı). |
| 9 | Nano form (ayrı kayıt, sprey/solunum yasağı) | **tam destekleniyor** | `substance.form = nano`, `scope.nanomaterial_covered`, `scope.excluded_product_types = inhalation_exposure_products` | AB: 5, TR: 4 | 'Nano form mu?' boşsa ve maddenin nano kaydı varsa karar uzman incelemesine düşer. |
| 10 | AB–TR sapması (iki yetki alanı ayrı sonuç) | **tam destekleniyor** | `rules/eu` ↔ `rules/tr` ayrı kütüphaneler, `eu_counterpart` | AB: 2349, TR: 2290 | 'Her ikisi' için iki sonuç ayrı raporlanır (`yetki_alani_sonuclari`); farklar `rapor/eu_tr_farklari.csv`. |

## Bilinen sınır: güvenilirlik kapısı

Kütüphanedeki 4639 kaydın **0**'i uzman onaylı. Görev §2.1c gereği doğrulanmamış kural tetiklendiğinde tek başına kesin "uygun" kararı üretemez; bu yüzden Ek III–VI'daki bir maddeyi içeren ve ihlal bulunmayan HER vaka `uzman_incelemesi_gerekli` çıkar. Bu bir hata değil, başvuru formunun açık hükmüdür ("doğrulaması tamamlanmayan kurallar otomatik kesin uygunluk kararında kullanılmayacaktır"). M8 kapsaması bu nedenle düşüktür; uzman onayı ilerledikçe artar.

Güvenilmezlik nedenleri (kayıt sayısı):

- doğrulama durumu: 4639
- koşul serbest metin olarak kaldı: 123
- ayrıştırılamamış koşul metni var: 108
- sınırın ürün kapsamı eşlenemedi: 40
- kural kapsamı: 13
- temsil edilemeyen koşul var: 2
- hesaplama bazı yok: 1

## Desteklenmeyen / kısmi maddelerin test vakalarına etkisi

- Madde 2 (kısmi): molar katsayısı tabloda olmayan tuzlarda dönüştürülmemiş değer sınırı aşıyorsa karar `uzman_incelemesi_gerekli`.
- Madde 8 (kısmi): geçiş dönemindeki ve güncel hükme uymayan vakalar `uzman_incelemesi_gerekli` (önceki sınır değeri kütüphanede yok; motor uydurmaz).
- Kütüphanede bulunmayan kurallar (REACH Ek XVII vb., bkz. `kural_eslemesi.csv` `eslenemedi`) için motor kural yazmaz; ilgili vakalar o kural açısından değerlendirilemez.
