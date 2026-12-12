"""Atıf doğrulama döngüsü (zorunlu).

1. Üretilen metinden mevzuat atıflarını çıkar: "AB Ek V s.29", "Ek III sıra 45",
   "Annex VI No 4", "Madde 22(1)(f)" ...
2. Her atfı kural kütüphanesindeki gerçek kayıtla karşılaştır: kayıt var mı, aynı
   cümledeki yüzde değerleri o kaydın sınırları / karar paketindeki C değerleri /
   eşikleriyle uyuşuyor mu?
3. Uyuşuyorsa dogrulandi, uyuşmuyorsa dogrulanamadi.
Doğrulanamayan ifade uygunluk kararı olarak sunulmaz (arayüzde işaretlenir); metnin
tamamı doğrulanamazsa çağıran şablon açıklamaya düşer.
"""
from __future__ import annotations

import re
from decimal import Decimal

from kozmetik.aciklama import Atif
from kozmetik.dsl.ayristir import ondalik

EK_RE = re.compile(
    r"(?:(?P<y>AB|EU|TR)\s+)?(?:Ek|Annex)\s+(?P<ek>VI|IV|V|III|II)\b"
    r"(?:\s*[,/]?\s*(?:s\.|sıra(?:\s+no)?\.?|sira|no\.?|No\.?|sıra numarası|madde|entry|reference number)\s*(?P<sira>\d+[a-z]?))?",
    re.I,
)
MADDE_RE = re.compile(r"\bMadde\s+(?P<no>\d+)(?P<alt>(?:\(\d+\))?(?:\([a-z]\))?)", re.I)
YUZDE_RE = re.compile(r"%\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*%")
CUMLE_RE = re.compile(r"(?<=[.!?\n])\s+")

# Motorun kodda uyguladığı genel hükümler (kural kaydı değil) — atıf olarak geçerli
BILINEN_MADDELER = {"5", "14", "16", "17", "19", "20", "22"}


def _degerler(cumle: str) -> list[Decimal]:
    out = []
    for a, b in YUZDE_RE.findall(cumle):
        d = ondalik(a or b)
        if d is not None:
            out.append(d)
    return out


def _yakın(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= max(Decimal("0.000001"), abs(b) * Decimal("0.0005"))


def _gecerli_degerler(kural, paket: dict | None, yetki: str | None) -> list[Decimal]:
    out: list[Decimal] = []
    for lim in kural.limitler:
        if lim.limit_degeri is not None:
            out.append(lim.limit_degeri)
    for g in kural.gereklilikler:
        for anahtar in ("value", "value_max", "leave_on_above_percent", "rinse_off_above_percent", "above_percent"):
            if g.ham.get(anahtar) is not None:
                d = ondalik(g.ham[anahtar])
                if d is not None:
                    out.append(d)
    if paket:
        for t in paket.get("tetiklenen_kurallar", []):
            if t["kural_id"] == kural.kural_id or (
                    t["mevzuat_atfi"]["ek"] == kural.ek and t["mevzuat_atfi"]["sira"] == kural.sira):
                for anahtar in ("C_min", "C_max", "sinir"):
                    if t.get(anahtar) is not None:
                        out.append(Decimal(str(t[anahtar])))
        for e in paket.get("etiket_yukumlulukleri", []):
            if kural.kural_id in (e.get("kural_id") or ""):
                for anahtar in ("C", "esik"):
                    if e.get(anahtar) is not None:
                        out.append(Decimal(str(e[anahtar])))
    return out


def _madde_atiflari(paket: dict | None) -> dict[str, set[tuple[str, str]]]:
    """Paketteki her INCI için motorun ilişkilendirdiği (ek, sıra) çiftleri."""
    out: dict[str, set[tuple[str, str]]] = {}
    if not paket:
        return out
    for t in paket.get("tetiklenen_kurallar", []):
        for inci in (t.get("inci") or "").split(", "):
            if inci:
                out.setdefault(inci.casefold(), set()).add((t["mevzuat_atfi"]["ek"], t["mevzuat_atfi"]["sira"]))
    for e in paket.get("etiket_yukumlulukleri", []):
        for kid in (e.get("kural_id") or "").split(", "):
            parca = kid.split("-")
            if len(parca) == 3:
                for inci in (e.get("inci") or "").split(", "):
                    out.setdefault(inci.casefold(), set()).add((parca[1], parca[2]))
    return out


def dogrula(metin: str, kutuphane, paket: dict | None = None) -> list[Atif]:
    atiflar: list[Atif] = []
    varsayilan_yetki = None
    if paket and len(paket.get("yetki_alani_sonuclari") or {}) == 1:
        varsayilan_yetki = next(iter(paket["yetki_alani_sonuclari"]))
    madde_atif = _madde_atiflari(paket)
    for cumle in [c.strip() for c in CUMLE_RE.split(metin) if c.strip()]:
        degerler = _degerler(cumle)
        cumle_k = cumle.casefold()
        anilan = [i for i in madde_atif if i and i in cumle_k]
        for m in EK_RE.finditer(cumle):
            y_ham = (m.group("y") or "").upper()
            yetki = {"EU": "AB", "AB": "AB", "TR": "TR"}.get(y_ham) or varsayilan_yetki
            ek, sira = m.group("ek").upper(), m.group("sira")
            ifade = m.group(0).strip()
            if not sira:
                atiflar.append(Atif(ifade, yetki, ek, None, [str(d) for d in degerler], "dogrulanamadi",
                                    "sıra numarası olmayan ek atfı doğrulanamaz", cumle))
                continue
            adaylar = [kutuphane[y].ek_sira(ek, sira) for y in ([yetki] if yetki else ["AB", "TR"])]
            adaylar = [k for k in adaylar if k]
            if not adaylar:
                atiflar.append(Atif(ifade, yetki, ek, sira, [str(d) for d in degerler], "dogrulanamadi",
                                    f"kütüphanede Ek {ek} s.{sira} kaydı yok", cumle))
                continue
            gecerli = [v for k in adaylar for v in _gecerli_degerler(k, paket, yetki)]
            uymayan = [d for d in degerler if not any(_yakın(d, g) for g in gecerli)]
            ilgisiz = anilan and not any((ek, sira) in madde_atif[i] for i in anilan)
            if ilgisiz:
                atiflar.append(Atif(ifade, yetki, ek, sira, [str(d) for d in degerler], "dogrulanamadi",
                                    f"Ek {ek} s.{sira} kaydı cümlede anılan madde(ler) ({', '.join(anilan)}) için "
                                    f"motorun uyguladığı kayıtlardan biri değil", cumle))
            elif uymayan:
                atiflar.append(Atif(ifade, yetki, ek, sira, [str(d) for d in degerler], "dogrulanamadi",
                                    f"değer(ler) {', '.join(str(u) for u in uymayan)} kaydın sınırları / paket "
                                    f"değerleriyle uyuşmuyor", cumle))
            else:
                atiflar.append(Atif(ifade, yetki, ek, sira, [str(d) for d in degerler], "dogrulandi",
                                    f"{adaylar[0].kural_id} kaydıyla uyuşuyor", cumle))
        for m in MADDE_RE.finditer(cumle):
            no = m.group("no")
            durum = "dogrulandi" if no in BILINEN_MADDELER else "dogrulanamadi"
            atiflar.append(Atif(m.group(0), None, None, None, [], durum,
                                "motorun uyguladığı genel hüküm" if durum == "dogrulandi"
                                else f"Madde {no} motorun dayandığı hükümler arasında değil", cumle))
    return atiflar
