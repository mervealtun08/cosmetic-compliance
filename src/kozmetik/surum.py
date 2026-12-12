"""Kural sürümü, veri sürümü ve kod sürümü.

Sürümler içerik özetinden türetilir (sha256); aynı girdi + aynı kurallar + aynı
kod => aynı sürüm dizgeleri. Karar paketine yazılır, M5 tekrarlanabilirliği
bunlara dayanır.
"""
from __future__ import annotations

import hashlib
import subprocess
from functools import lru_cache
from pathlib import Path

from kozmetik import __version__
from kozmetik.yollar import KOK, KURALLAR, TANIMLAR


def _klasor_ozeti(klasorler: list[Path], desen: str = "*.json") -> str:
    h = hashlib.sha256()
    for k in klasorler:
        if not k.exists():
            continue
        for p in sorted(k.rglob(desen)):
            h.update(p.relative_to(KOK).as_posix().encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


@lru_cache(maxsize=1)
def kural_surumu() -> str:
    return "kural-" + _klasor_ozeti([KURALLAR, TANIMLAR])


@lru_cache(maxsize=1)
def kod_surumu() -> str:
    kaynak = Path(__file__).resolve().parent
    ozet = _klasor_ozeti([kaynak], "*.py")
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=KOK, capture_output=True, text=True, timeout=5
        ).stdout.strip()
    except Exception:
        commit = ""
    return f"{__version__}+{ozet}" + (f".git-{commit}" if commit else "")


def veri_surumu(dosya: Path | None) -> str:
    """Tek girdi dosyasının özeti (vaka dosyası). Web formundan gelen girdide None."""
    if dosya is None or not Path(dosya).exists():
        return "form-girdisi"
    return "sha256-" + hashlib.sha256(Path(dosya).read_bytes()).hexdigest()[:16]
