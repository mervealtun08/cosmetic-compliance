"""
AB-TR yapilandirma simetrisi (enrich_conditions.py'den SONRA calisir).

Ayni ek/numaradaki AB ve TR kurallarinin structuring durumlari (limits / other_conditions / label_warnings)
karsilastirilir. Biri 'complete', oteki 'none'/'partial' ise cogu zaman ayristiricinin bir dildeki kalibi
tanimadigini gosterir (2026-11-26: 80 cift bu yolla bulundu). Gercek metin farklari ve kaynak kusurlari KNOWN
listesinde gerekceleriyle tutulur; listede olmayan her asimetri 'aciklanmamis' sayilir ve betik 1 ile cikar.

Calistirma:  py scripts/check_symmetry.py
Rapor:       docs/import-reports/eu-tr-structuring-symmetry.md
"""
import json
import sys
from pathlib import Path

REPORT = Path("docs/import-reports/eu-tr-structuring-symmetry.md")
FIELDS = ("limits", "other_conditions", "label_warnings", "scope")  # v2.2: scope (urun tipi sutunu) eklendi
STRUCTURED = {"complete", "partial", "none"}

# entry -> (tur, gerekce). tur: gercek_fark | tr_kaynak_kusuru | elle (iki dilde de elle yapilandirilacak)
KNOWN = {
    "III-70": ("gercek_fark", "AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md)."),
    "III-75": ("gercek_fark", "AB 2023/1545 urun tipine gore sinirlar ekledi; TR metninde g sutunu bos (docs/eu-tr-differences.md)."),
    "IV-142": ("gercek_fark", "AB dudak urunleri/far icin %0,2 sinir getirdi; TR satirinda yalniz 'E 174(*)' saflik olcutu var."),
    "V-7": ("gercek_fark", "AB h sutununda birlesik konsantrasyon, inhalasyon ve agiz urunu yasagi var; TR satirinda h bos."),
    "V-23": ("gercek_fark", "AB '6 yas alti cocuklar icin dis macununda kullanilmaz' kosulu ve etiket uyarisi var; TR'de yok."),
    "V-25": ("gercek_fark", "TR eski metin: (b) agiz calkalama suyu %0,2 hala izinli, dis macunu/cocuk kosulu ve etiket yok; "
                            "TR (a) bendinde urunler noktalamasiz siralandigi icin sinir urun tipine baglanamadi."),
    "VI-28": ("gercek_fark", "AB DnHexP safsizlik siniri (10 ppm) ekledi; TR'de h bos (docs/eu-tr-differences.md)."),
    "III-21": ("tr_kaynak_kusuru", "TR Word hucresi '(b) %0,2 (kinin' ile bitiyor; esas ifadesi eksik."),
    # Kapanis turu G1.2 (2026-12-14): III-15a ve III-2a artik iki dilde de kaynak satir yapisindan yapilandiriliyor (KNOWN'dan cikti)
    "III-57": ("tr_kaynak_kusuru", "TR Word hucresinde (a)/(b) degerleri ayri satirda degil ve etiketsiz ('% 3,5 (stronsiyum "
                                   "olarak) ... % 2,1 ...'); AB HTML'de her deger kendi bent satirinda. Etiketsiz coklu deger "
                                   "bende baglanmaz (DECISIONS 52)."),
    # Kapanis turu G2.2 (2026-12-14): structuring.scope (urun tipi sutunu) simetriye eklendi
    "III-24": ("gercek_fark", "AB f sutununda dort bent (yas gruplarina gore dis macunu, agiz gargarasi, diger urunler); "
                              "TR satirinda f bos, tek sinir tum urunlere."),
    "IV-59": ("tr_kaynak_kusuru", "TR Word hucresi yalniz 'uygulanan ürünlerde kullanılmamalıdır.' (urun tipi sozcugu "
                                  "kaynakta yok); AB 'Not to be used in products applied on mucous membranes'."),
    # Kapanis turu G1.1 (2026-12-14): Ek II adindaki kosullar
    "II-1597": ("gercek_fark", "AB adi 'with the exception of silver zinc zeolite under ... entry 61 in Annex V'; TR adi yalniz "
                               "'Gumus cinko zeolit' ve TR Ek V'te 61. sira yok (TR'de istisna yok)."),
    "II-1368": ("tr_kaynak_kusuru", "TR Word hucresi '... (Direct Blue 86; CI 74180) N29,N30,N31,N32kullanildiginda': "
                                    "'sac boyasinda madde olarak' ifadesi kaynakta yok; AB'de kapsam hair_dye_products."),
    "II-1369": ("tr_kaynak_kusuru", "TR Word hucresi '... (Pigment Green 7; CI 74260) N29,N30,N31,N32kullanildiginda': "
                                    "'sac boyasinda madde olarak' ifadesi kaynakta yok; AB'de kapsam hair_dye_products."),
}


def main():
    rules = {}
    for p in Path("rules").glob("*/*.json"):
        r = json.loads(p.read_text(encoding="utf-8"))
        rules[r["rule_id"]] = r
    rows, unexplained, pairs = [], [], 0
    for rid in sorted(rules):
        if not rid.startswith("EU-"):
            continue
        t = rules.get("TR-" + rid[3:])
        if not t:
            continue
        pairs += 1
        a, b = rules[rid].get("structuring") or {}, t.get("structuring") or {}
        diff = [(k, a.get(k), b.get(k)) for k in FIELDS
                if a.get(k) != b.get(k) and (a.get(k) in STRUCTURED or b.get(k) in STRUCTURED)]
        if not diff:
            continue
        entry = rid[3:]
        kind, why = KNOWN.get(entry, ("ACIKLANMAMIS", "-"))
        rows.append((entry, diff, kind, why))
        if entry not in KNOWN:
            unexplained.append(entry)
    stale = sorted(set(KNOWN) - {r[0] for r in rows})
    L = ["# AB–TR yapılandırma simetrisi", "",
         "Üreten: `scripts/check_symmetry.py` (`enrich_conditions.py`'den sonra). Aynı numaralı AB ve TR kuralının "
         "`structuring` durumları karşılaştırılır; bir dilde tam, ötekinde yok/kısmi olması çoğu zaman ayrıştırıcının "
         "bir kalıbı tanımadığını gösterir.", "",
         f"- Karşılaştırılan çift: **{pairs}**",
         f"- Asimetrik çift: **{len(rows)}** (açıklanmamış: **{len(unexplained)}**)", "",
         "| No | Alan: AB / TR | Tür | Gerekçe |", "|---|---|---|---|"]
    for entry, diff, kind, why in rows:
        d = "; ".join(f"{k}: {x} / {y}" for k, x, y in diff)
        L.append(f"| {entry} | {d} | {kind} | {why} |")
    if stale:
        L += ["", "## Artık asimetrik olmayan bilinen kayıtlar (KNOWN'dan silinebilir)", ""] + [f"- {e}" for e in stale]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"simetri: {pairs} cift, asimetrik {len(rows)}, aciklanmamis {len(unexplained)}"
          f"{' ' + str(unexplained) if unexplained else ''} -> {REPORT}")
    return 1 if unexplained else 0


if __name__ == "__main__":
    sys.exit(main())
