# Kural kütüphanesi envanteri

Otomatik üretildi (`make kural-yukle`). Kaynak: `rules/eu`, `rules/tr` (salt okunur).

## AB kütüphanesi (`rules/eu`)

- Dosya sayısı: **2349**, toplam kayıt: **2349** (her dosya tek kayıt; dosya başına kayıt dağılımı: 1 → 2349 dosya)
- Ek dağılımı: Ek II: 1737, Ek III: 370, Ek IV: 154, Ek V: 55, Ek VI: 33
- Kimlik alanı: `rule_id` (biçim `EU-<ek>-<sıra>`); yinelenen kimlik: 0 ; yinelenen (ek, sıra): 0
- Ek/sıra bilgisi: `annex` ("II"…"VI", metin) + `entry` ("29", "12a" — metin). Test kümesi `ANNEX-V-29` notasyonu bu iki alandan kurulur.
- Sınır değeri: `limits[].max_percent` (sayı, birim daima %), `limits[].basis` (as_is/as_acid/as_equivalent/retinol_equivalent), ham metin `limits[].source_text` (ör. "2,5 % (acid)"); grup toplamları `requirements[type=group_total_max].value`.
- Koşulların yapılandırılma durumu (`structuring.*`): bkz. aşağıdaki değer kümeleri; serbest metin kalan koşul içeren kayıt (partial/none/unparsed): 58
- Çapraz atıf taşıyan kayıt: 67; aynı CAS'ın birden çok ekte geçtiği madde: 27 (ör. 8007-00-9→['II', 'III'], 123-31-9→['II', 'III'], 111-46-6→['II', 'III'], 130328-20-0→['II', 'V'])
- Doğrulama durumu: {'draft': 2348, 'auto_checked': 1} → kanonik `uzman_onayli` kayıt: **0** (güvenilirlik kapısından geçebilen kural sayısı)

### Alanlar (iç içe yollar nokta ile)

| yol | dolu kayıt | tipler (öğe sayısı) | örnek değerler |
|---|---|---|---|
| `annex` | 2349 | string:2349 | II; III; IV |
| `conditions` | 1 | array:1 |  |
| `conditions.applies_to_substances` | 1 | array:2 | ['Salicylic acid']; ['Calcium salicylate', 'Magnesium salicylate', 'MEA-salicyla |
| `conditions.exception_product_types` | 1 | array:1 | ['shampoo'] |
| `conditions.excluded_product_types` | 1 | array:1 | ['oral_products', 'inhalation_exposure_products'] |
| `conditions.excluded_user_groups` | 1 | array:2 | ['children_under_3'] |
| `dates` | 2349 | object:2349 |  |
| `dates.applies_from` | 2349 | string:2349 | 2013-07-11; 2023-12-01; 2013-09-01 |
| `dates.availability_prohibited_from` | 115 | null:2234, string:115 | 2015-07-30; 2016-02-18; 2021-08-23 |
| `dates.placing_prohibited_from` | 115 | null:2234, string:115 | 2014-10-30; 2016-02-18; 2019-08-23 |
| `entry` | 2349 | string:2349 | 1; 10; 100 |
| `footnotes` | 178 | array:178 |  |
| `footnotes.column` | 178 | string:208 | row; name; other |
| `footnotes.effect` | 178 | string:208 | informative; dates; applied |
| `footnotes.kind` | 178 | string:208 | cross_reference; transitional_dates; informative |
| `footnotes.no` | 178 | string:208 | 4; 5; 6 |
| `footnotes.related_entries` | 42 | array:47 | ['II-364']; ['II-413']; ['V-23'] |
| `footnotes.text` | 178 | string:208 | for the individual ingredient see reference number 364 in An; for the individual ingredient see reference number 413 in An; From 23 August 2019 cosmetic products containing that substa |
| `jurisdiction` | 2349 | string:2349 | EU |
| `label_requirement` | 1 | object:1 |  |
| `label_requirement.legal_reference` | 1 | string:1 | Article 19(1)(g) |
| `label_requirement.thresholds` | 1 | array:1 |  |
| `label_requirement.thresholds.above_percent` | 1 | number:2 | 0.001; 0.01 |
| `label_requirement.thresholds.product_class` | 1 | string:2 | leave_on; rinse_off |
| `label_requirement.where` | 1 | string:1 | ingredient_list |
| `limits` | 336 | array:336 |  |
| `limits.applies_to` | 333 | string:529 | rinse_off_products; fine_fragrance; eau_de_toilette |
| `limits.applies_to_all_of` | 9 | array:15 | ['rinse_off_products', 'hair_products']; ['leave_on_products', 'hair_products']; ['leave_on_products', 'face_products'] |
| `limits.basis` | 335 | string:541 | as_is; as_equivalent; retinol_equivalent |
| `limits.concentration_in` | 336 | string:544 | ready_for_use_preparation; after_mixing_for_use; after_mixing_oxidative |
| `limits.equivalent_to` | 72 | string:123 | calcium hydroxide; sodium hydroxide; sulphate |
| `limits.except_product_types` | 3 | array:3 | ['hair_dye_products']; ['oral_products'] |
| `limits.max_percent` | 336 | number:543, integer:1 | 1.5; 0.01; 0.004 |
| `limits.original_value` | 1 | string:3 | (a) 0,02 %; (b) 0,01 %; (c) 0,0075 % |
| `limits.product_form` | 9 | string:20 | non_spray; spray; non_aerosol |
| `limits.product_text` | 211 | string:415 | Rinse-off products; Fine fragrance; Eau de toilette |
| `limits.source_text` | 236 | string:441 | 1,5 %; 0,01 %; 0,004 % |
| `limits.subpart` | 111 | string:298 | a; b; c |
| `notes` | 2349 | string:2349 | Otomatik aktarım (import_eu_annex_ii.py v0.2).; Otomatik aktarım (import_eu_annex_ii.py v0.2). ELLE KONTROL:; Otomatik aktarım (import_eu_annex_ii.py v0.2). Tarihler: M48 |
| `raw_columns` | 612 | object:612 |  |
| `raw_columns.label_warnings` | 162 | string:612 | Contains Dichlorophen; (a) (f) Wear suitable gloves (a) (b) (c) (e) Contains hydrog; — For professional use only — Avoid skin contact — Read dire |
| `raw_columns.max_concentration` | 307 | string:612 | 1,5 %; 0,01 % 0,004 % 0,002 % 0,0002 % 0,001 %; 0,5 % |
| `raw_columns.other` | 354 | string:612 | Purity criteria: 3,3',4,4'-Tetrachloroazobenzene ≤ 1 ppm 3,3; Peroxide value less than 10 mmoles/L ( 15 ); The presence of the substance or substances shall be indicat |
| `raw_columns.product_type_body_parts` | 315 | string:612 | Rinse-off products; Fine fragrance Eau de toilette Fragrance cream Other leave-o; (a) Hair products (b) Skin products (c) Nail hardening produ |
| `related_rules` | 1 | array:1 |  |
| `related_rules.relation` | 1 | string:1 | prohibited_when_used_in_hair_dye |
| `related_rules.rule_id` | 1 | string:1 | EU-II-1352 |
| `requirements` | 713 | array:713 |  |
| `requirements.above_percent` | 2 | number:2 | 2.0; 0.05 |
| `requirements.applies_to_raw_materials` | 32 | boolean:32 | True |
| `requirements.basis` | 37 | string:39 | as_is; as_equivalent; as_acid |
| `requirements.body_area` | 2 | string:2 | nappy_area; large_body_area |
| `requirements.children_relation` | 3 | string:4 | may_be_used_by; designed_for |
| `requirements.children_under_age` | 3 | number:4 | 3.0 |
| `requirements.concentration_range` | 20 | object:20 |  |
| `requirements.concentration_range.equivalent_to` | 20 | string:20 | F |
| `requirements.concentration_range.max_percent` | 20 | number:20 | 0.15 |
| `requirements.concentration_range.min_percent` | 20 | number:20 | 0.1 |
| `requirements.concentration_range.of` | 20 | string:20 | group_total |
| `requirements.condition` | 1 | string:1 | butyl- and propylparaben and their salts <= 0,14 % |
| `requirements.declared_as` | 17 | string:17 | Pinus Mugo; Pinus Pumila; Cedrus Atlantica Oil/ Extract |
| `requirements.denominator` | 1 | string:2 | zirconium; chlorine |
| `requirements.effective_from` | 15 | string:30 | 2018-03-03; 2021-12-03 |
| `requirements.equivalent_to` | 25 | string:26 | sodium hydroxide; F; strontium |
| `requirements.except_product_types` | 2 | array:3 | ['toothpaste']; ['bath_shower_products', 'shampoo'] |
| `requirements.exempt_if` | 1 | object:1 |  |
| `requirements.exempt_if.max_percent` | 1 | number:1 | 0.5 |
| `requirements.exempt_if.purpose` | 1 | string:1 | product_protection_only |
| `requirements.exempt_if_labelled_as` | 20 | string:20 | contra-indicated for children (e.g. ‘for adult use only’) |
| `requirements.footnote_ref` | 11 | string:11 | 16; 4; 5 |
| `requirements.inclusive` | 296 | boolean:300 | False; True |
| `requirements.leave_on_above_percent` | 80 | number:80 | 0.001 |
| `requirements.numerator` | 1 | string:2 | aluminium; (Al + Zr) |
| `requirements.operator` | 453 | string:493 | >; >=; <= |
| `requirements.operator_source` | 453 | string:493 | condition_text; column_g_header |
| `requirements.product_types` | 34 | array:40 | ['toothpaste']; ['eye_products', 'oral_products']; ['sunscreen_products'] |
| `requirements.product_types_all_of` | 1 | array:1 | ['sunscreen_products', 'inhalation_exposure_products'] |
| `requirements.related_entries` | 44 | array:68 | ['III-157', 'III-159', 'III-164']; ['III-15a', 'III-15b', 'III-15d']; ['III-26', 'III-27', 'III-28'] |
| `requirements.rinse_off_above_percent` | 80 | number:80 | 0.01 |
| `requirements.source_text` | 713 | string:1174 | except if the full refining history is known and it can be s; if it contains > 0,005 % w/w benzo[a]pyrene; if they contain ≥ 0,1 % w/w benzene |
| `requirements.subparts` | 88 | array:330 | ['f']; ['a', 'f']; ['a', 'b', 'c'] |
| `requirements.text` | 467 | string:679 | benzo[a]pyrene; benzene; 1,3-butadiene |
| `requirements.type` | 713 | string:1174 | exception_known_refining_history_non_carcinogen; prohibited_if_content_above; max_impurity_content |
| `requirements.unit` | 440 | string:472 | %; ppm; mmol/L |
| `requirements.value` | 453 | number:493 | 0.005; 0.1; 3.0 |
| `requirements.value_max` | 3 | number:8 | 9.5; 12.7; 10.0 |
| `rule_id` | 2349 | string:2349 | EU-II-1; EU-II-10; EU-II-100 |
| `rule_type` | 2349 | string:2349 | prohibition; restriction; labelling_requirement |
| `scope` | 2349 | object:2349 |  |
| `scope.covers_free_base` | 16 | boolean:16 | True |
| `scope.covers_salts` | 16 | boolean:16 | True |
| `scope.excluded_product_types` | 50 | array:50 | ['oral_products']; ['eye_products', 'oral_products']; ['inhalation_exposure_products'] |
| `scope.nanomaterial_basis` | 2349 | string:2349 | annex_ii_not_exempted; preamble_exemption; explicitly_mentioned |
| `scope.nanomaterial_covered` | 2349 | boolean:2349 | True; False |
| `scope.product_form` | 8 | string:8 | non_spray; non_aerosol |
| `scope.product_type_forms` | 3 | object:3 |  |
| `scope.product_type_forms.deodorants_antiperspirants` | 3 | string:3 | non_spray; spray |
| `scope.product_types` | 2349 | array:2349 | ['all']; ['hair_dye_products']; ['hair_dye_products', 'eyelash_dye_products'] |
| `source` | 2349 | object:2349 |  |
| `source.file` | 2349 | string:2349 | eu_1223-2009_konsolide_CELEX-02009R1223-20260518.pdf; eu_1223-2009_konsolide_CELEX-02009R1223-20260518.html |
| `source.identifier` | 2349 | string:2349 | CELEX 02009R1223-20260518 |
| `source.introduced_by` | 2349 | string:2349 | Regulation (EC) No 1223/2009 (B, asıl metin); Commission Regulation (EU) 2023/1490 (M48); Commission Regulation (EU) No 344/2013 (M1) |
| `source.location` | 2349 | string:2349 | Annex II, reference number 1 (PDF s. 35); Annex II, reference number 10 (PDF s. 35); Annex II, reference number 100 (PDF s. 38) |
| `source.verbatim` | 2349 | string:2349 | 1 \| N-(5-Chlorobenzoxazol-2-yl)acetamide \| 35783-57-4 \| ; 10 \| Trichloroacetic acid \| 76-03-9 \| 200-927-2; 100 \| Glycyclamide (INN) \| 664-95-9 \| 211-557-6 |
| `status` | 2349 | string:2349 | draft; auto_checked |
| `structuring` | 939 | object:939 |  |
| `structuring.footnotes` | 939 | string:939 | not_applicable; complete; partial |
| `structuring.label_warnings` | 939 | string:939 | not_applicable; complete |
| `structuring.limits` | 939 | string:939 | not_applicable; complete; none |
| `structuring.other_conditions` | 939 | string:939 | complete; not_applicable; partial |
| `structuring.unparsed` | 58 | array:58 | ['g: (a) 12 % of H 2 O 2 (40 volumes), present or released',; ['h: This material shall not be used in combination with any; ['g: (a) 0,4 % of Cumin oil'] |
| `substance` | 2349 | object:2349 |  |
| `substance.cas` | 2121 | array:2349 | ['35783-57-4']; ['76-03-9']; ['664-95-9'] |
| `substance.cas_ec_pairing` | 14 | string:14 | not_in_source |
| `substance.colour` | 154 | string:154 | green; red; violet |
| `substance.colour_index` | 145 | string:145 | 10006; 12120; 73360 |
| `substance.components` | 184 | array:184 |  |
| `substance.components.cas` | 184 | array:880 | ['87-86-5']; ['131-52-2']; ['7778-73-6'] |
| `substance.components.ec` | 182 | array:880 | ['201-778-6']; ['205-025-2']; ['231-911-3'] |
| `substance.components.inci` | 37 | string:114 | Alpha-Damascone; cis-Rose ketone 1; trans-Rose ketone 1 |
| `substance.components.name` | 48 | string:217 | 1,2-Benzenedicarboxylic acid, dipentylester, branched and li; n-Pentyl-isopentylphthalate; di-n-Pentyl phthalate |
| `substance.ec` | 2024 | array:2349 | ['200-927-2']; ['211-557-6']; ['203-906-6'] |
| `substance.form` | 5 | string:5 | nano |
| `substance.inci` | 452 | null:1897, array:452 | ['Triclocarban']; ['Methyl eugenol']; ['Abies Alba Cone Oil', 'Abies Alba Cone Extract', 'Abies Al |
| `substance.is_group` | 375 | boolean:375 | True |
| `substance.matching` | 82 | string:82 | manual_review |
| `substance.name` | 2349 | string:2349 | N-(5-Chlorobenzoxazol-2-yl)acetamide; Trichloroacetic acid; Glycyclamide (INN) |
| `tr_counterpart` | 0 | null:1 |  |
| `unrepresentable_conditions` | 1 | array:1 | ['Only nanomaterials having the following characteristics ar |
| `verified_by` | 0 | null:2349 |  |
| `verified_date` | 0 | null:2349 |  |
| `warnings` | 3 | array:3 |  |
| `warnings.required_when` | 3 | string:3 | always; product_may_be_used_for_children_under_3; face_product_with_alumina_and_manganese_dioxide_coating |
| `warnings.text` | 3 | string:3 | Contains Vitamin A. Consider your daily intake before use; Not to be used for children under 3 years of age; Not to be used on the lips |

### Kategorik alanların değer kümeleri

- `jurisdiction`: EU (2349)
- `annex`: II (1737), III (370), IV (154), V (55), VI (33)
- `rule_type`: prohibition (1737), restriction (456), permitted_with_conditions (155), labelling_requirement (1)
- `status`: draft (2348), auto_checked (1)
- `scope.product_types`: all (1935), hair_dye_products (152), oxidative_hair_dye_products (88), non_oxidative_hair_dye_products (86), rinse_off_products (70), oral_products (29), leave_on_products (23), eyelash_dye_products (22), hair_products (22), nail_products (12), face_products (12), deodorants_antiperspirants (11), toothpaste (8), eye_products (8), mouthwash (6), unmapped_scope (6), lip_products (5), hand_products (5), soap (4), shampoo (4), antidandruff_shampoo (3), body_lotion (3), face_cream (3), bath_shower_products (3), body_products (3), hair_lotion (2), self_tanning_products (2), fine_fragrance (1), eau_de_toilette (1), fragrance_cream (1), foot_products (1)
- `scope.excluded_product_types`: mucous_membrane_products (21), inhalation_exposure_products (13), oral_products (11), eye_products (7), children_under_3_products (5), lip_products (2), mouthwash (1)
- `scope.product_form`: non_spray (7), non_aerosol (1)
- `scope.nanomaterial_covered`: True (1744), False (605)
- `scope.nanomaterial_basis`: annex_ii_not_exempted (1737), preamble_exemption (605), explicitly_mentioned (7)
- `limits.applies_to`: all (98), oxidative_hair_dye_products (94), non_oxidative_hair_dye_products (89), oral_products (27), unmapped_scope (27), rinse_off_products (23), other_products (19), eyelash_dye_products (19), deodorants_antiperspirants (15), leave_on_products (14), hair_products (13), toothpaste (10), eye_products (9), mouthwash (8), face_products (8), nail_products (7), lip_products (7), body_lotion (5), hand_products (5), fine_fragrance (4), eau_de_toilette (3), soap (3), antidandruff_shampoo (3), shampoo (3), face_cream (3), bath_shower_products (3), body_products (3), hair_lotion (2), self_tanning_products (2), fragrance_cream (1), hair_dye_products (1), foot_products (1)
- `limits.basis`: as_is (399), as_equivalent (123), as_acid (17), retinol_equivalent (2)
- `limits.equivalent_to`: free base (21), F (20), Al (12), hydrochloride (11), thioglycolic acid (7), sulphate (5), free SO 2 (5), zinc (4), strontium (4), sulfate (3), dihydrochloride (3), benzalkonium chloride (3), quinine base (2), tetrahydrochloride salt (2), sulphur (2), base (2), Hg (2), phenol (2), calcium hydroxide (1), sodium hydroxide (1), tetrahydrochloride (1), % anhydrous substance (1), the mixture in the ratio 1:1 of 2,2’-[4-(4-aminophenylazo)phenylimino]diethanol and lignosulfate (1), AI (1), NH 3 (1), anhydrous aluminium zirconium chloride hydroxide (1), zirconium (1), a % ethanol and isopropyl alcohol (1), a mixture in the ratio 3:1 of 5-chloro-2-methylisothiazol 3(2H)-one and 2-methylisothiazol-3 (2H)-one (1), chlorhexidine (1), AgCl (1)
- `limits.concentration_in`: ready_for_use_preparation (432), after_mixing_oxidative (109), after_mixing_for_use (3)
- `limits.product_form`: spray (10), non_spray (7), aerosol (2), non_aerosol (1)
- `requirements.type`: label_warning (326), prohibited_if_content_above (288), ingredient_list_declaration (80), exception_known_refining_history_non_carcinogen (46), no_nitrosating_agents (46), nitrite_free_container (45), max_nitrosamine_content (45), group_total_max (42), purity_criteria_reference (37), professional_use_only (34), max_impurity_content (29), max_peroxide_value (29), max_free_allyl_alcohol_in_ester (18), excluded_product_types (14), no_inhalation_exposure (13), purpose_not_preservative (10), purpose_apparent_from_presentation (10), not_for_children_under_age (10), ph_max (9), general_use (8), ph_range (6), min_purity (6), max_secondary_amine_content (5), sum_of_ratios_max (3), free_from (3), permitted_use_purpose (2), no_aerosol_spray (2), atom_ratio_range (2), avoid_nitrosamine_formation (2), mutually_exclusive_with (2), subject_to_entry (1), ph_min (1)
- `requirements.operator`: > (279), <= (124), < (66), >= (16), between (8)
- `requirements.unit`: % (373), μg/kg (45), mmol/L (29), ppm (15), years (10)
- `structuring.limits`: not_applicable (636), complete (275), partial (16), none (12)
- `structuring.other_conditions`: complete (648), not_applicable (255), partial (21), none (15)
- `structuring.label_warnings`: not_applicable (780), complete (159)
- `structuring.footnotes`: not_applicable (779), complete (157), partial (2), none (1)
- `footnotes.kind`: transitional_dates (105), substance_not_product (29), cross_reference (28), salts_permitted (16), combined_use_sum (10), informative (4), hydroxide_basis (3), sum_of_ratios (3), children_products_only (3), mutually_exclusive (2), subject_to_entry (1), label_threshold (1), large_body_area (1), unrecognized (1), label_exemption (1)
- `footnotes.effect`: dates (105), applied (52), informative (32), scope_extension (16), unstructured (3)
- `substance.is_group`: True (375)
- `substance.form`: nano (5)
- `substance.matching`: manual_review (82)

## TR kütüphanesi (`rules/tr`)

- Dosya sayısı: **2290**, toplam kayıt: **2290** (her dosya tek kayıt; dosya başına kayıt dağılımı: 1 → 2290 dosya)
- Ek dağılımı: Ek II: 1690, Ek III: 358, Ek IV: 154, Ek V: 54, Ek VI: 34
- Kimlik alanı: `rule_id` (biçim `TR-<ek>-<sıra>`); yinelenen kimlik: 0 ; yinelenen (ek, sıra): 0
- Ek/sıra bilgisi: `annex` ("II"…"VI", metin) + `entry` ("29", "12a" — metin). Test kümesi `ANNEX-V-29` notasyonu bu iki alandan kurulur.
- Sınır değeri: `limits[].max_percent` (sayı, birim daima %), `limits[].basis` (as_is/as_acid/as_equivalent/retinol_equivalent), ham metin `limits[].source_text` (ör. "2,5 % (acid)"); grup toplamları `requirements[type=group_total_max].value`.
- Koşulların yapılandırılma durumu (`structuring.*`): bkz. aşağıdaki değer kümeleri; serbest metin kalan koşul içeren kayıt (partial/none/unparsed): 50
- Çapraz atıf taşıyan kayıt: 2285; aynı CAS'ın birden çok ekte geçtiği madde: 25 (ör. 8007-00-9→['II', 'III'], 123-31-9→['II', 'III'], 111-46-6→['II', 'III'], 84603-73-6→['II', 'III'])
- Doğrulama durumu: {'draft': 2290} → kanonik `uzman_onayli` kayıt: **0** (güvenilirlik kapısından geçebilen kural sayısı)

### Alanlar (iç içe yollar nokta ile)

| yol | dolu kayıt | tipler (öğe sayısı) | örnek değerler |
|---|---|---|---|
| `annex` | 2290 | string:2290 | II; III; IV |
| `conditions` | 1 | array:1 |  |
| `conditions.applies_to_substances` | 1 | array:2 | ['Salicylic acid']; ['Calcium salicylate', 'Magnesium salicylate', 'MEA-salicyla |
| `conditions.exception_product_types` | 1 | array:1 | ['shampoo'] |
| `conditions.excluded_product_types` | 1 | array:1 | ['oral_products', 'inhalation_exposure_products'] |
| `conditions.excluded_user_groups` | 1 | array:2 | ['children_under_3'] |
| `dates` | 2290 | object:2290 |  |
| `dates.applies_from` | 2290 | string:2290 | 2023-11-08; 2024-03-05 |
| `dates.availability_prohibited_from` | 66 | null:2224, string:66 | 2028-07-31; 2022-11-21; 2024-01-01 |
| `dates.placing_prohibited_from` | 66 | null:2224, string:66 | 2026-07-31; 2022-08-21; 2023-07-01 |
| `entry` | 2290 | string:2290 | 1; 10; 100 |
| `eu_counterpart` | 2285 | string:2285 | EU-II-1; EU-II-10; EU-II-100 |
| `footnotes` | 143 | array:143 |  |
| `footnotes.column` | 143 | string:163 | row; other; max_concentration |
| `footnotes.effect` | 143 | string:163 | informative; applied; dates |
| `footnotes.kind` | 143 | string:163 | cross_reference; informative; substance_not_product |
| `footnotes.no` | 143 | string:163 | 5; 1; 2 |
| `footnotes.related_entries` | 42 | array:45 | ['II-413']; ['V-23']; ['III-157', 'III-159', 'III-164'] |
| `footnotes.text` | 143 | string:163 | Tek bileşen için Ek II'de 413 referans numarasına bakınız.; 24/03/2000 tarihli 23999 sayılı resmi gazete’de yayımlanan R; Değiştirilmiş INNM-adı. |
| `jurisdiction` | 2290 | string:2290 | TR |
| `label_requirement` | 1 | object:1 |  |
| `label_requirement.legal_reference` | 1 | string:1 | Madde 22(1)(g) |
| `label_requirement.thresholds` | 1 | array:1 |  |
| `label_requirement.thresholds.above_percent` | 1 | number:2 | 0.001; 0.01 |
| `label_requirement.thresholds.product_class` | 1 | string:2 | leave_on; rinse_off |
| `label_requirement.where` | 1 | string:1 | ingredient_list |
| `limits` | 322 | array:322 |  |
| `limits.applies_to` | 319 | string:469 | rinse_off_products; fine_fragrance; eau_de_toilette |
| `limits.applies_to_all_of` | 6 | array:9 | ['rinse_off_products', 'hair_products']; ['leave_on_products', 'hair_products']; ['leave_on_products', 'face_products'] |
| `limits.basis` | 322 | string:478 | as_is; as_equivalent; as_acid |
| `limits.concentration_in` | 322 | string:478 | ready_for_use_preparation; after_mixing_for_use; after_mixing_oxidative |
| `limits.equivalent_to` | 75 | string:115 | sodyum hidroksit; kalsiyum hidroksit; sülfat |
| `limits.except_product_types` | 3 | array:3 | ['hair_dye_products']; ['oral_products'] |
| `limits.max_percent` | 322 | number:477, integer:1 | 1.5; 0.01; 0.004 |
| `limits.product_form` | 6 | string:14 | non_spray; spray; aerosol |
| `limits.product_text` | 194 | string:349 | Durulanan ürünler; Saf kokularda; Tuvalet suyu (eau de toilette) |
| `limits.source_text` | 219 | string:375 | %1,5; % 0,01; % 0,004 |
| `limits.subpart` | 101 | string:245 | a; b; b(i) |
| `notes` | 2290 | string:2290 | Otomatik aktarım (import_tr_annex_ii.py v0.2).; Otomatik aktarım (import_tr_annex_ii.py v0.2). ELLE KONTROL:; applies_from: 32480 sayılı değişikliğin yayımı tarihinde yür |
| `raw_columns` | 600 | object:600 |  |
| `raw_columns.label_warnings` | 157 | string:600 | Diklorofen içeir.; (a) ve (f) için: Uygun eldiven kullanınız. (a) (b) (c) ve (e; Sadece profesyonel kullanım içindir. — Deriyle temastan sakı |
| `raw_columns.max_concentration` | 293 | string:600 | %1,5; % 0,01 % 0,004 % 0,002 % 0,0002 % 0,001; %0,5 |
| `raw_columns.other` | 344 | string:600 | Saflık Kriterleri: 3,3',4,4'- Tetrakloroazobenzen ≤ 1 ppm 3,; Peroksit değeri 10 mmol/L’den az (15); Peroksit değeri 10 mmol//L’den az (15) |
| `raw_columns.product_type_body_parts` | 299 | string:600 | Durulanan ürünler; Saf kokularda Tuvalet suyu (eau de toilette) Kokulu krem Diğ; (a) Saç ürünleri (b) Cilt bakım ürünleri (c) Tırnak sertleşt |
| `related_rules` | 1 | array:1 |  |
| `related_rules.relation` | 1 | string:1 | prohibited_when_used_in_hair_dye |
| `related_rules.rule_id` | 1 | string:1 | TR-II-1352 |
| `requirements` | 708 | array:708 |  |
| `requirements.above_percent` | 2 | number:2 | 2.0; 0.05 |
| `requirements.applies_to_raw_materials` | 32 | boolean:32 | True |
| `requirements.basis` | 37 | string:40 | as_is; as_equivalent; as_acid |
| `requirements.body_area` | 2 | string:2 | nappy_area; large_body_area |
| `requirements.children_relation` | 3 | string:4 | may_be_used_by; designed_for |
| `requirements.children_under_age` | 3 | number:4 | 3.0 |
| `requirements.concentration_range` | 20 | object:20 |  |
| `requirements.concentration_range.equivalent_to` | 20 | string:20 | F |
| `requirements.concentration_range.max_percent` | 20 | number:20 | 0.15 |
| `requirements.concentration_range.min_percent` | 20 | number:20 | 0.1 |
| `requirements.concentration_range.of` | 20 | string:20 | group_total |
| `requirements.condition` | 1 | string:1 | Butil ve propilparabenin ve tuzlarının <= 0,14 % |
| `requirements.declared_as` | 17 | string:17 | Pinus Mugo; Pinus Pumila; Cedrus Atlantica Oil/ Extract |
| `requirements.denominator` | 1 | string:2 | zirkonyum; klorür |
| `requirements.equivalent_to` | 25 | string:27 | sodyum hidroksit; F; stronsiyum |
| `requirements.except_product_types` | 2 | array:3 | ['toothpaste']; ['bath_shower_products', 'shampoo'] |
| `requirements.exempt_if` | 1 | object:1 |  |
| `requirements.exempt_if.max_percent` | 1 | number:1 | 0.5 |
| `requirements.exempt_if.purpose` | 1 | string:1 | product_protection_only |
| `requirements.exempt_if_labelled_as` | 20 | string:20 | çocukların kullanımı için kontrendike olduğu (“Sadece yetişk |
| `requirements.footnote_ref` | 12 | string:14 | 16; 4; 5 |
| `requirements.inclusive` | 297 | boolean:302 | False; True |
| `requirements.leave_on_above_percent` | 80 | number:80 | 0.001 |
| `requirements.numerator` | 1 | string:2 | Alüminyum; (Al+Zr) |
| `requirements.operator` | 451 | string:495 | >; >=; <= |
| `requirements.operator_source` | 451 | string:495 | condition_text; column_g_header |
| `requirements.product_types` | 31 | array:33 | ['toothpaste']; ['eye_products', 'oral_products']; ['sunscreen_products'] |
| `requirements.related_entries` | 44 | array:69 | ['III-157', 'III-159', 'III-164']; ['III-15a', 'III-15b', 'III-15d']; ['III-26', 'III-27', 'III-28'] |
| `requirements.rinse_off_above_percent` | 80 | number:80 | 0.01 |
| `requirements.source_text` | 708 | string:1168 | tüm rafine edilme geçmişi bilinen ve ürünün üretildiği madde; % 0,005’den fazla benzo[a]piren; % 0,1’e eşit ve fazla benzen |
| `requirements.subparts` | 85 | array:334 | ['f']; ['a', 'f']; ['a', 'b', 'c'] |
| `requirements.text` | 463 | string:671 | benzo[a]piren; benzen; 1,3-butadien |
| `requirements.type` | 708 | string:1168 | exception_known_refining_history_non_carcinogen; prohibited_if_content_above; max_impurity_content |
| `requirements.unit` | 439 | string:474 | %; ppm; mmol/L |
| `requirements.value` | 451 | number:495 | 0.005; 0.1; 3.0 |
| `requirements.value_max` | 3 | number:8 | 9.5; 12.7; 10.0 |
| `rule_id` | 2290 | string:2290 | TR-II-1; TR-II-10; TR-II-100 |
| `rule_type` | 2290 | string:2290 | prohibition; restriction; labelling_requirement |
| `scope` | 2290 | object:2290 |  |
| `scope.covers_free_base` | 16 | boolean:16 | True |
| `scope.covers_salts` | 16 | boolean:16 | True |
| `scope.excluded_product_types` | 44 | array:44 | ['oral_products']; ['eye_products', 'oral_products']; ['children_under_3_products', 'inhalation_exposure_products' |
| `scope.nanomaterial_basis` | 2290 | string:2290 | annex_ii_not_exempted; preamble_exemption; explicitly_mentioned |
| `scope.nanomaterial_covered` | 2290 | boolean:2290 | True; False |
| `scope.product_form` | 8 | string:8 | non_spray; non_aerosol |
| `scope.product_type_forms` | 2 | object:2 |  |
| `scope.product_type_forms.deodorants_antiperspirants` | 2 | string:2 | non_spray |
| `scope.product_types` | 2290 | array:2290 | ['all']; ['hair_dye_products']; ['hair_dye_products', 'eyelash_dye_products'] |
| `source` | 2290 | object:2290 |  |
| `source.file` | 2290 | string:2290 | tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx |
| `source.identifier` | 2290 | string:2290 | RG 08.05.2023/32184 mük. + RG 05.03.2024/32480 |
| `source.introduced_by` | 2290 | string:2290 | RG 08.05.2023/32184 mük. (asıl metin); RG 05.03.2024/32480 (Değişik satır); RG 05.03.2024/32480 (Ek satır) |
| `source.location` | 2290 | string:2290 | Ek II, referans numarası 1; Ek II, referans numarası 10; Ek II, referans numarası 100 |
| `source.verbatim` | 2290 | string:2290 | 1 \| N-(5-Klorobenzoksazol-2-il)asetamid \| 35783-57-4 \| ; 10 \| Trikloroasetik asit \| 76-03-9 \| 200-927-2; 100 \| Glisiklamit (INN) \| 664-95-9 \| 211-557-6 |
| `status` | 2290 | string:2290 | draft |
| `structuring` | 928 | object:928 |  |
| `structuring.footnotes` | 928 | string:928 | not_applicable; complete; none |
| `structuring.label_warnings` | 928 | string:928 | not_applicable; complete |
| `structuring.limits` | 928 | string:928 | not_applicable; complete; none |
| `structuring.other_conditions` | 928 | string:928 | complete; not_applicable; partial |
| `structuring.unparsed` | 50 | array:50 | ['g: (a) % 12 H2O2 (40 volüm), mevcut veya açığa çıkan', 'g:; ['h: Bu materyal, herhangi bir başka 2-alkinoik asit ester (; ['g: (a) % 0,4 kimyon yağı'] |
| `substance` | 2290 | object:2290 |  |
| `substance.cas` | 2064 | array:2290 | ['35783-57-4']; ['76-03-9']; ['664-95-9'] |
| `substance.cas_ec_pairing` | 11 | string:11 | not_in_source |
| `substance.colour` | 154 | string:154 | green; red; violet |
| `substance.colour_index` | 145 | string:145 | 10006; 12120; 73360 |
| `substance.components` | 177 | array:177 |  |
| `substance.components.cas` | 177 | array:866 | ['87-86-5']; ['131-52-2']; ['7778-73-6'] |
| `substance.components.ec` | 176 | array:866 | ['201-778-6']; ['205-025-2']; ['231-911-3'] |
| `substance.components.inci` | 25 | string:72 | Alpha-Damascone; cis-Rose ketone 1; trans-Rose ketone 1 |
| `substance.components.name` | 29 | string:124 | 1,2-Benzendikarboksilik asit, dipentilester, dallı ve düz zi; n-Pentil-izopentilftalat; di-n-Pentil ftalat |
| `substance.ec` | 1979 | array:2290 | ['200-927-2']; ['211-557-6']; ['203-906-6'] |
| `substance.form` | 4 | string:4 | nano |
| `substance.inci` | 441 | null:1849, array:441 | ['Triclocarban']; ['Methyl eugenol']; ['Abies Alba Cone Oil', 'Abies Alba Cone Extract', 'Abies Al |
| `substance.is_group` | 375 | boolean:375 | True |
| `substance.matching` | 78 | string:78 | manual_review |
| `substance.name` | 2290 | string:2290 | N-(5-Klorobenzoksazol-2-il)asetamid; Trikloroasetik asit; Glisiklamit (INN) |
| `unrepresentable_conditions` | 1 | array:1 | ["Sadece aşağıdaki özelliklere sahip nanomateryallere izin v |
| `verified_by` | 0 | null:2290 |  |
| `verified_date` | 0 | null:2290 |  |
| `warnings` | 2 | array:2 |  |
| `warnings.required_when` | 2 | string:2 | product_may_be_used_for_children_under_3; face_product_with_alumina_and_manganese_dioxide_coating |
| `warnings.text` | 2 | string:2 | 3 yaş altı çocuklar için kullanılmamalıdır.; Dudaklarda kullanılmamalıdır. |

### Kategorik alanların değer kümeleri

- `jurisdiction`: TR (2290)
- `annex`: II (1690), III (358), IV (154), V (54), VI (34)
- `rule_type`: prohibition (1690), restriction (444), permitted_with_conditions (155), labelling_requirement (1)
- `status`: draft (2290)
- `scope.product_types`: all (1891), hair_dye_products (150), oxidative_hair_dye_products (84), non_oxidative_hair_dye_products (83), rinse_off_products (65), oral_products (27), eyelash_dye_products (22), hair_products (19), leave_on_products (18), nail_products (11), unmapped_scope (7), face_products (7), deodorants_antiperspirants (6), eye_products (5), mouthwash (4), toothpaste (4), antidandruff_shampoo (3), soap (3), shampoo (3), bath_shower_products (2), hair_lotion (2), self_tanning_products (2), hand_products (2), fine_fragrance (1), eau_de_toilette (1), fragrance_cream (1), body_lotion (1), lip_products (1), body_products (1), face_cream (1), foot_products (1)
- `scope.excluded_product_types`: mucous_membrane_products (20), inhalation_exposure_products (11), oral_products (10), eye_products (7), children_under_3_products (3), lip_products (2)
- `scope.product_form`: non_spray (7), non_aerosol (1)
- `scope.nanomaterial_covered`: True (1696), False (594)
- `scope.nanomaterial_basis`: annex_ii_not_exempted (1690), preamble_exemption (594), explicitly_mentioned (6)
- `limits.applies_to`: all (98), oxidative_hair_dye_products (90), non_oxidative_hair_dye_products (86), oral_products (26), rinse_off_products (22), eyelash_dye_products (19), other_products (17), hair_products (15), unmapped_scope (15), leave_on_products (12), deodorants_antiperspirants (9), nail_products (8), eye_products (5), mouthwash (5), fine_fragrance (4), face_products (4), toothpaste (4), eau_de_toilette (3), antidandruff_shampoo (3), hand_products (3), lip_products (3), soap (2), bath_shower_products (2), shampoo (2), hair_lotion (2), self_tanning_products (2), body_lotion (2), body_products (2), fragrance_cream (1), hair_dye_products (1), face_cream (1), foot_products (1)
- `limits.basis`: as_is (346), as_equivalent (115), as_acid (17)
- `limits.equivalent_to`: F (20), serbest baz (17), hidroklorür (11), sülfat (8), tiyoglikolik asit (7), borik asit (5), serbest SO2 (5), sodyum hidroksit (4), stronsiyum (4), dihidroklorür (3), Serbest baz (3), tetrahidroklorür tuzu (2), sülfür (2), baz (2), benzalkonyum klorür (2), serbest bz (2), Hg (2), fenol (2), kalsiyum hidroksit (1), kinin bazı (1), tetra hidroklorür (1), Çinko (1), % susuz madde (1), 2,2’-[4-(4- aminofenilazo) fenilimino] dietanol ve lignosülfat’ın 1:1 oranında karışımı (1), NH3 (1), susuz alüminyum zirkonyum klorür hidroksit (1), zirkonyum (1), % etanol ve izopropil alkol (1), 5- kloro-2- metilizotiyazol 3(2H)-on ve 2- metilizotiyazol-3 (2H)-on (3:1 oranında karışımı) (1), klor heksidin (1), AgCl (1), Benzalkonyum klorür (1)
- `limits.concentration_in`: ready_for_use_preparation (370), after_mixing_oxidative (105), after_mixing_for_use (3)
- `limits.product_form`: spray (7), non_spray (6), aerosol (1)
- `requirements.type`: label_warning (321), prohibited_if_content_above (288), ingredient_list_declaration (80), exception_known_refining_history_non_carcinogen (46), no_nitrosating_agents (46), max_nitrosamine_content (45), nitrite_free_container (44), group_total_max (43), purity_criteria_reference (39), professional_use_only (35), max_peroxide_value (29), max_impurity_content (28), max_free_allyl_alcohol_in_ester (18), excluded_product_types (12), not_for_children_under_age (11), purpose_not_preservative (10), purpose_apparent_from_presentation (10), no_inhalation_exposure (10), ph_max (9), general_use (8), min_purity (7), ph_range (6), max_secondary_amine_content (5), sum_of_ratios_max (3), free_from (3), permitted_use_purpose (2), no_aerosol_spray (2), atom_ratio_range (2), avoid_nitrosamine_formation (2), mutually_exclusive_with (2), subject_to_entry (1), ph_min (1)
- `requirements.operator`: > (281), <= (122), < (69), >= (15), between (8)
- `requirements.unit`: % (375), μg/kg (45), mmol/L (29), ppm (14), years (11)
- `structuring.limits`: not_applicable (638), complete (267), partial (12), none (11)
- `structuring.other_conditions`: complete (643), not_applicable (254), partial (20), none (11)
- `structuring.label_warnings`: not_applicable (773), complete (155)
- `structuring.footnotes`: not_applicable (788), complete (138), none (1), partial (1)
- `footnotes.kind`: transitional_dates (64), substance_not_product (29), cross_reference (26), salts_permitted (16), combined_use_sum (10), hydroxide_basis (3), sum_of_ratios (3), children_products_only (3), informative (2), mutually_exclusive (2), subject_to_entry (1), label_threshold (1), large_body_area (1), unrecognized (1), label_exemption (1)
- `footnotes.effect`: dates (64), applied (53), informative (28), scope_extension (16), unstructured (2)
- `substance.is_group`: True (375)
- `substance.form`: nano (4)
- `substance.matching`: manual_review (78)

## `sources/` yapılandırılmış veri

- `eu_amendment_dates.json`: 45 kayıt; alanlar: applies_from, availability_prohibited_from, celex, entry_into_force, marker, notes, oj, per_entry, placing_prohibited_from, published, source_file, title, verbatim
  - değişiklik tüzüklerinin yürürlük tarihleri; `per_entry` dolu kayıt: 6
- `eu_amendments.json`: 53 kayıt; alanlar: adopted, celex, marker, oj, published, title
- `manifest.json`: 55 kayıt; alanlar: bytes, file, identifier, jurisdiction, note, recorded_on, role, sha256, source_url, text_layer, title, version_date

Not: Kütüphane kayıtları yalnız GÜNCEL metni ve geçiş tarihlerini (`dates.*`) taşır; bir değişiklikten ÖNCEKİ sınır değeri hiçbir kayıtta yok. Bu nedenle geçiş dönemindeki ihlaller kesinleştirilemez (bkz. kapsam_raporu.md madde 8).
