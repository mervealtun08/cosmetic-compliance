# Korunan dosyalara yapılan eklemeler

Korunan dosyada (scripts/rule_protection.py) var olan değer asla değiştirilmez. Yalnız şemanın zorunlu kıldığı eksik bir alan eklenebilir; her ekleme burada kayıtlıdır (yalnız ekleme yapılan defter: protected-additions.json). Bunun dışındaki her yazma engellenir ve aşağıda listelenir.

| # | Tarih | Dosya | Alan yolu | Değer | Gerektiren şema | Betik | Koruma nedeni |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[1].operator` | `<` | v1.0 | enrich_conditions.py (commit 3f54c39; defter sonradan acildi, geriye donuk kayit) | status=auto_checked |
| 2 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[4].operator` | `<` | v1.0 | enrich_conditions.py (commit 3f54c39; defter sonradan acildi, geriye donuk kayit) | status=auto_checked |
| 3 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[1].operator_source` | `condition_text` | v1.1 | enrich_conditions.py | status=auto_checked |
| 4 | 2026-12-02 | rules/eu/EU-V-56.json | `requirements[4].operator_source` | `condition_text` | v1.1 | enrich_conditions.py | status=auto_checked |

## Son çalıştırmada engellenen yazmalar

Yok.
