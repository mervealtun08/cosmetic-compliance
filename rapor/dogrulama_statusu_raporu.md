# Doğrulama statüsü raporu (M1 çıktısı)

Başvuru formu s.11–12: DSL'de *doğrulama statüsü* alanı yer alır; aday kurallar kaynak mevzuatla ve **otomatik alan/tutarlılık kontrolleriyle** karşılaştırılır; doğrulaması tamamlanmayan kurallar otomatik kesin uygunluk kararında kullanılmaz. Bu rapor her kural kaydındaki `verification` alanının özetidir.

## Statü tanımları

| Statü | Kim verir | Kesin kararda kullanılır mı |
|---|---|---|
| `taslak` | — (beş otomatik ölçütten en az biri sağlanmıyor) | **Hayır** (en fazla uzman incelemesi) |
| `otomatik_dogrulandi` | Beş otomatik ölçüt (`src/kozmetik/kurallar/statu.py`) | Evet |
| `uzman_onayli` | İnsan, kaynak metinle karşılaştırdıktan sonra (`by` dolu) | Evet |

Ölçütler (hepsi sağlanmalı): 1 — şemaya karşı geçerli; 2 — kaynak ek/sıra numarasına çözülüyor; 3 — kısıt tipi belirli (değer/operatör/birim); 4 — kapsam çözülmüş, serbest metin koşul yok; 5 — AB–TR çelişki bayrağı yok.

`uzman_onayli` statüsü bu turda **hiçbir kayda verilmedi**; `by` alanı her kayıtta `null`. Uzman incelemesi için hazırlık: `rapor/uzman_inceleme_listesi.csv`.

## Dağılım

| Yetki alanı | otomatik_dogrulandi | taslak | uzman_onayli | Toplam |
|---|---|---|---|---|
| AB | 2265 | 84 | 0 | 2349 |
| TR | 2230 | 60 | 0 | 2290 |
| **Toplam** | **4495** | **144** | **0** | **4639** |

### Ek bazında (otomatik_dogrulandi / taslak)

| Ek | AB | TR |
|---|---|---|
| II | 1728 / 9 | 1684 / 6 |
| III | 329 / 41 | 325 / 33 |
| IV | 134 / 20 | 145 / 9 |
| V | 49 / 6 | 50 / 4 |
| VI | 25 / 8 | 26 / 8 |

## Taslak kalanların takıldığı ölçütler

Bir kayıt birden çok ölçütte takılabilir.

| Ölçüt | Takılan kayıt |
|---|---|
| 4 — kapsam çözülmüş, serbest metin koşul yok | 134 |
| 5 — AB–TR çelişki bayrağı yok | 10 |
| 3 — kısıt tipi belirli (değer/operatör/birim) | 1 |

### Ayrıntı (ölçüt içindeki neden)

| Ölçüt | Neden | Sayı |
|---|---|---|
| kapsam | structuring.unparsed | 106 |
| kapsam | structuring.other_conditions=partial | 41 |
| kapsam | limits | 38 |
| kapsam | scope.covers_salts belirlenemedi | 28 |
| kapsam | structuring.other_conditions=none | 26 |
| kapsam | structuring.limits=partial | 26 |
| kapsam | structuring.limits=none | 22 |
| kapsam | scope.product_types unmapped_scope | 11 |
| ab_tr_tutarlilik | AB–TR CAS farkı | 8 |
| kapsam | structuring.footnotes=partial | 3 |
| kisit_tipi | limits | 3 |
| kapsam | structuring.footnotes=none | 2 |
| ab_tr_tutarlilik | AB–TR yapılandırma asimetrisi | 2 |
| ab_tr_tutarlilik | tr_kaynak_kusuru: TR Word hucresi ' | 2 |
| ab_tr_tutarlilik | esas ifadesi eksik.) | 2 |
| kapsam | unrepresentable_conditions dolu | 2 |

## Taslak kayıtlar

| Kural | Madde | Takıldığı ölçütler |
|---|---|---|
| EU-II-1012 | Pentachlorophenol and its alkali salts | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-1137 | Isobutyl nitrite | ab_tr_tutarlilik: AB–TR CAS farkı (['542-56-2'] / ['542-56-3']) |
| EU-II-1396 | Borates, tetraborates, octaborates and boric acid salts and  | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-1460 | Nickel(II) trifluoroacetate [1] Nickel(II) propionate [2] Ni | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-1580 | cymoxanil (ISO); 2-cyano-N-[(ethylamino)carbonyl]-2-(methoxy | ab_tr_tutarlilik: AB–TR CAS farkı (['166900-80-7', '57966-95-7'] / ['57966-95-7']) |
| EU-II-1636 | Perfluorononan-1-oic acid [1] and its sodium [2] and ammoniu | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-191 | Hydrofluoric acid, its normal salts, its complexes and hydro | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-250 | Nitrocresols and their alkali metal salts | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-II-46 | Barium salts, with the exception of barium sulphide under th | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-III-12 | Hydrogen peroxide and other compounds or mixtures that relea | kapsam: structuring.limits=none; structuring.other_conditions=partial; structuring.unparsed (7 metin) |
| EU-III-152 | Allyl heptine carbonate (allyl oct-2-ynoate) | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-III-156 | Cuminum cyminum oil and extract | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-III-157 | 1-(2,6,6-trimethyl-2-cyclohexen-1-yl)-2-buten-1-one   1-(2,6 | ab_tr_tutarlilik: AB–TR CAS farkı (['23696-85-7', '23726-91-2', '23726-92-3', '23726-94-5', '24720-09-0', '43052-87-5', '57378-68-4', '71048-82-3'] / ['23696-85-7', '23726-91-2', '23726-92-2', '23726-94-5', '24720-09-0', |
| EU-III-15a | Potassium or sodium hydroxide | kapsam: structuring.footnotes=partial; structuring.unparsed (1 metin) |
| EU-III-15b | Lithium hydroxide | kapsam: structuring.limits=none; structuring.footnotes=none; structuring.unparsed (2 metin) |
| EU-III-15d | Potassium hydroxide | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-173 | Methyl octine carbonate; Methyl non-2-ynoate | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-III-182 | 1-(5,6,7,8-Tetrahydro-3,5,5,6,8,8,-hexamethyl-2-naphthyl)eth | kapsam: structuring.limits=none; structuring.unparsed (2 metin) |
| EU-III-186 | 2,2′-oxydiethanol Diethylene glycol (DEG) | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-21 | Cinchonan-9-ol, 6'-methoxy-, (8.alpha., 9R)- and its salts | ab_tr_tutarlilik: AB–TR yapılandırma asimetrisi (limits; tr_kaynak_kusuru: TR Word hucresi '(b) %0,2 (kinin' ile bitiyor; esas ifadesi eksik.) |
| EU-III-212 | 2-Methyl-1-naphthyl acetate | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-213 | 1-Hydroxy-2-methylnaphthalene | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-23 | (a) Alkali sulphides (b) Alkaline earth sulphides | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; limits[1].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-287 | C 22 -alkyltrimethylammonium chloride | kapsam: structuring.limits=none; structuring.unparsed (3 metin) |
| EU-III-2a | Thioglycolic acid and its salts | kapsam: limits[2].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-3 | Oxalic acid, its esters and alkaline salts | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-III-307 | Hydrolyzed wheat protein | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-III-308 | Tagetes minuta flower extract  Tagetes minuta flower oil | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-309 | Tagetes patula flower extract  Tagetes patula flower oil | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-317 | Di-[2-[(E)-2-[4-[bis(2-hydroxyethyl)aminophenyl]vinyl]pyridi | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-III-321 | Titanium dioxide in powder form containing 1 % or more of pa | kapsam: structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| EU-III-324 | Methyl 2-hydroxybenzoate | kapsam: limits[0].applies_to unmapped_scope; limits[1].applies_to unmapped_scope; limits[6].applies_to unmapped_scope; limits[8].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-372 | Hydroxyapatite | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-377 | 4-Hydroxyphenyl-alpha-D-glucopyranoside | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-III-378 | 4-Hydroxyphenyl-beta-D-glucopyranoside | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-III-380 | Hexyl 2-hydroxybenzoate | kapsam: limits[0].applies_to unmapped_scope; limits[1].applies_to unmapped_scope; limits[2].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| EU-III-381 | Aluminium-containing ingredients with the exception of those | kapsam: limits[4].applies_to unmapped_scope; limits[9].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (2 metin) |
| EU-III-382 | Vetiveria zizanioides, ext., acetylated  Oils, vetiver, acet | kapsam: limits[0].applies_to unmapped_scope; limits[2].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=none; structuring.unparsed (2 metin) |
| EU-III-52 | Methanol | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-53 | (1-Hydroxyethylidene-diphosphonic acid) and its salts | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-III-57 | Strontium chloride hexahydrate | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-III-63 | Strontium hydroxide | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-64 | Strontium peroxide | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-65 | Benzalkonium chloride, bromide and saccharinate | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-III-66 | Polyacrylamides | kapsam: structuring.other_conditions=none; structuring.unparsed (2 metin) |
| EU-III-70 | 3,7-Dimethyl-2,6-octadienal  (E)-3,7-dimethylocta-2,6-dienal | kapsam: limits[4].applies_to unmapped_scope; limits[5].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-75 | 2-hydroxybenzoic acid phenylmethyl ester | kapsam: limits[0].applies_to unmapped_scope; limits[3].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| EU-III-89 | Methyl Oct-2-ynoate; Methyl heptine carbonate | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-III-98 | Benzoic acid, 2-hydroxy- | kapsam: limits[1].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| EU-III-9a | 1,4-Benzenediamine, 2-methyl-2,5-Diaminotoluene sulphate | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-IV-126 | Carbon black | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| EU-IV-126a | Carbon black | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| EU-IV-143 | Titanium dioxide | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-IV-21 | Sodium 4-[(2-hydroxy-1-naphthyl)azo]benzenesulphonate and it | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-25 | Sodium 2-[(2-hydroxynaphthyl)azo]naphthalenesulphonate and i | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-27 | Disodium 3-hydroxy-4-[(4-methyl-2-sulphonatophenyl)azo]-2-na | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-28 | Disodium 4-[(5-chloro-4-methyl-2-sulphonatophenyl)azo]-3-hyd | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-3 | Disodium 5,7-dinitro-8-oxidonaphthalene-2-sulphonate and its | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-31 | Disodium 6-hydroxy-5-[(4-sulphonatophenyl)azo]naphthalene-2- | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-35 | Trisodium 1-(1-naphthylazo)-2-hydroxynaphthalene-4',6,8-tris | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-37 | Disodium 5-amino-4-hydroxy-3-(phenylazo)naphthalene-2,7-disu | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-44 | Trisodium 5-hydroxy-1-(4-sulphophenyl)-4-((4-sulphophenyl)az | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-60 | Ethanaminium, N-(4-((4-(diethylamino)phenyl)(5-hydroxy-2,4-d | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-75 | 4',5'-Dibromo-3',6'-dihydroxyspiro[isobenzofuran-1(3H),9'-[9 | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin); scope.covers_salts belirlenemedi (null) |
| EU-IV-76 | Disodium 2-(2,4,5,7-tetrabromo-6-oxido-3-oxoxanthen-9-yl)ben | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin); scope.covers_salts belirlenemedi (null) |
| EU-IV-77 | 3',6'-Dihydroxy-4',5'-dinitrospiro[isobenzofuran-1(3H),9'-[9 | kapsam: structuring.limits=none; structuring.other_conditions=none; structuring.unparsed (2 metin) |
| EU-IV-78 | Dipotassium 3,6-dichloro-2-(2,4,5,7-tetrabromo-6-oxido-3-oxo | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| EU-IV-79 | 3,4,5,6-Tetrachloro-2-(1,4,5,8-tetrabromo-6-hydroxy-3-oxoxan | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin); scope.covers_salts belirlenemedi (null) |
| EU-IV-80 | Disodium 2-(2,4,5,7-tetraiodo-6-oxido-3-oxoxanthen-9-yl)benz | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-IV-9 | 1-[(2-Chloro-4-nitrophenyl)azo]-2-naphthol and its insoluble | kapsam: scope.covers_salts belirlenemedi (null) |
| EU-V-51 | Sodium N-(hydroxymethyl) glycinate | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-V-52 | Silver chloride deposited on titanium dioxide | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-V-56 | 3-Iodo-2-propynylbutylcarbamate | kisit_tipi: limits[0] hesaplama bazı (basis) yok; limits[1] hesaplama bazı (basis) yok; limits[2] hesaplama bazı (basis) yok |
| EU-V-59 | 1,2,3-Propanetricarboxylic acid, 2-hydroxy-, monohydrate and | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| EU-V-61 | Silver zinc zeolite | kapsam: limits[1].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=none; structuring.unparsed (2 metin) |
| EU-V-7 | Biphenyl-2-ol; 2-phenylphenol; 2-hydroxybiphenyl Sodium 2-bi | ab_tr_tutarlilik: AB–TR CAS farkı (['132-27-4', '90-43-7'] / ['90-43-7']) |
| EU-VI-10 | 2-Cyano-3,3-diphenyl acrylic acid, 2-ethylhexyl ester/Octocr | kapsam: structuring.footnotes=partial; structuring.unparsed (1 metin) |
| EU-VI-23a | 2,2′-Methylene- bis(6-(2H-benzotriazol-2-yl)-4-(1,1,3,3-tetr | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-VI-27 | Titanium dioxide | kapsam: structuring.other_conditions=none; structuring.unparsed (4 metin) |
| EU-VI-27a | Titanium dioxide | kapsam: unrepresentable_conditions dolu |
| EU-VI-29 | 1,3,5-Triazine, 2,4,6-tris[1,1'-biphenyl]-4-yl-, including a | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-VI-30a | Zinc oxide | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-VI-34 | 1,1'-(1,4-piperazinediyl)bis[1-[2-[4-(diethylamino)-2-hydrox | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| EU-VI-4 | 2-Hydroxy-4-methoxy-benzophenone/Oxybenzone | kapsam: structuring.other_conditions=none; structuring.unparsed (3 metin) |
| TR-II-1012 | Pentaklorofenol ve alkali tuzları | kapsam: scope.covers_salts belirlenemedi (null) |
| TR-II-1137 | İzobutil nitrit | ab_tr_tutarlilik: AB–TR CAS farkı (['542-56-2'] / ['542-56-3']) |
| TR-II-1384 | 2-klorobenzen-1,4-diamin (2-Kloro-p-Fenilendiamin), sülfat v | kapsam: scope.covers_salts belirlenemedi (null) |
| TR-II-1460 | Nikel (II) trifloroasetat[1] Nikel (II) propiyonat [2] Nikel | kapsam: scope.covers_salts belirlenemedi (null) |
| TR-II-1580 | Simoksanil (ISO); 2-siyano-N-[(etilamino)karbonil]-2-(metoks | ab_tr_tutarlilik: AB–TR CAS farkı (['166900-80-7', '57966-95-7'] / ['57966-95-7']) |
| TR-II-250 | Nitrokrezoller ve alkali metal tuzları | kapsam: scope.covers_salts belirlenemedi (null) |
| TR-III-12 | Hidrojen peroksit ile karbamid peroksit ve çinko peroksit da | kapsam: structuring.limits=none; structuring.other_conditions=partial; structuring.unparsed (7 metin) |
| TR-III-152 | Allil heptin karbonat (allil okt-2-inoat) | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-III-156 | Cuminum cyminum yağ ve ekstresi | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-III-157 | 1-(2,6,6-trimetil-2-siklohekzen-1-il)-2-buten-1-on  1-(2,6,6 | ab_tr_tutarlilik: AB–TR CAS farkı (['23696-85-7', '23726-91-2', '23726-92-3', '23726-94-5', '24720-09-0', '43052-87-5', '57378-68-4', '71048-82-3'] / ['23696-85-7', '23726-91-2', '23726-92-2', '23726-94-5', '24720-09-0', |
| TR-III-15b | Lityum hidroksit | kapsam: structuring.limits=none; structuring.footnotes=none; structuring.unparsed (2 metin) |
| TR-III-15d | Potasyum hidroksit | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-173 | Metil oktin karbonat; Metil non-2-inoat | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-III-182 | 1-(5,6,7,8-Tetrahidro-3,5,5,6,8,8,- hekzametil-2-naftil- )et | kapsam: structuring.limits=none; structuring.unparsed (2 metin) |
| TR-III-186 | 2,2′-oksidietanol Dietilen glikol (DEG) | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-1a | Ek II 1184, 1400, 1401, 1427 ve 1462 nolu satırlardaki madde | kapsam: limits[0].applies_to unmapped_scope; limits[2].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (3 metin) |
| TR-III-21 | Cinchonan-9-ol, 6'-metoksi-, (8.alfa., 9R)- ve tuzları | kapsam: structuring.limits=partial; structuring.unparsed (1 metin)<br>ab_tr_tutarlilik: AB–TR yapılandırma asimetrisi (limits; tr_kaynak_kusuru: TR Word hucresi '(b) %0,2 (kinin' ile bitiyor; esas ifadesi eksik.) |
| TR-III-212 | 2-Metil-1-naftil asetat | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-III-213 | 1-Hidroksi-2-metil naftalen | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-III-23 | (a) Alkali sülfürler (b) Toprak alkali sülfürleri | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; limits[1].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-287 | C22-alkiltrimetilamonyum klorür | kapsam: structuring.limits=none; structuring.unparsed (3 metin) |
| TR-III-2a | Tiyoglikolik asit ve tuzları | kapsam: limits[2].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-3 | Okzalik asit, esterleri ve alkali tuzları | kapsam: scope.covers_salts belirlenemedi (null) |
| TR-III-307 | Hidrolize buğday proteini | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-III-308 | Tagetes minuta çiçek ekstresi yağ | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-III-309 | Tagetes patula çiçek ekstresi Tagetes patula çiçek yağı | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-III-317 | Di-[2-[(E)-2-[4-[bis (2-hidroksietil) aminofenil] vinil]piri | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-III-321 | Aerodinamik çapı ≤ 10 µm olan, %1 veya daha fazla partikül i | kapsam: structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-III-324 | Metil 2-hidroksibenzoat | kapsam: limits[0].applies_to unmapped_scope; limits[1].applies_to unmapped_scope; limits[6].applies_to unmapped_scope; limits[8].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-52 | Metanol | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-53 | (1-Hidroksietiliden- difosfonik asit) ve tuzları | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-III-57 | Stronsiyum klorür hekzahidrat | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-III-63 | Stronsiyum hidroksit | kapsam: scope.product_types unmapped_scope; limits[0].applies_to unmapped_scope; structuring.limits=partial; structuring.unparsed (1 metin) |
| TR-III-64 | Stronsiyum peroksit | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-III-65 | Benzalkonyum klorür, bromür ve sakkarinat | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-III-66 | Poliakrilamidler | kapsam: structuring.other_conditions=none; structuring.unparsed (2 metin) |
| TR-III-89 | Metil Okt-2-inoat; Metil heptine karbonat | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-III-98 | Benzoik asit, 2-hidroksi | kapsam: limits[1].applies_to unmapped_scope; structuring.limits=partial; structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-III-9a | 1,4-Benzendiamin, 2-metil 2,5-Diaminotoluen sülfat | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-IV-126 | Karbon siyahı | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-IV-126a | Karbon siyahı | kapsam: structuring.other_conditions=partial; structuring.unparsed (2 metin) |
| TR-IV-143 | Titanyum dioksit | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-IV-59 | Amonyum, (4-(alfa-(p-(dietil amino)fenil)-2,4-disülfo benzil | kapsam: scope.product_types unmapped_scope |
| TR-IV-75 | 4',5'-Dibromo-3',6'-dihidroksis piro[izobenzofuran-1(3H),9'- | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-IV-76 | Disodyum 2-(2,4,5,7-tetra bromo-6-oksido-3-oksoksanthen- 9-i | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-IV-77 | 3',6'-Dihidroksi-4',5'-dinitro spiro[izobenzofuran-1(3H),9'- | kapsam: structuring.limits=none; structuring.other_conditions=none; structuring.unparsed (2 metin) |
| TR-IV-78 | Dipotasyum 3,6-dikloro-2-(2,4,5,7-tetrabromo-6-oksido-3-okso | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-IV-79 | 3,4,5,6-Tetrakloro-2-(1,4,5,8-tetrabromo-6-hidroksi-3-oksoks | kapsam: structuring.other_conditions=none; structuring.unparsed (1 metin) |
| TR-V-51 | Sodyum N-(hidroksimetil)glisinat | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-V-52 | Titanyum dioksit üzerinde biriken gümüş klorür | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-V-59 | 1,2,3-Propantrikarboksilik asit, 2-hidroksi-, monohidrat ve1 | kapsam: structuring.limits=none; structuring.unparsed (1 metin) |
| TR-V-7 | Bifenil-2-ol | ab_tr_tutarlilik: AB–TR CAS farkı (['132-27-4', '90-43-7'] / ['90-43-7']) |
| TR-VI-10 | 2-Siyano-3,3-difenil akrilic asit, 2-etilhekzil ester/Oktokr | kapsam: structuring.footnotes=partial; structuring.unparsed (1 metin) |
| TR-VI-23a | 2,2′-Metilen- bis(6-(2H-benzotriazol-2-il)-4-(1,1,3,3-tetram | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-VI-27 | Titanyum dioksit | kapsam: structuring.other_conditions=none; structuring.unparsed (4 metin) |
| TR-VI-27a | Titanyum dioksit | kapsam: unrepresentable_conditions dolu |
| TR-VI-29 | 1,3,5-Triazin, 2,4,6-tris[1,1'-bifenil]-4-il-, nanomateryal  | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-VI-30a | Çinko oksit | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-VI-34 | 1,1'-(1,4-piperazindiil)bis[1-[2-[4-(dietilamino)-2-hydroksi | kapsam: structuring.other_conditions=partial; structuring.unparsed (1 metin) |
| TR-VI-4 | 2-Hidroksi-4-metoksibenzofenon/ Oksibenzon | kapsam: structuring.other_conditions=none; structuring.unparsed (3 metin) |
