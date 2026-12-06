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
from docx_text import cell_text, paragraph_text
import sys
import warnings
from pathlib import Path

import docx
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from amendments import CONSOLIDATED_HTML
from rule_protection import Guard
from source_text import split_inci_joiners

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
        # "+" / "," baglac artigi ad parcasi degildir (EU-III-250 "HC Red No 10 +", V-17 "Phenyl Mercuric Acetate,")
        for x in [y for z in part.split(";") for y in split_inci_joiners(z)]:
            x = clean_name(x) if x.strip() else None
            if not x:
                continue
            x = re.sub(r"^(?:and|ve)\s+", "", x, flags=re.I)  # "and Hydroxypropyl-..." (EU-III-384)
            # Ayni paragrafta iki ad: "Indigofera tinctoria leaf Indigofera tinctoria leaf powder" (EU-III-320)
            mrep = re.match(r"^((\S+ \S+)\b.*?)\s+(\2\b.*)$", x)
            if mrep and not x.startswith("("):
                first, second = mrep.group(1).strip(), mrep.group(3).strip()
                # V-17 "Phenyl Mercuric Acetate, Phenyl Mercuric Benzoate": ayirici virgul ilk ada ait degil
                for y in [z for w in (first, second) for z in split_inci_joiners(w)]:
                    if y not in out:
                        out.append(y)
                continue
            if x.startswith("(") and out:
                # parantezli es anlamli onceki adin devamidir: "cis-Rose ketone 2" + "(cis-beta-Damascone)"
                out[-1] = f"{out[-1]} {x}"
                continue
            if x not in out:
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


def slot_components(cas, ec):
    """
    H8 (v1.4): tek satirda CAS ve EC hucreleri AYNI ayracla (';' ya da '/') AYNI sayida yuvaya bolunuyorsa
    yuva i'deki CAS'lar yuva i'deki EC'lerle ayni maddeye aittir; bos yuva kaynaktaki acik 'karsiligi yok'tur.
      TR-III-124: CAS "9005-90-7; 8006-64-2; 8052-14-0" / EC "232-688-5; 232-350-7;" -> 3 bilesen, ucuncusunun EC'si yok
    Yapi yoksa (ayrac yok, yuva sayilari farkli, bos bilesen) None: eslesme kaynakta yoktur, uydurulmaz.
    Ad yazilmaz (TR satir sonu kaymasi, DECISIONS 63); amac yalniz CAS-EC eslesmesi.
    """
    for d in (";", "/"):
        if d not in cas or d not in ec:
            continue
        cs, es = cas.split(d), ec.split(d)
        if len(cs) != len(es) or len(cs) < 2:
            return None
        comps = []
        for c_, e_ in zip(cs, es):
            comp = {"cas": [norm_num(x) for x in re.findall(CAS_TOKEN, c_)],
                    "ec": [norm_num(x) for x in re.findall(EC_TOKEN, e_)]}
            if not comp["cas"] and not comp["ec"]:
                return None
            comps.append(comp)
        return comps
    return None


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

def tight_text(el):
    """Satir ici etiketleri bosluksuz birlestirir; yalniz ust simge (<sup>) oncesine bosluk koyar.
    'C<sub>10-13</sub>' -> 'C10-13'; '0<sup>2,6</sup>' -> '0 2,6' (von Baeyer gosterimi okunur kalir)."""
    out = []
    for node in el.descendants:
        if isinstance(node, str) and not getattr(node, "name", None):
            text = str(node)
            par = node.parent
            is_sup = par is not None and (par.name == "sup" or "superscript" in (par.get("class") or []))
            if is_sup and out and not out[-1].endswith(" "):
                text = " " + text
            out.append(text)
    return "".join(out)


def eu_grid():
    """
    {(annex, ref): [{"cells": [sutun metni, ...], "parts": [[<p> paragraflari], ...]}, ...]}
    Konsolide HTML ek tablolari; rowspan hucreleri asagi tasinir, ▼ isaret satirlari atlanir.
    enrich_components ve build_review (kaynaktan yeniden okuma) ortak kullanir.
    """
    soup = BeautifulSoup(Path(CONSOLIDATED_HTML).read_text(encoding="utf-8"), "lxml")
    heads = {a: soup.find(string=re.compile(rf"^\s*ANNEX {a}\s*$")) for a in EU_LAYOUT}
    order = ["II", "III", "IV", "V", "VI"]
    out = {}
    for idx, annex in enumerate(order):
        ncols = EU_LAYOUT[annex][0]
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
                if len(tds) == 1 and (not carry or MARKER_ONLY_RE.match(tds[0].get_text(" ", strip=True))):
                    for col in list(carry):
                        carry[col][0] -= 1
                        if carry[col][0] == 0:
                            del carry[col]
                    continue
                row, parts, tight, it = [], [], [], iter(tds)
                for col in range(ncols):
                    if col in carry:
                        row.append(carry[col][1])
                        parts.append(carry[col][2])
                        tight.append(carry[col][3])
                        carry[col][0] -= 1
                        if carry[col][0] == 0:
                            del carry[col]
                        continue
                    td = next(it, None)
                    if td is None:
                        row.append("")
                        parts.append([])
                        tight.append("")
                        continue
                    t = clean(td.get_text(" ", strip=True))
                    ps = [clean(x.get_text(" ", strip=True)) for x in td.find_all("p")] or [t]
                    ps = [x for x in ps if x]
                    # "tight": satir ici etiketler (<i>, <sub>) bosluksuz; yalniz paragraflar bosluklu
                    # ("S-metolachlor", "C10-13" -- get_text(" ") "S -metolachlor" yapiyordu)
                    tt = " ".join(clean(tight_text(x)) for x in td.find_all("p")) or clean(tight_text(td))
                    span = int(td.get("rowspan", 1))
                    if span > 1:
                        carry[col] = [span - 1, t, ps, tt]
                    row.append(t)
                    parts.append(ps)
                    tight.append(tt)
                m = re.fullmatch(r"(\d+[a-z]?)", row[0])
                if m:
                    current = (annex, m.group(1))
                    out.setdefault(current, [])
                elif row[0] or current is None:
                    continue
                out[current].append({"cells": row, "parts": parts, "tight": tight})
    return out


def eu_rows():
    """{(annex, ref): [(name_parts, inci_parts|None, cas_parts, ec_parts), ...]}"""
    out = {}
    for key, rows in eu_grid().items():
        _, ni, ii, ci, ei = EU_LAYOUT[key[0]]
        out[key] = [([r["cells"][ni]], r["parts"][ii] if ii is not None else None, [r["cells"][ci]], [r["cells"][ei]])
                    for r in rows]
    return out


def tr_grid():
    """
    {(annex, ref): [{"cells": [[paragraflar], ...], "loc": (tablo_no, satir_no)}, ...]}
    TR Word ek tablolari; Word otomatik numaralandirmasi (docx_text) dahil.
    """
    document = docx.Document(str(TR_DOCX))
    out = {}
    for annex, tables in TR_TABLES.items():
        ncols = TR_LAYOUT[annex][0]
        current = None
        for t in tables:
            for ri, row in enumerate(document.tables[t].rows):
                cells, prev = [], None
                for c in row.cells:
                    if c._tc is prev:
                        continue
                    prev = c._tc
                    cells.append([clean(paragraph_text(p)) for p in c.paragraphs if clean(paragraph_text(p))])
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
                out[current].append({"cells": cells, "loc": (t, ri)})
    return out


def tr_rows():
    out = {}
    for key, rows in tr_grid().items():
        _, ni, ii, ci, ei = TR_LAYOUT[key[0]]
        lst = []
        for r in rows:
            cells = r["cells"]
            inci = [" ".join(cells[ii])] if ii is not None and cells[ii] else ([] if ii is not None else None)
            lst.append((cells[ni], inci, cells[ci], cells[ei]))
        out[key] = lst
    return out


# ---------- kurallara uygulama ----------

def build(rows, wrap_merge=False):
    comps = []
    for name, inci, cas, ec in normalize_rows(rows, wrap_merge):
        idx = by_index(name, cas, ec)
        if idx is not None:
            comps.extend(idx)  # [n] dizinli: ad/CAS/EC eslesmesi kaynakta acik
            continue
        row = row_components(name, inci, cas, ec)
        indexed = len(set(INDEX_RE.findall(cas)) | set(INDEX_RE.findall(ec))) == 1  # ad [n] dizininden (TR-II-1151)
        if wrap_merge and not indexed:
            # TR Word: ad satir sonunda kelime ortasindan bolunebiliyor (TR-V-39 "Methylchloroisothiazo" / "linone")
            for c in row:
                c.pop("name", None)
            row = [c for c in row if c.get("cas") or c.get("ec") or c.get("inci")]
        comps.extend(row)
    return comps


def tr_inci_from_eu(comps, eu_comps):
    """TR bilesen INCI'si yalniz AB karsiliginin ayni CAS'taki INCI'siyle harf harf ayniysa tutulur (AB yazimiyla)."""
    by_cas = {}
    for c in eu_comps or []:
        for cas in c.get("cas", []):
            if c.get("inci"):
                by_cas[cas] = c["inci"]
    for c in comps:
        inci = c.pop("inci", None)
        if not inci:
            continue
        for cas in c.get("cas", []):
            eu = by_cas.get(cas)
            if eu and squash(eu) == squash(inci):
                c["inci"] = eu
                break
    return comps


def squash(s):
    """Icerik karsilastirmasi: bosluk, ';', ',', tire, ayri duran '+' ve 'and'/'ve' baglaclari yok sayilir."""
    s = re.sub(r"(?:^|\s)\(?(?:and|ve)\)?(?=\s)", " ", s or "", flags=re.I)  # "(and)" de baglactir (EU-V-39)
    s = re.sub(r"(?:^|\s)\+(?=\s|$)", " ", s)  # TR-III-250 "HC Red No 10 HC Red No 11 +" (baglac yeri kaymis)
    return re.sub(r"[\s;,\-‐]", "", s).lower()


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
    comps = [c for c in comps if c.get("cas") or c.get("ec") or c.get("inci") or c.get("name")]
    if len(comps) < 2:
        return None, "tek"
    ns["components"] = [{k: c[k] for k in ("name", "inci", "cas", "ec") if k in c} for c in comps]
    return new, "yazildi"


def split_inci(rule, candidates, allow_same_length=False):
    """
    Duz inci'yi, icerigi degistirmeden (harf dizisi ayni) daha ayrintili bir listeyle degistirir.
    allow_same_length (TR, aday AB listesi): ayni eleman sayisinda da AB yazimi kullanilir; TR'deki satir sonu
    bosluk/tireleri ('Methoxypropylami no', 'Hydroxyethy-laminoanisole') boylece temizlenir.
    """
    current = rule["substance"].get("inci")
    if not current:
        return rule
    for cand in candidates:
        longer = len(cand or []) > len(current) or (allow_same_length and cand and cand != current)
        if cand and longer and squash(" ".join(cand)) == squash(" ".join(current)):
            new = json.loads(json.dumps(rule))
            new["substance"]["inci"] = cand
            return new
    return rule


def main():
    sources = {"EU": eu_rows(), "TR": tr_rows()}
    written, single, review, manual, inci_split = [], 0, [], [], []
    slot_built, pairing_none = [], []  # H8 (v1.4)
    eu_inci, eu_comps = {}, {}
    guard = Guard("enrich_components.py")
    for path in sorted(Path("rules").glob("*/*.json")):  # once eu/, sonra tr/ (TR, AB bolmesini kullanir)
        text = path.read_text(encoding="utf-8")
        rule = json.loads(text)
        s = rule["substance"]
        rows = sources[rule["jurisdiction"]].get((rule["annex"], rule["entry"])) or []
        new = json.loads(text)
        new["substance"].pop("components", None)
        new["substance"].pop("cas_ec_pairing", None)  # v1.4: her calismada yeniden belirlenir

        if rows and (len(s["cas"]) > 1 or len(s["ec"]) > 1):
            comps = build(rows, wrap_merge=rule["jurisdiction"] == "TR")
            if rule["jurisdiction"] == "TR":
                comps = tr_inci_from_eu(comps, eu_comps.get(rule.get("eu_counterpart")))
            withc, status = apply(new, comps)
            norm = normalize_rows(rows, rule["jurisdiction"] == "TR")
            if status == "tek" and rule["annex"] != "II" and s["cas"] and s["ec"] and len(s["cas"]) != len(s["ec"]) \
                    and len(norm) == 1:  # hizasizlik = iki dizi de dolu ve uzunluklar farkli (validate_rules ile ayni)
                # H8: hizasiz duz diziler. Once kaynak hucrelerdeki acik yuva yapisi (';' / '/') denenir
                slots = slot_components(norm[0][2] or "", norm[0][3] or "")
                s_new, _ = apply(new, slots) if slots else (None, "tek")
                if s_new is not None:  # yuva yapisi duz dizilerle birebir ayni kumeyi verdi
                    withc, status = s_new, "yazildi"
                    slot_built.append(rule["rule_id"])
                else:
                    # Eslesme kaynakta YOK: duz diziler kume olarak dogru; konumsal eslestirme (zip) yapilmaz
                    new["substance"]["cas_ec_pairing"] = "not_in_source"
                    pairing_none.append(rule["rule_id"])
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
        new = split_inci(new, candidates, allow_same_length=rule["jurisdiction"] == "TR")
        if new["substance"].get("inci") != before:
            inci_split.append(rule["rule_id"])
        if rule["jurisdiction"] == "EU":
            eu_inci[rule["rule_id"]] = new["substance"].get("inci")
            eu_comps[rule["rule_id"]] = new["substance"].get("components")

        canonical = json.dumps(rule, ensure_ascii=False, indent=2) + "\n" == text
        if new != rule and not canonical:
            manual.append((rule["rule_id"], new["substance"]))
            continue
        if new != rule and guard.write(path, json.loads(text), new,
                                       json.dumps(new, ensure_ascii=False, indent=2) + "\n"):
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
    lines += ["", "## Hizasız CAS/EC dizileri (H8, v1.4)", "",
              "Ek III–VI, components yok, CAS ve EC sayısı farklı kayıtlar. Kaynak hücreler aynı ayraçla (';' / '/') "
              "aynı sayıda yuvaya bölünüyorsa yuva bazında components kuruldu; bölünmüyorsa eşleşme kaynakta yoktur, "
              "düz diziler küme olarak doğrudur ve substance.cas_ec_pairing = \"not_in_source\" yazıldı (zip yapılmaz).", "",
              f"- Yuva yapısından components kurulan: **{len(slot_built)}** {', '.join(slot_built) or '—'}",
              f"- Eşleşme kaynakta yok (cas_ec_pairing=not_in_source): **{len(pairing_none)}** "
              f"{', '.join(pairing_none) or '—'}"]
    lines += ["", "## Elle biçimlendirilmiş dosyalar için önerilen substance alanı", "",
              "Bu dosyalar elle düzenlendiği için betik yazmadı; aşağıdaki substance bloğu önerilir.", ""]
    for r, sub in manual:
        lines += [f"### {r}", "", "```json", json.dumps(sub, ensure_ascii=False, indent=2), "```", ""]
    if not manual:
        lines.append("Yok.")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    guard.finish()
    print(f"components: toplam {total}, degisen {len(written)}, tek {single}, elle kontrol {len(review)}, "
          f"elle bicimli {len(manual)}, inci bolunen {len(inci_split)}; H8 yuvadan bilesen {len(slot_built)}, "
          f"eslesme kaynakta yok {len(pairing_none)} -> {REPORT}")


if __name__ == "__main__":
    sys.exit(main())
