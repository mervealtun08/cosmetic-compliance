# Bileşen (components) ve INCI zenginleştirme raporu

Üreten: `scripts/enrich_components.py`. Kaynak: AB konsolide HTML satırları/paragrafları, TR Word satırları.

- components alanı olan kural: 361
- Tek bileşen (bir maddeye birden çok CAS/EC; eşleşme kaynakta yok, düz diziler doğru): 78
- Elle kontrol (kaynak satırları düz dizilerle uyuşmadı): 0
- Elle biçimlendirilmiş dosya, öneri aşağıda: 7
- Tek elemanlı inci listesi olan kural (çoğu gerçekten tek INCI): 735

## Elle kontrol

Bileşen kümesi kuraldaki CAS/EC ile birebir tutmadı; bileşen yazılmadı.

| Kural | CAS/EC | Ayrıntı |
|---|---|---|
| — | — | Yok |

## Hizasız CAS/EC dizileri (H8, v1.4)

Ek III–VI, components yok, CAS ve EC sayısı farklı kayıtlar. Kaynak hücreler aynı ayraçla (';' / '/') aynı sayıda yuvaya bölünüyorsa yuva bazında components kuruldu; bölünmüyorsa eşleşme kaynakta yoktur, düz diziler küme olarak doğrudur ve substance.cas_ec_pairing = "not_in_source" yazıldı (zip yapılmaz).

- Yuva yapısından components kurulan: **3** EU-III-308, TR-III-122, TR-III-124
- Eşleşme kaynakta yok (cas_ec_pairing=not_in_source): **25** EU-III-217, EU-III-283, EU-III-284, EU-IV-126, EU-IV-126a, EU-IV-150, EU-V-13, EU-V-18, EU-V-28, EU-V-35, EU-V-39, EU-V-47, EU-V-54, EU-VI-7, TR-III-217, TR-III-283, TR-III-284, TR-III-307, TR-IV-126, TR-IV-126a, TR-IV-150, TR-V-13, TR-V-35, TR-V-47, TR-VI-7

## Elle biçimlendirilmiş dosyalar için önerilen substance alanı

Bu dosyalar elle düzenlendiği için betik yazmadı; aşağıdaki substance bloğu önerilir.

### EU-III-376

```json
{
  "name": "Retinol; Retinyl Acetate; Retinyl Palmitate",
  "inci": [
    "Retinol",
    "Retinyl Acetate",
    "Retinyl Palmitate"
  ],
  "cas": [
    "11103-57-4",
    "68-26-8",
    "127-47-9",
    "79-81-2"
  ],
  "ec": [
    "234-328-2",
    "200-683-7",
    "204-844-2",
    "201-228-5"
  ],
  "components": [
    {
      "name": "(2E,4E,6E,8E)-3,7-dimethyl-9-(2,6,6-trimethylcyclohexen-1-yl)nona-2,4,6,8-tetraen-1-ol",
      "cas": [
        "11103-57-4"
      ],
      "ec": [
        "234-328-2"
      ]
    },
    {
      "name": "(2E,4E,6E,8E)-3,7-dimethyl-9-(2,6,6-trimethylcyclohexen-1-yl)nona-2,4,6,8-tetraen-1-ol",
      "cas": [
        "68-26-8"
      ],
      "ec": [
        "200-683-7"
      ]
    },
    {
      "name": "[(2E,4E,6E,8E)-3,7-dimethyl-9-(2,6,6-trimethylcyclohexen-1-yl)nona-2,4,6,8-tetraenyl] acetate",
      "inci": "Retinyl Acetate",
      "cas": [
        "127-47-9"
      ],
      "ec": [
        "204-844-2"
      ]
    },
    {
      "name": "[(2E,4E,6E,8E)-3,7-dimethyl-9-(2,6,6-trimethylcyclohexen-1-yl)nona-2,4,6,8-tetraenyl] hexadecanoate",
      "inci": "Retinyl Palmitate",
      "cas": [
        "79-81-2"
      ],
      "ec": [
        "201-228-5"
      ]
    }
  ]
}
```

### EU-V-12

```json
{
  "name": "4-Hydroxybenzoic acid and its Methyl- and Ethyl-esters, and their salts",
  "inci": [
    "4-Hydroxybenzoic acid",
    "methylparaben",
    "potassium ethylparaben",
    "potassium paraben",
    "sodium methylparaben",
    "sodium ethylparaben",
    "ethylparaben",
    "sodium paraben",
    "potassium methylparaben",
    "calcium paraben"
  ],
  "cas": [
    "99-96-7",
    "99-76-3",
    "36457-19-9",
    "16782-08-4",
    "5026-62-0",
    "35285-68-8",
    "120-47-8",
    "114-63-6",
    "26112-07-2",
    "69959-44-0"
  ],
  "ec": [
    "202-804-9",
    "202-785-7",
    "253-048-1",
    "240-830-2",
    "225-714-1",
    "252-487-6",
    "204-399-4",
    "204-051-1",
    "247-464-2",
    "274-235-4"
  ],
  "components": [
    {
      "inci": "4-Hydroxybenzoic acid",
      "cas": [
        "99-96-7"
      ],
      "ec": [
        "202-804-9"
      ]
    },
    {
      "inci": "methylparaben",
      "cas": [
        "99-76-3"
      ],
      "ec": [
        "202-785-7"
      ]
    },
    {
      "inci": "potassium ethylparaben",
      "cas": [
        "36457-19-9"
      ],
      "ec": [
        "253-048-1"
      ]
    },
    {
      "inci": "potassium paraben",
      "cas": [
        "16782-08-4"
      ],
      "ec": [
        "240-830-2"
      ]
    },
    {
      "inci": "sodium methylparaben",
      "cas": [
        "5026-62-0"
      ],
      "ec": [
        "225-714-1"
      ]
    },
    {
      "inci": "sodium ethylparaben",
      "cas": [
        "35285-68-8"
      ],
      "ec": [
        "252-487-6"
      ]
    },
    {
      "inci": "ethylparaben",
      "cas": [
        "120-47-8"
      ],
      "ec": [
        "204-399-4"
      ]
    },
    {
      "inci": "sodium paraben",
      "cas": [
        "114-63-6"
      ],
      "ec": [
        "204-051-1"
      ]
    },
    {
      "inci": "potassium methylparaben",
      "cas": [
        "26112-07-2"
      ],
      "ec": [
        "247-464-2"
      ]
    },
    {
      "inci": "calcium paraben",
      "cas": [
        "69959-44-0"
      ],
      "ec": [
        "274-235-4"
      ]
    }
  ]
}
```

### EU-V-3

```json
{
  "name": "Salicylic acid and its salts",
  "inci": [
    "Salicylic acid",
    "Calcium salicylate",
    "Magnesium salicylate",
    "MEA-salicylate",
    "Sodium salicylate",
    "Potassium salicylate",
    "TEA-salicylate"
  ],
  "cas": [
    "69-72-7",
    "824-35-1",
    "18917-89-0",
    "59866-70-5",
    "54-21-7",
    "578-36-9",
    "2174-16-5"
  ],
  "ec": [
    "200-712-3",
    "212-525-4",
    "242-669-3",
    "261-963-2",
    "200-198-0",
    "209-421-6",
    "218-531-3"
  ],
  "components": [
    {
      "inci": "Salicylic acid",
      "cas": [
        "69-72-7"
      ],
      "ec": [
        "200-712-3"
      ]
    },
    {
      "cas": [
        "824-35-1"
      ],
      "ec": [
        "212-525-4"
      ]
    },
    {
      "cas": [
        "18917-89-0"
      ],
      "ec": [
        "242-669-3"
      ]
    },
    {
      "cas": [
        "59866-70-5"
      ],
      "ec": [
        "261-963-2"
      ]
    },
    {
      "cas": [
        "54-21-7"
      ],
      "ec": [
        "200-198-0"
      ]
    },
    {
      "cas": [
        "578-36-9"
      ],
      "ec": [
        "209-421-6"
      ]
    },
    {
      "cas": [
        "2174-16-5"
      ],
      "ec": [
        "218-531-3"
      ]
    }
  ]
}
```

### EU-VI-27a

```json
{
  "name": "Titanium dioxide",
  "inci": [
    "Titanium Dioxide (nano)"
  ],
  "cas": [
    "13463-67-7",
    "1317-70-0",
    "1317-80-2"
  ],
  "ec": [
    "236-675-5",
    "215-280-1",
    "215-282-2"
  ],
  "form": "nano",
  "components": [
    {
      "cas": [
        "13463-67-7"
      ],
      "ec": [
        "236-675-5"
      ]
    },
    {
      "cas": [
        "1317-70-0"
      ],
      "ec": [
        "215-280-1"
      ]
    },
    {
      "cas": [
        "1317-80-2"
      ],
      "ec": [
        "215-282-2"
      ]
    }
  ]
}
```

### TR-V-12

```json
{
  "name": "4-Hidroksibenzoik asit ve onun Metil- ve Etil-esterleri, ve onların tuzları",
  "inci": [
    "4-Hydroxybenzoic acid",
    "methylparaben",
    "potassium ethylparaben",
    "potassium paraben",
    "sodium methylparaben",
    "sodium ethylparaben",
    "ethylparaben",
    "sodium paraben",
    "potassium methylparaben",
    "calcium paraben"
  ],
  "cas": [
    "99-96-7",
    "99-76-3",
    "36457-19-9",
    "16782-08-4",
    "5026-62-0",
    "35285-68-8",
    "120-47-8",
    "114-63-6",
    "26112-07-2",
    "69959-44-0"
  ],
  "ec": [
    "202-804-9",
    "202-785-7",
    "253-048-1",
    "240-830-2",
    "225-714-1",
    "252-487-6",
    "204-399-4",
    "204-051-1",
    "247-464-2",
    "274-235-4"
  ],
  "components": [
    {
      "inci": "4-Hydroxybenzoic acid",
      "cas": [
        "99-96-7"
      ],
      "ec": [
        "202-804-9"
      ]
    },
    {
      "inci": "methylparaben",
      "cas": [
        "99-76-3"
      ],
      "ec": [
        "202-785-7"
      ]
    },
    {
      "inci": "potassium ethylparaben",
      "cas": [
        "36457-19-9"
      ],
      "ec": [
        "253-048-1"
      ]
    },
    {
      "inci": "potassium paraben",
      "cas": [
        "16782-08-4"
      ],
      "ec": [
        "240-830-2"
      ]
    },
    {
      "inci": "sodium methylparaben",
      "cas": [
        "5026-62-0"
      ],
      "ec": [
        "225-714-1"
      ]
    },
    {
      "inci": "sodium ethylparaben",
      "cas": [
        "35285-68-8"
      ],
      "ec": [
        "252-487-6"
      ]
    },
    {
      "inci": "ethylparaben",
      "cas": [
        "120-47-8"
      ],
      "ec": [
        "204-399-4"
      ]
    },
    {
      "inci": "sodium paraben",
      "cas": [
        "114-63-6"
      ],
      "ec": [
        "204-051-1"
      ]
    },
    {
      "inci": "potassium methylparaben",
      "cas": [
        "26112-07-2"
      ],
      "ec": [
        "247-464-2"
      ]
    },
    {
      "inci": "calcium paraben",
      "cas": [
        "69959-44-0"
      ],
      "ec": [
        "274-235-4"
      ]
    }
  ]
}
```

### TR-V-3

```json
{
  "name": "Salisilik asit ve tuzları",
  "inci": [
    "Salicylic acid",
    "Calcium salicylate",
    "Magnesium salicylate",
    "MEA-salicylate",
    "Sodium salicylate",
    "Potassium salicylate",
    "TEA-salicylate"
  ],
  "cas": [
    "69-72-7",
    "824-35-1",
    "18917-89-0",
    "59866-70-5",
    "54-21-7",
    "578-36-9",
    "2174-16-5"
  ],
  "ec": [
    "200-712-3",
    "212-525-4",
    "242-669-3",
    "261-963-2",
    "200-198-0",
    "209-421-6",
    "218-531-3"
  ],
  "components": [
    {
      "inci": "Salicylic acid",
      "cas": [
        "69-72-7"
      ],
      "ec": [
        "200-712-3"
      ]
    },
    {
      "cas": [
        "824-35-1"
      ],
      "ec": [
        "212-525-4"
      ]
    },
    {
      "cas": [
        "18917-89-0"
      ],
      "ec": [
        "242-669-3"
      ]
    },
    {
      "cas": [
        "59866-70-5"
      ],
      "ec": [
        "261-963-2"
      ]
    },
    {
      "cas": [
        "54-21-7"
      ],
      "ec": [
        "200-198-0"
      ]
    },
    {
      "cas": [
        "578-36-9"
      ],
      "ec": [
        "209-421-6"
      ]
    },
    {
      "cas": [
        "2174-16-5"
      ],
      "ec": [
        "218-531-3"
      ]
    }
  ]
}
```

### TR-VI-27a

```json
{
  "name": "Titanyum dioksit",
  "inci": [
    "Titanium Dioxide (nano)"
  ],
  "cas": [
    "13463-67-7",
    "1317-70-0",
    "1317-80-2"
  ],
  "ec": [
    "236-675-5",
    "215-280-1",
    "215-282-2"
  ],
  "form": "nano",
  "components": [
    {
      "cas": [
        "13463-67-7"
      ],
      "ec": [
        "236-675-5"
      ]
    },
    {
      "cas": [
        "1317-70-0"
      ],
      "ec": [
        "215-280-1"
      ]
    },
    {
      "cas": [
        "1317-80-2"
      ],
      "ec": [
        "215-282-2"
      ]
    }
  ]
}
```

