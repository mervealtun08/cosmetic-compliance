"""İP4 — Açıklama katmanı.

Arayüz: karar_paketi -> Aciklama (metin + atıf doğrulama sonuçları). Dönüş tipinde
KARAR ALANI YOKTUR; açıklama katmanı motor kararını değiştiremez.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Atif:
    metin: str                 # metindeki atıf ifadesi ("AB Ek V s.29")
    yetki_alani: str | None
    ek: str | None
    sira: str | None
    degerler: list[str]        # aynı cümledeki sayısal değerler ("1", "0,95")
    durum: str                 # dogrulandi | dogrulanamadi
    neden: str
    cumle: str


@dataclass
class Aciklama:
    metin: str
    kaynak: str                       # llm | sablon
    atiflar: list[Atif] = field(default_factory=list)
    model: str | None = None
    notlar: list[str] = field(default_factory=list)

    @property
    def dogrulanan(self) -> int:
        return sum(1 for a in self.atiflar if a.durum == "dogrulandi")

    @property
    def dogrulanamayan(self) -> int:
        return sum(1 for a in self.atiflar if a.durum == "dogrulanamadi")
