# -*- coding: utf-8 -*-
import sys, os, shutil, collections
sys.path.insert(0,"/home/claude/kozmetik/v1")
sys.path.insert(0,"/home/claude/kozmetik/final/kod")
import openpyxl
from sablon11 import workbook, SURUM
import yeni_vakalar as Y

KAY="/home/claude/kozmetik/gelen"
CIK="/home/claude/kozmetik/final"
VAK=os.path.join(CIK,"vakalar"); os.makedirs(VAK,exist_ok=True)
TARIH="10.12.2026"

# ---------- 1. mevcut indeksi oku
wb=openpyxl.load_workbook(os.path.join(KAY,"z1/GF_48_100_Yeni_53_Vaka/00_INDEX.xlsx"),data_only=True)
ws=wb["Tum_100_Vaka"]; rows=[list(r) for r in ws.iter_rows(values_only=True)]
hi=[i for i,r in enumerate(rows) if r and r[0]=="Vaka Kodu"][0]
H=rows[hi]; D=[r for r in rows[hi+1:] if r[0] and str(r[0]).startswith("GF-")]
def ix(n): return H.index(n)
IK,IAD,IDOS,IURN=ix("Test Kategorisi"),ix("Urun Adi"),ix("Dosya Adi"),ix("Urun Adi")
IALT,IKOK,IBOL=ix("Alt Kategori / Senaryo"),ix("Koken"),ix("Veri Seti Bolumu")
IKAR,IKID,IGER,IKAYN=ix("Beklenen Karar"),ix("Ilgili Mevzuat / Kural ID"),ix("Beklenen Karar Gerekcesi"),ix("Kaynak")
IYET,IKAT,IDUR,IBLG,IYAS,IFRM=ix("Yetki Alani"),ix("Urun Kategorisi"),ix("Durulanan"),ix("Uygulama Bolgesi"),ix("Hedef Yas Grubu"),ix("Urun Formu")
IDEG,IARZ,ITOP=ix("Degerlendirme Tarihi"),ix("Ilk Piyasaya Arz"),ix("Formul Toplami")

kayit={r[0]:r for r in D}

# ---------- 2. kategori yeniden atamasi
# Eski G (GF-93..GF-100) = veri kalitesi -> yeni H kategorisi (forma ek)
ESKI_G=[k for k,r in kayit.items() if r[IK]=="G"]
for k in ESKI_G: kayit[k][IK]="H"

# C ve D fazlasini ek kumeye tasi: ayni kural ID'si baska bir cekirdek vakada zaten varsa once o gider
def fazla_sec(kat, hedef):
    adaylar=[k for k,r in kayit.items() if r[IK]==kat]
    adaylar.sort()
    sayac=collections.Counter(kayit[k][IKID] for k in adaylar)
    # tekrar eden kural ID'leri olan vakalar once ek kumeye
    puan=lambda k:(-sayac[kayit[k][IKID]], k)
    adaylar.sort(key=puan)
    return adaylar[:len(adaylar)-hedef]

EK_C=fazla_sec("C",15); EK_D=fazla_sec("D",10)
for k in EK_C+EK_D: kayit[k][IK]=kayit[k][IK]+"-ek"

# ---------- 3. telif / koken duzeltmesi
TELIF={"Flick":("Sentetik (literatur esinli - Flick Vol.2)",
   "Cosmetic and Toiletry Formulations Vol.2 (E.W. Flick, Noyes Publications, 1992) telifli bir eserdir; "
   "formulasyon ACIK LISANSLA yeniden yayimlanamaz. Bu vaka yalnizca senaryo esini olarak kullanilmis, "
   "oranlar proje ekibince yeniden olusturulmustur.")}
for k,r in kayit.items():
    if "Flick" in str(r[IKOK]):
        r[IKOK]=TELIF["Flick"][0]
        r[IKAYN]=str(r[IKAYN])+" | TELIF NOTU: "+TELIF["Flick"][1]

# ---------- 4. yeni vakalari ekle
YENI=[]
for grup in (Y.A_UCLU, Y.G_VAKA, Y.I_VAKA):
    for (kod,ad,kat,alt,rows_,ukat,dur,blg,frm,kar,kid,ger,kayn) in grup:
        YENI.append(dict(kod=kod,ad=ad,kat=kat,alt=alt,rows=rows_,ukat=ukat,dur=dur,
                         blg=blg,frm=frm,kar=kar,kid=kid,ger=ger,kayn=kayn))

# ---------- 5. yeni vaka dosyalarini uret
def bol(rows):
    formul=[]; icerik=[]; gor=set()
    for r in rows:
        faz,hm,ad,ted,h,islev,inci,cas,ec,b,bmax,kay,sat,nano,ac=r
        if hm not in gor:
            gor.add(hm)
            dk="Evet" if kay=="dogal_kompleks_madde" else "Hayir"
            formul.append([faz,hm,ad,ted,h,islev,dk,"",""])
        icerik.append([hm,inci,cas,ec,b,bmax,kay,sat,nano,ac])
    # bilesim durumu
    top=collections.defaultdict(float)
    for i in icerik:
        if i[7]=="bilesim": top[i[0]]+=i[4]
    for f in formul:
        s=top.get(f[1],0.0)
        f[7]="tam" if abs(s-100.0)<0.01 else ("kismi" if s>0 else "beyan_edilmemis")
    return formul,icerik

def dosya_adi(kod,ad):
    t="".join(c if (c.isalnum() or c in " -_") else "" for c in ad).strip().replace(" ","_")
    return f"{kod}_{t[:60]}.xlsx"

uretilen={}
for v in YENI:
    formul,icerik=bol(v["rows"])
    urun=dict(urun_kodu=v["kod"],urun_adi=v["ad"],yetki_alani="Her ikisi",
              urun_kategorisi=v["ukat"],durulanan_mi=v["dur"],uygulama_bolgesi=v["blg"],
              hedef_yas_grubu="Genel",urun_formu=v["frm"],degerlendirme_tarihi=TARIH,
              arz_durumu="Henuz arz edilmedi (gelistirme)",arz_tarihi="-",reaksiyon_var_mi="Hayir")
    w=workbook(urun=urun,formul=formul,icerik=icerik)
    fn=dosya_adi(v["kod"],v["ad"]); w.save(os.path.join(VAK,fn)); uretilen[v["kod"]]=fn

# ---------- 6. mevcut 100 dosyayi kopyala
for k,r in kayit.items():
    src=os.path.join("/home/claude/kozmetik/tum100",r[IDOS])
    if os.path.exists(src): shutil.copy(src,os.path.join(VAK,r[IDOS]))
    else: print("EKSIK DOSYA:",r[IDOS])

print("yeni uretilen:",len(uretilen),"| toplam dosya:",len(os.listdir(VAK)))
import json
json.dump({"kayit":{k:[("" if x is None else x) for x in v] for k,v in kayit.items()},
           "H":H,"yeni":[{kk:vv for kk,vv in v.items() if kk!="rows"} for v in YENI],
           "uretilen":uretilen},
          open(os.path.join(CIK,"ara.json"),"w"),ensure_ascii=False)
