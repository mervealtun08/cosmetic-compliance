# -*- coding: utf-8 -*-
import json, os, collections, random, hashlib
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

CIK="/home/claude/kozmetik/final"; VAK=os.path.join(CIK,"vakalar")
A=json.load(open(os.path.join(CIK,"ara.json")))
H=A["H"]; kayit=A["kayit"]; yeni=A["yeni"]; uretilen=A["uretilen"]
def ix(n): return H.index(n)

CEKIRDEK=["A","B","C","D","E","F","G"]
KAT_AD={"A":"Konsantrasyon siniri senaryolari (sinir alti / tam sinir / sinir ustu)",
 "B":"Coklu ham madde birikimi (>=2 kaynaktan ayni bilesen, carry-over)",
 "C":"Urun kategorisine bagli kosullu hukum (rinse-off / leave-on)",
 "D":"Cift islevli bilesen (Ek IV + Ek V cakismasi)",
 "E":"Yururluk tarihi gecisi (eski <-> yeni sinir degeri)",
 "F":"AB - TR mevzuat farki (Kozmetik Yonetmeligi Madde 6 sapmalari)",
 "G":"Alerjen beyan senaryolari (Reg. (EU) 2023/1545, Ek III, 82 koku alerjeni)",
 "C-ek":"EK KUME - Urun kategorisi (cekirdek kota disi ek dogrulama vakalari)",
 "D-ek":"EK KUME - Cift islevli bilesen (cekirdek kota disi ek dogrulama vakalari)",
 "H":"EK KUME - Eksik, tutarsiz ve belirsiz veri girisi (girdi dogrulama)",
 "I":"EK KUME - Piyasa gozetimi / Safety Gate bildirimi (nitel vaka)"}
HEDEF={"A":30,"B":15,"C":15,"D":10,"E":10,"F":10,"G":10}

# ---------- tum vakalari tek listeye topla
V=[]
for k in sorted(kayit, key=lambda x:int(x.split("-")[1])):
    r=kayit[k]
    V.append(dict(kod=k,dosya=r[ix("Dosya Adi")],ad=r[ix("Urun Adi")],kat=r[ix("Test Kategorisi")],
      alt=r[ix("Alt Kategori / Senaryo")],koken=r[ix("Koken")],yetki=r[ix("Yetki Alani")],
      ukat=r[ix("Urun Kategorisi")],dur=r[ix("Durulanan")],blg=r[ix("Uygulama Bolgesi")],
      yas=r[ix("Hedef Yas Grubu")],frm=r[ix("Urun Formu")],deg=r[ix("Degerlendirme Tarihi")],
      arz=r[ix("Ilk Piyasaya Arz")],kar=r[ix("Beklenen Karar")],kid=r[ix("Ilgili Mevzuat / Kural ID")],
      ger=r[ix("Beklenen Karar Gerekcesi")],kayn=r[ix("Kaynak")],top=r[ix("Formul Toplami")]))
for v in yeni:
    V.append(dict(kod=v["kod"],dosya=uretilen[v["kod"]],ad=v["ad"],kat=v["kat"],alt=v["alt"],
      koken="Sentetik (mevzuat/kilavuz temelli, gercek iskelet uzerine)",yetki="Her ikisi",
      ukat=v["ukat"],dur=v["dur"],blg=v["blg"],yas="Genel",frm=v["frm"],deg="10.12.2026",arz="-",
      kar=v["kar"],kid=v["kid"],ger=v["ger"],kayn=v["kayn"],top="100.00"))

cek=[v for v in V if v["kat"] in CEKIRDEK]
ek=[v for v in V if v["kat"] not in CEKIRDEK]
say=collections.Counter(v["kat"] for v in cek)
assert all(say[k]==HEDEF[k] for k in HEDEF), say
assert len(cek)==100, len(cek)

# ---------- 70/30 bolme: KURAL BAZLI (ayni kural ID'si hep ayni tarafta -> sizinti yok)
rnd=random.Random(1002)
gruplar=collections.defaultdict(list)
for v in cek: gruplar[(v["kat"],str(v["kid"]))].append(v)
for kat in CEKIRDEK:
    gk=[g for g in gruplar if g[0]==kat]; rnd.shuffle(gk)
    hedef_test=round(HEDEF[kat]*0.30); n=0
    for g in gk:
        if n+len(gruplar[g])<=hedef_test:
            for v in gruplar[g]: v["bol"]="Bagimsiz Test (%30)"
            n+=len(gruplar[g])
        else:
            for v in gruplar[g]: v.setdefault("bol","Gelistirme (%70)")
for v in cek: v.setdefault("bol","Gelistirme (%70)")
for v in ek: v["bol"]="Ek kume (bolmeye dahil degil)"
bs=collections.Counter(v["bol"] for v in cek)
print("70/30:",dict(bs))

# ---------- dogrulama sutunlari (DURUST)
for v in V:
    v["dog_durum"]="Ic kontrol tamamlandi - uzman dogrulamasi BEKLIYOR"
    v["dog_kisi"]=""; v["dog_tarih"]=""
    v["altin"]="Hayir - uzman onayi alinana kadar kesin altin standart degildir"
    if v["kat"]=="I":
        v["altin"]="Hayir - nicel bilesim yok; nitel (varlik temelli) vaka"

# ---------- SHA-256
for v in V:
    p=os.path.join(VAK,v["dosya"])
    v["sha"]=hashlib.sha256(open(p,"rb").read()).hexdigest() if os.path.exists(p) else "DOSYA YOK"

json.dump(V,open(os.path.join(CIK,"vakalar.json"),"w"),ensure_ascii=False,indent=1)
print("toplam vaka:",len(V),"| cekirdek:",len(cek),"| ek:",len(ek))
print("kategori:",dict(collections.Counter(v["kat"] for v in V)))
