# -*- coding: utf-8 -*-
"""Her vakanin hangi kategoriye NEDEN girdigini aciklayan ayri tablo."""
import os,json,re,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
CIK="/home/claude/kozmetik/final"
V=json.load(open(os.path.join(CIK,"vakalar_v4.json")))
HES=json.load(open(os.path.join(CIK,"hesap_v4.json")))
cok=collections.defaultdict(list)
for h in HES:
    if h["kaynak_sayisi"]>=2: cok[h["kod"]].append((h["inci"],h["kaynak_sayisi"],h["C_max"]))

TANIM={
 "A":("Konsantrasyon siniri senaryolari","Basvuru formu Tablo 2: 'Ek III-VI esik degerleri'. "
   "Vakanin karari, tek bir maddenin konsantrasyonunun bir ek tablosundaki azami degerle karsilastirilmasindan cikar."),
 "B":("Coklu ham madde birikimi","Basvuru formu Tablo 2: 'Carry-over toplama kurali'. "
   "Ayni INCI bileseni EN AZ IKI farkli ham maddeden gelir; karar ancak C(i)=SUM[H(j)xB(i,j)/100] toplandiktan sonra verilebilir."),
 "C":("Urun kategorisine bagli kosullu hukum","Basvuru formu Tablo 2: 'Ek III kisitlama kosullari'. "
   "Ayni konsantrasyon farkli urun tipi, uygulama bolgesi veya yas grubunda FARKLI karar uretir."),
 "D":("Cift islevli bilesen","Basvuru formu Tablo 2: 'Ek IV + Ek V cakismasi'. "
   "Ayni madde birden fazla ekte, birden fazla islevle listelenmistir; motorun hangi hukmu uygulayacagina karar vermesi gerekir."),
 "E":("Yururluk tarihi gecisi","Basvuru formu Tablo 2: 'Mevzuat revizyon tarihleri'. "
   "Karar, degerlendirme tarihine baglidir; ayni formul farkli tarihlerde farkli sonuc verir."),
 "F":("AB - TR mevzuat farki","Basvuru formu Tablo 2: 'Kozmetik Yonetmeligi Madde 6 sapmalari'. "
   "AB ve TR mevzuati bu madde icin ayni hukmu tasimaz; karar yetki alanina baglidir."),
 "G":("Alerjen beyan senaryolari","Basvuru formu Tablo 2: 'Reg. (EU) 2023/1545, Ek III'. "
   "Karar, koku alerjeninin %0,001 (durulanmayan) / %0,01 (durulanan) esigini asip asmadigina ve "
   "etiket yukumluluguunun dogup dogmadigina baglidir."),
 "A-ek":("EK - Konsantrasyon siniri ucsluleri, kota disi","Formdaki A kotasi (30) doludur. 20 ayri dogrulanmis kural, "
   "her biri sinir alti / tam sinir / sinir ustu olmak uzere uc noktada test edilir. Girdi bicimi degisir: saf madde, "
   "on karisim icinde (B(i,j) hesabi) veya iki ayri ham maddeden (carry-over toplamasi)."),
 "J":("EK - Siniflandirma gucluku","Formda karsiligi YOKTUR; ekip tarafindan eklenmistir. Vaka birden fazla kategoriye "
   "ayni anda benzer veya ilk bakista yanlis kategoriye isaret eder. Amac, LLM tabanli siniflandiricinin ve kural "
   "motorunun ayirt etme yetenegini olcmektir."),
 "C-ek":("EK - Urun kategorisi, kota disi","Formdaki C kotasi (15) doludur. Bu vakalar gecerli C vakalaridir ancak "
   "test ettikleri kural cekirdek kumede zaten baska bir vaka tarafindan kapsanmaktadir."),
 "D-ek":("EK - Cift islevli bilesen, kota disi","Formdaki D kotasi (10) doludur. Gecerli bir D vakasidir ancak "
   "ayni cakisma cekirdek kumede zaten temsil edilmektedir."),
 "H":("EK - Eksik, tutarsiz, belirsiz veri girisi","Formda karsiligi YOKTUR; ekip tarafindan eklenmistir. "
   "Vakanin karari formulun mevzuata uygunlugundan degil, GIRDININ kendisinin eksik, celiskili veya "
   "belirsiz olmasindan kaynaklanir. Motorun 'veri yetersiz' diyebilmesini test eder."),
 "I":("EK - Piyasa gozetimi / Safety Gate","Formda karsiligi YOKTUR; ekip tarafindan eklenmistir. "
   "Kaynak resmi bir piyasa gozetimi bildirimidir. Nicel bilesim icermedigi icin basvuru formu geregi "
   "nicel altin standart sayilmaz; yalnizca yasakli madde VARLIGI test edilir."),
}

def neden(v):
    kat=v["kat"]; kid=str(v["kid"]); alt=str(v["alt"]); ger=str(v["ger"])
    p=[]
    if kat=="A":
        m=re.search(r"(sinir alti|tam sinir|sinir ustu)",alt,re.I)
        if m: p.append(f"Sinir ucslusunun '{m.group(1).lower()}' ayagidir.")
        p.append(f"Tek maddenin {kid} azami degeriyle dogrudan karsilastirilmasiyla karar verilir; "
                 "carry-over toplamasi veya urun tipi ayrimi gerektirmez.")
    elif kat=="B":
        c=cok.get(v["kod"],[])
        if c:
            en=max(c,key=lambda x:x[1])
            p.append(f"'{en[0]}' bileseni {en[1]} ayri ham maddeden gelmektedir (toplam %{en[2]:g}).")
        p.append("Hicbir ham madde tek basina degerlendirildiginde dogru karara ulasilamaz; "
                 "carry-over toplamasi zorunludur.")
    elif kat=="C":
        p.append(f"Urun tipi '{v['ukat']}', uygulama bolgesi '{v['blg']}', durulanan: {v['dur']}, "
                 f"hedef yas grubu '{v['yas']}'.")
        p.append(f"{kid} hukmu bu kombinasyona ozgu bir kosul tasir; ayni oran baska bir urun tipinde "
                 "farkli karar uretirdi.")
    elif kat=="D":
        p.append(f"{kid} - ayni madde birden fazla ekte farkli islevle listelenmistir.")
        p.append("Motorun hangi ekin hukmunu uygulayacagina (veya ikisini birden kontrol edecegine) karar vermesi gerekir.")
    elif kat=="E":
        p.append(f"Degerlendirme tarihi: {v['deg']}. Karar bu tarihin mevzuat gecis tarihine gore "
                 "hangi tarafta kaldigina baglidir.")
        p.append("Ayni formul baska bir degerlendirme tarihinde farkli karar uretir.")
    elif kat=="F":
        p.append(f"Yetki alani: {v['yetki']}. AB ve TR mevzuati bu madde icin ayni hukmu tasimamaktadir.")
        p.append("Motorun hangi mevzuat setini uygulayacagini yetki alanindan secmesi gerekir.")
    elif kat=="G":
        p.append(f"Durulanan: {v['dur']} -> gecerli esik %{'0,01' if v['dur']=='Evet' else '0,001'}.")
        p.append(f"{kid} alerjeni icin etiket yukumluluguunun dogup dogmadigi test edilir.")
    elif kat=="A-ek":
        import re as _re
        m=_re.search(r"\((Sinir alti|Tam sinir|Sinir ustu) / giris bicimi: (\w+)\)",alt)
        if m:
            bic={"saf":"madde saf halde tek ham maddeden gelir (B=%100)",
                 "on":"madde bir on karisim icindedir; B(i,j) hesabi gerekir",
                 "coklu":"madde IKI ayri ham maddeden gelir; carry-over toplamasi gerekir"}[m.group(2)]
            p.append(f"{kid} kuralinin '{m.group(1).lower()}' ayagi; {bic}.")
        p.append("Formdaki A kotasi (30) dolu oldugundan ek kumeye alinmistir.")
    elif kat in ("C-ek","D-ek"):
        p.append(f"Gecerli bir {kat[0]} vakasidir ancak formdaki {kat[0]} kotasi doludur.")
        p.append(f"Test ettigi kural ({kid}) cekirdek kumede zaten baska bir vaka ile kapsanmaktadir.")
    elif kat=="H":
        p.append("Formulun mevzuata uygunlugu DEGERLENDIRILEMEZ; sorun girdinin kendisindedir.")
        p.append(f"{alt}")
    elif kat=="J":
        p.append(alt.replace("J (","").rstrip(")")+".")
        p.append("Tek bir kategoriye kesin olarak yerlestirilemez; bu yuzden ayri tutulmustur.")
    elif kat=="I":
        p.append("Kaynak resmi bir Safety Gate (RAPEX) bildirimidir; nicel formulasyon bilgisi icermez.")
        p.append("Yalnizca Ek II yasakli maddenin varligi test edilir, esik karsilastirmasi yapilmaz.")
    return " ".join(p)

wb=Workbook(); ws=wb.active; ws.title="Kategori_Gerekce"
HDR=PatternFill("solid",fgColor="1F4E5F"); HF=Font(bold=True,color="FFFFFF",size=10)
T=Side(style="thin",color="C8C8C8"); BD=Border(left=T,right=T,top=T,bottom=T)
REN={"J":"F8CBAD","A-ek":"D6DCE4","A":"DDEBF7","B":"E2EFDA","C":"FFF2CC","D":"FCE4D6","E":"E4DFEC","F":"D9E1F2","G":"FFE699"}
ws.cell(row=1,column=1,value="VAKA NUMARASI - KATEGORI ATAMASI VE GEREKCESI").font=Font(bold=True,size=13,color="1F4E5F")
ws.cell(row=2,column=1,value="200 vaka. Numaralar KARISIKTIR - numaradan kategori cikarilamaz. Dosya adlari yalnizca numaradir. Kategori ve beklenen karar SADECE bu tabloda ve indekste bulunur.").font=Font(italic=True,size=9,color="606060")
B=["Vaka No","Kategori Kodu","Dosya Adi","Kategori","Kategori Adi","Kategori Tanimi (form)","Vaka Tanimi",
   "Alt Senaryo","Ilgili Mevzuat / Kural ID","BU KATEGORIDE OLMASININ NEDENI","Beklenen Karar","Veri Seti Bolumu","Kume"]
for i,h in enumerate(B,1):
    c=ws.cell(row=4,column=i,value=h); c.fill=HDR; c.font=HF
    c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=BD
ws.row_dimensions[4].height=38
for j,v in enumerate(V,5):
    t=TANIM[v["kat"]]
    row=[v["kod"],v["kkod"],v["dosya"],v["kat"],t[0],t[1],v["ad_tanimlayici"],v["alt"],v["kid"],neden(v),
         v["kar"],v["bol"],"Cekirdek (forma birebir)" if v["kat"] in list("ABCDEFG") else "Ek kume (forma ek)"]
    for i,x in enumerate(row,1):
        c=ws.cell(row=j,column=i,value=x); c.border=BD
        c.alignment=Alignment(vertical="top",wrap_text=(i>=5))
        if v["kat"] in REN: c.fill=PatternFill("solid",fgColor=REN[v["kat"]])
for i,w in enumerate([11,13,14,9,36,78,52,40,32,110,22,24,24],1):
    ws.column_dimensions[get_column_letter(i)].width=w
ws.freeze_panes="D5"; ws.auto_filter.ref=f"A4:M{4+len(V)}"

# 2. sayfa: kategori ozeti
ws2=wb.create_sheet("Kategori_Ozeti")
ws2.cell(row=1,column=1,value="KATEGORI ARALIKLARI").font=Font(bold=True,size=13,color="1F4E5F")
B2=["Kategori","Kategori Adi","Vaka Numaralari","Kategori Kodu Araligi","n","Kume","Kategori Tanimi (form)"]
for i,h in enumerate(B2,1):
    c=ws2.cell(row=3,column=i,value=h); c.fill=HDR; c.font=HF
    c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=BD
r=4
for kat in ["A","B","C","D","E","F","G","A-ek","C-ek","D-ek","H","I","J"]:
    g=[v for v in V if v["kat"]==kat]
    if not g: continue
    t=TANIM[kat]
    row=[kat,t[0],"karisik (indekse bakiniz)",f"{g[0]['kkod']} - {g[-1]['kkod']}",len(g),
         "Cekirdek" if kat in list("ABCDEFG") else "Ek kume",t[1]]
    for i,x in enumerate(row,1):
        c=ws2.cell(row=r,column=i,value=x); c.border=BD
        c.alignment=Alignment(vertical="top",wrap_text=(i==7 or i==2))
        if kat in REN: c.fill=PatternFill("solid",fgColor=REN[kat])
    r+=1
for i,w in enumerate([10,36,22,24,7,14,100],1): ws2.column_dimensions[get_column_letter(i)].width=w

p=os.path.join(CIK,"KATEGORI_GEREKCE_TABLOSU.xlsx"); wb.save(p)
print("yazildi:",p,"|",len(V),"satir")
