"""Kural kütüphanesi zincirinin sürümü (kapanış turu G4.1, 2026-12-14).

Tek doğruluk kaynağı schema/rule.schema.json üst düzeyindeki "x-version" anahtarıdır: zincir, şablonun hangi
sürümüne göre kayıt ürettiyse o sürümdür. Her kaydın provenance.version alanı buradan yazılır; içe aktarıcı notlarında
sürüm ibaresi YOKTUR (eskiden "import_annex_iii.py v0.2" yazıyordu, aktarıcılar o sürümde değildi).
"""
import json
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "schema" / "rule.schema.json"


def pipeline_version() -> str:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))["x-version"]


PIPELINE_VERSION = pipeline_version()
