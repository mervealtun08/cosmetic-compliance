# -*- coding: utf-8 -*-
"""Vaka DOSYALARININ icinden kategori/karar sizintisi yapan metinleri temizler.
   Tanimlayici ad yalnizca indekste kalir."""
import os,json,re,hashlib,openpyxl
CIK="/home/claude/kozmetik/final"; VAK=os.path.join(CIK,"vakalar_v4")
V=json.load(open(os.path.join(CIK,"vakalar_v4.json")))

SIZ=re.compile(r"(sinir\s*(alti|ustu)|tam\s*sinir|esik\s*(alti|ustu)|tuzak|violation|prohibited|"
  r"compliant|boundary|worst\s*case|worstcase|error|missing|inconsistent|undeclared|ambiguous|"
  r"legacy|cutoff|sell\s*through|sellthrough|jurisdiction|difference|exceeds|blank|"
  r"ek\s+[ivx]+\s*s\.|annex|madde\s*\d|azami|yasak|uygun|carry.?over|dagilim\s*beyan|"
  r"molar|donusum|sinir|esik|%\s*0,\d|%\s*\d+,\d)", re.I)

def notr(v):
    k=v["ukat"] if v["ukat"] else "Kozmetik urun"
    return f"{k} numunesi {v['kod']}"

deg=0
for v in V:
    p=os.path.join(VAK,v["dosya"])
    wb=openpyxl.load_workbook(p); ws=wb["Formulasyon"]
    v["ad_tanimlayici"]=v["ad"]          # indekste kalir
    v["ad"]=notr(v)                      # dosyaya yazilan
    chg=False
    for row in ws.iter_rows():
        for c in row:
            if not isinstance(c.value,str): continue
            s=c.value.strip()
            if s==v["ad_tanimlayici"]:
                c.value=v["ad"]; chg=True; continue
            # Aciklama sutunlarindaki sizinti
            if len(s)>12 and SIZ.search(s):
                # tedarikci notu niteligindekileri koru, digerlerini sil
                if re.search(r"tedarikci|supplier|analiz sertifikasi|IFRA|TDS|beyan edilmemis|aralik",s,re.I) \
                   and not re.search(r"ek\s+[ivx]+\s*s\.|annex|azami|sinir|uygun|yasak",s,re.I):
                    continue
                c.value=""; chg=True
    if chg: deg+=1
    wb.save(p)
    v["sha"]=hashlib.sha256(open(p,"rb").read()).hexdigest()
json.dump(V,open(os.path.join(CIK,"vakalar_v4.json"),"w"),ensure_ascii=False,indent=1)
print("temizlenen dosya:",deg,"/",len(V))

# dogrulama: hicbir dosyada sizinti kalmadi mi?
kalan=[]
for v in V:
    ws=openpyxl.load_workbook(os.path.join(VAK,v["dosya"]),data_only=True)["Formulasyon"]
    for row in ws.iter_rows(values_only=True):
        for c in row:
            if isinstance(c,str) and len(c.strip())>12 and SIZ.search(c):
                kalan.append((v["kod"],c.strip()[:70])); break
print("kalan sizinti:",len(kalan))
for k in kalan[:10]: print("  ",k)
