# NEREDE_NE_VAR — Proje yer haritası

Kozmetik formülasyonların AB 1223/2009 ve Türkiye Kozmetik Ürünler Yönetmeliği'ne uygunluğunu denetleyen kural
tabanlı sistem. Tüm yollar depo köküne göredir (VS Code'da `Ctrl+P` ile aranır). Aşağıdaki her yol ve sayı depoda
gerçekten kontrol edilmiştir (14–15 Aralık 2026 durumu, dal `motor/ip3-ip5`).

## 1) Bir bakışta

| Soru | Cevap |
|---|---|
| Motorun kalbi (karar üreten ana fonksiyon) | `src/kozmetik/motor/karar.py` → `degerlendir()`; dosyadan başlatan `dosya_degerlendir()`; her yetki alanı (AB / TR) için işi `_YetkiDegerlendirme` sınıfı yapar (`calistir`, `_kural`, `_limit_degerlendir`, `karar`) |
| Konsantrasyon hesabı (C = ΣH×B/100, carry-over) | `src/kozmetik/motor/hesaplama.py` → `hesapla()`; sınır karşılaştırma `sinir_karsilastir()`, birim çevirme `birim_cevir()` |
| INCI/CAS eşleştirme | `src/kozmetik/motor/eslestirme.py` → `kanonik_kimlik()`, `eslestir()`; ad temizliği `src/kozmetik/girdi/normalize.py` (`inci_anahtari`, `cas_normalize`) |
| Kural JSON'ları | `rules/eu/` (2349 dosya) ve `rules/tr/` (2290 dosya) = **4639**; örnek: `rules/eu/EU-VI-15.json` (Ethylhexyl Triazone, UV filtresi) ve TR karşılığı `rules/tr/TR-VI-15.json` |
| JSON şeması | `schema/rule.schema.json`, sürüm **v2.4** (dosyada `"x-version": "v2.4"`) |
| 200 test vakası | `veri/test_kumesi/vakalar/` (200 `.xlsx`); örnek: `veri/test_kumesi/vakalar/GF-042.xlsx` |
| Test kümesi indeksi | `veri/test_kumesi/00_INDEKS_v4.0.xlsx` (sayfalar `Cekirdek_100`, `Ek_Kume_100`); gerekçe tablosu `veri/test_kumesi/KATEGORI_GEREKCE_TABLOSU.xlsx`; bütünlük kaydı `veri/test_kumesi/MANIFEST_SHA256.csv` |
| Metrik sonuçları (M1–M8) | `rapor/metrikler.json` (özet: `ozet` anahtarı) |
| Değerlendirme raporu | `rapor/degerlendirme_raporu.md` (hata analizi `rapor/hata_analizi.md`; kural kütüphanesi kapanış turu `rapor/kapanis_turu.md`) |
| Web prototipi | `python -m kozmetik.cli web` (tanımı `src/kozmetik/cli.py` içinde `web()`; uygulama `src/kozmetik/web/app.py`; kısayollar `gorev.py web`, `Makefile` hedefi `web`); adres http://127.0.0.1:8000 |
| Otomatik testler | `tests/` (19 dosya) + `tests/motor/` (13 dosya) = 32 dosya, **434 test**. Komut: `.venv\Scripts\python.exe -m pytest tests` (ya da `python gorev.py test`) |

## 2) Klasör ağacı

```
cosmetic-compliance/
├─ src/kozmetik/            ← MOTOR KODU (47 Python dosyası, 6486 satır)
│  ├─ cli.py                  komut satırı girişi (calistir, degerlendir, web, kural-yukle, eski-yeni)
│  ├─ surum.py, yollar.py     sürüm damgaları; motorun görebildiği yollar (test indeksi bilerek YOK)
│  ├─ girdi/        (5 dosya) Excel formülasyonunu okur, temizler, doğrular: excel_okuyucu.py, normalize.py, dogrulama.py, modeller.py
│  ├─ kurallar/     (7 dosya) rules/*.json'ı yükler, doğrulama statüsünü hesaplar, kütüphane raporlarını üretir: kutuphane.py, statu.py
│  ├─ dsl/          (6 dosya) JSON kuralı motorun iç nesnesine çevirir ve şemaya karşı doğrular: loader.py, models.py, validate.py
│  ├─ motor/        (7 dosya) ASIL HESAP VE KARAR: hesaplama.py, eslestirme.py, kosul.py, cakisma.py, molar.py, karar.py
│  ├─ aciklama/     (5 dosya) karar paketinden okunur açıklama üretir (şablon / isteğe bağlı LLM), atıfları doğrular
│  ├─ degerlendirme/ (10 dosya) 200 vakayı koşturur, M1–M8 metriklerini ve raporu üretir: kosu.py, metrikler.py, indeks.py
│  └─ web/          app.py, rapor.py ve templates/ (3 HTML): tarayıcıdan Excel yükleyip sonuç gösteren prototip
├─ rules/                   KURAL KÜTÜPHANESİ: eu/ (2349) ve tr/ (2290) JSON; her dosya mevzuatın bir satırı
├─ schema/                  JSON kural şeması (v2.4)
├─ definitions/             sözlükler: ürün tipleri, ön açıklamalar, AB–TR madde eşlemesi (article_mapping.json), öncelik kuralı
├─ sources/                 mevzuat kaynaklarının kaydı (manifest.json, AB değişiklik tarihleri); ham PDF/HTML/Word dosyaları sources/raw/
├─ scripts/                 kuralları mevzuattan ÜRETEN ve doğrulayan araçlar (import_*, enrich_*, validate_rules.py, zincir.py) — motor DEĞİL
├─ veri/test_kumesi/        200 test vakası (vakalar/), indeks, manifest; uretim_kodu/ vakaları üreten betikler
├─ tests/                   otomatik testler (tests/motor/ motor testleri; geri kalanı kural üretim hattının testleri)
├─ rapor/                   ÇIKTILAR: metrikler.json, degerlendirme_raporu.md, kararlar/ (200 vaka için JSON karar paketi), hata_analizi.md
├─ docs/                    DECISIONS.md (kütüphane karar günlüğü), eu-tr-differences.md, import-reports/ (29 üretim/doğrulama raporu)
├─ review/                  elle doğrulama örneklemi (HTML kontrol sayfaları, sonuç JSON'ları)
├─ KARARLAR.md, README.md   motor/değerlendirme kararları (K-01…K-42) ve kurulum/kullanım
├─ gorev.py, Makefile, Dockerfile, docker-compose.yml, pyproject.toml   çalıştırma kısayolları ve paket tanımı
└─ GÖSTERMEYİN: rules_yedek_*/ (11 klasör, kural yedekleri), veri/test_kumesi/*_yedek_*/, test.py + compliance_results.json
   (eski tek-dosya prototip), parser/ ve testcases/ (boş klasörler), src/kozmetik_uygunluk.egg-info/
```

## 3) Bir kararın izi — GF-042 (güneş ürünü; carry-over: aynı UV filtresi iki ham maddeden gelir)

Neden bu vaka: `Makefile`'ın varsayılan vakası. Ethylhexyl Triazone hem HM-20'de (ön karışım, %40) hem HM-21'de (saf)
var; toplam tam sınırda (%5,0) ve karar doğru (`uygun`). AB ve TR kuralı birlikte tetiklenir.

0. **Girdi:** `veri/test_kumesi/vakalar/GF-042.xlsx` — 3 blok: ürün bilgisi, formül (HM-20 %7,5; HM-21 %2), ham madde içeriği (HM-20 içinde %40, HM-21 içinde %100 triazon; CAS 88122-99-0).
1. **Giriş:** `src/kozmetik/cli.py` `calistir()` → `src/kozmetik/motor/karar.py` `dosya_degerlendir()`.
2. **Okuma:** `src/kozmetik/girdi/excel_okuyucu.py` `oku()` → `Formulasyon` nesnesi (`girdi/modeller.py`); ad/CAS temizliği `girdi/normalize.py`.
3. **Girdi doğrulama:** `src/kozmetik/girdi/dogrulama.py` `dogrula()` (formül toplamı, eksik veri bulguları).
4. **Kural kütüphanesi:** `src/kozmetik/kurallar/kutuphane.py` `varsayilan()` → `yukle()` `rules/eu|tr/*.json`'ı okur; `src/kozmetik/dsl/loader.py` `kayit_esle()` her JSON'u `KuralKaydi`'na çevirir ve `verification.status` ile güvenilirlik kapısını belirler (statüyü `src/kozmetik/kurallar/statu.py` hesaplamıştır).
5. **Hesap (carry-over):** `src/kozmetik/motor/hesaplama.py` `hesapla()` — aynı CAS'ı tek maddede toplar (anahtar `src/kozmetik/motor/eslestirme.py` `kanonik_kimlik()`): 7,5×40/100 = 3 + 2×100/100 = 2 → **C = %5**; adımlar karar paketinde `hesap_adimlari`.
6. **Kural eşleşmesi:** `src/kozmetik/motor/eslestirme.py` `eslestir()` — CAS yoluyla `rules/eu/EU-VI-15.json` ve `rules/tr/TR-VI-15.json`.
7. **Ürün profili ve kapsam:** `src/kozmetik/motor/kosul.py` `urun_profili()` (güneş ürünü → `sunscreen_products`, `leave_on_products`), `kapsam_kontrol()`, `uygulanan_limitler()`; yürürlük tarihi `yururluk_durumu()`.
8. **Karşılaştırma:** `src/kozmetik/motor/karar.py` `_kural()` → `_limit_degerlendir()` (C ≤ sınır, sınır dahil: 5,0 ≤ 5,0 → `uygun`) → `_kayit()`; kuralın statüsü `otomatik_dogrulandi` olduğu için güvenilirlik kapısından geçer.
9. **Birleştirme:** `karar.py` `_YetkiDegerlendirme.karar()` (en kötü sonuç kazanır; AB ve TR ayrı) → `degerlendir()` karar paketini kurar.
10. **Çıktı:** karar paketi (JSON): `python -m kozmetik.cli calistir ...` ekrana yazar; hazır hâli `rapor/kararlar/GF-042.json` (`karar`, `yetki_alani_sonuclari`, `tetiklenen_kurallar`, `maddeler[].hesap_adimlari`, `surumler`). Tüm vakalar için `src/kozmetik/degerlendirme/kosu.py` `kos()` bunu indeksteki beklenen kararla karşılaştırıp `rapor/metrikler.json`'u üretir.

## 4) Sayılar (sayarak)

- Kural JSON: **AB 2349, TR 2290, toplam 4639**.
- Test vakası: **200** (çekirdek 100 + ek küme 100); carry-over kategorisi ("B") 15 vaka.
- `src/` altında: **47 Python dosyası, 6486 satır**.
- Otomatik test: **434 test, 32 dosya** (`pytest --collect-only`).
- Karar paketi: `rapor/kararlar/` altında 200 JSON.

## 5) 5 dakikalık gösterim sırası (mevzuat → kural → motor → test → sonuç)

1. `sources/manifest.json` — "Kaynaklarım AB 1223/2009 (CELEX 02009R1223-20260518) ve TR Yönetmeliği; sürümleri ve özetleri (hash) burada kayıtlı."
2. `rules/eu/EU-VI-15.json` (yanında `rules/tr/TR-VI-15.json`) — "Mevzuatın tek satırı bir JSON; sınır %5, kaynak metin `source.verbatim`'de birebir."
3. `schema/rule.schema.json` — "Her kural bu şemaya uymak zorunda (v2.4); `verification` alanı kuralın doğrulanma durumunu söyler."
4. `src/kozmetik/motor/hesaplama.py` — "Carry-over burada: aynı madde iki ham maddeden gelirse C = ΣH×B/100; Decimal ile, kayan nokta hatası yok."
5. `src/kozmetik/motor/karar.py` — "Karar burada: uygun / uygun değil / uzman incelemesi gerekli; emin olamıyorsa uydurma 'uygun' vermiyor."
6. `veri/test_kumesi/vakalar/GF-042.xlsx` — "Test vakası gerçek şablon formatında; cevap anahtarı motorun göremediği indekste."
7. `rapor/kararlar/GF-042.json` — "Aynı vakanın karar paketi: hesap adımları, tetiklenen kural, sürüm damgaları."
8. `rapor/degerlendirme_raporu.md` — "200 vakanın M1–M8 sonuçları ve hata analizi."

## 6) Çalıştırılabilir komutlar

Windows, depo kökünde; Türkçe karakter için önce `$env:PYTHONIOENCODING="utf-8"`. Süreler bu makinede ölçüldü.

| Amaç | Komut | Süre / çıktı |
|---|---|---|
| Kural doğrulayıcı | `.venv\Scripts\python.exe scripts\validate_rules.py` | ~10 sn; sonda `Hatali dosya: 0` ve "SONUC: Tum kural dosyalari sablona ve tutarlilik kontrollerine uygun." |
| Otomatik testler | `.venv\Scripts\python.exe -m pytest tests -q` | ~2,5 dk; sonda tüm testlerin geçtiği nokta dizisi (434 test) |
| Tek vaka | `.venv\Scripts\python.exe -m kozmetik.cli calistir veri\test_kumesi\vakalar\GF-042.xlsx` | ilk çağrıda ~1,3 dk (4639 kuralı yükler), sonra daha hızlı; ekrana karar paketi JSON'u (`"karar": "uygun"`). `--cikti x.json` dosyaya yazar |
| Tam değerlendirme | `.venv\Scripts\python.exe -m kozmetik.cli degerlendir --llm-yok` | ~20 sn (`rapor/kosu_kunyesi.json` `sure_sn`); M1–M8 özetini basar. **Dikkat:** `rapor/` altındaki dosyaları yeniden yazar; gösterimden sonra `git status` bakın, istemiyorsanız `git checkout rapor/` |
| Web prototipi | `.venv\Scripts\python.exe -m kozmetik.cli web` | hemen açılır; http://127.0.0.1:8000 → Excel yükle → sonuç sayfası (JSON/PDF) |
| Kural kütüphanesini baştan üretme | `.venv\Scripts\python.exe scripts\zincir.py` | ~4–6 dk, `rules/`'u yeniden üretir; **gösterimde çalıştırmayın** |

## 7) Hocanın sorabileceği 5 soru

1. **"Kuralların doğru olduğunu nereden biliyorsun?"** → `src/kozmetik/kurallar/statu.py` (5 otomatik ölçüt), `rapor/dogrulama_statusu_raporu.md`, `scripts/validate_rules.py`, elle örneklem `review/` + `docs/import-reports/review-summary.md`, AB–TR çapraz denetimi `scripts/check_symmetry.py`. Dürüst cevap: `uzman_onayli` statüsü hiçbir kayda verilmedi (`KARARLAR.md` K-31); doğrulama otomatik ölçütler + örneklemdir.
2. **"Test cevabı motora sızmıyor mu, kendi kendini mi sınıyorsun?"** → `src/kozmetik/yollar.py` (motor indeksi bilmez), `tests/motor/test_sizinti.py`, `veri/test_kumesi/MANIFEST_SHA256.csv`, `KARARLAR.md` K-39 (vaka dosyalarındaki cevap satırları temizlendi).
3. **"Emin değilse ne yapıyor?"** → `src/kozmetik/motor/karar.py` üst açıklaması (güvenilirlik kapısı, üç karar); taslak kural tek başına "uygun" üretemez; `rapor/uzman_inceleme_listesi.csv`.
4. **"Sonuçlar ne, hedeflere ulaştın mı?"** → `rapor/metrikler.json`, `rapor/degerlendirme_raporu.md`, `rapor/hata_analizi.md`: M1 0,023 (hedef ≤ 0,05 ✔), M2 0,956 (≥ 0,95 ✔), M3 0,977, M4 0,966, M5 ve M6 1,0, M7 0,997, **M8 0,675 (hedef ≥ 0,85 ✘)**: kesin karar verme oranı hedefin altında; nedeni çekimser kalınan vakalar (`rapor/kapanis_turu.md`).
5. **"AB ile Türkiye arasındaki fark nasıl ele alınıyor?"** → her kuralın AB/TR ikizi (`rules/eu/EU-VI-15.json` ↔ `rules/tr/TR-VI-15.json`), `docs/eu-tr-differences.md`, `rapor/eu_tr_farklari.csv`, `definitions/article_mapping.json`; motor iki yetki alanını ayrı değerlendirir (`karar.py` `_hedefler`).
