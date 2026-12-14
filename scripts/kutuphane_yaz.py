"""Kural kütüphanesine İZİN VERİLEN alanları yazar (ADIMLAR.md, düzeltme turu).

Bu betik İP1 hattının parçasıdır; uygunluk motoru (src/kozmetik) kütüphaneye yazmaz.
Her çalıştırma:
  1. rules/ klasörünün tamamını rules_yedek_<tarih>_<etiket>/ altına kopyalar,
  2. yalnız izin verilen alanı METİN DÜZEYİNDE ekler/değiştirir (öteki baytlar aynen kalır),
  3. scripts/kutuphane_kanit.py ile yedek ↔ yeni karşılaştırmasını yapar ve raporlar.

Kullanım:
  py scripts/kutuphane_yaz.py verification [--tarih 2026-12-11]
  py scripts/kutuphane_yaz.py covers_salts
  py scripts/kutuphane_yaz.py scope
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "scripts"))

RULES = KOK / "rules"
VBAS = b',\r\n  "verification": '


def yedekle(etiket: str, tarih: str) -> Path:
    hedef = KOK / f"rules_yedek_{tarih}_{etiket}"
    if hedef.exists():
        raise SystemExit(f"Yedek zaten var: {hedef} (üzerine yazılmaz)")
    shutil.copytree(RULES, hedef)
    return hedef


def _blok(nesne: dict) -> bytes:
    """2 boşluk girintili, CRLF; üst düzey anahtar değeri olarak."""
    metin = json.dumps(nesne, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    return metin.replace("\n", "\r\n").encode("utf-8")


def _kuyruk(ham: bytes) -> bytes:
    """Dosyanın özgün sonu: '\\r\\n}\\r\\n' ya da (elle düzenlenmiş 13 dosyada) '\\r\\n}'. Korunur."""
    j = ham.rstrip(b"\r\n").rfind(b"\r\n}")
    if j < 0 or ham[j:].strip(b"\r\n") != b"}":
        raise ValueError("beklenmeyen dosya sonu")
    return ham[j:]


def verification_yaz(ham: bytes, v: dict) -> bytes:
    """verification her zaman SON üst düzey anahtardır; varsa yerine konur, yoksa eklenir."""
    kuyruk = _kuyruk(ham)
    i = ham.find(VBAS)
    if i >= 0:
        # kapanis turu: verification'dan SONRA baska anahtar varsa kesilip kaybolmasin (EU-V-56 footnotes[] olayi)
        eski = json.loads(ham)
        if list(eski)[-1] != "verification":
            raise ValueError(f"verification son anahtar degil ({list(eski)[-1]} ondan sonra); metin duzeyinde yazilmaz")
    govde = ham[:i] if i >= 0 else ham[:-len(kuyruk)]
    return govde + VBAS + _blok(v) + kuyruk


def verification_kaldir(ham: bytes) -> bytes:
    """Kanıt için: eklenen bloğu çıkarınca özgün bayt dizisi elde edilmeli."""
    i = ham.find(VBAS)
    return ham if i < 0 else ham[:i] + _kuyruk(ham)


def adim_verification(tarih: str) -> list[str]:
    from kozmetik.kurallar.statu import kayitlari_oku, statu_hesapla
    kayit = kayitlari_oku(RULES)
    statuler = statu_hesapla({rid: d for rid, (_, d) in kayit.items()}, tarih)
    degisen = []
    for rid, (p, _) in kayit.items():
        eski = p.read_bytes()
        yeni = verification_yaz(eski, statuler[rid])
        if yeni != eski:
            p.write_bytes(yeni)
            degisen.append(rid)
    return degisen


# --------------------------------------------------------------------------- ADIM 2
# 2b: kaynak metni kütüphane ürün tipi sözlüğüyle BİREBİR ifade edilebilen unmapped_scope kayıtları.
# Her satır: (rule_id, alt bent | None=scope, beklenen kaynak metin, yeni kapsam alanları)
KAPSAM_DUZELTME = [
    ("EU-III-99", "c", "Self-tanning products for the face",
     {"applies_to_all_of": ["self_tanning_products", "face_products"]}),
    ("TR-III-99", "c", "Otobronzan yüz ürünleri",
     {"applies_to_all_of": ["self_tanning_products", "face_products"]}),
    ("EU-III-70", "h", "Skin and hair rinse-off products",
     {"applies_to": "rinse_off_products", "except_product_types": ["oral_products"]}),
    ("EU-III-75", "b", "Rinse-off skin and hair products (except shower gel/bath products)",
     {"applies_to": "rinse_off_products", "except_product_types": ["oral_products", "bath_shower_products"]}),
    ("EU-III-59", None, "(a) Powdery products intended to be used for children under 3 years of age (b) Other products",
     {"product_types": ["all"]}),
    ("TR-III-59", None, "(a) 3 yaş altı çocuklar için hazırlanan toz ürünler (b) Diğer ürünler",
     {"product_types": ["all"]}),
]
UNPARSED_UNMAPPED = "limits: alt bent urun tipi eslestirilemedi (applies_to=unmapped_scope)"


def _kanonik(d: dict) -> bytes:
    return (json.dumps(d, ensure_ascii=False, indent=2) + "\n").replace("\n", "\r\n").encode("utf-8")


def covers_salts_yaz(ham: bytes, deger: bool | None) -> bytes:
    """scope nesnesinin ilk anahtarı olarak ekler (metin düzeyinde; öteki baytlar aynen)."""
    i = ham.find(b'"scope": {')
    if i < 0:
        raise ValueError("scope bulunamadı")
    j = i + len(b'"scope": {')
    if ham[j:j + 2] != b"\r\n":
        raise ValueError("scope biçimi beklenmedik")
    k = j + 2
    girinti = ham[k:len(ham) - len(ham[k:].lstrip(b" "))]
    v = b"null" if deger is None else (b"true" if deger else b"false")
    return ham[:j] + b"\r\n" + girinti + b'"covers_salts": ' + v + b"," + ham[j:]


def kapsam_duzelt(d: dict) -> list[str]:
    """KAPSAM_DUZELTME tablosunu uygular; kaynak metin birebir değilse uygulamaz. Değişiklik notları döner."""
    notlar = []
    for rid, bent, metin, yeni in KAPSAM_DUZELTME:
        if d["rule_id"] != rid:
            continue
        if bent is None:
            ham_metin = (d.get("raw_columns") or {}).get("product_type_body_parts", "")
            if ham_metin.strip() != metin or "unmapped_scope" not in d["scope"].get("product_types", []):
                notlar.append(f"{rid}: kaynak metin uyuşmadı, uygulanmadı")
                continue
            d["scope"]["product_types"] = yeni["product_types"]
            notlar.append(f"{rid}: scope.product_types unmapped_scope -> {yeni['product_types']} ('{metin}')")
            continue
        for i, lim in enumerate(d.get("limits") or []):
            if lim.get("subpart") == bent and lim.get("applies_to") == "unmapped_scope":
                if lim.get("product_text") != metin:
                    notlar.append(f"{rid} ({bent}): kaynak metin uyuşmadı, uygulanmadı")
                    break
                yeni_lim = {}
                for k, v in lim.items():
                    if k == "applies_to":
                        yeni_lim.update(yeni)
                    else:
                        yeni_lim[k] = v
                d["limits"][i] = yeni_lim
                notlar.append(f"{rid} ({bent}): limits.applies_to unmapped_scope -> {yeni} ('{metin}')")
        # yalnız unmapped_scope'tan kaynaklanan yapılandırma işaretleri: başka eşlenmemiş bent kalmadıysa
        kalan = [l for l in d.get("limits") or [] if l.get("applies_to") == "unmapped_scope"]
        st = d.get("structuring") or {}
        if not kalan and st.get("unparsed") == [UNPARSED_UNMAPPED] and st.get("limits") == "partial":
            st.pop("unparsed")
            st["limits"] = "complete"
            notlar.append(f"{rid}: structuring.limits partial -> complete, unparsed (yalnız unmapped_scope notu) kaldırıldı")
    return notlar


def adim_tuz_kapsam(tarih: str) -> tuple[list[str], dict]:
    from kozmetik.kurallar.statu import statu_hesapla
    from kozmetik.kurallar.tuzlar import covers_salts, hedefte_mi
    yollar = {}
    for p in sorted(RULES.glob("*/*.json")):
        yollar[json.loads(p.read_bytes())["rule_id"]] = p
    sayac = {"true": 0, "false": 0, "null": 0, "mevcut_dokunulmadi": 0}
    notlar: list[str] = []
    yeni_ham: dict[str, bytes] = {}
    for rid, p in yollar.items():
        ham = p.read_bytes()
        d = json.loads(ham)
        if "covers_salts" in d["scope"]:
            sayac["mevcut_dokunulmadi"] += 1
        elif hedefte_mi(d["substance"].get("name") or ""):
            v, _ = covers_salts(d["substance"].get("name") or "")
            sayac["null" if v is None else ("true" if v else "false")] += 1
            ham = covers_salts_yaz(ham, v)
        if any(r == rid for r, *_ in KAPSAM_DUZELTME):
            d2 = json.loads(ham)
            v_blok = d2.pop("verification", None)
            if _kanonik(d2) != verification_kaldir(ham):
                raise SystemExit(f"{rid} kanonik değil; metin düzeyinde güvenli düzenlenemez")
            n = kapsam_duzelt(d2)
            notlar += n
            if v_blok is not None:
                ham = verification_yaz(_kanonik(d2), v_blok)
            else:
                ham = _kanonik(d2)
        yeni_ham[rid] = ham
    statuler = statu_hesapla({rid: json.loads(h) for rid, h in yeni_ham.items()}, tarih)
    degisen = []
    for rid, ham in yeni_ham.items():
        ham = verification_yaz(ham, statuler[rid])
        if ham != yollar[rid].read_bytes():
            yollar[rid].write_bytes(ham)
            degisen.append(rid)
    return degisen, {"covers_salts": sayac, "kapsam_notlari": notlar}


# --------------------------------------------------------------------------- ADIM 3
# III-15a (K/Na hidroksit): kaynak f sütunu "(a) Nail cuticle solvent (b) Hair straightener (c) pH adjuster for
# depilatories (d) Other uses as pH adjuster". (d) her ürün tipinde pH ayarlayıcı kullanımı kapsar -> scope 'all'.
# AB g sütunu "(a) 5 % ( 4 ) 2 % ( 4 ) 4,5 % ( 4 )" yapılandırılmamıştı (structuring.limits=none); (b)(i)/(ii)
# etiketleri AB metninde kayıp, sıra ve i sütunu ("General use Professional use") ile TR metni
# ("(b) (i) % 2 (b) (ii) % 4,5", "(b) (i) Genel Kullanım (b) (ii) Profesyonel Kullanım") aynı yapıyı verir.
III15A_AB_SINIRLAR = [
    {"applies_to": "nail_products", "max_percent": 5.0, "basis": "as_equivalent",
     "concentration_in": "ready_for_use_preparation", "subpart": "a", "product_text": "Nail cuticle solvent",
     "source_text": "5 % ( 4 )", "equivalent_to": "sodium hydroxide"},
    {"applies_to": "hair_products", "max_percent": 2.0, "basis": "as_equivalent",
     "concentration_in": "ready_for_use_preparation", "subpart": "b(i)", "product_text": "Hair straightener",
     "source_text": "2 % ( 4 )", "equivalent_to": "sodium hydroxide"},
    {"applies_to": "hair_products", "max_percent": 4.5, "basis": "as_equivalent",
     "concentration_in": "ready_for_use_preparation", "subpart": "b(ii)", "product_text": "Hair straightener",
     "source_text": "4,5 % ( 4 )", "equivalent_to": "sodium hydroxide"},
]


def adim_iii15a(tarih: str) -> tuple[list[str], list[str]]:
    from kozmetik.kurallar.statu import statu_hesapla
    notlar = []
    for rid, klasor in (("EU-III-15a", "eu"), ("TR-III-15a", "tr")):
        p = RULES / klasor / f"{rid}.json"
        ham = p.read_bytes()
        d = json.loads(ham)
        v = d.pop("verification", None)
        if _kanonik(d) != verification_kaldir(ham):
            raise SystemExit(f"{rid} kanonik değil")
        f = (d.get("raw_columns") or {}).get("product_type_body_parts", "")
        if "Other uses as pH adjuster" not in f and "Diğer pH ayarlayıcısı olarak kullanımlar" not in f:
            raise SystemExit(f"{rid}: kaynak f sütunu beklenen bendi içermiyor")
        d["scope"]["product_types"] = ["all"]
        notlar.append(f"{rid}: scope.product_types {['nail_products', 'hair_products']} -> ['all'] "
                      f"(f sütunu (d): '{'Other uses as pH adjuster' if rid.startswith('EU') else 'Diğer pH ayarlayıcısı olarak kullanımlar'}')")
        if rid == "EU-III-15a":
            g = d["raw_columns"]["max_concentration"]
            if g.strip() != "(a) 5 % ( 4 ) 2 % ( 4 ) 4,5 % ( 4 )" or d.get("limits"):
                raise SystemExit("EU-III-15a g sütunu beklenen metin değil ya da limits zaten dolu")
            yeni = {}
            for k_, v_ in d.items():
                yeni[k_] = v_
                if k_ == "raw_columns":
                    yeni["limits"] = III15A_AB_SINIRLAR
            d = yeni
            st = d["structuring"]
            st["limits"] = "complete"
            st["unparsed"] = [u for u in st.get("unparsed", []) if not u.startswith("g: ")]
            notlar.append("EU-III-15a: limits (a) %5, (b)(i) %2, (b)(ii) %4,5 (NaOH olarak) g sütunundan eklendi; "
                          "structuring.limits none -> complete; unparsed'tan 'g: ...' notu kaldırıldı (dipnot (4) notu kaldı)")
        ham = _kanonik(d)
        p.write_bytes(verification_yaz(ham, v) if v else ham)
    # statüler yeniden
    from kozmetik.kurallar.statu import kayitlari_oku
    kayit = kayitlari_oku(RULES)
    statuler = statu_hesapla({r: d for r, (_, d) in kayit.items()}, tarih)
    degisen = []
    for rid, (p, _) in kayit.items():
        eski = p.read_bytes()
        yeni_ham = verification_yaz(eski, statuler[rid])
        if yeni_ham != eski:
            p.write_bytes(yeni_ham)
            degisen.append(rid)
    return degisen, notlar


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("adim", choices=["verification", "tuz_kapsam", "iii15a"])
    ap.add_argument("--tarih", default=date.today().isoformat())
    ap.add_argument("--etiket", default=None)
    a = ap.parse_args()
    etiket = a.etiket or a.adim
    yedek = yedekle(etiket, a.tarih)
    import kutuphane_kanit
    if a.adim == "verification":
        degisen = adim_verification(a.tarih)
        print(f"yedek: {yedek.name}; yazılan kayıt: {len(degisen)}")
        return kutuphane_kanit.main(["--yedek", str(yedek), "--izin", "verification",
                                     "--rapor", "rapor/verification_ekleme_dogrulama.md"])
    if a.adim == "iii15a":
        degisen, notlar = adim_iii15a(a.tarih)
        print(f"yedek: {yedek.name}; statüsü değişen kayıt: {len(degisen)}")
        print("\n".join(notlar))
        (KOK / "rapor" / "asama3_yazma_ozeti.json").write_text(
            json.dumps({"notlar": notlar, "statusu_degisen": degisen}, ensure_ascii=False, indent=1), encoding="utf-8")
        return kutuphane_kanit.main(["--yedek", str(yedek), "--izin", "verification",
                                     "--izin", "kayit:EU-III-15a", "--izin", "kayit:TR-III-15a",
                                     "--rapor", "rapor/asama3_yazma_dogrulama.md"])
    degisen, ozet = adim_tuz_kapsam(a.tarih)
    print(f"yedek: {yedek.name}; yazılan kayıt: {len(degisen)}")
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    (KOK / "rapor" / "asama2_yazma_ozeti.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
    return kutuphane_kanit.main(["--yedek", str(yedek), "--izin", "verification", "--izin", "scope.covers_salts",
                                 "--izin", "scope.product_types", "--izin", "limits.applies_to",
                                 "--izin", "structuring.unmapped",
                                 "--rapor", "rapor/asama2_yazma_dogrulama.md"])


if __name__ == "__main__":
    raise SystemExit(main())
