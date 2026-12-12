# Kozmetik mevzuat uygunluk motoru — görev hedefleri.
# make kurulu değilse aynı hedefler: python gorev.py <hedef>
PYTHON ?= python3
VENV   := .venv
ifeq ($(OS),Windows_NT)
  PY := $(VENV)/Scripts/python.exe
else
  PY := $(VENV)/bin/python
endif
VAKA ?= veri/test_kumesi/vakalar/GF-042.xlsx
ESKI_VAKALAR ?= testcases
export PYTHONIOENCODING := utf-8

.PHONY: kur kural-yukle test calistir degerlendir eski-yeni web

kur:
	test -x $(PY) || $(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -e ".[test]"

kural-yukle:
	$(PY) -m kozmetik.cli kural-yukle

test:
	$(PY) -m pytest tests

calistir:
	$(PY) -m kozmetik.cli calistir $(VAKA)

degerlendir:
	$(PY) -m kozmetik.cli degerlendir

eski-yeni:
	$(PY) -m kozmetik.cli eski-yeni --eski-vakalar "$(ESKI_VAKALAR)"

web:
	$(PY) -m kozmetik.cli web --host 0.0.0.0 --port 8000
