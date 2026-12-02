"""
Kontrol sayfasindan (review/review.html) indirilen sonuc dosyasini kurallara isler.

- Alti maddesi de ✓ olan kural: status = human_verified, verified_by, verified_date yazilir
  (rule_protection bu dosyalari sonraki ice aktarmalarda korur).
- En az bir ✗ olan kural: docs/import-reports/review-findings.md'ye yazilir (kok neden betikte duzeltilecek).
- Ozet: docs/import-reports/review-summary.md -- orneklem, hata sayisi, %95 guvenle hata orani ust siniri
  (kesin binom / Clopper-Pearson; hic hata yoksa ~3/n "uc kurali").

Calistirma:  py scripts/apply_review.py review/review-results.json [review/recheck-results.json] [--report-only]
  - Birden cok sonuc dosyasi verilirse birlestirilir; sonraki dosya oncekini ezer (yeniden kontrol).
  - --report-only: yalniz raporlar yazilir, kural dosyalarina dokunulmaz.
  - review/findings-classification.json varsa bulgular "yanlis bilgi" / "eksik (isaretli)" diye ayrilir.
"""
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

from build_review import CHECKS

SAMPLE = Path("review/sample.json")
FINDINGS = Path("docs/import-reports/review-findings.md")
SUMMARY = Path("docs/import-reports/review-summary.md")


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def upper_bound(k, n, conf=0.95):
    """Tek yonlu kesin ust sinir: P(X <= k | n, p) = 1 - conf olan p."""
    if n == 0:
        return 1.0
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(k, n, mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


def rule_path(rid):
    return Path("rules") / rid.split("-")[0].lower() / f"{rid}.json"


def mark_verified(rid, who, date, dry):
    path = rule_path(rid)
    text = path.read_text(encoding="utf-8")
    rule = json.loads(text)
    new = dict(rule, status="human_verified", verified_by=who, verified_date=date)
    if dry or new == rule:
        return
    if json.dumps(rule, ensure_ascii=False, indent=2) + "\n" == text:
        path.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return
    # Elle bicimlendirilmis dosya: yalniz uc satiri yerinde degistir
    patched = re.sub(r'("status"\s*:\s*)"[^"]*"', r'\1"human_verified"', text, count=1)
    patched = re.sub(r'("verified_by"\s*:\s*)(null|"[^"]*")', lambda m: f'{m.group(1)}{json.dumps(who, ensure_ascii=False)}', patched, count=1)
    patched = re.sub(r'("verified_date"\s*:\s*)(null|"[^"]*")', lambda m: f'{m.group(1)}"{date}"', patched, count=1)
    if json.loads(patched) != new:
        sys.exit(f"HATA: {rid} yerinde guncellenemedi")
    path.write_text(patched, encoding="utf-8")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv or "--report-only" in sys.argv
    if not args:
        sys.exit("Kullanim: py scripts/apply_review.py review/review-results.json [recheck.json] [--report-only]")
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    res = {"results": {}}
    first = None
    for a in args:
        part = json.loads(Path(a).read_text(encoding="utf-8"))
        if part.get("seed") != sample["seed"]:
            sys.exit(f"HATA: {a} bu orneklemle (seed) uyusmuyor")
        first = first or part
        res["results"].update(part.get("results", {}))
        res["reviewer"], res["date"] = part.get("reviewer"), part.get("date")
    cls_path = Path("review/findings-classification.json")
    classes = json.loads(cls_path.read_text(encoding="utf-8")) if cls_path.exists() else {}
    who, date = (res.get("reviewer") or "").strip(), res.get("date")
    if not who or not date:
        sys.exit("HATA: dogrulayan adi veya tarih yok")
    strata = {r["rule_id"]: r["stratum"] for r in sample["rules"]}
    for cards in sorted(Path("review").glob("*-cards.json")):  # yeniden kontrolde eklenen ornekleme disi kartlar
        for rid, st in json.loads(cards.read_text(encoding="utf-8")).get("cards", {}).items():
            strata.setdefault(rid, st)
    keys = [k for k, _ in CHECKS]
    labels = dict(CHECKS)

    def evaluate(results):
        done, verified, findings = [], [], []
        for rid in strata:
            r = results.get(rid)
            if not r:
                continue
            checks = r.get("checks", {})
            if any(k not in checks for k in keys):
                if any(v == "err" for v in checks.values()):  # eksik isaretli ama hata bildirilmis
                    done.append(rid)
                    findings.append((rid, [k for k in keys if checks.get(k) == "err"], r.get("note", "")))
                continue
            done.append(rid)
            bad = [k for k in keys if checks[k] == "err"]
            if bad:
                findings.append((rid, bad, r.get("note", "")))
            else:
                verified.append(rid)
        return done, verified, findings

    def is_random(rid):  # bilerek secilen tabakalar (kismi, duzeltilmis, elle alanli) oran hesabina girmez
        return re.match(r"^(EU|TR) Ek ", strata[rid]) is not None

    def stats_block(title, done, verified, findings):
        rd = [r for r in done if is_random(r)]
        rf = [f for f in findings if is_random(f[0])]
        out = [f"## {title}", "",
               f"- Tamamlanan: {len(done)} (rastgele tabakalar: {len(rd)}); hatasız: {len(verified)}; "
               f"en az bir ✗: {len(findings)}"]
        if rd:
            out.append(f"- **Rastgele tabakalarda hata oranı:** {len(rf) / len(rd):.1%} "
                       f"({len(rf)}/{len(rd)}); %95 güvenle en fazla {upper_bound(len(rf), len(rd)):.1%} (kesin binom)")
        if classes and findings:
            wrong = [f for f in rf if classes.get(f[0], {}).get("class") == "yanlis_bilgi"]
            flagged = [f for f in rf if classes.get(f[0], {}).get("class") == "eksik_isaretli"]
            out.append(f"  - yanlış bilgi: {len(wrong)}/{len(rd)} = {len(wrong) / len(rd):.1%} "
                       f"(%95 üst sınır {upper_bound(len(wrong), len(rd)):.1%})")
            out.append(f"  - eksik ama 'kısmi' işaretli: {len(flagged)}/{len(rd)} = {len(flagged) / len(rd):.1%}")
        by = defaultdict(lambda: [0, 0])
        for rid in done:
            by[strata[rid]][0] += 1
        for rid, _, _ in findings:
            by[strata[rid]][1] += 1
        # Orantisiz tabakalama: kutuphane geneli icin her tabakanin orani kendi kural sayisiyla agirliklandirilir
        pop = defaultdict(int)
        for f in Path("rules").glob("*/*.json"):
            j, annex = f.stem.split("-")[:2]
            pop[f"{j} Ek {annex}"] += 1
        rand = {s: v for s, v in by.items() if s in pop and v[0]}
        if rand:
            total = sum(pop[s] for s in rand)
            est = sum(pop[s] * v[1] / v[0] for s, v in rand.items()) / total
            out.append(f"- **Kütüphane geneli (tabaka büyüklüğüyle ağırlıklı) tahmini hata oranı:** {est:.1%} "
                       f"({total} kural üzerinden)")
            if classes and findings:
                wrong_by = defaultdict(int)
                for f in rf:
                    if classes.get(f[0], {}).get("class") == "yanlis_bilgi":
                        wrong_by[strata[f[0]]] += 1
                west = sum(pop[s] * wrong_by[s] / v[0] for s, v in rand.items()) / total
                out.append(f"  - bunun yanlış bilgi kısmı (ağırlıklı): {west:.1%}")
        out += ["", "| Tabaka | Kural sayısı | Kontrol edilen | ✗ |", "|---|---|---|---|"]
        out += [f"| {s}{'' if re.match(r'^(EU|TR) Ek ', s) else ' (bilerek seçilmiş)'} | {pop.get(s, '—')} | {a} | {b} |"
                for s, (a, b) in sorted(by.items())]
        return out

    first_res = json.loads(Path(args[0]).read_text(encoding="utf-8")).get("results", {})
    d1, v1, f1 = evaluate(first_res)
    done, verified, findings = evaluate(res["results"])
    if not dry:
        for rid in verified:
            mark_verified(rid, who, date, dry)

    lines = ["# Elle doğrulama özeti", "",
             f"Doğrulayan: {who} · Tarih: {date} · Örneklem tohumu: {sample['seed']} · Örneklem: {len(sample['rules'])} kural"
             + (f" (+{len(strata) - len(sample['rules'])} yeniden kontrolde eklenen kart)" if len(strata) > len(sample['rules']) else ""),
             ""]
    lines += stats_block("İlk tur (düzeltmeler öncesi)", d1, v1, f1)
    # Sonraki turlar: her sonuc dosyasindan sonra birikimli durum (corrections.json bir sonraki tura katilir)
    names = {"recheck-results.json": "2. tur (yeniden kontrol)", "recheck-3-results.json": "3. tur (yeniden kontrol)",
             "recheck-4-results.json": "4. tur (yeniden kontrol)",
             "corrections.json": "elle düzeltme kaydı"}
    cum = dict(first_res)
    for a in args[1:]:
        cum.update(json.loads(Path(a).read_text(encoding="utf-8")).get("results", {}))
        if Path(a).name == "corrections.json" and a != args[-1]:
            continue
        block = stats_block(f"{names.get(Path(a).name, Path(a).name)} sonrası (birikimli)", *evaluate(cum))
        block.insert(2, "- **Uyarı:** bu oran, bulunan hatalar düzeltildikten sonra AYNI örneklemde ölçülmüştür; "
                        "bağımsız bir tahmin değildir (iyimserdir). Kütüphane geneli için yeni tohumla yeni örneklem gerekir.")
        lines += [""] + block
    lines += ["", f"Durum: {'yalnız rapor (kural dosyalarına dokunulmadı)' if dry else f'{len(verified)} kural human_verified yapıldı'}.",
              "", "Yöntem: tabakalı rastgele örneklem (scripts/build_review.py, sabit tohum); her kural için kaynak satırı "
              "kaynaktan yeniden okunup JSON ile altı maddede karşılaştırıldı. Oranlar yalnız rastgele tabakalardan "
              "hesaplanır; 'kısmi', 'önceden düzeltilmiş' ve 'elle alanlı' tabakalar bilerek seçildiği için orana girmez. "
              "Bulunan hatalar kök nedeninde (betikte) düzeltilir; düzeltme sonrası değişen kurallar yeniden kontrol edilir."]
    SUMMARY.write_text("\n".join(lines) + "\n", encoding="utf-8")
    fl = ["# Elle doğrulama bulguları", "", "Her bulgu kök nedeninde (betikte) düzeltilir; aynı türden tüm kurallar birlikte düzelir.", ""]

    def cls_txt(rid):
        c = classes.get(rid)
        if not c:
            return ""
        kind = {"yanlis_bilgi": "YANLIŞ BİLGİ", "eksik_isaretli": "eksik (işaretli)"}.get(c.get("class"), c.get("class"))
        return f" — **{kind}**; kök neden: {c.get('root_cause', '')}" + (f"; düzeltme: {c['fix']}" if c.get("fix") else "")
    title = "## Açık bulgular (son durum)" if len(args) > 1 else "## İlk tur bulguları"
    fl += [title, ""]
    fl += [f"- **{rid}** ({strata[rid]}): {', '.join(labels[b] for b in bad)}" + (f" — not: {note}" if note else "")
           + cls_txt(rid) for rid, bad, note in findings] or ["Açık bulgu yok."]
    if len(args) > 1:
        closed = [f for f in f1 if f[0] not in {x[0] for x in findings}]
        fl += ["", "## Kapanan bulgular (ilk turda ✗, yeniden kontrolde ✓)", ""]
        fl += [f"- {rid}: {cls_txt(rid).lstrip(' —')}" for rid, _, _ in closed] or ["Yok."]
    FINDINGS.write_text("\n".join(fl) + "\n", encoding="utf-8")
    print(f"tamamlanan {len(done)}, dogrulanan {len(verified)}, acik bulgu {len(findings)}"
          f"{' (yalniz rapor: dosyalar degismedi)' if dry else ''} -> {SUMMARY}, {FINDINGS}")


if __name__ == "__main__":
    main()
