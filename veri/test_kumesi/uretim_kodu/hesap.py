# -*- coding: utf-8 -*-
"""Her vaka dosyasini okuyup C(i) = SUM[ H(j) x B(i,j) / 100 ] degerlerini KOD ile hesaplar."""
import os, json, collections, openpyxl
CIK="/home/claude/kozmetik/final"; VAK=os.path.join(CIK,"vakalar_v4")
V=json.load(open(os.path.join(CIK,"vakalar_v4.json")))

def oku(p):
    ws=openpyxl.load_workbook(p,data_only=True)["Formulasyon"]
    R=[[("" if c is None else c) for c in r] for r in ws.iter_rows(values_only=True)]
    def band(t):
        for i,r in enumerate(R):
            if r and str(r[0]).strip().startswith(t): return i
        return None
    i2,i3=band("2 - FORMUL"),band("3 - HAM MADDE ICERIKLERI")
    formul=[]; 
    for r in R[i2+2:i3]:
        if str(r[1]).strip(): formul.append(r)
    icerik=[]
    for r in R[i3+2:]:
        if str(r[0]).strip(): icerik.append(r)
    return formul,icerik

def f(x):
    try: return float(str(x).replace(",","."))
    except: return None

sonuc=[]
for v in V:
    p=os.path.join(VAK,v["dosya"])
    if not os.path.exists(p): continue
    formul,icerik=oku(p)
    Hj={}
    for r in formul:
        h=f(r[4])
        if h is not None: Hj.setdefault(str(r[1]).strip(),h)
    pay=collections.defaultdict(list)
    for r in icerik:
        hm=str(r[0]).strip(); inci=str(r[1]).strip()
        if not inci: continue
        b=f(r[4]); bmax=f(r[5]); h=Hj.get(hm)
        if h is None or b is None: continue
        bm=bmax if bmax is not None else b
        pay[inci].append((hm,h,b,bm,str(r[6]),str(r[7])))
    for inci,lst in sorted(pay.items()):
        cmin=sum(h*b/100.0 for _,h,b,_,_,_ in lst)
        cmax=sum(h*bm/100.0 for _,h,_,bm,_,_ in lst)
        adim=" + ".join(f"{hm}: %{h:g} x {b:g}/100 = %{h*b/100:.6g}" for hm,h,b,_,_,_ in lst)
        sonuc.append(dict(kod=v["kod"],kat=v["kat"],inci=inci,kaynak_sayisi=len(lst),
            C_min=round(cmin,6),C_max=round(cmax,6),adimlar=adim,
            kaynak_tipleri="; ".join(sorted(set(x[4] for x in lst))),
            satir_tipleri="; ".join(sorted(set(x[5] for x in lst)))))
json.dump(sonuc,open(os.path.join(CIK,"hesap_v4.json"),"w"),ensure_ascii=False)
print("hesaplanan INCI satiri:",len(sonuc))
cok=[s for s in sonuc if s["kaynak_sayisi"]>=2]
print("coklu kaynaktan gelen (carry-over) INCI:",len(cok),"| etkilenen vaka:",len(set(s['kod'] for s in cok)))
