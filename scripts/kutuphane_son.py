"""Zincirin SON adımı (kapanış turu, 2026-12-14): içe aktarma + zenginleştirmeden sonra kütüphaneye
zincirin dışında yazılmış alanları yeniden üretir. Böylece zincir baştan çalıştırıldığında önceki turların
düzeltmeleri kaybolmaz ve ikinci çalıştırma hiçbir dosyayı değiştirmez.

Sırasıyla:
  (K-35 kapsam tablosu kapanış turu G2.1'de zincirin içine, enrich_conditions.VERIFIED_TEXT_TARGETS ve
   scope_parser'a alındı; burada uygulanmaz.)
  1. scope.covers_salts  — başlık metninden (src/kozmetik/kurallar/tuzlar.py; KARARLAR K-34). Alan zaten
                           varsa (dipnot (17)'den enrich_conditions yazdı ya da korunan pilot) dokunulmaz.
  2. provenance          — {importer, version, generated} (şema v2.4, kapanış turu G4.1). importer notes'taki
                           "Otomatik aktarım (<betik>)" kalıbından, version schema x-version'dan; generated yalnız
                           içerik ya da sürüm değiştiyse bugünün tarihi. Korunan elle düzenlenmiş kayıtta
                           {"elle", null, null}; korunan dosyaya ekleme şema gereğidir ve deftere yazılır.
  3. verification        — src/kozmetik/kurallar/statu.py (KARARLAR K-31). `date` yalnız kayıt ya da statü
                           değiştiyse bugünün tarihi olur; aksi halde --onceki anlık görüntüdeki tarih korunur
                           (zincir günler arasında da idempotent kalır).

Metin düzeyinde yazar (kutuphane_yaz ile aynı yöntem, K-33): öteki baytlar aynen kalır.
Kullanım: py scripts/kutuphane_son.py --onceki <zincir öncesi rules kopyası> [--tarih YYYY-AA-GG]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK / "scripts"))

import kutuphane_yaz as KY  # noqa: E402
from pipeline_version import PIPELINE_VERSION  # noqa: E402
from rule_protection import Guard, protection_reason  # noqa: E402

RULES = KOK / "rules"


def _icerik(d: dict) -> dict:
    """Tarih kararlılığı için karşılaştırılan içerik: verification ve provenance hariç."""
    d = json.loads(json.dumps(d))
    d.pop("verification", None)
    d.pop("provenance", None)
    return d


PROV_RE = re.compile(rb',\r\n  "provenance": \{.*?\r\n  \}', re.S)
AUTO_RE = re.compile(r"Otomatik aktarım \(([\w]+\.py)")


def provenance_yaz(ham: bytes, prov: dict) -> bytes:
    """Üst düzey provenance nesnesini metin düzeyinde yazar (varsa yerine; yoksa verification'dan önce)."""
    blok = b',\r\n  "provenance": ' + KY._blok(prov)
    m = PROV_RE.search(ham)
    if m:
        return ham[:m.start()] + blok + ham[m.end():]
    i = ham.find(KY.VBAS)
    if i >= 0:
        return ham[:i] + blok + ham[i:]
    kuyruk = KY._kuyruk(ham)
    return ham[:-len(kuyruk)] + blok + kuyruk


def provenance_hesapla(d: dict, e: dict | None, tarih: str) -> dict:
    m = AUTO_RE.match(d.get("notes") or "")
    if not m or protection_reason(d):
        return {"importer": "elle", "version": None, "generated": None}
    onceki = (e or {}).get("provenance") or {}
    gen = tarih
    if onceki.get("version") == PIPELINE_VERSION and onceki.get("importer") == m.group(1) and onceki.get("generated") \
            and e is not None and _icerik(e) == _icerik(d):
        gen = onceki["generated"]
    return {"importer": m.group(1), "version": PIPELINE_VERSION, "generated": gen}


def _v_ozu(v: dict | None) -> dict | None:
    if v is None:
        return None
    return {k: x for k, x in v.items() if k != "date"}


def calistir(onceki: Path | None, tarih: str) -> dict:
    from kozmetik.kurallar.statu import statu_hesapla
    from kozmetik.kurallar.tuzlar import covers_salts, hedefte_mi

    yollar = {json.loads(p.read_bytes())["rule_id"]: p for p in sorted(RULES.glob("*/*.json"))}
    eski = {}
    if onceki and onceki.exists():
        for p in onceki.glob("*/*.json"):
            d = json.loads(p.read_bytes())
            eski[d["rule_id"]] = d
    guard = Guard("kutuphane_son.py")
    sayac = {"covers_salts_yazilan": 0, "verification_degisen": 0, "tarih_korunan": 0}
    yeni_ham: dict[str, bytes] = {}
    for rid, p in yollar.items():
        ham = p.read_bytes()
        d = json.loads(ham)
        if "covers_salts" not in d["scope"] and hedefte_mi(d["substance"].get("name") or ""):
            v, _ = covers_salts(d["substance"].get("name") or "")
            ham = KY.covers_salts_yaz(ham, v)
            sayac["covers_salts_yazilan"] += 1
        d = json.loads(ham)
        prov = provenance_hesapla(d, eski.get(rid), tarih)
        if d.get("provenance") != prov:
            if "provenance" not in d and protection_reason(d):
                # korunan dosyaya sema geregi ekleme (v2.4): deftere
                guard.added.append({"date": tarih, "rule_id": rid, "file": p.relative_to(KOK).as_posix(),
                                    "path": "provenance", "value": prov, "schema_version": "v2.4",
                                    "script": "kutuphane_son.py", "protection": protection_reason(d)})
            ham = provenance_yaz(ham, prov)
        yeni_ham[rid] = ham

    if guard.added:
        guard.finish()
    kayitlar = {rid: json.loads(h) for rid, h in yeni_ham.items()}
    statuler = statu_hesapla(kayitlar, tarih)
    for rid, ham in yeni_ham.items():
        v = statuler[rid]
        e = eski.get(rid)
        if e is not None and e.get("verification") and _v_ozu(e["verification"]) == _v_ozu(v) \
                and _icerik(e) == _icerik(kayitlar[rid]):
            v = dict(v, date=e["verification"]["date"])
            sayac["tarih_korunan"] += 1
        ham = KY.verification_yaz(ham, v)
        if ham != yollar[rid].read_bytes():
            yollar[rid].write_bytes(ham)
            sayac["verification_degisen"] += 1
    return sayac


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--onceki", type=Path, default=None)
    ap.add_argument("--tarih", default=date.today().isoformat())
    a = ap.parse_args(argv)
    s = calistir(a.onceki, a.tarih)
    print(f"kutuphane_son: covers_salts yazılan {s['covers_salts_yazilan']}, dosyası değişen "
          f"{s['verification_degisen']}, tarihi korunan {s['tarih_korunan']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
