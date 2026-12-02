# Korunan dosyalara yapılan eklemeler

Korunan dosyada (scripts/rule_protection.py) var olan değer asla değiştirilmez. Yalnız şemanın zorunlu kıldığı eksik bir alan eklenebilir; her ekleme burada kayıtlıdır (yalnız ekleme yapılan defter: protected-additions.json). Bunun dışındaki her yazma engellenir ve aşağıda listelenir.

| # | Tarih | Dosya | Alan yolu | Değer | Gerektiren şema | Betik | Koruma nedeni |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[1].operator` | `<` | v1.0 | enrich_conditions.py (commit 3f54c39; defter sonradan acildi, geriye donuk kayit) | status=auto_checked |
| 2 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[4].operator` | `<` | v1.0 | enrich_conditions.py (commit 3f54c39; defter sonradan acildi, geriye donuk kayit) | status=auto_checked |
| 3 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[1].operator_source` | `condition_text` | v1.1 | enrich_conditions.py | status=auto_checked |
| 4 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[4].operator_source` | `condition_text` | v1.1 | enrich_conditions.py | status=auto_checked |
| 5 | 2026-12-02 | rules/eu/EU-V-56.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | status=auto_checked |
| 6 | 2026-12-02 | rules/eu/EU-V-56.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | status=auto_checked |
| 7 | 2026-12-02 | rules/eu/EU-II-1695.json | `scope.nanomaterial_covered` | `true` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 8 | 2026-12-02 | rules/eu/EU-II-1695.json | `scope.nanomaterial_basis` | `annex_ii_not_exempted` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 9 | 2026-12-02 | rules/eu/EU-III-328.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 10 | 2026-12-02 | rules/eu/EU-III-328.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 11 | 2026-12-02 | rules/eu/EU-III-376.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 12 | 2026-12-02 | rules/eu/EU-III-376.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 13 | 2026-12-02 | rules/eu/EU-IV-49.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 14 | 2026-12-02 | rules/eu/EU-IV-49.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 15 | 2026-12-02 | rules/eu/EU-V-12.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 16 | 2026-12-02 | rules/eu/EU-V-12.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 17 | 2026-12-02 | rules/eu/EU-V-3.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 18 | 2026-12-02 | rules/eu/EU-V-3.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 19 | 2026-12-02 | rules/eu/EU-VI-27a.json | `scope.nanomaterial_covered` | `true` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 20 | 2026-12-02 | rules/eu/EU-VI-27a.json | `scope.nanomaterial_basis` | `explicitly_mentioned` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 21 | 2026-12-02 | rules/tr/TR-II-1695.json | `scope.nanomaterial_covered` | `true` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 22 | 2026-12-02 | rules/tr/TR-II-1695.json | `scope.nanomaterial_basis` | `annex_ii_not_exempted` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 23 | 2026-12-02 | rules/tr/TR-III-328.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 24 | 2026-12-02 | rules/tr/TR-III-328.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 25 | 2026-12-02 | rules/tr/TR-IV-49.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 26 | 2026-12-02 | rules/tr/TR-IV-49.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 27 | 2026-12-02 | rules/tr/TR-V-12.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 28 | 2026-12-02 | rules/tr/TR-V-12.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 29 | 2026-12-02 | rules/tr/TR-V-3.json | `scope.nanomaterial_covered` | `false` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 30 | 2026-12-02 | rules/tr/TR-V-3.json | `scope.nanomaterial_basis` | `preamble_exemption` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 31 | 2026-12-02 | rules/tr/TR-VI-27a.json | `scope.nanomaterial_covered` | `true` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |
| 32 | 2026-12-02 | rules/tr/TR-VI-27a.json | `scope.nanomaterial_basis` | `explicitly_mentioned` | v1.2 | enrich_conditions.py | notes otomatik aktarım kalıbında değil |

## Son çalıştırmada engellenen yazmalar

Yok.
