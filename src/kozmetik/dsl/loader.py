"""JSON kural kaydı -> kanonik KuralKaydi eşlemesi.

Eşleme kuralları (görev §2.1b):
  1. Bilgi kaybetme: orijinal kayıt `ham_kayit` içinde saklanır; kanonik
     karşılığı olmayan yollar KULLANILAN_YOLLAR dışında kalır ve
     rapor/eslenemeyen_alanlar.md'de listelenir.
  2. Uydurma: JSON'da olmayan değer None kalır.
  3. Ayrıştırılamayan sınır metni: kisit_tip=kosullu_izin, kural güvenilmez.
  4. yetki_alani eşanlamlı tablosu YETKI_ESANLAM (KARARLAR.md'de de yazılı).

Bu modül dosya YAZMAZ.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from kozmetik.dsl.ayristir import deger_ayristir, ondalik
from kozmetik.dsl.models import (
    AltLimit,
    Bilesen,
    Etiket,
    Gecis,
    Gereklilik,
    Kapsam,
    Kaynak,
    KuralKaydi,
    YasakKosulu,
    Yururluk,
)
from kozmetik.dsl.validate import dogrula

YETKI_ESANLAM = {
    "TR": "TR", "TUR": "TR", "TURKIYE": "TR", "TÜRKIYE": "TR", "TÜRKİYE": "TR", "TURKEY": "TR",
    "AB": "AB", "EU": "AB", "EC": "AB", "EEC": "AB", "AVRUPA BIRLIGI": "AB", "AVRUPA BİRLİĞİ": "AB",
}

VERIFICATION_ESLEME = {
    "taslak": "taslak",
    "otomatik_dogrulandi": "otomatik_dogrulandi",
    "uzman_onayli": "uzman_onayli",
}
KAPIDAN_GECER = {"otomatik_dogrulandi", "uzman_onayli"}

DURUM_ESLEME = {
    "draft": "taslak",
    "auto_checked": "otomatik_cikarim",
    "human_verified": "uzman_onayli",
    "verified": "uzman_onayli",
}

BAZ_ESLEME = {
    "as_is": "dogrudan",
    "as_acid": "asit_esdegeri",
    "as_equivalent": "element_esdegeri",
    "retinol_equivalent": "retinol_esdegeri",
}

MEVZUAT_ADI = {
    "AB": "Tüzük (AT) No 1223/2009 (AB Kozmetik Ürünler Tüzüğü)",
    "TR": "Kozmetik Ürünler Yönetmeliği (RG 08.05.2023/32184)",
}

# Etiket (karar dışı yükümlülük) gereklilikleri
ETIKET_TIPLERI = {"label_warning", "ingredient_list_declaration"}
# Mutlak yasak koşulu doğuran gereklilikler
YASAK_TIPLERI = {"not_for_children_under_age", "excluded_product_types", "no_inhalation_exposure", "no_aerosol_spray"}
# Ham madde kalite / saflık kriteri gereklilikleri
SAFLIK_TIPLERI = {
    "purity_criteria_reference", "min_purity", "max_impurity_content", "max_nitrosamine_content",
    "max_peroxide_value", "max_free_allyl_alcohol_in_ester", "max_secondary_amine_content", "free_from",
}

# Kanonik modele eşlenen JSON yolları (envanter bunların dışındakileri raporlar)
KULLANILAN_YOLLAR = {
    "rule_id", "jurisdiction", "annex", "entry", "rule_type", "status",
    "substance.name", "substance.inci", "substance.cas", "substance.ec", "substance.is_group",
    "substance.form", "substance.colour_index", "substance.matching", "substance.components",
    "substance.components.inci", "substance.components.cas", "substance.components.ec",
    "scope.product_types", "scope.excluded_product_types", "scope.product_form", "scope.product_type_forms",
    "scope.nanomaterial_covered", "scope.nanomaterial_basis",
    "limits", "limits.applies_to", "limits.applies_to_all_of", "limits.except_product_types",
    "limits.max_percent", "limits.basis", "limits.equivalent_to", "limits.product_form", "limits.subpart",
    "limits.product_text", "limits.source_text", "limits.concentration_in", "limits.no_maximum",
    "requirements", "requirements.type", "requirements.source_text", "requirements.subparts",
    "requirements.value", "requirements.unit", "requirements.operator", "requirements.text",
    "requirements.product_types", "requirements.except_product_types", "requirements.related_entries",
    "requirements.declared_as", "requirements.leave_on_above_percent", "requirements.rinse_off_above_percent",
    "requirements.above_percent", "requirements.body_area", "requirements.purpose", "requirements.annexes",
    "requirements.concentration_in",
    "conditions", "conditions.applies_to_substances", "conditions.excluded_user_groups",
    "conditions.excluded_product_types", "conditions.exception_product_types",
    "dates", "dates.applies_from", "dates.placing_prohibited_from", "dates.availability_prohibited_from",
    "source", "source.file", "source.identifier", "source.location", "source.verbatim", "source.introduced_by",
    "eu_counterpart", "tr_counterpart", "related_rules", "structuring", "structuring.limits",
    "structuring.other_conditions", "structuring.label_warnings", "structuring.footnotes", "structuring.unparsed",
    "structuring.scope",
    "unrepresentable_conditions", "warnings", "footnotes", "footnotes.related_entries",
    "verification", "verification.status", "verification.checks", "verification.failed_checks",
    "verification.date", "verification.by", "scope.covers_salts",
    "provenance", "provenance.importer", "provenance.version", "provenance.generated",
}


def yetki_normalize(deger: str | None, klasor: str | None = None) -> str:
    if deger:
        k = str(deger).strip().upper()
        if k in YETKI_ESANLAM:
            return YETKI_ESANLAM[k]
    if klasor:
        return YETKI_ESANLAM.get(klasor.strip().upper(), "bilinmiyor")
    return "bilinmiyor"


def _liste(v: Any) -> list:
    if v is None:
        return []
    return list(v) if isinstance(v, (list, tuple)) else [v]


def _kisit_tipi(ham: dict[str, Any], limitler: list[AltLimit], etiket_var: bool, saflik_var: bool) -> str:
    if ham.get("annex") == "II" or ham.get("rule_type") == "prohibition":
        return "yasak"
    if limitler:
        return "azami_konsantrasyon"
    if ham.get("rule_type") == "labelling_requirement":
        return "etiket_yukumlulugu"
    reqs = ham.get("requirements") or []
    if reqs and all(r.get("type") in ETIKET_TIPLERI for r in reqs):
        return "etiket_yukumlulugu"
    if saflik_var and not etiket_var and reqs and all(r.get("type") in SAFLIK_TIPLERI for r in reqs):
        return "saflik_kriteri"
    return "kosullu_izin"


def kayit_esle(ham: dict[str, Any], dosya: str = "", klasor: str | None = None) -> KuralKaydi:
    ham = copy.deepcopy(ham)
    nedenler: list[str] = []
    yetki = yetki_normalize(ham.get("jurisdiction"), klasor)
    if yetki == "bilinmiyor":
        nedenler.append("yetki alanı normalize edilemedi")

    ihlaller = dogrula(ham, dosya)
    if ihlaller:
        nedenler.append(f"şema doğrulamasından geçmedi ({len(ihlaller)} ihlal)")

    # Doğrulama statüsü: kayıttaki `verification.status` (KARARLAR K-31). Eski `status` alanı
    # (draft/auto_checked/human_verified, İP1 hattının iş akışı alanı) kapıda KULLANILMAZ.
    v = ham.get("verification") or {}
    durum = VERIFICATION_ESLEME.get(str(v.get("status")), "bilinmiyor")
    if durum not in KAPIDAN_GECER:
        ayrinti = "; ".join(v.get("failed_checks") or []) or "verification alanı yok"
        nedenler.append(f"doğrulama durumu: {durum} ({ayrinti[:300]})")

    src = ham.get("source") or {}
    kaynak = Kaynak(
        mevzuat=MEVZUAT_ADI.get(yetki, "bilinmiyor"),
        ek=str(ham.get("annex")),
        sira=str(ham.get("entry")),
        metin_surumu=src.get("identifier"),
        alinti=src.get("verbatim"),
        konum=src.get("location"),
        dosya=src.get("file"),
        getiren_degisiklik=src.get("introduced_by"),
    )

    sub = ham.get("substance") or {}
    inci = _liste(sub.get("inci"))
    cas = _liste(sub.get("cas"))
    ec = _liste(sub.get("ec"))
    for c in sub.get("components") or []:
        inci += [x for x in _liste(c.get("inci")) if x not in inci]
        cas += [x for x in _liste(c.get("cas")) if x not in cas]
        ec += [x for x in _liste(c.get("ec")) if x not in ec]

    grup_id = None
    capraz: list[str] = []
    for r in ham.get("requirements") or []:
        if r.get("type") in ("group_total_max", "sum_of_ratios_max") and r.get("related_entries"):
            grup_id = f"{yetki}:" + "+".join(sorted(r["related_entries"]))
        for e in r.get("related_entries") or []:
            capraz.append(f"{ham.get('jurisdiction')}-{e}")
    for fn in ham.get("footnotes") or []:
        for e in fn.get("related_entries") or []:
            capraz.append(f"{ham.get('jurisdiction')}-{e}")
    for k in ("eu_counterpart", "tr_counterpart"):
        if ham.get(k):
            capraz.append(ham[k])
    for r in _liste(ham.get("related_rules")):
        capraz.append(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
    kendi = ham.get("rule_id")
    capraz = sorted({c for c in capraz if c and c != kendi})

    bilesen = Bilesen(
        ad=str(sub.get("name") or ""),
        inci=[str(x) for x in inci if x],
        cas=[str(x) for x in cas if x],
        ec=[str(x) for x in ec if x],
        grup_id=grup_id,
        grup_mu=sub.get("is_group"),
        nano_form=str(sub.get("form") or "").lower() == "nano",
        renk_indeksi=str(sub["colour_index"]) if sub.get("colour_index") else None,
        elle_eslesme=sub.get("matching") == "manual_review",
    )

    # --- limitler ---
    limitler: list[AltLimit] = []
    for lim in ham.get("limits") or []:
        deger = ondalik(lim.get("max_percent"))
        baz = BAZ_ESLEME.get(lim.get("basis")) if lim.get("basis") else None
        if deger is None and lim.get("source_text"):
            ayr = deger_ayristir(lim.get("source_text"))
            if ayr is not None and ayr.birim == "yuzde":
                deger = ayr.deger
                baz = baz or ayr.hesaplama_bazi
        sinirsiz = bool(lim.get("no_maximum"))
        if deger is None and not sinirsiz:
            nedenler.append(f"sınır değeri ayrıştırılamadı: {lim.get('source_text')!r}")
        if baz is None and not sinirsiz:
            nedenler.append(f"hesaplama bazı yok (limits.basis): {lim.get('source_text')!r}")
        uyg = _liste(lim.get("applies_to_all_of")) or _liste(lim.get("applies_to"))
        if "unmapped_scope" in uyg:
            nedenler.append(f"sınırın ürün kapsamı eşlenemedi: {lim.get('product_text')!r}")
        limitler.append(
            AltLimit(
                uygulanir=[str(u) for u in uyg if u],
                hepsi_birlikte=bool(lim.get("applies_to_all_of")),
                haric_tipler=_liste(lim.get("except_product_types")),
                limit_degeri=deger,
                limit_birimi="yuzde",
                hesaplama_bazi=baz or "bilinmiyor",
                esdeger_hedef=lim.get("equivalent_to"),
                urun_formu=lim.get("product_form"),
                alt_bent=lim.get("subpart"),
                urun_metni=lim.get("product_text"),
                kaynak_metin=lim.get("source_text"),
                sinirsiz=sinirsiz,
            )
        )

    scope = ham.get("scope") or {}
    if "unmapped_scope" in _liste(scope.get("product_types")):
        nedenler.append("kural kapsamı (scope.product_types) eşlenemedi")

    # --- yasak koşulları ---
    yasaklar: list[YasakKosulu] = []
    for t in _liste(scope.get("excluded_product_types")):
        yasaklar.append(YasakKosulu("urun_tipi", t, "scope.excluded_product_types"))
    if scope.get("product_form"):
        yasaklar.append(YasakKosulu("urun_formu_izinli", scope["product_form"], "scope.product_form"))
    for c in ham.get("conditions") or []:
        for g in _liste(c.get("excluded_user_groups")):
            yasaklar.append(
                YasakKosulu("yas_grubu", g, "conditions.excluded_user_groups",
                            istisna_tipler=_liste(c.get("exception_product_types")) or None,
                            madde_kapsami=_liste(c.get("applies_to_substances")) or None)
            )
        for t in _liste(c.get("excluded_product_types")):
            yasaklar.append(
                YasakKosulu("urun_tipi", t, "conditions.excluded_product_types",
                            madde_kapsami=_liste(c.get("applies_to_substances")) or None)
            )

    etiketler: list[Etiket] = []
    gereklilikler: list[Gereklilik] = []
    saflik_var = etiket_var = False
    for r in ham.get("requirements") or []:
        tip = r.get("type")
        gereklilikler.append(Gereklilik(tip, r))
        if r.get("needs_review"):
            nedenler.append(f"gereklilik elle kontrol bekliyor: {tip}")
        if tip == "ingredient_list_declaration":
            etiket_var = True
            etiketler.append(
                Etiket(
                    zorunlu_mu=True,
                    esik_durulanmayan=ondalik(r.get("leave_on_above_percent")),
                    esik_durulanan=ondalik(r.get("rinse_off_above_percent")),
                    metin=r.get("source_text"),
                    grup_adi=r.get("declared_as"),
                    alt_bentler=r.get("subparts"),
                )
            )
        elif tip == "label_warning":
            etiket_var = True
            etiketler.append(
                Etiket(
                    zorunlu_mu=True, esik_durulanmayan=None, esik_durulanan=None,
                    metin=r.get("text"), grup_adi=None, alt_bentler=r.get("subparts"),
                    esik=ondalik(r.get("above_percent")), urun_tipleri=r.get("product_types"),
                )
            )
        elif tip in SAFLIK_TIPLERI:
            saflik_var = True
        elif tip == "not_for_children_under_age":
            yasaklar.append(
                YasakKosulu("yas_alti", ondalik(r.get("value")), r.get("source_text"),
                            alt_bentler=r.get("subparts"),
                            istisna_tipler=_liste(r.get("except_product_types")) or None)
            )
        elif tip == "excluded_product_types":
            for t in _liste(r.get("product_types")):
                yasaklar.append(YasakKosulu("urun_tipi", t, r.get("source_text"), alt_bentler=r.get("subparts")))
            if r.get("body_area"):
                yasaklar.append(YasakKosulu("uygulama_bolgesi", r.get("body_area"), r.get("source_text"),
                                            alt_bentler=r.get("subparts")))
        elif tip == "no_inhalation_exposure":
            yasaklar.append(YasakKosulu("solunum", True, r.get("source_text"), alt_bentler=r.get("subparts")))
        elif tip == "no_aerosol_spray":
            yasaklar.append(YasakKosulu("aerosol", True, r.get("source_text"), alt_bentler=r.get("subparts")))

    struct = ham.get("structuring") or {}
    for k in ("limits", "other_conditions", "label_warnings", "footnotes", "scope"):
        if struct.get(k) in ("partial", "none"):
            nedenler.append(f"koşul serbest metin olarak kaldı (structuring.{k}={struct.get(k)})")
    if struct.get("unparsed"):
        nedenler.append("ayrıştırılamamış koşul metni var (structuring.unparsed)")
    if ham.get("unrepresentable_conditions"):
        nedenler.append("temsil edilemeyen koşul var (unrepresentable_conditions)")

    limit_degeri = limitler[0].limit_degeri if len(limitler) == 1 else None
    kisit = _kisit_tipi(ham, limitler, etiket_var, saflik_var)
    if kisit == "azami_konsantrasyon" and any(l.limit_degeri is None and not l.sinirsiz for l in limitler):
        kisit = "kosullu_izin"
        nedenler.append("azami konsantrasyon kuralı ama sınır değeri yok")

    dates = ham.get("dates") or {}
    yururluk = Yururluk(
        baslangic=dates.get("applies_from"),
        bitis=None,
        gecis=Gecis(dates.get("placing_prohibited_from"), dates.get("availability_prohibited_from")),
    )

    kapsam = Kapsam(
        urun_kategorisi=_liste(scope.get("product_types")),
        haric_urun_tipleri=_liste(scope.get("excluded_product_types")),
        urun_formu=scope.get("product_form"),
        tip_formlari=scope.get("product_type_forms"),
        uygulama_bolgesi=[],
        durulanan=None,
        hedef_yas_grubu=[],
        beyan_edilen_islev=[],
        nano=scope.get("nanomaterial_covered"),
        nano_dayanak=scope.get("nanomaterial_basis"),
        tuzlari_kapsar=scope.get("covers_salts"),
    )

    return KuralKaydi(
        kural_id=str(ham.get("rule_id")),
        yetki_alani=yetki,
        kaynak=kaynak,
        bilesen=bilesen,
        kisit_tip=kisit,
        limit_degeri=limit_degeri,
        limit_birimi="yuzde" if limitler else None,
        hesaplama_bazi=limitler[0].hesaplama_bazi if len(limitler) == 1 else None,
        karsilastirma="kucuk_esit",
        limitler=limitler,
        kapsam=kapsam,
        yasak_kosullari=yasaklar,
        yururluk=yururluk,
        etiketler=etiketler,
        gereklilikler=gereklilikler,
        capraz_atif=capraz,
        dogrulama_durumu=durum,
        guvenilmezlik_nedenleri=sorted(set(nedenler)),
        sema_gecerli=not ihlaller,
        ham_kayit=ham,
    )


def dosya_yukle(yol: Path) -> KuralKaydi:
    with open(yol, encoding="utf-8") as f:
        ham = json.load(f)
    return kayit_esle(ham, dosya=yol.as_posix(), klasor=yol.parent.name)
