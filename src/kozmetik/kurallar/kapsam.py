"""Kapsam raporu (görev §2.3a): §2.2'deki 10 davranışı kütüphane ifade edebiliyor mu?"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from kozmetik.kurallar.kutuphane import Kutuphane
from kozmetik.motor import molar
from kozmetik.girdi.normalize import inci_anahtari
from kozmetik.yollar import RAPOR


def _say(kutuphane: Kutuphane, kosul) -> dict[str, int]:
    return {y: sum(1 for k in yk.kurallar.values() if kosul(k)) for y, yk in kutuphane.yetki.items()}


def _gtip(k, *tipler) -> bool:
    return any(g.tip in tipler for g in k.gereklilikler)


def degerlendir(kutuphane: Kutuphane) -> list[dict]:
    satirlar: list[dict] = []

    def ekle(no, ad, durum, alan, sayi, not_, motor=False):
        satirlar.append({"no": no, "davranis": ad, "durum": durum, "alan": alan, "kural_sayisi": sayi,
                         "not": not_, "motor_kurali": motor})

    ekle(1, "Alt kırılımlı sınırlar (ürün tipine göre farklı değer)", "tam destekleniyor",
         "`limits[].applies_to` / `applies_to_all_of` / `except_product_types` / `subpart`",
         _say(kutuphane, lambda k: len(k.limitler) > 1),
         "Alt bendi `unmapped_scope` olan kayıtlar (" + str(_say(kutuphane, lambda k: any(
             'unmapped_scope' in l.uygulanir for l in k.limitler))) + ") için alt sınır seçilemez → uzman incelemesi.")

    asit = [k for k in kutuphane.tum_kurallar() if any(l.hesaplama_bazi == "asit_esdegeri" for l in k.limitler)]
    kapsanan = sum(1 for k in asit for i in k.bilesen.inci if molar.katsayi(i, "asit_esdegeri")[0] is not None)
    toplam_inci = sum(len(k.bilesen.inci) for k in asit)
    ekle(2, "\"Asit olarak\" hesaplama bazı (tuz→asit molar dönüşüm)", "kismi",
         "`limits[].basis` = as_acid / as_equivalent (+ `equivalent_to`) / retinol_equivalent",
         _say(kutuphane, lambda k: any(l.hesaplama_bazi != "dogrudan" for l in k.limitler)),
         f"Baz bilgisi JSON'da tam; molekül kütleleri JSON'da YOK. Motor kimyasal sabit tablosu "
         f"(`motor/molar.py`, mevzuat değeri değil) as_acid kayıtlarındaki {toplam_inci} INCI'nin {kapsanan}'ini "
         f"kapsıyor. Katsayısı olmayan tuzda, dönüştürülmemiş C_max sınırın altındaysa uygun (eşdeğer ≤ kütle), "
         f"değilse uzman incelemesi.")

    ekle(3, "Yaş grubu / ürün formu yasakları", "tam destekleniyor",
         "`conditions[].excluded_user_groups`, `requirements[type=not_for_children_under_age|no_inhalation_exposure|"
         "no_aerosol_spray|excluded_product_types]`, `scope.product_form`, `scope.excluded_product_types`",
         _say(kutuphane, lambda k: bool(k.yasak_kosullari)),
         "Ürün formu sözlüğü (`definitions/product_forms.json`) kesişim kuralıyla uygulanır.")

    ekle(4, "İşlev bağımlı ek seçimi (Ek V koruyucu / Ek III başka amaç)", "tam destekleniyor",
         "`requirements[type=purpose_not_preservative]` + `footnotes[kind=cross_reference]`",
         _say(kutuphane, lambda k: _gtip(k, "purpose_not_preservative")),
         "Seçim mantığı motorda (`motor/cakisma.py`); işlev beyanı belirsizse iki ek birlikte değerlendirilir.")

    ekle(5, "Madde 17 çapraz yükümlülük", "motor_kurali", "— (kodda: `motor/cakisma.py::ek_secimi`)",
         {}, "Ek IV/V/VI'da listelenen madde başka amaçla beyan edilse de o ekin koşulları kontrol edilir.", True)
    ekle(6, "Madde 20 yasaklı madde kalıntısı", "motor_kurali",
         "— (kodda: `motor/karar.py::_ek_ii`, girdi `Kaynak tipi = safsizlik_kalinti`)", {},
         "Ek II maddesi yalnız safsızlık olarak bulunuyorsa uygun_degil değil uzman incelemesi.", True)

    ekle(7, "Alerjen etiket yükümlülüğü (eşik, grup adı, doğal kompleks madde)", "tam destekleniyor",
         "`requirements[type=ingredient_list_declaration].leave_on_above_percent / rinse_off_above_percent / declared_as`",
         _say(kutuphane, lambda k: _gtip(k, "ingredient_list_declaration")),
         "Grup adı (`declared_as`) taşıyan kayıt: " + str(_say(kutuphane, lambda k: any(e.grup_adi for e in k.etiketler)))
         + ". Madde 22(1)(f) (doğrudan eklenen alerjen konsantrasyondan bağımsız beyan) motor kuralıdır.", False)
    ekle("7b", "Madde 22(1)(f) doğrudan eklenen alerjen", "motor_kurali",
         "— (kodda: `motor/karar.py::_alerjen_gruplari`)", {}, "JSON'dan gelmez.", True)

    gecis = _say(kutuphane, lambda k: bool(k.yururluk.gecis.arz_son or k.yururluk.gecis.piyasada_bulundurma_son))
    ekle(8, "Yürürlük / geçiş tarihleri (arz ve piyasada bulundurma ayrı)", "kismi",
         "`dates.applies_from`, `dates.placing_prohibited_from`, `dates.availability_prohibited_from`",
         gecis,
         "Arz ve piyasada bulundurma tarihleri ayrı modellenir. ANCAK kayıtlar yalnız GÜNCEL hükmü taşır; "
         "değişiklikten önceki sınır değeri kütüphanede yok. Geçiş dönemindeki bir ürün güncel hükme uymuyorsa "
         "önceki hüküm bilinemediği için karar uzman incelemesine düşer (E kategorisi vakalarının bir kısmı).")

    ekle(9, "Nano form (ayrı kayıt, sprey/solunum yasağı)", "tam destekleniyor",
         "`substance.form = nano`, `scope.nanomaterial_covered`, `scope.excluded_product_types = inhalation_exposure_products`",
         _say(kutuphane, lambda k: k.bilesen.nano_form),
         "'Nano form mu?' boşsa ve maddenin nano kaydı varsa karar uzman incelemesine düşer.")

    ekle(10, "AB–TR sapması (iki yetki alanı ayrı sonuç)", "tam destekleniyor",
         "`rules/eu` ↔ `rules/tr` ayrı kütüphaneler, `eu_counterpart`",
         {y: len(yk.kurallar) for y, yk in kutuphane.yetki.items()},
         "'Her ikisi' için iki sonuç ayrı raporlanır (`yetki_alani_sonuclari`); farklar `rapor/eu_tr_farklari.csv`.")
    return satirlar


def raporla(kutuphane: Kutuphane, rapor: Path = RAPOR) -> list[dict]:
    satirlar = degerlendir(kutuphane)
    dogrulanmis = sum(1 for k in kutuphane.tum_kurallar() if k.dogrulama_durumu == "uzman_onayli")
    toplam = sum(1 for _ in kutuphane.tum_kurallar())
    guvenilmez = Counter()
    for k in kutuphane.tum_kurallar():
        for n in k.guvenilmezlik_nedenleri:
            guvenilmez[n.split(":")[0].split("(")[0].strip()] += 1
    md = ["# Kapsam raporu — kütüphane §2.2 davranışlarını ifade edebiliyor mu?", "",
          "| # | Davranış | Durum | Karşılayan alan(lar) | Kural sayısı | Not |", "|---|---|---|---|---|---|"]
    for s in satirlar:
        sayi = ", ".join(f"{y}: {n}" for y, n in s["kural_sayisi"].items()) if s["kural_sayisi"] else "—"
        md.append(f"| {s['no']} | {s['davranis']} | **{s['durum']}** | {s['alan']} | {sayi} | {s['not']} |")
    md += ["", "## Bilinen sınır: güvenilirlik kapısı", "",
           f"Kütüphanedeki {toplam} kaydın **{dogrulanmis}**'i uzman onaylı. Görev §2.1c gereği doğrulanmamış "
           f"kural tetiklendiğinde tek başına kesin \"uygun\" kararı üretemez; bu yüzden Ek III–VI'daki bir "
           f"maddeyi içeren ve ihlal bulunmayan HER vaka `uzman_incelemesi_gerekli` çıkar. Bu bir hata değil, "
           f"başvuru formunun açık hükmüdür (\"doğrulaması tamamlanmayan kurallar otomatik kesin uygunluk "
           f"kararında kullanılmayacaktır\"). M8 kapsaması bu nedenle düşüktür; uzman onayı ilerledikçe artar.", "",
           "Güvenilmezlik nedenleri (kayıt sayısı):", ""]
    md += [f"- {n}: {c}" for n, c in guvenilmez.most_common()]
    md += ["", "## Desteklenmeyen / kısmi maddelerin test vakalarına etkisi", "",
           "- Madde 2 (kısmi): molar katsayısı tabloda olmayan tuzlarda dönüştürülmemiş değer sınırı aşıyorsa "
           "karar `uzman_incelemesi_gerekli`.",
           "- Madde 8 (kısmi): geçiş dönemindeki ve güncel hükme uymayan vakalar `uzman_incelemesi_gerekli` "
           "(önceki sınır değeri kütüphanede yok; motor uydurmaz).",
           "- Kütüphanede bulunmayan kurallar (REACH Ek XVII vb., bkz. `kural_eslemesi.csv` `eslenemedi`) "
           "için motor kural yazmaz; ilgili vakalar o kural açısından değerlendirilemez.", ""]
    (rapor / "kapsam_raporu.md").write_text("\n".join(md), encoding="utf-8")
    return satirlar
