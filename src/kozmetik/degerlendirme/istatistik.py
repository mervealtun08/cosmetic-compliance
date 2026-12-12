"""İstatistik yardımcıları: Wilson güven aralığı, kesin McNemar testi."""
from __future__ import annotations

import math

from scipy.stats import binomtest


def wilson(basari: int, n: int, z: float = 1.959964) -> tuple[float, float] | None:
    """Oran için %95 Wilson güven aralığı. n=0 ise None (tanımsız)."""
    if n == 0:
        return None
    p = basari / n
    payda = 1 + z * z / n
    merkez = (p + z * z / (2 * n)) / payda
    yari = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / payda
    return (max(0.0, merkez - yari), min(1.0, merkez + yari))


def mcnemar(b: int, c: int) -> dict:
    """Eşleşmiş ikili sonuçlarda kesin (binom) McNemar testi.

    b: hibrit doğru, yalnız-LLM yanlış;  c: hibrit yanlış, yalnız-LLM doğru.
    Uyumsuz çift sayısı < 10 ise test gücü çok düşük kabul edilir ve yalnız tanımlayıcı rapor önerilir.
    """
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "p": None, "yeterli_orneklem": False,
                "not": "uyumsuz çift yok; test uygulanamaz"}
    p = binomtest(b, n, 0.5, alternative="two-sided").pvalue
    return {"b": b, "c": c, "p": p, "yeterli_orneklem": n >= 10,
            "not": "kesin binom McNemar" + ("" if n >= 10 else "; uyumsuz çift < 10, sonuç yalnız tanımlayıcı")}
