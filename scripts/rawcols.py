"""
H5 (sema v1.4): raw_columns -- Ek III-VI kaynak kosul sutunlari, dort anahtar HER ZAMAN, bos sutun "".
Ek II'de raw_columns YOKTUR (f/g/h/i sutunu yok, yalniz madde kimligi).

Korunan (elle yazilmis) dosyalarda raw_columns yoksa ice aktarici kaynaktan okudugu degerleri ekler: bu, semanin
zorunlu kildigi eksik alanin eklenmesidir (rule_protection ikinci kip, deftere yazilir). Elle bicimli dosyada
yalniz bu blok metin icinde eklenir; diger satirlara dokunulmaz.
"""
import json
import re

RAW_KEYS = ("product_type_body_parts", "max_concentration", "other", "label_warnings")


def raw_columns(product_type, max_concentration, other, label_warnings) -> dict:
    """Dort anahtar, sabit sirada; None -> "" (bos sutun)."""
    vals = (product_type, max_concentration, other, label_warnings)
    return {k: (v or "") for k, v in zip(RAW_KEYS, vals)}


def _object_end(text: str, start: int) -> int | None:
    """text[start] '{' ise eslesen '}' konumu (dize icindeki parantezler sayilmaz)."""
    depth, i, in_str = 0, start, False
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def insert_top_level_after(text: str, anchor: str, key: str, value) -> str | None:
    """
    Ust duzey `anchor` nesnesinin hemen ardina `"key": value` ekler (anchor'in girintisiyle). Baska satira dokunmaz.
    anchor bulunamazsa ya da key zaten varsa None.
    """
    if re.search(rf'^\s*"{re.escape(key)}"\s*:', text, re.M):
        return None
    m = re.search(rf'^([ \t]*)"{re.escape(anchor)}"\s*:\s*\{{', text, re.M)
    if not m:
        return None
    end = _object_end(text, m.end() - 1)
    if end is None:
        return None
    indent = m.group(1)
    body = json.dumps(value, ensure_ascii=False, indent=2).replace("\n", "\n" + indent)
    return text[:end + 1] + f',\n{indent}"{key}": {body}' + text[end + 1:]


def add_missing_raw_columns(path, manual: dict, built: dict, guard) -> bool:
    """
    Korunan dosyada raw_columns yoksa (ya da anahtari eksikse) ice aktaricinin kaynaktan okudugu degerleri ekler.
    Var olan deger degistirilmez (Guard). Yazildiysa True.
    """
    raw = (manual.get("raw_columns") or {})
    want = {k: raw.get(k, built["raw_columns"].get(k, "")) for k in RAW_KEYS}
    if raw == want:
        return False
    new = json.loads(json.dumps(manual))
    text = path.read_text(encoding="utf-8")
    canonical = json.dumps(manual, ensure_ascii=False, indent=2) + "\n" == text
    if "raw_columns" not in manual:
        new = {}
        for k, v in manual.items():  # sira: scope'tan hemen sonra (metin icindeki konumla ayni)
            new[k] = v
            if k == "scope":
                new["raw_columns"] = want
        out = json.dumps(new, ensure_ascii=False, indent=2) + "\n" if canonical else \
            insert_top_level_after(text, "scope", "raw_columns", want)
    else:
        new["raw_columns"] = {**want, **raw}
        out = json.dumps(new, ensure_ascii=False, indent=2) + "\n" if canonical else None
    if out is None or json.loads(out) != new:
        return False
    return guard.write(path, manual, new, out)
