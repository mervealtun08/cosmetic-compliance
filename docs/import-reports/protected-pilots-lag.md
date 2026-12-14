# Korunan pilotların geri kalması (iş 27)

Korunan (elle yazılmış / doğrulanmış) pilot dosyalar `scripts/rule_protection.py` kapısından geçer: var olan değer değişmez; yalnız şemanın ZORUNLU kıldığı eksik alan eklenebilir (`SCHEMA_REQUIRED_ADDITIONS`, defter: `protected-additions.json`). İsteğe bağlı yeni alanlar bu dosyalara yazılmaz; bu yüzden kütüphanenin geri kalanına uygulanan yenilikler pilotlarda eksik kalır. Bu liste o eksikleri tek yerde tutar; pilotların elle güncellenmesi ayrı iştir.

## structuring yok (Ek III–VI)

`structuring` şemada üst düzeyde zorunlu değil (isteğe bağlı yeni alan): koruma kapısı engeller. Ek III–VI'daki diğer her kayıtta var (2026-12-07, tekdüzelik kararı); validate_rules korunan pilotları bu kuraldan muaf tutar.

| rule_id | koruma nedeni | madde | listeye eklendiği tarih |
|---|---|---|---|
| EU-III-328 | notes otomatik aktarım kalıbında değil | Pentyl-2-hydroxy-benzoate | 2026-12-07 (ilk liste) |
| EU-III-376 | notes otomatik aktarım kalıbında değil | Retinol; Retinyl Acetate; Retinyl Palmitate | 2026-12-07 (ilk liste) |
| EU-IV-49 | notes otomatik aktarım kalıbında değil | 2,2'-[Cyclohexylidenebis[(2-methyl-4,1-phenylene)azo]]bis[4- | 2026-12-07 (Ek IV structuring turu) |
| EU-V-12 | notes otomatik aktarım kalıbında değil | 4-Hydroxybenzoic acid and its Methyl- and Ethyl-esters, and  | 2026-12-07 (ilk liste) |
| EU-V-3 | notes otomatik aktarım kalıbında değil | Salicylic acid and its salts | 2026-12-07 (ilk liste) |
| EU-VI-27a | notes otomatik aktarım kalıbında değil | Titanium dioxide | 2026-12-07 (ilk liste) |
| TR-III-328 | notes otomatik aktarım kalıbında değil | Pentil-2-hidroksi-benzoat | 2026-12-07 (ilk liste) |
| TR-IV-49 | notes otomatik aktarım kalıbında değil | 2,2'-[Siklohekzilidenbis[(2-metil-4,1-fenilen)azo]]bis[4-sik | 2026-12-07 (Ek IV structuring turu) |
| TR-V-12 | notes otomatik aktarım kalıbında değil | 4-Hidroksibenzoik asit ve onun Metil- ve Etil-esterleri, ve  | 2026-12-07 (ilk liste) |
| TR-V-3 | notes otomatik aktarım kalıbında değil | Salisilik asit ve tuzları | 2026-12-07 (ilk liste) |
| TR-VI-27a | notes otomatik aktarım kalıbında değil | Titanyum dioksit | 2026-12-07 (ilk liste) |

Toplam: 11 kayıt. EU/TR-IV-49 bu turda eklendi: Ek IV'ün diğer 306 kaydına structuring yazıldı, bu ikisine yazılmadı (koruma kapısı; kullanıcı kararı).

## Kapanış turu (2026-12-14): structuring eklendi

Şema v2.2 Ek III–VI'da structuring'i zorunlu kıldı; 11 pilotun hepsine `SCHEMA_REQUIRED_ADDITIONS` yoluyla,
defterli (`protected-additions.json`) eklendi. Değer elle yazılmadı: pilotun kendi alanları kaynak sütunlarıyla
mekanik karşılaştırıldı (`enrich_conditions.pilot_structuring`). Tam: EU-III-328, EU/TR-IV-49, EU/TR-V-12.
Eksikliğini ilan eden (taslak): EU/TR-V-3 ve TR-III-328 (dipnot işaretli, `footnotes[]` yok), EU-III-376 (etiket
başlığı), EU/TR-VI-27a (nano koşulları `unrepresentable_conditions`'ta). Bu listede structuring gecikmesi kalmadı;
kalan pilot işleri (dipnotlar, elle) ayrıdır.

