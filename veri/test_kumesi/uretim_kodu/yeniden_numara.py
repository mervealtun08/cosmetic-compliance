# -*- coding: utf-8 -*-
import os,sys,json,shutil,hashlib,collections
sys.path.insert(0,"/home/claude/kozmetik/v1"); sys.path.insert(0,"/home/claude/kozmetik/final/kod")
from sablon11 import workbook, SURUM
import ek_vakalar as E
import openpyxl

CIK="/home/claude/kozmetik/final"
ESKI=os.path.join(CIK,"vakalar"); YENI=os.path.join(CIK,"vakalar_v3")
if os.path.exists(YENI): shutil.rmtree(YENI)
os.makedirs(YENI)
V=json.load(open(os.path.join(CIK,"vakalar.json")))
TARIH="10.12.2026"

# --- A-ek vakalarini uret (gecici klasore)
def bol(rows):
    formul=[];icerik=[];gor=set()
    for faz,hm,ad,ted,h,islev,inci,cas,ec,b,bmax,kay,sat,nano,ac in rows:
        if hm not in gor:
            gor.add(hm)
            formul.append([faz,hm,ad,ted,h,islev,"Evet" if kay=="dogal_kompleks_madde" else "Hayir","",""])
        icerik.append([hm,inci,cas,ec,b,bmax,kay,sat,nano,ac])
    t=collections.defaultdict(float)
    for i in icerik:
        if i[7]=="bilesim": t[i[0]]+=i[4]
    for f in formul:
        s=t.get(f[1],0.0); f[7]="tam" if abs(s-100)<0.01 else ("kismi" if s>0 else "beyan_edilmemis")
    return formul,icerik

for (ad,kat,alt,rows,ukat,dur,blg,frm,kar,kid,ger,kayn) in E.AEK:
    V.append(dict(kod="TMP-"+str(len(V)),dosya=None,ad=ad,kat=kat,alt=alt,
      koken="Sentetik (mevzuat temelli, gercek iskelet uzerine)",yetki="Her ikisi",ukat=ukat,dur=dur,
      blg=blg,yas="Genel",frm=frm,deg=TARIH,arz="-",kar=kar,kid=kid,ger=ger,kayn=kayn,top="100.00",
      bol="Ek kume (bolmeye dahil degil)",
      dog_durum="Ic kontrol tamamlandi - uzman dogrulamasi BEKLIYOR",dog_kisi="",dog_tarih="",
      altin="Hayir - uzman onayi alinana kadar kesin altin standart degildir",
      _rows=rows))

# --- yeni numara atamasi
SIRA=["A","B","C","D","E","F","G","A-ek","C-ek","D-ek","H","I"]
ON={"A":"A","B":"B","C":"C","D":"D","E":"E","F":"F","G":"G",
    "A-ek":"AEK","C-ek":"CEK","D-ek":"DEK","H":"H","I":"I"}
def eski_no(v):
    k=v["kod"]
    return int(k.split("-")[1]) if k.startswith("GF-") else 9999
gruplu=collections.defaultdict(list)
for v in V: gruplu[v["kat"]].append(v)
for k in gruplu: gruplu[k].sort(key=eski_no)

n=0; harita=[]
for kat in SIRA:
    for i,v in enumerate(gruplu.get(kat,[]),1):
        n+=1
        v["eski_kod"]=v["kod"] if v["kod"].startswith("GF-") else "(yeni)"
        v["kod"]=f"GF-{n:03d}"
        v["kkod"]=f"{ON[kat]}-{i:02d}"
        harita.append(v)
assert n==len(V), (n,len(V))

# --- dosyalari yeni adla yaz
def ad_temiz(s):
    s="".join(c if (c.isalnum() or c in " -_") else "" for c in s).strip().replace(" ","_")
    return s[:58].rstrip("_")
for v in harita:
    yd=f"{v['kod']}_{v['kkod']}_{ad_temiz(v['ad'])}.xlsx"
    hedef=os.path.join(YENI,yd)
    if v.get("_rows"):
        formul,icerik=bol(v["_rows"])
        urun=dict(urun_kodu=v["kod"],urun_adi=v["ad"],yetki_alani=v["yetki"],urun_kategorisi=v["ukat"],
            durulanan_mi=v["dur"],uygulama_bolgesi=v["blg"],hedef_yas_grubu=v["yas"],urun_formu=v["frm"],
            degerlendirme_tarihi=v["deg"],arz_durumu="Henuz arz edilmedi (gelistirme)",arz_tarihi="-",
            reaksiyon_var_mi="Hayir")
        workbook(urun=urun,formul=formul,icerik=icerik).save(hedef)
    else:
        shutil.copy(os.path.join(ESKI,v["dosya"]),hedef)
        # urun kodunu dosya icinde de guncelle
        wb=openpyxl.load_workbook(hedef)
        ws=wb["Formulasyon"]
        for r in ws.iter_rows(min_row=1,max_row=12):
            for c in r:
                if c.value==v["eski_kod"]: c.value=v["kod"]
        wb.save(hedef)
    v["dosya"]=yd
    v["sha"]=hashlib.sha256(open(hedef,"rb").read()).hexdigest()
    v.pop("_rows",None)

json.dump(harita,open(os.path.join(CIK,"vakalar_v3.json"),"w"),ensure_ascii=False,indent=1)
print("toplam:",len(harita),"| dosya:",len(os.listdir(YENI)))
for kat in SIRA:
    g=[v for v in harita if v["kat"]==kat]
    if g: print(f"  {kat:5s} {len(g):3d}  {g[0]['kod']} .. {g[-1]['kod']}   ({g[0]['kkod']} .. {g[-1]['kkod']})")
print("tekrar eden sha:",[k for k,c in collections.Counter(v['sha'] for v in harita).items() if c>1] or "yok")
