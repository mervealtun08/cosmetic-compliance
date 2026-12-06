# is_group değişiklikleri (A grubu, 2026-12-06)

Üreten: `scripts/substance_group.py` (Ek II, III, V, VI içe aktarıcıları). Karşılaştırma: düzeltmeden önceki kural dosyaları ↔ zincirin yeniden çalıştırılmış hâli. Kural: is_group YALNIZ adın metninden; matching YALNIZ tanımlayıcıdan (CAS ve INCI ikisi de yoksa `manual_review`). Bağlayıcı kural: is_group true olan kuralda CAS/INCI listeleri tüketici değildir (DECISIONS, 2026-12-06).

- true→false: **79** (daraltma yönü; aşağıda gözden geçirildi)
- false→true: **121**
- true→false içinde `matching: manual_review` hâlâ duran (emniyet işareti sürüyor): **69**; hiçbir işaret kalmayan: **10** (EU-II-1485, EU-III-37, EU-III-38, EU-V-59, TR-II-633, TR-II-634, TR-II-635, TR-III-37, TR-III-38, TR-V-59)
- Şüpheli işaretlenen: **16** (YÜKSEK 4, ORTA 6, DÜŞÜK 6). YÜKSEK = emniyet işareti tamamen kalktı ve ad bir aileye işaret ediyor olabilir.

## 1. is_group true → false (79)

Eski gerekçe: önceki içe aktarıcı CAS boşsa grup sayıyordu ("CAS yok") ya da Ek II'de alt dize eşleşmesi kullanıyordu. Şüpheli sütunu boşsa gözden geçirmede tekil kimlik doğru bulundu.

| rule_id | substance.name | eski gerekçe | tekil sayılma nedeni (metin kuralı) | şimdiki matching | şüpheli |
|---|---|---|---|---|---|
| EU-II-106 | Anamirta cocculus L. (fruit) | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1066 | Hexahydrocyclopenta(c)pyrrole-1-(1H)-ammonium N-ethoxycarbonyl-N-(p-tolylsulfonyl)azanide | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1128 | Reaction product of acetophenone, formaldehyde, cyclohexylamine, methanol and acetic acid | CAS yok | tek madde kimliği ("Reaction product of") | manual_review |  |
| EU-II-1131 | Trisodium bis(7-acetamido-2-(4-nitro-2-oxidophenylazo)-3-sulfonato-1-naphtholato)chromate(1-) | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1132 | A mixture of: 4-allyl-2,6-bis(2,3-epoxypropyl)phenol, 4-allyl-6-(3-(6-(3-(6-(3-(4-allyl-2,6-bis(2,3-epoxypropyl)-phenoxy)2-hydroxypropyl)-4… | CAS yok | tek madde kimliği ("A mixture of") | manual_review |  |
| EU-II-1154 | A mixture of: disodium 4-(3-ethoxycarbonyl-4-(5-(3-ethoxycarbonyl-5-hydroxy-1-(4-sulfonatophenyl) pyrazol-4-yl)penta-2,4-dienylidene)-4,5-d… | CAS yok | tek madde kimliği ("A mixture of") | manual_review |  |
| EU-II-1155 | (Methylenebis(4,1-phenylenazo(1-(3-(dimethylamino)propyl)-1,2-dihydro-6-hydroxy-4-methyl-2-oxopyridine-5,3-diyl)))-1,1′-dipyridinium dichlo… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1156 | 2-[2-Hydroxy-3-(2-chlorophenyl)carbamoyl-1-naphthylazo]-7-[2-hydroxy-3-(3-methylphenyl)carbamoyl-1-naphthylazo]fluoren-9-one | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1164 | A mixture of: 1,3,5-tris(3-aminomethylphenyl)-1,3,5-(1H,3H,5H)-triazine-2,4,6-trione and a mixture of oligomers of 3,5-bis(3-aminomethylphe… | CAS yok | tek madde kimliği ("A mixture of") | manual_review | ORTA — "... and a mixture of oligomers of ...": oligomer karışımı zincir uzunluğu ailesidir. manual_review duruyor. |
| EU-II-1185 | O,O′-(Ethenylmethylsilylene) di[(4-methylpentan-2-one) oxime] | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1187 | A mixture of: reaction product of 4,4′-methylenebis[2-(4-hydroxybenzyl)-3,6-dimethylphenol] and 6-diazo-5,6-dihydro-5-oxo-naphthalenesulfon… | CAS yok | tek madde kimliği ("A mixture of") | manual_review |  |
| EU-II-1194 | 2-{]4-(2-Ammoniopropylamino)-6-[}4-hydroxy-3-(5-methyl-2-methoxy-4-sulfamoylphenylazo)-2-sulfonatonaphth-7-ylamino{]-1,3,5-triazin-2-ylamin… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1201 | N-[2-(3-Acetyl-5-nitrothiophen-2-ylazo)-5-diethylaminophenyl]acetamide | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1224 | N,N-Dimethyl-2,6-Pyridinediamine and its HCl salt, when used as a substance in hair dye products | CAS yok | tekil tuz (belirli madde: "its HCl salt" / "HCl tuzu") | manual_review |  |
| EU-II-1412 | Reaction mass of: dimethyl (2-(hydroxymethylcarbamoyl)ethyl)phosphonate; diethyl (2-(hydroxymethylcarbamoyl)ethyl)phosphonate; methyl ethyl… | CAS yok | tek madde kimliği ("Reaction mass of") | manual_review |  |
| EU-II-1464 | Cobalt lithium nickel oxide | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1478 | 2-Methyl-5-tert-butylthiophenol | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1484 | Reaction mass of: Ca salicylates (branched C10-14 and C18-30 alkylated); Ca phenates (branched C10-14 and C18-30 alkylated); Ca sulfurised … | CAS yok | tek madde kimliği ("Reaction mass of") | manual_review | ORTA — "Ca salicylates ...; Ca phenates ...; Ca sulfurised phenates" (alkil aralıklı çoğul tuz sınıfları) "Reaction mass of" içinde olduğu için tekil sayıldı. manual_review duruyor. |
| EU-II-1485 | 1,2-Benzenedicarboxylic acid; di-C6-8-branched alkylesters, C7-rich | eski alt dize "esters" | bitişik "alkylesters" (aile kalıbı kelime sınırı ister) | — | YÜKSEK — emniyet işareti kalmadı (CAS var). "di-C6-8-branched alkylesters": karbon aralıklı ester karışımı, bir ester ailesi olabilir; "alkylesters" bitişik yazıldığı için aile kalıbına takılmadı (aynı yapıdaki TR-II-1153 "alkil esterleri" grup). |
| EU-II-1486 | Reaction mass of: diester of 4,4′-methylenebis[2-(2-hydroxy-5-methylbenzyl)-3,6-dimethylphenol] and 6-diazo-5,6-dihydro-5-oxonaphthalene-1-… | CAS yok | tek madde kimliği ("Reaction mass of") | manual_review |  |
| EU-II-1497 | 6,6′-Bis(diazo-5,5′,6,6′-tetrahydro-5,5′-dioxo)[methylene-bis(5-(6-diazo-5,6-dihydro-5-oxo-1-naphthylsulphonyloxy)-6-methyl-2-phenylene]di(… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1507 | Diaminotoluene, methyl-phenylenediamine, technical product-reaction mass of [4-methyl-m-phenylenediamine and 2-methyl-m-phenylenediamine] | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review | DÜŞÜK — "Diaminotoluene, methyl-phenylenediamine, technical product": genel ad izomerleri kapsar; kaynak iki izomerin reaksiyon kütlesi olarak tanımlıyor. manual_review duruyor. |
| EU-II-1538 | Reaction mass of: 2,2′-[(3,3′-dichloro[1,1′-biphenyl]-4,4′-diyl)bis(azo)]bis[N-(2,4-dimethylphenyl)]-3-oxo-butanamide; 2-[[3,3′-dichloro-4′… | CAS yok | tek madde kimliği ("Reaction mass of") | manual_review |  |
| EU-II-1606 | Reaction products of paraformaldehyde with 2-hydroxypropylamine (3:2); [formaldehyde released from 3,3′-methylenebis[5–methyloxazolidine]; … | CAS yok | tek madde kimliği ("Reaction products of") | manual_review |  |
| EU-II-1607 | Reaction products of paraformaldehyde with 2-hydroxypropylamine (1:1)); [formaldehyde released from α,α,α-trimethyl-1,3,5-triazine-1,3,5(2H… | CAS yok | tek madde kimliği ("Reaction products of") | manual_review |  |
| EU-II-1709 | 6-[C12-18-alkyl-(branched, unsaturated)-2,5-dioxopyrrolidin-1-yl]hexanoic acid | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review | ORTA — "C12-18-alkyl" aralıklı UVCB; tuzları (II-1707 "sodium and tris(2-hydroxyethyl)ammonium salts") grup sayıldı, asit kendisi sayılmadı. manual_review duruyor. |
| EU-II-1712 | Fluopicolide (ISO); 2,6-dichloro-N-[3-chloro-5-(trifluoromethyl)-2-pyridylmethyl]benzamide | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-1737 | reaction mass of 4,4'-[2,2,2-trifluoro-1-(trifluoromethyl)ethylidene]diphenol and benzyl(diethylamino)diphenylphosphonium 4-[1,1,1,3,3,3-he… | CAS yok | tek madde kimliği ("reaction mass of") | manual_review |  |
| EU-II-1738 | reaction mass of 4,4'-[2,2,2-trifluoro-1-(trifluoromethyl)ethylidene]diphenol and benzyltriphenylphosphonium, salt with 4,4'-[2,2,2-trifluo… | CAS yok | tek madde kimliği ("reaction mass of") | manual_review |  |
| EU-II-1742 | reaction mass of 1-(2,3-epoxypropoxy)-2,2-bis ((2,3-epoxypropoxy)methyl) butane and 1-(2,3-epoxypropoxy)-2-((2,3-epoxypropoxy)methyl)-2-hyd… | CAS yok | tek madde kimliği ("reaction mass of") | manual_review |  |
| EU-II-1753 | reaction mass of 1,3-dioxan-5-ol and 1,3-dioxolan-4-ylmethanol | CAS yok | tek madde kimliği ("reaction mass of") | manual_review |  |
| EU-II-207 | 4,4'-Dihydroxy-3,3'-(3-methylthiopropylidene) dicoumarin | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-345 | Pyrethrum album L. and its galenical preparations | CAS yok | bitki ve galenik preparatları (madde ailesi sayılmaz) | manual_review | DÜŞÜK — "Pyrethrum album L. and its galenical preparations": galenik preparatlar (tentür, ekstre...) bitkinin birden çok materyalidir; aynı kalıptaki II-98 "its alkaloids" nedeniyle grup. manual_review duruyor. |
| EU-II-404 | Strontium polycarboxylate | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review | DÜŞÜK — "Strontium polycarboxylate" tekil yazılmış ama genel ad; birden çok polikarboksilik asidin stronsiyum tuzunu kapsayabilir. manual_review duruyor. |
| EU-II-754 | A mixture of: 4-[[bis-(4-Fluorophenyl)methylsilyl]methyl]-4H-1,2,4-triazole and 1-[[bis-(4-fluorophenyl)methylsilyl]methyl]-1H-1,2,4-triazo… | CAS yok | tek madde kimliği ("A mixture of") | manual_review |  |
| EU-II-758 | Trisodium [4′-(8-acetylamino-3,6-disulfonato-2-naphthylazo)-4″-(6-benzoylamino-3-Sulfonato-2-naphthylazo)-biphenyl-1,3′,3″,1′′′-tetraolato-… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| EU-II-759 | A mixture of: N-[3-Hydroxy-2-(2-methylacryloylaminomethoxy)propoxymethyl]-2-methylacrylamide and N-[2,3-bis-(2-Methylacryloylaminomethoxy)p… | CAS yok | tek madde kimliği ("A mixture of") | manual_review |  |
| EU-III-37 | 3-(N-Hexadecyl-N-2-hydroxyethylammonio)propylbis(2-hydroxyethyl) ammonium difluoride | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |
| EU-III-38 | N,N′,N′-Tris(polyoxyethylene)-N-hexadecylpropylenediamine dihydrofluoride | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |
| EU-V-59 | 1,2,3-Propanetricarboxylic acid, 2-hydroxy-, monohydrate and 1,2,3-Propanetricarboxylic acid, 2-hydroxy-, silver(1+) salt, monohydrate | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |
| TR-II-106 | Anamirta cocculus L. (meyve) | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1066 | Hekzahidrosiklopenta(c)pirol-1-(1H)-amonyum N- etoksikarbonil-N-(p- tolilsülfonil)azanid | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1128 | Asetofenon, formaldehit, siklohekzilamin, metanol ve asetik asit’in reaksiyon ürünleri | CAS yok | tek madde kimliği ("reaksiyon ürünleri") | manual_review |  |
| TR-II-1131 | Trisodyum bis(7-asetamido-2-(4-nitro-2-oksidofenilazo)-3-sülfonato-1-naftolato) kromat (1-) | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1132 | 4-allil-2,6-bis(2,3-epoksipropil)fenol, 4-allil-6-(3-(6-(3-(6-(3-(4-allil-2,6-bis(2,3-epoksipropil)-fenoksi)2-hidroksipropil)-4-allil-2-(2,… | CAS yok | tek madde kimliği ("karışımı") | manual_review |  |
| TR-II-1133 | Costus kök yağı kullanıldığında (Saussüre lappa Clarke), koku bileşeni | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1154 | Disodyum 4-(3-etoksikarbonil-4-(5-(3-etoksikarbonil-5-hidroksi-1-(4-sülfonatofenil) pirazol-4-il)penta-2,4-dieniliden)-4,5-dihidro-5-oksopi… | CAS yok | tek madde kimliği ("karışımı") | manual_review |  |
| TR-II-1155 | (Metilenbis(4,1-fenilenazo(1-(3-(dimetil­ amino)propil)-1,2-dihidro-6-hidroksi-4-metil-2-oksopiridin-5,3-diil)))-1,1′-dipiridinyum diklorür… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1156 | 2-[2-Hidroksi-3-(2-klorofenil)karbamoil-1-naftilazo]-7-[2-hidroksi-3-(3-metilfenil)karbamoil-1-naftilazo]floren-9-on | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1164 | 1,3,5-tris(3-aminometilfenil)-1,3,5-(1H,3H,5H)-triazin-2,4,6-trion ve 3,5-bis(3-aminometilfenil)-1-poli[3,5-bis(3-aminometilfenil)-2,4,6-tr… | CAS yok | tek madde kimliği ("karışımı") | manual_review | ORTA — EU-II-1164 ile aynı ("poli[...]" oligomerleri). manual_review duruyor. |
| TR-II-1185 | O,O′-(Etenilmetilsililen) di[(4-metilpentan-2-on) oksim] | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1187 | 4,4′-metilenbis[2-(4-hidroksibenzil)-3,6-dimetilfenol] ve 6-diazo-5,6-dihidro-5-okso-naftalensülfonat (1:2) reaksiyon ürünü ile 4,4′-metile… | CAS yok | tek madde kimliği ("reaksiyon ürünü") | manual_review |  |
| TR-II-1194 | 2-{]4-(2-Amoniyopropilamino)-6-[}4-hidroksi-3-(5-metil-2-metoksi-4-sülfamoilfenilazo)-2-sülfonatonaft-7-ilamino{]-1,3,5-triazin-2-ilamino[}… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1201 | N-[2-(3-Asetil-5-nitrotiyofen-2-ilazo)-5-dietilaminofenil]asetamid | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1224 | N,N-Dimetil-2,6-Piridindiamin ve HCl tuzu, saç boyalarında kullanıldığında | CAS yok | tekil tuz (belirli madde: "its HCl salt" / "HCl tuzu") | manual_review |  |
| TR-II-1412 | Dimetil (2-(hidroksimetilkarbamoil)etil)fosfonat; dietil (2-(hidroksimetilkarbamoil)etil)fosfonat; metil etil (2-(hidroksimetilkarbamoil)et… | CAS yok | tek madde kimliği ("reaksiyon kütlesi") | manual_review |  |
| TR-II-1464 | Kobalt lityum nikel oksit | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1478 | 2-Metil-5-tert-butiltiyofenol | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1484 | Ca salisilatlar (dallı yapıda C10-14 ve C18-30 alkillenmiş); Ca fenatlar (dallı yapıda C10-14 ve C18-30 alkillenmiş); Ca kükürtlü fenatlar … | CAS yok | tek madde kimliği ("reaksiyon kütlesi") | manual_review | ORTA — EU-II-1484 ile aynı. manual_review duruyor. |
| TR-II-1486 | 4,4′-metilenbis[2-(2-hidroksi-5-metilbenzil)-3,6-dimetilfenol] diesteri ve 6-diazo-5,6-dihidro-5-oksonaftalen-1-sülfonik asit (1:2); 4,4′-m… | CAS yok | tek madde kimliği ("reaksiyon kütlesi") | manual_review |  |
| TR-II-1497 | 6,6′-Bis(diazo-5,5′,6,6′-tetrahidro-5,5′-diokso)[metilen-bis(5-(6-diazo- 5,6-dihidro-5-okso-1-naftilsülfoniloksi)-6-metil-2-fenilen]di(naft… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-1507 | Diaminotoluen, metil-fenilendiamin, [4-metil-m-fenilendiamin ve 2-metil-m-fenilendiamin]’ in teknik ürün reaksiyon kütlesi | CAS yok | tek madde kimliği ("reaksiyon kütlesi") | manual_review | DÜŞÜK — EU-II-1507 ile aynı. manual_review duruyor. |
| TR-II-1538 | 2,2′-[(3,3′-dikloro[1,1′-bifenil]-4,4′-diil)bis(azo)]bis[N-(2,4-dimetilfenil)]-3-okso- butanamid; 2-[[3,3′-dikloro-4′-[[1[[(2,4-dimetilfeni… | CAS yok | tek madde kimliği ("reaksiyon kütlesi") | manual_review |  |
| TR-II-1606 | 2-hidroksipropilamin (3: 2) ile paraformaldehitin reaksiyon ürünleri; [3,3′-metilenbis [5-metiloksazolidin] den salınan formaldehit; [oksaz… | CAS yok | tek madde kimliği ("reaksiyon ürünleri") | manual_review |  |
| TR-II-1607 | Paraformaldehitin 2-hidroksipropilamin (1: 1) ile reaksiyon ürünleri; [a, a, a-trimetil-1,3,5-triazin-1,3,5 (2H, 4H, 6H) - trietanolden sal… | CAS yok | tek madde kimliği ("reaksiyon ürünleri") | manual_review |  |
| TR-II-1709 | 6-[C12-18-alkil-(dallanmış, doymamış)-2,5-dioksopirolidin-1-il]hekzanoik asit | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review | ORTA — EU-II-1709 ile aynı. manual_review duruyor. |
| TR-II-1712 | Fluopikolit (ISO); 2,6-dikloro-N-[3-kloro-5-(triflorometil)-2-pridilmetil]benzamit | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-207 | 4,4'-Dihidroksi-3,3'-(3-metiltiyopropiliden) dikumarin | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-345 | Pyrethrum album L. ve galenik preparatları | CAS yok | bitki ve galenik preparatları (madde ailesi sayılmaz) | manual_review | DÜŞÜK — EU-II-345 ile aynı. manual_review duruyor. |
| TR-II-404 | Strontiyum polikarboksilat | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review | DÜŞÜK — EU-II-404 ile aynı. manual_review duruyor. |
| TR-II-633 | Aromatik hidrokarbonlar, C20-28, polisiklik, karışım halinde kömür katranı zift-polietilen polipropilen piroliz-türevleri, a/a cinsinden % … | eski alt dize "türevleri" | tireyle bağlı niteleyici ("piroliz-türevleri" = AB "pyrolysis-derived") | — | YÜKSEK — emniyet işareti kalmadı (CAS var). "Aromatik hidrokarbonlar, C20-28, polisiklik": çok bileşenli aralık. "piroliz-türevleri" niteleyici olduğu için tekil sayıldı; AB karşılığı hiç grup değildi, iki yönlü karar gerekir. |
| TR-II-634 | Aromatik hidrokarbonlar, C20-28, polisiklik, karışım halinde kömür katranı zift-polietilen piroliz-türevleri, a/a cinsinden % 0,005’ten faz… | eski alt dize "türevleri" | tireyle bağlı niteleyici ("piroliz-türevleri" = AB "pyrolysis-derived") | — | YÜKSEK — TR-II-633 ile aynı gerekçe. |
| TR-II-635 | Aromatik hidrokarbonlar, C20-28, polisiklik, karışım halinde kömür katranı zift-polistiren piroliz-türevleri, a/a cinsinden % 0,005’ten faz… | eski alt dize "türevleri" | tireyle bağlı niteleyici ("piroliz-türevleri" = AB "pyrolysis-derived") | — | YÜKSEK — TR-II-633 ile aynı gerekçe. |
| TR-II-754 | 4-[[bis-(4-Fluorofenil) metil-silil]metil]-4H-1,2,4-triazol ve 1-[[bis-(4-florofenil) metilsilil]metil]-1H-1,2,4-triazol karışımı | CAS yok | tek madde kimliği ("karışımı") | manual_review |  |
| TR-II-758 | Trisodyum[4′-(8-asetilamino-3,6-disüfonato-2-naftilazo)-4″-(6-benzoilamino-3-Sülfonato-2-naftilazo)-bifenil-1,3′,3″,1′′′-tetraolato- O,O′,O… | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | manual_review |  |
| TR-II-759 | N-[3-Hidroksi-2-(2-metilakriloilaminometoksi)propoksimetil]-2-metilakrilamid ve N- [2,3-bis-(2-Metilakriloilaminometoksi)propoksi metil]-2-… | CAS yok | tek madde kimliği ("karışımı") | manual_review |  |
| TR-III-37 | 3-(N-Hekzadesil-N-2-hidroksietilam monio)propilbis(2-hidroksietil) amonyum diflorür | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |
| TR-III-38 | N,N′,N′-Tris(poli oksietilen)-N- hekzadesilpropilen diamin dihidroflorür | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |
| TR-V-59 | 1,2,3-Propantrikarboksilik asit, 2-hidroksi-, monohidrat ve1,2,3-Propantri karboksilik asit, 2-hidroksi-, Gümüş(+1) tuzu, monohidrat | CAS yok | adda grup ifadesi yok (eski gerekçe tanımlayıcı eksikliğiydi) | — |  |

### Şüpheli işaretlenenler (özet)

- **EU-II-1164** — ORTA — "... and a mixture of oligomers of ...": oligomer karışımı zincir uzunluğu ailesidir. manual_review duruyor.
- **EU-II-1484** — ORTA — "Ca salicylates ...; Ca phenates ...; Ca sulfurised phenates" (alkil aralıklı çoğul tuz sınıfları) "Reaction mass of" içinde olduğu için tekil sayıldı. manual_review duruyor.
- **EU-II-1485** — YÜKSEK — emniyet işareti kalmadı (CAS var). "di-C6-8-branched alkylesters": karbon aralıklı ester karışımı, bir ester ailesi olabilir; "alkylesters" bitişik yazıldığı için aile kalıbına takılmadı (aynı yapıdaki TR-II-1153 "alkil esterleri" grup).
- **EU-II-1507** — DÜŞÜK — "Diaminotoluene, methyl-phenylenediamine, technical product": genel ad izomerleri kapsar; kaynak iki izomerin reaksiyon kütlesi olarak tanımlıyor. manual_review duruyor.
- **EU-II-1709** — ORTA — "C12-18-alkyl" aralıklı UVCB; tuzları (II-1707 "sodium and tris(2-hydroxyethyl)ammonium salts") grup sayıldı, asit kendisi sayılmadı. manual_review duruyor.
- **EU-II-345** — DÜŞÜK — "Pyrethrum album L. and its galenical preparations": galenik preparatlar (tentür, ekstre...) bitkinin birden çok materyalidir; aynı kalıptaki II-98 "its alkaloids" nedeniyle grup. manual_review duruyor.
- **EU-II-404** — DÜŞÜK — "Strontium polycarboxylate" tekil yazılmış ama genel ad; birden çok polikarboksilik asidin stronsiyum tuzunu kapsayabilir. manual_review duruyor.
- **TR-II-1164** — ORTA — EU-II-1164 ile aynı ("poli[...]" oligomerleri). manual_review duruyor.
- **TR-II-1484** — ORTA — EU-II-1484 ile aynı. manual_review duruyor.
- **TR-II-1507** — DÜŞÜK — EU-II-1507 ile aynı. manual_review duruyor.
- **TR-II-1709** — ORTA — EU-II-1709 ile aynı. manual_review duruyor.
- **TR-II-345** — DÜŞÜK — EU-II-345 ile aynı. manual_review duruyor.
- **TR-II-404** — DÜŞÜK — EU-II-404 ile aynı. manual_review duruyor.
- **TR-II-633** — YÜKSEK — emniyet işareti kalmadı (CAS var). "Aromatik hidrokarbonlar, C20-28, polisiklik": çok bileşenli aralık. "piroliz-türevleri" niteleyici olduğu için tekil sayıldı; AB karşılığı hiç grup değildi, iki yönlü karar gerekir.
- **TR-II-634** — YÜKSEK — TR-II-633 ile aynı gerekçe.
- **TR-II-635** — YÜKSEK — TR-II-633 ile aynı gerekçe.

## 2. is_group false → true (121)

| rule_id | substance.name | grup saydıran ifade | şimdiki matching |
|---|---|---|---|
| EU-II-1012 | Pentachlorophenol and its alkali salts | and its alkali salts | — |
| EU-II-120 | N,N'-Pentamethylenebis(trimethylammonium) salts, e. g. pentamethonium bromide (INN) | salts | — |
| EU-II-121 | N,N'-[(Methylimino)diethylene]bis(ethyldimethylammonium) salts, e. g. azamethonium bromide (INN) | salts | — |
| EU-II-124 | N,N'-Hexamethylenebis(trimethylammonium) salts, e. g. hexamethonium bromide (INN) | salts | — |
| EU-II-132 | [Oxalylbis(iminoethylene)]bis[(o-chlorobenzyl)diethylammonium] salts, e. g. ambenonium chloride (INN) | salts | — |
| EU-II-1338 | 1-Hydroxy-2,4-diaminobenzene (2,4-Diaminophenol) and its dihydrochloride salts (2,4-Diaminophenol HCl) when used as a substance in hair dye… | and its dihydrochloride salts | — |
| EU-II-1374 | Isopropyl 4-hydroxybenzoate (INCI: Isopropylparaben) Sodium salt or Salts of Isopropylparaben | Salts | — |
| EU-II-1375 | Isobutyl 4-hydroxybenzoate (INCI: Isobutylparaben) Sodium salt or Salts of Isobutylparaben | Salts | — |
| EU-II-1384 | 2-chlorobenzene-1,4-diamine (2-Chloro-p-Phenylenediamine), its sulfate and dihydrochloride salts ( 9) when used as a substance in hair dye … | salts | — |
| EU-II-1460 | Nickel(II) trifluoroacetate [1] Nickel(II) propionate [2] Nickel bis(benzenesulfonate) [3] Nickel(II) hydrogen citrate [4] Citric acid, amm… | salts | — |
| EU-II-156 | N-(3-Carbamoyl-3,3-diphenylpropyl)-N,N-diisopropylmethyl-ammonium salts, e. g. isopropamide iodide (INN) | salts | — |
| EU-II-1636 | Perfluorononan-1-oic acid [1] and its sodium [2] and ammonium [3] salts | salts | — |
| EU-II-1650 | Ethanol, 2,2'-iminobis-, N- (C13-15-branched and linear alkyl) derivs. | derivs | — |
| EU-II-1660 | Dioctyltin dilaurate; [1] stannane, dioctyl-, bis (coco acyloxy) derivs. [2] | derivs | — |
| EU-II-1746 | 1,4-Benzenediamine, N,N’-mixed Ph and tolyl derivs. | derivs | — |
| EU-II-191 | Hydrofluoric acid, its normal salts, its complexes and hydrofluorides with the exception of those given in Annex III | salts | — |
| EU-II-192 | Furfuryltrimethylammonium salts, e. g. furtrethonium iodide (INN) | salts | — |
| EU-II-204 | Ethyl bis(4-hydroxy-2-oxo-1-benzopyran-3-yl)acetate and salts of the acid | salts | — |
| EU-II-21 | Sympathicomimetic amines acting on the central nervous system: any substance contained in the first list of medicaments which are subject t… | amines | — |
| EU-II-214 | Decamethylenebis(trimethylammonium) salts, e. g. decamethonium bromide (INN) | salts | — |
| EU-II-215 | Ipecacuanha (Cephaelis ipecacuanha Brot. and related species) (roots, powder and galenical preparations) | species | — |
| EU-II-250 | Nitrocresols and their alkali metal salts | salts | — |
| EU-II-348 | Tetrachlorosalicylanilides | Tetrachlorosalicylanilides | — |
| EU-II-349 | Dichlorosalicylanilides | Dichlorosalicylanilides | — |
| EU-II-353 | Thiuram monosulphides | monosulphides | — |
| EU-II-397 | Colouring agent CI 12075 (Pigment Orange 5) and its lakes, pigments and salts | salts | — |
| EU-II-410 | Nitrosamines e.g. Dimethylnitrosoamine; Nitrosodipropylamine; 2,2'-Nitrosoimino)bisethanol | Nitrosamines | — |
| EU-II-98 | Claviceps purpurea Tul., its alkaloids and galenical preparations | alkaloids | — |
| EU-III-115 | Pinus species oil and extract | species | — |
| EU-III-12 | Hydrogen peroxide and other compounds or mixtures that release hydrogen peroxide, including carbamide peroxide and zinc peroxide, with the … | compounds | — |
| EU-III-129 | Terpenes and terpenoids with the exception of limonene (d-, l-, and dl-isomers) listed under reference numbers 88, 167 and 168 of this Anne… | isomers | — |
| EU-III-130 | Terpenes and terpenoids | terpenoids | — |
| EU-III-190 | Benzenemethanaminium, N-ethyl-N-[4-[[4-[ethyl-[(3-sulfophenyl)-methyl]-amino]-phenyl](2-sulfophenyl)methylene]-2,5-cyclohexadien-1-ylidene]… | salts | — |
| EU-III-21 | Cinchonan-9-ol, 6'-methoxy-, (8.alpha., 9R)- and its salts | and its salts | — |
| EU-III-217 | m-Aminophenol and its salts | and its salts | — |
| EU-III-233 | 1-(beta-Aminoethyl)amino-4-(beta-hydroxyethyl)oxy-2-nitrobenzene and its salts | and its salts | — |
| EU-III-234 | Ethanol, 2-[(4-amino-2-methyl-5-nitrophenyl)amino]- and its salts | and its salts | — |
| EU-III-236 | 2-[(2-methoxy-4-nitrophenyl)amino]ethanol and its salts | and its salts | — |
| EU-III-24 | Water-soluble zinc salts with the exception of zinc 4-hydroxy-benzene sulphonate (entry 25 of Annex III) | salts | — |
| EU-III-2a | Thioglycolic acid and its salts | and its salts | — |
| EU-III-3 | Oxalic acid, its esters and alkaline salts | esters | — |
| EU-III-306 | Peanut oil, extracts and derivatives | derivatives | — |
| EU-III-326 | 1H-Indene-1,3(2H)-dione, 2-(2-quinolinyl)-, sulfonated, sodium salts (CI 47005) , | salts | — |
| EU-III-53 | (1-Hydroxyethylidene-diphosphonic acid) and its salts | and its salts | — |
| EU-III-8a | p-Phenylenediamine and its salts | and its salts | — |
| EU-III-8b | p-Phenylenediamine and its salts | and its salts | — |
| EU-V-12a | Butyl 4-hydroxybenzoate and its salts Propyl 4-hydroxybenzoate and its salts | and its salts | — |
| EU-V-13 | 3-Acetyl-6-methylpyran-2,4 (3H)-dione and its salts | and its salts | — |
| EU-V-15 | 3,3'-Dibromo-4,4'-hexamethylenedioxydi-benzamidine and its salts (including isethionate) | and its salts | — |
| EU-V-17 | Phenylmercuric salts (including borate) | salts | — |
| EU-V-18 | Undec-10-enoic acid and its salts | and its salts | — |
| EU-V-1a | Salts of benzoic acid other than that listed under reference number 1 and esters of benzoic acid | Salts | — |
| EU-V-2 | Propionic acid and its salts | and its salts | — |
| EU-V-4 | Hexa-2,4-dienoic acid and its salts | and its salts | — |
| EU-V-47 | Benzenecarboximidamide, 4,4'-(1,6-hexanediylbis (oxy))bis- and its salts (including isethionate and p-hydroxybenzoate) | and its salts | — |
| EU-V-9 | Inorganic sulphites and hydrogen- sulphites | sulphites | — |
| EU-VI-6 | 2-Phenylbenzimidazole-5-sulfonic acid and its potassium, sodium and triethanolamine salts/Ensulizole | salts | — |
| EU-VI-7 | 3,3'-(1,4-Phenylenedimethylene) bis(7, 7-dimethyl-2-oxobicyclo-[2.2.1]hept-1-yl-methanesulfonic acid) and its salts/Ecamsule | and its salts | — |
| EU-VI-9 | alpha-(2-Oxoborn-3-ylidene)-toluene-4-sulphonic acid and its salts | and its salts | — |
| TR-II-1012 | Pentaklorofenol ve alkali tuzları | tuzları | — |
| TR-II-1153 | 1,2-Benzendikarboksilik asit, di-C7-11, dallı ve düz zincirli alkil esterleri | esterleri | — |
| TR-II-120 | N,N'-Pentametilenbis(trimetilamonyum) tuzları, örn. pentametonyum bromür (INN) | tuzları | — |
| TR-II-121 | N,N'-[(Metilimino)dietilen]bis(etildimetilamonyum) tuzları, örn.azametonyum bromür (INN) | tuzları | — |
| TR-II-1212 | 6-Metoksi-2,3-Piridindiamin ve HCl tuzları, saç boyalarında kullanıldığında | tuzları | — |
| TR-II-124 | N,N'-Hekzametilenbis(trimetilamonyum) tuzları, örn.hekzametonyum bromür (INN) | tuzları | — |
| TR-II-132 | [Oksalilbis(iminoetilen)]bis[(o-klorobenzil)dietilamonyum] tuzları, örn.ambenonyum klorür (INN) | tuzları | — |
| TR-II-1338 | 1-Hidroksi-2,4-diaminobenzen (2,4-Diaminofenol) ve dihidroklorür tuzları (2,4-Diaminofenol HCl) saç boyalarında kullanıldığında | tuzları | — |
| TR-II-1374 | İzopropil 4-hidroksibenzoat (INCI: İzopropilparaben), sodyum tuzu veya İzopropilparaben’in tuzları | tuzları | — |
| TR-II-1375 | İzobutil 4-hidroksibenzoat (INCI: İzobutilparaben) Sodyum tuzu veya İzobutilparaben tuzları | tuzları | — |
| TR-II-1384 | 2-klorobenzen-1,4-diamin (2-Kloro-p-Fenilendiamin), sülfat ve dihidroklorür tuzları kaş boyaları ve kirpik boyaları da dahil olmak üzere sa… | tuzları | — |
| TR-II-1460 | Nikel (II) trifloroasetat[1] Nikel (II) propiyonat [2] Nikel bis(benzensülfonat) [3] Nikel (II) hidrojen sitrat [4] Sitrik asit, amonyum ni… | tuzları | — |
| TR-II-156 | N-(3-Karbamoil-3,3-difenilpropil)-N,N-diizopropilmetil-amonyum tuzları, örn.izopropamid iyodür (INN) | tuzları | — |
| TR-II-1636 | Perflorononan-1-oik asit [1] ve sodyum [2] ve amonyum [3] tuzları | tuzları | — |
| TR-II-167 | Serbest amino grupları olan 4-Aminobenzoik asit ve esterleri | esterleri | — |
| TR-II-191 | Hidroflorik asit, Ek III'de belirtilenler hariç normal tuzları, kompleksleri ve hidroflorürleri | tuzları | — |
| TR-II-192 | Furfuriltrimetilamonyum tuzları, örn. furtretonyum iyodür (INN) | tuzları | — |
| TR-II-20 | Nalorfin (INN), tuzları ve eterleri | tuzları | — |
| TR-II-204 | Etil bis(4-hidroksi-2-okso-1-benzopiran-3-il)asetat ve asit tuzları | tuzları | — |
| TR-II-21 | Merkezi sinir sistemi üzerinde etkili sempatomimetik aminler: Avrupa Konseyinin AP 2 sayılı kararında atıfta bulunulan, tıbbi reçeteye tabi… | aminler | — |
| TR-II-214 | Dekametilenbis(trimetilamonyum) tuzları, örn.dekametonyum bromür (INN) | tuzları | — |
| TR-II-215 | Ipekakuanha (Cephaelis ipecacuanha Brot. ve bağlı türleri) (kökleri, tozu ve galenik preparatları) | türleri | — |
| TR-II-250 | Nitrokrezoller ve alkali metal tuzları | tuzları | — |
| TR-II-322 | Mefenesin (INN) ve esterleri | esterleri | — |
| TR-II-331 | Veratrin, tuzları ve galenik preparatları | tuzları | — |
| TR-II-348 | Tetraklorosalisilanilid’ler | Tetraklorosalisilanilid’ler | — |
| TR-II-349 | Diklorosalisilanilid’ler | Diklorosalisilanilid’ler | — |
| TR-II-353 | Tiuram monosülfitler | monosülfitler | — |
| TR-II-385 | 11-α-Hidroksipregn-4-en-3,20-dion ve esterleri | esterleri | — |
| TR-II-410 | Nitrozaminler örn.Dimetilnitrosoamin; Nitrosodipropilamin; 2,2'-Nitrosoimino)bisetanol | Nitrozaminler | — |
| TR-II-98 | Claviceps purpurea Tul., alkaloidleri ve galenik preparatları | alkaloidleri | — |
| TR-III-115 | Pinus species yağ ve ekstresi | species | — |
| TR-III-12 | Hidrojen peroksit ile karbamid peroksit ve çinko peroksit dahil hidrojen peroksit açığa çıkaran diğer bileşikler veya karışımlar | bileşikler | — |
| TR-III-129 | Ek III’teki 88, 167 ve 168 referans numaralı satırlarda listelenen limonen (d-,l-, ve dl- isomerleri) hariç terpenler ve terpenoitler | terpenoitler | — |
| TR-III-130 | Terpenler ve terpenoitler | terpenoitler | — |
| TR-III-190 | Benzenmetanaminyu m, N-etil-N- [4-[[4-[etil-[(3-sülfofenil)-metil]-amino]-fenil](2-sülfofenil)metilen]-2,5-siklohekzadien-1-iliden]-3-sülfo… | tuzları | — |
| TR-III-1a | Ek II 1184, 1400, 1401, 1427 ve 1462 nolu satırlardaki maddeler haricindeki Borik asit, boratlar ve tetraboratlar | maddeler | — |
| TR-III-21 | Cinchonan-9-ol, 6'-metoksi-, (8.alfa., 9R)- ve tuzları | tuzları | — |
| TR-III-217 | m-Aminofenol ve tuzları | tuzları | — |
| TR-III-233 | 1-(beta-Aminoe til)amino-4-(beta- hidroksietil)oksi-2-nitrobenzen ve tuzları | tuzları | — |
| TR-III-234 | Etanol, 2-[(4-amino-2-metil-5-nitrofenil)amino]- ve tuzları | tuzları | — |
| TR-III-236 | 2-[(2-metoksi-4-nitrofenil)amino]etan ol ve tuzları | tuzları | — |
| TR-III-2a | Tiyoglikolik asit ve tuzları | tuzları | — |
| TR-III-3 | Okzalik asit, esterleri ve alkali tuzları | esterleri | — |
| TR-III-306 | Yer fıstığı yağı, ekstresi ve türevleri | türevleri | — |
| TR-III-326 | 1H-Inden-1,3(2H)-dion, 2-(2-kinolinil)-, sulfonlanmış, sodium tuzları (CI 47005) , | tuzları | — |
| TR-III-53 | (1-Hidroksietiliden- difosfonik asit) ve tuzları | tuzları | — |
| TR-III-8a | p-Fenilendiamin ve tuzları | tuzları | — |
| TR-III-8b | p-Fenilendiamin ve tuzları | tuzları | — |
| TR-V-12a | Butil 4-hidroksi benzoat ve tuzları Propil 4-hidroksi benzoat ve tuzları | tuzları | — |
| TR-V-13 | 3-Asetil-6-metil piran-2,4 (3H)-dion ve tuzları | tuzları | — |
| TR-V-15 | 3,3'-Dibromo-4,4'-hekzametilen dioksidi- benzamidine ve tuzları (including isetiyonat) | tuzları | — |
| TR-V-17 | Fenilmerkürik tuzları (borat içeren) | tuzları | — |
| TR-V-18 | Undek-10-enoik asit ve tuzları | tuzları | — |
| TR-V-1a | 1 referans numarası altında listelenenler dışındaki benzoik asit tuzları ve benzoik asit esterleri | tuzları | — |
| TR-V-2 | Propiyonik asit ve tuzları | tuzları | — |
| TR-V-4 | Hekza-2,4-dienoik asit ve tuzları | tuzları | — |
| TR-V-47 | Benzenkarboksimidamid, 4,4'-(1,6-hekzandiil-bis (oksi))bis- ve tuzları ( izetiyonat ve p-hidroksibenzoat içeren) | tuzları | — |
| TR-V-9 | İnorganik sülfitler ve hidrojen- sülfitler | sülfitler | — |
| TR-VI-6 | 2-Fenilbenzimidazol-5-sülfonik asit ve onun potasyum, sodyum ve trietanolamin tuzları/ Ensulizol | tuzları | — |
| TR-VI-7 | 3,3'-(1,4-Fenilendi metilen) bis(7, 7-dimetil-2-oksobisiklo- [2.2.1]hept-1-il- metansülfonik asit) ve tuzları/Ekamsül | tuzları | — |
| TR-VI-9 | alfa-(2-Oksoborn-3-iliden)-toluen-4-sülfonik asit ve tuzları | tuzları | — |

## 3. Değiştirilen iki test (tests/test_conditions.py)

Her ikisi de eski ayrıştırıcının iki kademeli alt bendi ÇÖZEMEMESİNİ doğru davranış olarak sabitliyordu: o zamanki karar "(i)/(ii) hangi alt-alt bende ait belirsiz, elle kontrole bırak"tı; A grubu görev 1 bu belirsizliği a(i)/a(ii) etiketiyle kaldırdığı için testler yeni anlama güncellendi.

### 3.1 Subparts.test_nested_roman_not_split → test_nested_roman_split

Önce:

```python
    def test_nested_roman_not_split(self):
        out = E.split_subparts("(a) (i) 8 % (ii) 11 % (b) 5 %")
        self.assertEqual(out, [(["a"], "(i) 8 % (ii) 11 %"), (["b"], "5 %")])
```

Sonra:

```python
    def test_nested_roman_split(self):
        # 2026-12-06: EU-III-2a g "(a) (i) 8 % (ii) 11 % (b) 5 %" -> alt-alt bent etiketleri (onceden bolunmuyordu)
        out = E.split_subparts("(a) (i) 8 % (ii) 11 % (b) 5 %")
        self.assertEqual(out, [(["a(i)"], "8 %"), (["a(ii)"], "11 %"), (["b"], "5 %")])
```

Neden eski davranışı sabitliyordu: (a) parçası "(i) 8 % (ii) 11 %" olarak bölünmeden kalıyor, parse_value iki değer görüp sınır üretmiyordu; test bu "bölme" kararını (yanlış sınır yazmaktansa hiç yazmama) koruyordu.

### 3.2 OtherConditions.test_nested_roman_in_h_left_for_review → test_nested_roman_in_h_structured

Önce:

```python
    def test_nested_roman_in_h_left_for_review(self):
        _, st = E.enrich(rule("(a) Hair waving", h="(a) (i) General use ready for use pH 7 to 9,5 (ii) Professional use"))
        self.assertEqual(st["other_conditions"], "none")
```

Sonra:

```python
    def test_nested_roman_in_h_structured(self):
        # 2026-12-06: iki kademeli h artik alt-alt bentlere baglanir (EU-III-2a h "(a) (i) General use ready for use
        # pH 7 to 9,5 (ii) Professional use ..."); onceden elle kontrole birakiliyordu
        new, st = E.enrich(rule("(a) Hair waving", h="(a) (i) General use ready for use pH 7 to 9,5 (ii) Professional use"))
        self.assertEqual(st["other_conditions"], "complete")
        self.assertEqual([(q["type"], q["subparts"]) for q in new["requirements"]],
                         [("ph_range", ["a(i)"]), ("general_use", ["a(i)"]), ("professional_use_only", ["a(ii)"])])
```

Neden eski davranışı sabitliyordu: h'de iç içe numaralandırma görülünce koşul hiçbir bende bağlanmadan unparsed'a atılıyordu (genel/profesyonel kullanım yanlış bende yazılmasın diye); test bu "elle kontrole bırak" (other_conditions = none) sonucunu koruyordu.
