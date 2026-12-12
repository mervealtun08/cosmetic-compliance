"""Makefile hedeflerinin platformdan bağımsız karşılığı (make kurulu olmayan Windows için).

    python gorev.py kur | kural-yukle | test | calistir <VAKA.xlsx> | degerlendir | eski-yeni | web
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
VENV = KOK / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def calis(*komut: str) -> int:
    print("$", " ".join(komut), flush=True)
    return subprocess.call(list(komut), cwd=KOK, env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    hedef, *arg = argv
    if hedef == "kur":
        if not PY.exists():
            r = calis(sys.executable, "-m", "venv", str(VENV))
            if r:
                return r
        return calis(str(PY), "-m", "pip", "install", "-e", ".[test]")
    py = str(PY if PY.exists() else Path(sys.executable))
    if hedef == "kural-yukle":
        return calis(py, "-m", "kozmetik.cli", "kural-yukle")
    if hedef == "test":
        return calis(py, "-m", "pytest", "tests", *arg)
    if hedef == "calistir":
        vaka = arg[0] if arg else os.environ.get("VAKA", "veri/test_kumesi/vakalar/GF-042.xlsx")
        return calis(py, "-m", "kozmetik.cli", "calistir", vaka, *arg[1:])
    if hedef == "degerlendir":
        return calis(py, "-m", "kozmetik.cli", "degerlendir", *arg)
    if hedef == "eski-yeni":
        return calis(py, "-m", "kozmetik.cli", "eski-yeni", *arg)
    if hedef == "web":
        return calis(py, "-m", "kozmetik.cli", "web", *arg)
    print(f"Bilinmeyen hedef: {hedef}\n{__doc__}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
