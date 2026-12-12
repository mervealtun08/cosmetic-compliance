# -*- coding: utf-8 -*-
import os,sys,json,shutil,hashlib,collections,random
sys.path.insert(0,"/home/claude/kozmetik/v1"); sys.path.insert(0,"/home/claude/kozmetik/final/kod")
from sablon11 import workbook, SURUM
import openpyxl, ucluler, zor
CIK="/home/claude/kozmetik/final"
ESKI=os.path.join(CIK,"vakalar_v3"); YENI=os.path.join(CIK,"vakalar_v4")
if os.path.exists(YENI): shutil.rmtree(YENI)
os.makedirs(YENI)
V=json.load(open(os.path.join(CIK,"vakalar_v3.json")))
TARIH="10.12.2026"

YAS_OZEL={"Sampuan Salisilik Asit %0,40 (3 yas alti)":"3 yas alti"}
def ekle(lst):
    for t in lst:
        ad,kat,alt,rows,ukat,dur,blg,frm,karar,kid,ger,kayn = t
        V.append(dict(kod="TMP%d"%len(V),kkod="",eski_kod="(yeni v4)",dosya=None,ad=ad,kat=kat,alt=alt,
          koken="Sentetik (mevzuat temelli, gercek iskelet uzerine)",yetki="Her ikisi",ukat=ukat,dur=dur,
          blg=blg,yas=YAS_OZEL.get(ad,"Genel"),frm=frm,deg=TARIH,arz="-",kar=karar,kid=kid,ger=ger,kayn=kayn,
          top="100.00",bol="Ek kume (bolmeye dahil degil)",
          dog_durum="Ic kontrol tamamlandi - uzman dogrulamasi BEKLIYOR",dog_kisi="",dog_tarih="",
          altin="Hayir - uzman onayi alinana kadar kesin altin standart degildir",_rows=rows))
ekle(ucluler.UCLU); ekle(zor.J)
assert len(V)==200, len(V)

# ---- karisik numaralandirma (kategori numaradan ANLASILMASIN)
rnd=random.Random(20261210)
sira=list(range(len(V))); rnd.shuffle(sira)
SAY=collections.Counter()
for yeni_no,i in enumerate(sira,1):
    v=V[i]; v["eski_kod_v3"]=v["kod"]; v["kod"]=f"GF-{yeni_no:03d}"
for v in V:
    SAY[v["kat"]]+=1; v["kkod"]=f"{v['kat']}-{SAY[v['kat']]:02d}"
V.sort(key=lambda v:int(v["kod"].split("-")[1]))

# ---- dosyalar: SADECE NUMARA
def bol(rows):
    formul=[];icerik=[];gor=set()
    for r in rows:
        faz,hm,ad,ted,h,islev,inci,cas,ec,b,bmax,kay,sat,nano,ac=r[:15]
        if hm not in gor:
            gor.add(hm); formul.append([faz,hm,ad,ted,h,islev,"Evet" if kay=="dogal_kompleks_madde" else "Hayir","",""])
        icerik.append([hm,inci,cas,ec,b,bmax,kay,sat,nano,ac])
    t=collections.defaultdict(float)
    for i in icerik:
        if i[7]=="bilesim": t[i[0]]+=i[4]
    for f in formul:
        s=t.get(f[1],0.0); f[7]="tam" if abs(s-100)<0.01 else ("kismi" if s>0 else "beyan_edilmemis")
    return formul,icerik

for v in V:
    yd=v["kod"]+".xlsx"; hedef=os.path.join(YENI,yd)
    if v.get("_rows"):
        formul,icerik=bol(v["_rows"])
        urun=dict(urun_kodu=v["kod"],urun_adi=v["ad"],yetki_alani=v["yetki"],urun_kategorisi=v["ukat"],
            durulanan_mi=v["dur"],uygulama_bolgesi=v["blg"],hedef_yas_grubu=v["yas"],urun_formu=v["frm"],
            degerlendirme_tarihi=v["deg"],arz_durumu="Henuz arz edilmedi (gelistirme)",arz_tarihi="-",
            reaksiyon_var_mi="Hayir")
        workbook(urun=urun,formul=formul,icerik=icerik).save(hedef)
    else:
        shutil.copy(os.path.join(ESKI,v["dosya"]),hedef)
        wb=openpyxl.load_workbook(hedef); ws=wb["Formulasyon"]
        for r in ws.iter_rows(min_row=1,max_row=12):
            for c in r:
                if c.value==v["eski_kod_v3"]: c.value=v["kod"]
        wb.save(hedef)
    v["dosya"]=yd
    v["sha"]=hashlib.sha256(open(hedef,"rb").read()).hexdigest()
    v.pop("_rows",None)

# ---- 70/30: cekirdek 100 degismedi, yeniden dogrula
cek=[v for v in V if v["kat"] in list("ABCDEFG")]
b=collections.Counter(v["bol"] for v in cek)
g=collections.defaultdict(set)
for v in cek: g[(v["kat"],str(v["kid"]))].add(v["bol"])
leak=sum(1 for s in g.values() if len(s)>1)
json.dump(V,open(os.path.join(CIK,"vakalar_v4.json"),"w"),ensure_ascii=False,indent=1)
print("toplam:",len(V),"| dosya:",len(os.listdir(YENI)))
print("cekirdek bolme:",dict(b),"| kural sizintisi:",leak)
print("kategori:",dict(sorted(collections.Counter(v['kat'] for v in V).items())))
print("tekrar eden sha:",[k for k,c in collections.Counter(v['sha'] for v in V).items() if c>1] or "yok")
# numaradan kategori anlasiliyor mu? ardisik ayni kategori en uzun seri
mx=1;cur=1
for i in range(1,len(V)):
    cur = cur+1 if V[i]["kat"]==V[i-1]["kat"] else 1
    mx=max(mx,cur)
print("en uzun ardisik ayni-kategori serisi:",mx)
