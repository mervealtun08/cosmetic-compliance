"""Doğrulama statüsü (verification) ölçütleri — YALNIZ HESAPLAR, dosyaya yazmaz.

Başvuru formu s.12: "Aday kurallar, kaynak mevzuatla ve otomatik alan/tutarlılık
kontrolleriyle karşılaştırılacak". `otomatik_dogrulandi` için beş ölçütün HEPSİ
sağlanmalı (ADIMLAR.md 1b):

  1. sema              kayıt schema/rule.schema.json'a karşı geçerli
  2. kaynak            source.file / identifier / location dolu, location kaydın ek-sıra
                       numarasını içeriyor ve rule_id = <EU|TR>-<annex>-<entry>
  3. kisit_tipi        sınır değeri olan kuralda değer + operatör + birim belli:
                       - limits[]: değer = max_percent, operatör = "≤" ve birim = % alan
                         adının kendisinde tanımlı (şema: "max_percent"); ayrıca basis dolu olmalı
                       - requirements[] içinde value olan her öğede operator dolu; unit dolu
                         (boyutsuz büyüklükler hariç: pH, atom oranı, oranlar toplamı)
                       - Ek II yasak kaydında sınır beklenmez -> kendiliğinden sağlanır
  4. kapsam            unmapped_scope yok (scope ve limits), structuring.unparsed boş,
                       structuring.* partial/none değil, unrepresentable_conditions yok,
                       needs_review işaretli gereklilik yok
  5. ab_tr_tutarlilik  AB–TR karşılaştırmasında çelişki bayrağı yok:
                       - karşılık kayıtla CAS kümesi farklı değil
                       - scripts/check_symmetry.py yapılandırma asimetrisi 'gercek_fark'
                         (açıklanmış gerçek mevzuat farkı) DIŞINDA bir türde değil
                         (tr_kaynak_kusuru / elle / açıklanmamış = çelişki)

`uzman_onayli` bu modülde ASLA atanmaz; `by` daima None.
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

from kozmetik.dsl.validate import dogrula
from kozmetik.yollar import KOK

OLCUTLER = ("sema", "kaynak", "kisit_tipi", "kapsam", "ab_tr_tutarlilik")
BOYUTSUZ = {"ph_max", "ph_min", "ph_range", "atom_ratio_range", "sum_of_ratios_max"}
STRUCTURING_ALANLARI = ("limits", "other_conditions", "label_warnings", "footnotes", "scope")
SIMETRI_ALANLARI = ("limits", "other_conditions", "label_warnings", "scope")


def _simetri_bilinen() -> dict[str, tuple[str, str]]:
    """scripts/check_symmetry.py KNOWN sözlüğü (tek doğruluk kaynağı; kopyalanmaz)."""
    yol = KOK / "scripts" / "check_symmetry.py"
    spec = importlib.util.spec_from_file_location("_check_symmetry", yol)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return dict(mod.KNOWN)


def ab_tr_bayraklari(kayitlar: dict[str, dict]) -> dict[str, list[str]]:
    """rule_id -> çelişki açıklamaları (çift kayıtların ikisine de yazılır)."""
    bilinen = _simetri_bilinen()
    bayrak: dict[str, list[str]] = {}
    for rid, ab in kayitlar.items():
        if not rid.startswith("EU-"):
            continue
        tid = "TR-" + rid[3:]
        tr = kayitlar.get(tid)
        if tr is None:
            continue
        sira = rid[3:]
        notlar = []
        ca, ct = set(ab["substance"].get("cas") or []), set(tr["substance"].get("cas") or [])
        if ca and ct and ca != ct:
            notlar.append(f"AB–TR CAS farkı ({sorted(ca)} / {sorted(ct)})")
        sa, st = ab.get("structuring") or {}, tr.get("structuring") or {}
        fark = [k for k in SIMETRI_ALANLARI if sa.get(k) != st.get(k)
                and (sa.get(k) in ("complete", "partial", "none") or st.get(k) in ("complete", "partial", "none"))]
        if fark:
            tur, neden = bilinen.get(sira, ("aciklanmamis", "-"))
            if tur != "gercek_fark":
                notlar.append(f"AB–TR yapılandırma asimetrisi ({', '.join(fark)}; {tur}: {neden[:120]})")
        if notlar:
            bayrak.setdefault(rid, []).extend(notlar)
            bayrak.setdefault(tid, []).extend(notlar)
    return bayrak


def olcut_kontrol(d: dict[str, Any], ab_tr: dict[str, list[str]]) -> tuple[list[str], list[str]]:
    gecen: list[str] = []
    kalan: list[str] = []
    ham = {k: v for k, v in d.items() if k != "verification"}

    # 1 şema (verification alanı ayrıca şemada tanımlı; ölçüt kaydın kendi alanlarına bakar)
    ihlal = dogrula(d)
    (kalan.append(f"sema: {len(ihlal)} ihlal ({ihlal[0].yol}: {ihlal[0].mesaj[:80]})") if ihlal
     else gecen.append("sema"))

    # 2 kaynak
    s = ham.get("source") or {}
    loc = s.get("location") or ""
    onek = "EU" if ham.get("jurisdiction") == "EU" else "TR"
    sorun = [a for a in ("file", "identifier", "location") if not s.get(a)]
    if str(ham.get("entry")) not in re.findall(r"\d+[a-z]?", loc):
        sorun.append("location ek-sıra numarasına çözülmüyor")
    if ham.get("rule_id") != f"{onek}-{ham.get('annex')}-{ham.get('entry')}":
        sorun.append("rule_id ek/sıra ile uyuşmuyor")
    (kalan.append("kaynak: " + "; ".join(sorun)) if sorun else gecen.append("kaynak"))

    # 3 kısıt tipi
    sorun = []
    for i, lim in enumerate(ham.get("limits") or []):
        if lim.get("no_maximum"):
            continue  # v2.1: bentte sayısal sınır yok (kaynakta değer yok); değer/baz beklenmez
        if lim.get("max_percent") is None:
            sorun.append(f"limits[{i}] değer (max_percent) yok")
        if not lim.get("basis"):
            sorun.append(f"limits[{i}] hesaplama bazı (basis) yok")
    for i, r in enumerate(ham.get("requirements") or []):
        if r.get("value") is None:
            continue
        if not r.get("operator"):
            sorun.append(f"requirements[{i}] ({r.get('type')}) operator yok")
        if not r.get("unit") and r.get("type") not in BOYUTSUZ:
            sorun.append(f"requirements[{i}] ({r.get('type')}) unit yok")
    (kalan.append("kisit_tipi: " + "; ".join(sorun)) if sorun else gecen.append("kisit_tipi"))

    # 4 kapsam / serbest metin
    sorun = []
    sc = ham.get("scope") or {}
    if "unmapped_scope" in (sc.get("product_types") or []):
        sorun.append("scope.product_types unmapped_scope")
    for i, lim in enumerate(ham.get("limits") or []):
        hedef = [lim.get("applies_to")] + list(lim.get("applies_to_all_of") or [])
        if "unmapped_scope" in hedef:
            sorun.append(f"limits[{i}].applies_to unmapped_scope")
    st = ham.get("structuring") or {}
    for k in STRUCTURING_ALANLARI:
        if st.get(k) in ("partial", "none"):
            sorun.append(f"structuring.{k}={st.get(k)}")
    if st.get("unparsed"):
        sorun.append(f"structuring.unparsed ({len(st['unparsed'])} metin)")
    if ham.get("unrepresentable_conditions"):
        sorun.append("unrepresentable_conditions dolu")
    if any(r.get("needs_review") for r in ham.get("requirements") or []):
        sorun.append("requirements needs_review")
    if (sc.get("covers_salts", False) is None):
        sorun.append("scope.covers_salts belirlenemedi (null)")
    (kalan.append("kapsam: " + "; ".join(sorun)) if sorun else gecen.append("kapsam"))

    # 5 AB–TR
    b = ab_tr.get(ham.get("rule_id"), [])
    (kalan.append("ab_tr_tutarlilik: " + "; ".join(b)) if b else gecen.append("ab_tr_tutarlilik"))
    return gecen, kalan


def statu_hesapla(kayitlar: dict[str, dict], tarih: str) -> dict[str, dict]:
    """rule_id -> verification nesnesi. Mevcut 'uzman_onayli' statüsü (insan verdiyse) korunur."""
    ab_tr = ab_tr_bayraklari(kayitlar)
    out = {}
    for rid, d in kayitlar.items():
        onceki = d.get("verification") or {}
        gecen, kalan = olcut_kontrol(d, ab_tr)
        if onceki.get("status") == "uzman_onayli":
            out[rid] = onceki          # insan onayı bu modülde değiştirilmez
            continue
        out[rid] = {
            "status": "otomatik_dogrulandi" if not kalan else "taslak",
            "checks": gecen,
            "failed_checks": kalan,
            "date": tarih,
            "by": None,
        }
    return out


def kayitlari_oku(klasor: Path) -> dict[str, tuple[Path, dict]]:
    out = {}
    for p in sorted(klasor.glob("*/*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[d["rule_id"]] = (p, d)
    return out
