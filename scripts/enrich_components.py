"""
Cok bilesenli girisler icin substance.components alanini uretir (ice aktarmadan SONRA, idempotent).

Kaynak tablolarda her bilesen ayri satirda (AB HTML <tr>, TR Word satiri / hucre paragrafi) ya da
Ek II'de [1], [2] ... dizinleriyle eslenmis durumda. Ice aktaricilar bu yapiyi duz cas/ec/inci
dizilerine birlestirdigi icin hangi CAS'in hangi EC/INCI'ye ait oldugu kayboluyordu.

Eslestirme (yalniz kaynakta acikca bulunan iliski kullanilir, tahmin yok):
1. Dizin: hucrelerde "[n]" varsa ad/CAS/EC n'ye gore eslenir.
2. Satir: her kaynak satiri bir bilesendir. Satir icinde CAS ve EC parcalari ("/", ";", ",", paragraf)
   ayni sayidaysa ('-' = o konumda numara yok) konum konum eslenir; INCI parca sayisi da ayniysa o da eslenir.
3. Aksi halde satir tek bilesen olarak kalir (bir maddeye birden cok CAS/EC; or. karbon siyahi).

Dogrulama: bilesenlerdeki CAS ve EC kumeleri kuraldaki duz dizilerle birebir ayni olmali; degilse dosyaya
dokunulmaz ve docs/import-reports/components-review.md listesine yazilir.
Duz inci yalnizca bilesen INCI'lerinin birlesimi mevcut dizeyle (bosluk/noktalama disinda) ayniysa bolunur.
Elle bicimlendirilmis (kanonik olmayan) dosyalara yazilmaz; onerilen bilesenler raporda verilir.

Calistirma:  py scripts/enrich_components.py
"""
import json
import re
import sys
import warnings
from pathlib import Path

import docx
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from amendments import CONSOLIDATED_HTML

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

TR_DOCX = Path("sources/raw/tr_yonetmelik_konsolide_ekler_mevzuat-gov-tr.docx")
REPORT = Path("docs/import-reports/components-review.md")

# (sutun sayisi, ad, inci, cas, ec) -- inci yoksa None
EU_LAYOUT = {"II": (4, 1, None, 2, 3), "III": (9, 1, 2, 3, 4), "IV": (10, 1, None, 3, 4),
             "V": (9, 1, 2, 3, 4), "VI": (9, 1, 2, 3, 4)}
TR_TABLES = {"II": (0, 1), "III": range(2, 204), "IV": range(204, 224), "V": range(224, 237),
             "VI": range(237, 239)}
TR_LAYOUT = {"II": (4, 1, None, 2, 3), "III": (9, 1, 2, 3, 4), "IV": (10, 1, None, 3, 4),
             "V": (9, 1, 2, 3, 4), "VI": (9, 1, 2, 3, 4)}

CAS_TOKEN = r"\d{2,7}\s*-\s*\d{2}\s*-\s*\d"
EC_TOKEN = r"\d{3}\s*-\s*\d{3}\s*-\s*\d"
DASH = r"(?<![\w-])[-—–](?![\w-])"
INDEX_RE = re.compile(r"\[\s*(\d+)\s*\]")
FOOTNOTE_RE = re.compile(r"\(\s*\d{1,2}\s*\)")
REF_RE = re.compile(r"^(?:►\s*[MC]\d+\s*)?(\d+[a-z]?)\b")
MARKER_ONLY_RE = re.compile(r"^\s*(?:▼\s*(?:B|M\d+|C\d+|A\d+)\s*)+(?:—+\s*)?$")


def clean(text):
    text = text.replace("\xad", "").replace("\xa0", " ")
    text = re.sub(r"►\s*[MC]\d+\s*|►|◄|▼\s*(?:B|M\d+|C\d+)", "", text)
    return re.sub(r"\s+", " ", text).strip()


def norm_num(s):
    return re.sub(r"\s+", "", s)


def tokens(text, pattern):
    """Hucre metninden sirali numara/'-' listesi ('-' -> None)."""
    out = []
    for m in re.finditer(f"{pattern}|{DASH}", text):
        t = m.group(0)
        out.append(None if t in "-—–" else norm_num(t))
    return out


def inci_tokens(parts):
    """INCI parcalari (AB: <p> paragraflari) -> ';' ile de bolunmus, temizlenmis ad listesi."""
    out = []
    for part in parts or []:
        for x in part.split(";"):
            x = clean_name(x) if x.strip() else None
            if x and x not in out:
                out.append(x)
    return out


def clean_name(text):
    return re.sub(r"\s+", " ", FOOTNOTE_RE.sub("", INDEX_RE.sub("", text))).strip(" ;,") or None


def fix_wrap(text):
    """Satir sonunda bolunmus numaralari birlestirir: '7775-09- 9' -> '7775-09-9', '231- 153-3' -> '231-153-3'."""
    return re.sub(r"(\d)-\s+(\d)", r"\1-\2", text)


def normalize_rows(rows, wrap_merge=False):
    """
    Hucre parcalarini dizeye cevirir; tekrarlanan satirlari atar; devam satirlarini oncekine katar.
    wrap_merge (TR Word): CAS/EC'siz satir, onceki satirin satir-kaydirma devamidir; ad/INCI metni
    onceki satirin son parcasina eklenir (Word'de kaydirma ile yeni madde ayirt edilemez).
    """
    out = []
    for name, inci, cas, ec in rows:
        r = [" ".join(name or []).strip(), None if inci is None else [x for x in inci if x.strip()],
             fix_wrap(" ".join(cas or [])).strip(), fix_wrap(" ".join(ec or [])).strip()]
        if not any(x for x in r if x):
            continue
        if out and r == out[-1]:
            continue
        if out:
            prev = out[-1]
            broken = prev[2].endswith("-") or prev[3].endswith("-")
            orphan = not r[0] and not r[1]
            wrapped = wrap_merge and not r[2] and not r[3]
            if broken or orphan or wrapped:
                for i in range(4):
                    if not r[i]:
                        continue
                    if i == 1:
                        if wrap_merge and prev[1]:
                            prev[1] = prev[1][:-1] + [prev[1][-1] + " " + " ".join(r[1])]
                        else:
                            prev[1] = (prev[1] or []) + r[1]
                        continue
                    sep = "" if (i >= 2 and prev[i].endswith("-")) else " "
                    prev[i] = fix_wrap((prev[i] + sep + r[i]).strip()) if prev[i] is not None else r[i]
                continue
        out.append(r)
    return out


def indexed_names(name):
    """'A [1] B [2]' -> {1: 'A', 2: 'B'} ('[INCI]' etiketleri yok sayilir)."""
    out = {}
    for m in re.finditer(r"([^\[\]]+?)\s*\[\s*(\d+)\s*\]", re.sub(r"\[\s*INCI\s*\]", " ", name)):
        nm = clean_name(m.group(1))
        if nm:
            out.setdefault(int(m.group(2)), nm)
    return out


def by_index(name, cas, ec):
    """Tek satirda birden cok '[n]' -> dizinle eslenen bilesenler; uygun degilse None."""
    if len(INDEX_RE.findall(cas)) < 2 and len(INDEX_RE.findall(ec)) < 2:
        return None
    if not INDEX_RE.search(cas) or not INDEX_RE.search(ec):
        return None
    comps = {}

    def collect(text, pattern, key):
        for m in re.finditer(rf"((?:{pattern}|{DASH})(?:\s*[,;/]?\s*(?:{pattern}))*)\s*\[\s*(\d+)\s*\]", text):
            vals = [norm_num(v) for v in re.findall(pattern, m.group(1))]
            comps.setdefault(int(m.group(2)), {"cas": [], "ec": []})[key].extend(vals)

    collect(cas, CAS_TOKEN, "cas")
    collect(ec, EC_TOKEN, "ec")
    for m in re.finditer(r"([^\[\]]+?)\s*\[\s*(\d+)\s*\]", re.sub(r"\[\s*INCI\s*\]", " ", name)):
        n = int(m.group(2))
        if n in comps:
            nm = clean_name(m.group(1))
            if nm:
                comps[n]["name"] = nm
    return [comps[k] for k in sorted(comps)]


def row_components(name, inci, cas, ec):
    """Tek kaynak satiri -> bilesen listesi."""
    cas_t, ec_t = tokens(INDEX_RE.sub(" ", cas), CAS_TOKEN), tokens(INDEX_RE.sub(" ", ec), EC_TOKEN)
    inc = inci_tokens(inci)
    nm = clean_name(name) if name else None
    # Ad hucresi birlesik (tum '[n]' adlari her satirda) ve satirin numarasi tek '[n]' tasiyorsa o adi al
    row_idx = set(INDEX_RE.findall(cas)) | set(INDEX_RE.findall(ec))
    if name and len(row_idx) == 1:
        nm = indexed_names(name).get(int(row_idx.pop()), nm)
    # Numarasi da INCI'si de olmayan satir bilesen degildir -- kaynakta acik '-' yer tutucusu varsa
    # (or. "n-Pentyl-isopentylphthalate [2] | -[2]") ad tasiyan bilesen olarak kalir.
    if not any(cas_t) and not any(ec_t) and not inc and not (cas_t or ec_t):
        return []
    n = len(cas_t)
    if n > 1 and n == len(ec_t):
        comps = []
        for i in range(n):
            c = {"cas": [cas_t[i]] if cas_t[i] else [], "ec": [ec_t[i]] if ec_t[i] else []}
            if nm:
                c["name"] = nm
            if len(inc) == n:
                c["inci"] = inc[i]
            comps.append(c)
        return comps
    c = {"cas": [x for x in cas_t if x], "ec": [x for x in ec_t if x]}
    if nm:
        c["name"] = nm
    if inc:
        c["inci"] = " ".join(inc) if len(inc) > 1 else inc[0]
    return [c]


# ---------- kaynak okuyucular ----------

def eu_rows():
    """{(annex, ref): [(name_parts, inci_parts|None, cas_parts, ec_parts), ...]}"""
    soup = BeautifulSoup(Path(CONSOLIDATED_HTML).read_text(encoding="utf-8"), "lxml")
    heads = {a: soup.find(string=re.compile(rf"^\s*ANNEX {a}\s*$")) for a in EU_LAYOUT}
    order = ["II", "III", "IV", "V", "VI"]
    out = {}
    for idx, annex in enumerate(order):
        ncols, ni, ii, ci, ei = EU_LAYOUT[annex]
        stop = heads[order[idx + 1]] if idx + 1 < len(order) else None
        stop_tables = set(id(t) for t in stop.find_all_next("table")) if stop else set()
        tables = [t for t in heads[annex].find_all_next("table")
                  if id(t) not in stop_tables
                  and any(len(tr.find_all(["td", "th"])) == ncols for tr in t.find_all("tr"))]
        for table in tables:
            carry, current = {}, None
            for tr in table.find_all("tr"):
                tds = tr.find_all(["td", "th"])
                if not tds:
                    continue
                first = clean(tds[0].get_text(" ", strip=True))
                if len(tds) == 1 and (not carry or MARKER_ONLY_RE.match(tds[0].get_text(" ", strip=True))):
                    for col in list(carry):
                        carry[col][0] -= 1
                        if carry[col][0] == 0:
                            del carry[col]
                    continue
                row, parts, it = [], [], iter(tds)
                for col in range(ncols):
                    if col in carry:
                        row.append(carry[col][1])
                        parts.append(carry[col][2])
                        carry[col][0] -= 1
                        if carry[col][0] == 0:
                            del carry[col]
                        continue
                    td = next(it, None)
                    if td is None:
                        row.append("")
                        parts.append([])
                        continue
                    t = clean(td.get_text(" ", strip=True))
                    ps = [clean(x.get_text(" ", strip=True)) for x in td.find_all("p")] or [t]
                    ps = [x for x in ps if x]
                    span = int(td.get("rowspan", 1))
                    if span > 1:
                        carry[col] = [span - 1, t, ps]
                    row.append(t)
                    parts.append(ps)
                m = re.fullmatch(r"(\d+[a-z]?)", row[0])
                if m:
                    current = (annex, m.group(1))
                    out.setdefault(current, [])
                elif row[0] or current is None:
                    continue
                out[current].append(([row[ni]], parts[ii] if ii is not None else None, [row[ci]], [row[ei]]))
    return out


def tr_rows():
    document = docx.Document(str(TR_DOCX))
    out = {}
    for annex, tables in TR_TABLES.items():
        ncols, ni, ii, ci, ei = TR_LAYOUT[annex]
        current = None
        for t in tables:
            for row in document.tables[t].rows:
                cells, prev = [], None
                for c in row.cells:
                    if c._tc is prev:
                        continue
                    prev = c._tc
                    cells.append([clean(p.text) for p in c.paragraphs if clean(p.text)])
                if annex == "III" and len(cells) == 10:
                    cells = cells[:2] + [cells[2] + cells[3]] + cells[4:]
                if annex == "II" and len(cells) > 4:
                    continue
                if len(cells) != ncols:
                    continue
                ref_txt = " ".join(cells[0])
                m = REF_RE.match(ref_txt)
                if m:
                    current = (annex, m.group(1))
                    out.setdefault(current, [])
                elif ref_txt or current is None:
                    continue
                inci = [" ".join(cells[ii])] if ii is not None and cells[ii] else ([] if ii is not None else None)
                out[current].append((cells[ni], inci, cells[ci], cells[ei]))
    return out


# ---------- kurallara uygulama ----------

def build(rows, wrap_merge=False):
    comps = []
    for name, inci, cas, ec in normalize_rows(rows, wrap_merge):
        idx = by_index(name, cas, ec)
        comps.extend(idx if idx is not None else row_components(name, inci, cas, ec))
    return comps


def squash(s):
    return re.sub(r"[\s;,]", "", s or "").lower()


def apply(rule, comps):
    """(yeni_kural | None, durum) -- durum: 'yazildi', 'tek', 'uyusmuyor:...'"""
    if len(comps) < 2:
        return None, "tek"
    s = rule["substance"]
    ccas = [c for comp in comps for c in comp["cas"]]
    cec = [e for comp in comps for e in comp["ec"]]
    if set(ccas) != set(s["cas"]) or set(cec) != set(s["ec"]):
        return None, (f"uyusmuyor: CAS fazla {sorted(set(ccas) - set(s['cas']))} eksik {sorted(set(s['cas']) - set(ccas))}; "
                      f"EC fazla {sorted(set(cec) - set(s['ec']))} eksik {sorted(set(s['ec']) - set(cec))}")
    new = json.loads(json.dumps(rule))
    ns = new["substance"]
    comps = json.loads(json.dumps(comps))
    for key in ("name", "inci"):
        vals = {c.get(key) for c in comps}
        if len(vals) == 1:  # tum bilesenlerde ayni -> giris duzeyindeki bilgiyle ayni, tekrar etme
            for c in comps:
                c.pop(key, None)
    ns["components"] = [{k: c[k] for k in ("name", "inci", "cas", "ec") if k in c} for c in comps]
    return new, "yazildi"


def split_inci(rule, candidates):
    """Duz inci'yi, icerigi degistirmeden (harf dizisi ayni) daha ayrintili bir listeyle degistirir."""
    current = rule["substance"].get("inci")
    if not current:
        return rule
    for cand in candidates:
        if cand and len(cand) > len(current) and squash(" ".join(cand)) == squash(" ".join(current)):
            new = json.loads(json.dumps(rule))
            new["substance"]["inci"] = cand
            return new
    return rule


def main():
    sources = {"EU": eu_rows(), "TR": tr_rows()}
    written, single, review, manual, inci_split = [], 0, [], [], []
    eu_inci = {}
    for path in sorted(Path("rules").glob("*/*.json")):  # once eu/, sonra tr/ (TR, AB bolmesini kullanir)
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        s = rule["substance"]
        rows = sources[rule["jurisdiction"]].get((rule["annex"], rule["entry"])) or []
        new = json.loads(text)
        new["substance"].pop("components", None)

        if rows and (len(s["cas"]) > 1 or len(s["ec"]) > 1):
            withc, status = apply(new, build(rows, wrap_merge=rule["jurisdiction"] == "TR"))
            if status == "tek":
                single += 1
            elif withc is None:
                review.append((rule["rule_id"], status, len(s["cas"]), len(s["ec"])))
                new = json.loads(text)  # bilesenlere dokunma
            else:
                new = withc

        candidates = []
        if rule["jurisdiction"] == "TR" and rule.get("eu_counterpart") in eu_inci:
            candidates.append(eu_inci[rule["eu_counterpart"]])
        if rows and rule["jurisdiction"] == "EU":  # TR: Word kaydirmasi guvenilmez, yalniz AB listesi
            candidates.append(inci_tokens([x for r in normalize_rows(rows) for x in (r[1] or [])]))
        before = new["substance"].get("inci")
        new = split_inci(new, candidates)
        if new["substance"].get("inci") != before:
            inci_split.append(rule["rule_id"])
        if rule["jurisdiction"] == "EU":
            eu_inci[rule["rule_id"]] = new["substance"].get("inci")

        canonical = json.dumps(rule, ensure_ascii=False, indent=2) + "\n" == text
        if new != rule and not canonical:
            manual.append((rule["rule_id"], new["substance"]))
            continue
        if new != rule:
            path.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            written.append(rule["rule_id"])

    total = sum(1 for p in Path("rules").glob("*/*.json")
                if "components" in json.loads(p.read_text(encoding="utf-8"))["substance"])
    packed = sum(1 for p in Path("rules").glob("*/*.json")
                 if len(json.loads(p.read_text(encoding="utf-8"))["substance"].get("inci") or []) == 1)
    lines = [
        "# Bileşen (components) ve INCI zenginleştirme raporu",
        "",
        "Üreten: `scripts/enrich_components.py`. Kaynak: AB konsolide HTML satırları/paragrafları, TR Word satırları.",
        "",
        f"- components alanı olan kural: {total}",
        f"- Tek bileşen (bir maddeye birden çok CAS/EC; eşleşme kaynakta yok, düz diziler doğru): {single}",
        f"- Elle kontrol (kaynak satırları düz dizilerle uyuşmadı): {len(review)}",
        f"- Elle biçimlendirilmiş dosya, öneri aşağıda: {len(manual)}",
        f"- Tek elemanlı inci listesi olan kural (çoğu gerçekten tek INCI): {packed}",
        "",
        "## Elle kontrol",
        "",
        "Bileşen kümesi kuraldaki CAS/EC ile birebir tutmadı; bileşen yazılmadı.",
        "",
        "| Kural | CAS/EC | Ayrıntı |",
        "|---|---|---|",
    ]
    lines += [f"| {r} | {nc}/{ne} | {st} |" for r, st, nc, ne in review] or ["| — | — | Yok |"]
    lines += ["", "## Elle biçimlendirilmiş dosyalar için önerilen substance alanı", "",
              "Bu dosyalar elle düzenlendiği için betik yazmadı; aşağıdaki substance bloğu önerilir.", ""]
    for r, sub in manual:
        lines += [f"### {r}", "", "```json", json.dumps(sub, ensure_ascii=False, indent=2), "```", ""]
    if not manual:
        lines.append("Yok.")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"components: toplam {total}, degisen {len(written)}, tek {single}, elle kontrol {len(review)}, "
          f"elle bicimli {len(manual)}, inci bolunen {len(inci_split)} -> {REPORT}")


if __name__ == "__main__":
    sys.exit(main())
