"""
substance.is_group ve substance.matching iki AYRI sorudur; biri otekini belirlemez.

- is_group: girdi bir madde AILESINI mi kapsiyor? Yalniz ADIN METNINDEN okunur ("... and its salts", "... compounds",
  "Barbiturates", "... ve tuzları", "... bileşikleri", "İnorganik sülfitler ve bisülfitler"). Tanimlayici (CAS/EC)
  varligi grup kaniti DEGILDIR: EU-II-1155 tekil bir azo boyasidir, CAS'i yok ama EC'si var -> grup degil.
- matching: motor maddeyi tanimlayiciyla eslestirebilir mi? Yalniz tanimlayici durumundan: CAS, INCI ve colour_index
  UCU de yoksa "manual_review"; aksi halde alan YAZILMAZ (yokluk = tanimlayiciyla eslestirme; kullanici karari).
  colour_index Ek IV'te kimliktir (281 kaydin tek tanimlayicisi): Ek IV istisna degil, kural genel.
- Ek IV: "... and its insoluble barium, strontium and zirconium lakes, salts and pigments" ad kuraliyla grup (lakes,
  pigments; TR lakları / lakeleri / pigmentleri). On aciklamadaki tuz/lak hukmu (preamble.json
  colorant_salts_and_lakes) kayit bazinda YAZILMAZ: genel kural tek yerde (Ek II onceligi karariyla ayni kalip).

"Reaction mass of ...", "A mixture of: ...", "Reaction product(s) of/with ..." tek bir madde kimligidir (EC numarali
UVCB / tanimli karisim), aile degil: icindeki cogul SINIF kelimeleri grup sayilmaz.
"""
import re

# Acik aile ifadeleri. Tekil tuz ("X, sodium salt", "and its tetrahydrochloride salt") belirli maddedir, aile degil.
# Aile kelimesi bilesik kelimenin SONUNDA da taninir, YALNIZ COGUL bicimde: "di-C6-8-branched alkylesters" (EU-II-1485),
# "Nitroderivatives" (EU-II-72) aile; "dipentylester" (II-1151), "diester of ..." tekil, belirli madde.
FAMILY_EN = re.compile(
    r"\b(?:and|or)\s+(?:its|their)\s+(?:[\w-]+\s+)?salts\b|\b\w*(?:compounds|derivatives|isomers|esters|salts|lakes|pigments)\b"
    r"|\bderivs\b", re.I)
# Cogul kimyasal sinif adlari tek tek (genel cogul eki KULLANILMAZ: "Anamirta cocculus", "Strontium polycarboxylate"
# tekildir). "galenical preparations" bitkinin bicimidir, madde ailesi degil.
CLASS_EN = re.compile(
    r"\bcomplexes\b|\bspecies\b|\bsubstances\b|\bingredients\b|\bdyes\b|\bmicrofibres\b"
    r"|\b[\w-]*(?:ogens|oids|biotics|otics|urates|borates|benzoates|sulphides|sulfides|sulphites|sulfites"
    r"|amides|anilides|amines|izants)\b"
    r"|\bvaccines\b|\bcells\b|\bwool\b|\bcategory\s+1\s+material\b|\bcarbon\s+tubes\b",
    re.I)

# Turkce karsiliklari (AB-TR ayni girdide ayni sonuc vermeli); cogul + iyelik eki ("bileşikler", "bileşikleri").
# "tuzu" (tekil: "sodyum tuzu") aile DEGILDIR; "saç boyalarında" (urun baglami) sinif adi degildir.
FAMILY_TR = re.compile(
    # Bilesik kelime sonunda da (yalniz cogul "-ler"): "alkilesterleri" (TR-II-1485) aile; "dipentilester" (TR-II-1151),
    # "Hekzilester" (TR-VI-28), "tuzu" tekil. "piroliz-türevleri" (AB "pyrolysis-derived") tireyle bagli niteleyicidir,
    # aile degil (EU/TR-II-633..635)
    r"\b\w*(?:tuzlar|bileşikler|izomerler|esterler|laklar|lakeler|pigmentler)\w*|(?<!-)\b\w*türevler\w*", re.I)
CLASS_TR = re.compile(
    r"\bkompleksler\w*|\btürleri\b|\bspecies\b|\bmaddeler\b|\bboyalar[ıi]?\b|\bmikrofiberler\w*"
    r"|\b[\wçğıöşü’'-]*(?:jenler|oi[dt]ler|biyotikler|otikler|uratlar|boratlar|benzoatlar|sülfürler"
    r"|sülfitler|amidler|anilid[’']?ler|aminler|izanlar)(?:[ıi]|leri)?\b"
    r"|\başılar\b|\bhücre,\s*doku\b|\byün\b|\bkategori\s+1\b|\bkarbon\s+tüpler\b",
    re.I)

# Tek madde kimligi: icindeki cogul SINIF kelimeleri aileye isaret etmez; acik aile ifadesi ("... and its salts",
# "... ve tuzları") yine gruptur (EU/TR-II-1256).
SINGLE_IDENTITY = re.compile(
    r"^\s*(?:A\s+mixture\s+of|Reaction\s+mass(?:es)?\s+of|Reaction\s+products?\s+of)\b|\breaction\s+products?\s+with\b"
    r"|\breaksiyon\s+(?:kütlesi|ürünleri|ürünü)\b|\bkarışımı\b",
    re.I)


def group_phrase(name: str, jurisdiction: str):
    """Adda bulunan grup ifadesi (yoksa None)."""
    text = re.sub(r"\s+", " ", name or "")
    fam, cls = (FAMILY_TR, CLASS_TR) if jurisdiction == "TR" else (FAMILY_EN, CLASS_EN)
    m = fam.search(text)
    if m:
        return m.group(0)
    if SINGLE_IDENTITY.search(text):
        return None
    m = cls.search(text)
    return m.group(0) if m else None


def is_group_name(name: str, jurisdiction: str) -> bool:
    """Adin metninde grup (aile) ifadesi var mi?"""
    return group_phrase(name, jurisdiction) is not None


def set_group_fields(substance: dict, jurisdiction: str) -> dict:
    """is_group adin metninden, matching tanimlayici durumundan (yerinde; anahtarlar yalniz gerekiyorsa yazilir)."""
    substance.pop("is_group", None)
    substance.pop("matching", None)
    if is_group_name(substance.get("name") or "", jurisdiction):
        substance["is_group"] = True
    if not substance.get("cas") and not substance.get("inci") and not substance.get("colour_index"):
        substance["matching"] = "manual_review"
    return substance
