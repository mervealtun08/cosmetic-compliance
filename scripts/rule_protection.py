"""
Elle duzeltilmis / dogrulanmis kural dosyalarinin korunmasi.

Bir dosya asagidakilerden biri dogruysa KORUNUR:
- status 'draft' degil (auto_checked / human_verified),
- notes alani tam olarak "Otomatik aktarım (" ile baslamiyor
  (or. "Otomatik aktarım sonrası ... yapılandırıldı" gibi elle yazilmis notlar),
- ice aktaricilarin hic uretmedigi bir alan var (elle eklenmis demektir).

Koruma IKI KIPTEN olusur (2026-12-02):
1. DEGER UZERINE YAZMA YASAK. Korunan dosyada var olan bir deger degistirilemez, silinemez; liste uzunlugu
   degistirilemez. Ice aktaricilar korunan dosyayi hic yeniden uretmez (is_protected).
2. SEMANIN ZORUNLU KILDIGI EKSIK ALAN EKLENEBILIR. Sema yukseltmesi yeni bir alani zorunlu yaparsa
   (SCHEMA_REQUIRED_ADDITIONS) korunan dosyaya YALNIZ o alan eklenebilir; her ekleme defterine yazilir
   (dosya, alan yolu, deger, gerektiren sema surumu, betik, tarih): docs/import-reports/protected-additions.*
   Aksi halde her sema yukseltmesinde korunan dosyalar kalici olarak dogrulamadan duserdi.

Bu iki kipin disindaki her degisiklik (istege bagli yeni alan, null bir alani doldurma, deger degisikligi) korunan
dosyada ENGELLENIR ve ayni raporda listelenir; dosyaya yazilmaz.
Kural dosyasina yazan her betik (zenginlestirme, karsilastirma) guarded_write kullanir.
"""
import datetime
import json
import re
from pathlib import Path

AUTO_PREFIX = "Otomatik aktarım ("

MANUAL_ONLY_FIELDS = (
    "unrepresentable_conditions",
    "warnings",
    "conditions",
    "exceptions",
    "related_rules",
    "label_requirement",
)

# Korunan dosyaya eklenebilecek alanlar: alan yolu kalibi ("[]" = herhangi bir liste ogesi) -> gerektiren sema surumu.
# Yeni bir zorunlu alan eklenirse BURAYA ve DECISIONS.md'ye yazilir.
SCHEMA_REQUIRED_ADDITIONS = {
    "requirements[].operator": "v1.0",
    "requirements[].operator_source": "v1.1",
    "scope.nanomaterial_covered": "v1.2",
    "scope.nanomaterial_basis": "v1.2",
    "raw_columns": "v1.4",  # Ek III-VI: kaynak sutunlari (deger ice aktaricinin kaynaktan okudugu metin)
    "raw_columns.product_type_body_parts": "v1.4",
    "raw_columns.max_concentration": "v1.4",
    "raw_columns.other": "v1.4",
    "raw_columns.label_warnings": "v1.4",
    "structuring.footnotes": "v1.9",  # dipnotlarin yapilandirilma durumu (structuring icinde zorunlu)
    "structuring": "v2.2",  # kapanis turu G2.3: Ek III-VI'da structuring zorunlu (korunan pilotlar dahil)
    "structuring.scope": "v2.2",  # kapanis turu G2.2: urun tipi sutununun (f) kapsama cevrilme durumu
    "provenance": "v2.4",  # kapanis turu G4.1: uretim kaydi (korunan elle kayitta {"elle", null, null})
}

LEDGER = Path("docs/import-reports/protected-additions.json")
BLOCKED = Path("docs/import-reports/protected-blocked.json")
REPORT = Path("docs/import-reports/protected-additions.md")


def protection_reason(existing: dict) -> str | None:
    """Dosya korunacaksa nedenini, korunmayacaksa None dondurur."""
    status = existing.get("status")
    if status != "draft":
        return f"status={status}"
    notes = existing.get("notes", "") or ""
    if not notes.startswith(AUTO_PREFIX):
        return "notes otomatik aktarım kalıbında değil"
    for field in MANUAL_ONLY_FIELDS:
        if field in existing:
            return f"elle eklenmiş alan: {field}"
    for lim in existing.get("limits", []) or []:
        if "original_value" in lim:
            return "elle eklenmiş alan: limits.original_value"
    return None


def is_protected(existing: dict) -> bool:
    return protection_reason(existing) is not None


def diff_paths(old, new, path=""):
    """
    old -> new farki: (uzerine_yazmalar, eklemeler).
    uzerine_yazmalar: [(yol, eski, yeni)] -- deger degisti, silindi, null doldu ya da liste uzunlugu degisti.
    eklemeler: [(yol, deger)] -- eski nesnede hic olmayan anahtar.
    """
    over, add = [], []
    if isinstance(old, dict) and isinstance(new, dict):
        for k in old:
            p = f"{path}.{k}" if path else k
            if k not in new:
                over.append((p, old[k], "<silindi>"))
            else:
                o, a = diff_paths(old[k], new[k], p)
                over += o
                add += a
        for k in new:
            if k not in old:
                add.append((f"{path}.{k}" if path else k, new[k]))
    elif isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            over.append((path, f"<{len(old)} oge>", f"<{len(new)} oge>"))
        else:
            for i, (o_, n_) in enumerate(zip(old, new)):
                o, a = diff_paths(o_, n_, f"{path}[{i}]")
                over += o
                add += a
    elif old != new:
        over.append((path, old, new))
    return over, add


def path_pattern(path: str) -> str:
    return re.sub(r"\[\d+\]", "[]", path)


def classify_write(old: dict, new: dict):
    """Korunan dosya icin: (izinli_eklemeler [(yol, deger, surum)], engellenenler [(yol, eski, yeni, neden)])."""
    over, add = diff_paths(old, new)
    allowed = []
    blocked = [(p, o, n, "null alan doldurma (sema geregi degil)" if o is None else "deger uzerine yazma")
               for p, o, n in over]
    for p, v in add:
        ver = SCHEMA_REQUIRED_ADDITIONS.get(path_pattern(p))
        if ver:
            allowed.append((p, v, ver))
        else:
            blocked.append((p, None, v, "sema geregi olmayan ekleme"))
    return allowed, blocked


class Guard:
    """Bir betik calismasi boyunca korunan dosya yazmalarini denetler ve kaydeder."""

    def __init__(self, script: str, ledger: Path = LEDGER, blocked_path: Path = BLOCKED, report: Path = REPORT):
        self.script, self.ledger, self.blocked_path, self.report = script, ledger, blocked_path, report
        self.added, self.blocked = [], []

    def write(self, path: Path, old: dict, new: dict, text: str) -> bool:
        """Yazmaya izin varsa dosyayi yazar ve True dondurur. Korunmayan dosya serbest."""
        if old == new:
            return False
        reason = protection_reason(old)
        if reason is None:
            path.write_text(text, encoding="utf-8")
            return True
        allowed, blocked = classify_write(old, new)
        if blocked:
            self.blocked += [{"rule_id": old.get("rule_id"), "file": path.as_posix(), "path": p,
                              "old": o, "new": n, "why": w, "protection": reason} for p, o, n, w in blocked]
            return False
        path.write_text(text, encoding="utf-8")
        today = datetime.date.today().isoformat()
        self.added += [{"date": today, "rule_id": old.get("rule_id"), "file": path.as_posix(), "path": p,
                        "value": v, "schema_version": ver, "script": self.script, "protection": reason}
                       for p, v, ver in allowed]
        return True

    def finish(self) -> None:
        """Defteri (yalniz ekleme) ve bu betigin engellenen listesini gunceller, raporu yeniden uretir."""
        ledger = json.loads(self.ledger.read_text(encoding="utf-8")) if self.ledger.exists() else []
        ledger += self.added
        self.ledger.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        blocked = json.loads(self.blocked_path.read_text(encoding="utf-8")) if self.blocked_path.exists() else {}
        if self.blocked:
            blocked[self.script] = self.blocked
        else:
            blocked.pop(self.script, None)
        self.blocked_path.write_text(json.dumps(blocked, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                     encoding="utf-8")
        write_report(ledger, blocked, self.report)
        if self.blocked:
            print(f"KORUMA: {len(self.blocked)} yazma engellendi ({self.report})")


def _fmt(v):
    return json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v


def write_report(ledger, blocked, report: Path = REPORT) -> None:
    lines = ["# Korunan dosyalara yapılan eklemeler", "",
             "Korunan dosyada (scripts/rule_protection.py) var olan değer asla değiştirilmez. Yalnız şemanın zorunlu "
             "kıldığı eksik bir alan eklenebilir; her ekleme burada kayıtlıdır (yalnız ekleme yapılan defter: "
             "protected-additions.json). Bunun dışındaki her yazma engellenir ve aşağıda listelenir.", "",
             "| # | Tarih | Dosya | Alan yolu | Değer | Gerektiren şema | Betik | Koruma nedeni |",
             "|---|---|---|---|---|---|---|---|"]
    for i, e in enumerate(ledger, 1):
        lines.append(f"| {i} | {e['date']} | {e['file']} | `{e['path']}` | `{_fmt(e['value'])}` | "
                     f"{e['schema_version']} | {e['script']} | {e['protection']} |")
    if not ledger:
        lines.append("| – | | | | | | | |")
    lines += ["", "## Son çalıştırmada engellenen yazmalar", ""]
    rows = [(s, b) for s, items in sorted(blocked.items()) for b in items]
    if not rows:
        lines.append("Yok.")
    else:
        lines += ["| Betik | Dosya | Alan yolu | Eski | Yeni | Neden |", "|---|---|---|---|---|---|"]
        lines += [f"| {s} | {b['file']} | `{b['path']}` | `{_fmt(b['old'])}` | `{_fmt(b['new'])}` | {b['why']} |"
                  for s, b in rows]
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
