"""Komut satırı: `python -m kozmetik.cli <komut>` ya da `kozmetik <komut>`.

  kural-yukle               JSON'ları doğrula, envanterle, kanonik modele eşle, raporları üret
  calistir VAKA.xlsx        tek vaka -> karar paketi JSON (stdout ya da --cikti)
  degerlendir               200 vaka -> rapor/metrikler.json + degerlendirme_raporu.md
  eski-yeni --eski-vakalar  27 ortak vakada eski (test.py) ve yeni motor karşılaştırması
  web                       FastAPI web prototipi
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _utf8():
    for akim in (sys.stdout, sys.stderr):
        try:
            akim.reconfigure(encoding="utf-8")
        except Exception:
            pass


def kural_yukle(_args) -> int:
    from kozmetik.kurallar import envanter, esleme, kapsam
    from kozmetik.kurallar.kutuphane import varsayilan
    k = varsayilan()
    if k.yukleme_hatalari:
        print("Yükleme hataları:", *k.yukleme_hatalari[:20], sep="\n  ")
    ozet = envanter.raporla(k)
    kapsam.raporla(k)
    try:
        from kozmetik.degerlendirme.indeks import test_kural_kimlikleri
        kimlikler = test_kural_kimlikleri()
    except FileNotFoundError:
        kimlikler = []
        print("Uyarı: test kümesi indeksi yok; kural_eslemesi.csv boş üretildi.")
    satirlar = esleme.raporla(kimlikler, k)
    from collections import Counter
    print(json.dumps({"kutuphane": ozet, "test_kural_kimligi": len(kimlikler),
                      "esleme": dict(Counter(s["eslesme_turu"] for s in satirlar))}, ensure_ascii=False, indent=1))
    print("Raporlar: rapor/kural_envanteri.md, kapsam_raporu.md, kural_eslemesi.csv, sema_ihlalleri.csv, "
          "sema_veri_farki.md, eslenemeyen_alanlar.md, eu_tr_farklari.csv")
    return 0


def calistir(args) -> int:
    from kozmetik.motor.karar import dosya_degerlendir
    paket = dosya_degerlendir(args.vaka, kapi=args.kapi)
    if args.aciklama:
        from dataclasses import asdict
        from kozmetik.aciklama.llm import aciklama_uret
        from kozmetik.girdi.excel_okuyucu import oku
        from kozmetik.kurallar.kutuphane import varsayilan
        a = aciklama_uret(paket, varsayilan(), oku(args.vaka))
        paket = {**paket, "aciklama": {"metin": a.metin, "kaynak": a.kaynak, "model": a.model, "notlar": a.notlar,
                                       "atiflar": [asdict(x) for x in a.atiflar]}}
    metin = json.dumps(paket, ensure_ascii=False, indent=2)
    if args.cikti:
        Path(args.cikti).write_text(metin, encoding="utf-8")
        print(f"{paket['vaka_kodu']}: {paket['karar']} {paket['yetki_alani_sonuclari']} -> {args.cikti}")
    else:
        print(metin)
    return 0


def degerlendir(args) -> int:
    from kozmetik.degerlendirme.kosu import kos
    sonuc = kos(tekrar=args.tekrar, llm=not args.llm_yok)
    print(json.dumps(sonuc["ozet"], ensure_ascii=False, indent=1))
    if args.asama is not None:
        from kozmetik.yollar import RAPOR
        m = json.loads((RAPOR / "metrikler.json").read_text(encoding="utf-8"))
        m["asama"] = f"{args.asama} — {args.asama_adi or ''}".strip(" —")
        (RAPOR / f"asama{args.asama}_metrikler.json").write_text(json.dumps(m, ensure_ascii=False, indent=1),
                                                                encoding="utf-8")
        print(f"Aşama kaydı: rapor/asama{args.asama}_metrikler.json")
    print("Raporlar: rapor/degerlendirme_raporu.md, metrikler.json, karisiklik_matrisi.csv, kosu_kunyesi.json")
    return 0


def eski_yeni(args) -> int:
    from kozmetik.degerlendirme.eski_yeni import karsilastir
    print(json.dumps(karsilastir(Path(args.eski_vakalar)), ensure_ascii=False))
    return 0


def web(args) -> int:
    import uvicorn
    uvicorn.run("kozmetik.web.app:app", host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    _utf8()
    p = argparse.ArgumentParser(prog="kozmetik", description="Kozmetik mevzuat uygunluk motoru")
    alt = p.add_subparsers(dest="komut", required=True)
    alt.add_parser("kural-yukle").set_defaults(fn=kural_yukle)
    c = alt.add_parser("calistir")
    c.add_argument("vaka")
    c.add_argument("--cikti")
    c.add_argument("--kapi", default="tam", choices=["tam", "dogrulama_haric", "kapali"])
    c.add_argument("--aciklama", action="store_true", help="LLM/şablon açıklamasını pakete ekle")
    c.set_defaults(fn=calistir)
    d = alt.add_parser("degerlendir")
    d.add_argument("--tekrar", type=int, default=5)
    d.add_argument("--llm-yok", action="store_true", help="yalnız-LLM karşılaştırmasını atla")
    d.add_argument("--asama", type=int, help="sonucu rapor/asama<N>_metrikler.json olarak da sakla")
    d.add_argument("--asama-adi")
    d.set_defaults(fn=degerlendir)
    e = alt.add_parser("eski-yeni")
    e.add_argument("--eski-vakalar", default="testcases")
    e.set_defaults(fn=eski_yeni)
    w = alt.add_parser("web")
    w.add_argument("--host", default="127.0.0.1")
    w.add_argument("--port", type=int, default=8000)
    w.set_defaults(fn=web)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
