"""Aşama 2: C(i) = Σ H(j) × B(i,j) / 100, carry-over, alerjen beyanı, belirsizlik."""
from decimal import Decimal as D

from kozmetik.motor.hesaplama import hesapla
from tests.motor.yardimci import formul, hm, su, urun


def _m(maruz, inci):
    return next(m for m in maruz.values() if m.inci == inci)


def test_carry_over_toplami():
    f = formul(urun(), su(97),
               hm("HM-01", 2, ("PHENOXYETHANOL", "122-99-6", 30), ("AQUA", "7732-18-5", 70)),
               hm("HM-02", 1, ("PHENOXYETHANOL", "122-99-6", 50), ("GLYCERIN", "56-81-5", 50)))
    m = _m(hesapla(f), "PHENOXYETHANOL")
    assert m.c_min == m.c_max == D("1.1")          # 2×30/100 + 1×50/100
    assert len(m.katkilar) == 2 and len(m.hesap_adimlari()) == 3


def test_sahte_carry_over_toplanmaz():
    f = formul(urun(), su(98),
               hm("HM-01", 2, ("PHENOXYETHANOL", "122-99-6", 40), ("PHENOXYETHANOL", "122-99-6", 40),
                  ("AQUA", "7732-18-5", 20)))
    m = _m(hesapla(f), "PHENOXYETHANOL")
    assert m.c_max == D("0.8")                       # 1.6 DEĞİL
    assert m.sahte_carryover


def test_alerjen_beyani_bilesime_girmez_ama_alerjen_hesabina_girer():
    f = formul(urun(), su(98),
               hm("HM-01", 2, ("LAVANDULA ANGUSTIFOLIA OIL", "8000-28-0", 100, None, "dogal_kompleks_madde"),
                  ("LINALOOL", "78-70-6", 30, None, "dogal_kompleks_madde", "alerjen_beyani")))
    maruz = hesapla(f)
    lin = _m(maruz, "LINALOOL")
    assert lin.c_max == 0 and not lin.katkilar        # bileşim toplamına girmedi
    assert lin.c_alerjen_max == D("0.6")              # 2×30/100
    assert _m(maruz, "LAVANDULA ANGUSTIFOLIA OIL").c_max == D("2")


def test_bmax_aralik():
    f = formul(urun(), su(98), hm("HM-01", 2, ("ZINC OXIDE", "1314-13-2", 40, 55), ("AQUA", "7732-18-5", 45, 60)))
    m = _m(hesapla(f), "ZINC OXIDE")
    assert (m.c_min, m.c_max) == (D("0.8"), D("1.1"))


def test_beyan_edilmemis_en_kotu_durum_ve_tds():
    f = formul(urun(), su(99), hm("HM-01", 1, ("SODIUM BENZOATE", "532-32-1", None), ("AQUA", "7732-18-5", None),
                                  durum="beyan_edilmemis"))
    m = _m(hesapla(f), "SODIUM BENZOATE")
    assert (m.c_min, m.c_max) == (D("0"), D("1"))
    assert m.tds_talepleri


def test_kismi_bilesim_eksik_pay_en_kotu_duruma():
    f = formul(urun(), su(99), hm("HM-01", 1, ("PHENOXYETHANOL", "122-99-6", 80), ("ETHYLHEXYLGLYCERIN", "70445-33-9", 10),
                                  durum="kismi"))
    m = _m(hesapla(f), "PHENOXYETHANOL")
    assert m.c_min == D("0.8") and m.c_max == D("0.9")  # beyan edilmeyen %10'un tamamı bu madde olabilir
