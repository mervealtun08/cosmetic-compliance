"""Kural dosyalarını şemaya karşı doğrular. Yalnız okur."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import jsonschema

from kozmetik.dsl.schema import sema


@dataclass(frozen=True)
class SemaIhlali:
    kural_id: str
    dosya: str
    yol: str
    mesaj: str


@lru_cache(maxsize=1)
def _dogrulayici():
    s = sema()
    cls = jsonschema.validators.validator_for(s)
    cls.check_schema(s)
    return cls(s)


def dogrula(kayit: dict[str, Any], dosya: str = "") -> list[SemaIhlali]:
    out = []
    for e in _dogrulayici().iter_errors(kayit):
        out.append(
            SemaIhlali(
                kural_id=str(kayit.get("rule_id", "?")),
                dosya=dosya,
                yol="/".join(str(p) for p in e.absolute_path) or "(kök)",
                mesaj=e.message[:300],
            )
        )
    return out
