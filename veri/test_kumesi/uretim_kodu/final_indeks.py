# -*- coding: utf-8 -*-
import os, json, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

CIK="/home/claude/kozmetik/final"
V=json.load(open(os.path.join(CIK,"vakalar_v4.json")))
HES=json.load(open(os.path.join(CIK,"hesap_v4.json")))
CEK=list("ABCDEFG")
KAT_AD={"A":"Konsantrasyon siniri senaryolari (sinir alti / tam sinir / sinir ustu)",
 "B":"Coklu ham madde birikimi (>=2 kaynaktan ayni bilesen - carry-over)",
 "C":"Urun kategorisine bagli kosullu hukum (rinse-off / leave-on)",
 "D":"Cift islevli bilesen (Ek IV + Ek V cakismasi)",
 "E":"Yururluk tarihi gecisi (eski <-> yeni sinir degeri)",
 "F":"AB - TR mevzuat farki (Kozmetik Yonetmeligi Madde 6 sapmalari)",
 "G":"Alerjen beyan senaryolari (Reg. (EU) 2023/1545 / Ek III - 82 koku alerjeni)",
 "A-ek":"EK KUME - Konsantrasyon siniri sinir ucsluleri (20 ayri kural x 3 nokta): tuz->asit donusumu, on karisim B(i,j) hesabi, carry-over toplamasi",
 "J":"EK KUME - Siniflandirma gucluku: birden fazla kategoriye benzeyen veya ilk bakista yanlis kategoriye isaret eden vakalar",
 "C-ek":"EK KUME - Urun kategorisi (cekirdek kota disi)",
 "D-ek":"EK KUME - Cift islevli bilesen (cekirdek kota disi)",
 "H":"EK KUME - Eksik, tutarsiz, belirsiz veri girisi (girdi dogrulama)",
 "I":"EK KUME - Piyasa gozetimi / Safety Gate bildirimi (nitel vaka)"}
IP={"A":"IP3 dogrulama","B":"IP3 hesaplama","C":"IP3 kosul motoru","D":"IP3 cakisma yonetimi",
 "E":"IP1 DSL, IP3","F":"IP1 cift mevzuat","G":"IP3, IP4 LLM",
 "A-ek":"IP3 hesaplama","J":"IP4 LLM siniflandirma","C-ek":"IP3 kosul motoru","D-ek":"IP3 cakisma yonetimi","H":"IP3 girdi dogrulama","I":"IP5 degerlendirme"}

HDR=PatternFill("solid",fgColor="1F4E5F"); HF=Font(bold=True,color="FFFFFF",size=10)
T=Side(style="thin",color="C8C8C8"); BD=Border(left=T,right=T,top=T,bottom=T)
TT=Font(bold=True,size=13,color="1F4E5F"); NT=Font(italic=True,size=9,color="606060")
VUR=PatternFill("solid",fgColor="FFF2CC"); YES=PatternFill("solid",fgColor="E2EFDA")

wb=Workbook(); wb.remove(wb.active)

def tablo(ws,basliklar,satirlar,genislik,baslik=None,not_=None):
    r=1
    if baslik:
        ws.cell(row=1,column=1,value=baslik).font=TT; r=2
    if not_:
        ws.cell(row=r,column=1,value=not_).font=NT; r+=1
    r+=1
    for i,h in enumerate(basliklar,1):
        c=ws.cell(row=r,column=i,value=h); c.fill=HDR; c.font=HF
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=BD
    ws.row_dimensions[r].height=36
    for j,s in enumerate(satirlar,r+1):
        for i,x in enumerate(s,1):
            c=ws.cell(row=j,column=i,value=x); c.border=BD
            c.alignment=Alignment(vertical="top",wrap_text=(i>3))
    for i,w in enumerate(genislik,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes=ws.cell(row=r+1,column=1)
    return ws

# ---------------- 00 OKU
ws=wb.create_sheet("00_OKU")
sat=[
 ["Kume adi","Kozmetik Formulasyon Uygunluk Degerlendirme Referans Test Kumesi"],
 ["Proje","TUBITAK 1002 - Kozmetik Formulasyonlarin Mevzuata Uygunlugunun Kural Tabanli ve Aciklanabilir Yapay Zeka ile Denetlenmesi"],
 ["Is paketi","IP2 - Referans Test Kumelerinin Hazirlanmasi"],
 ["Sablon surumu","1.1"],["Kume surumu","4.0 (10.12.2026) - 200 vaka, karisik numaralandirma, sizintisiz dosya adlari"],
 ["SIZINTI ONLEME","Vaka numaralari KARISIKTIR; numaradan kategori cikarilamaz."],
 ["","Dosya adlari yalnizca numaradir (GF-001.xlsx ... GF-200.xlsx); kategori, senaryo veya karar icermez."],
 ["","Vaka dosyalarinin ICINDE de kategori, beklenen karar, mevzuat atfi veya senaryo etiketi YOKTUR;"],
 ["","urun adi notr hale getirilmistir (orn. 'Gunes urunu numunesi GF-042'). Kod ile dogrulandi: 0 sizinti."],
 ["","Kategori ve beklenen karar YALNIZCA bu indekste ve KATEGORI_GEREKCE_TABLOSU.xlsx dosyasinda bulunur."],
 ["","Boylece bir model vaka dosyasindan cevabi okuyamaz."],
 ["",""],
 ["CEKIRDEK KUME","100 vaka - basvuru formu Tablo 2 ile BIREBIR ayni dagilim (A30 B15 C15 D10 E10 F10 G10)"],
 ["EK KUME","100 vaka - formda yer almayan, ekip tarafindan eklenen (A-ek 60, J 23, C-ek 7, H 8, D-ek 1, I 1)"],
 ["TOPLAM","200 vaka dosyasi"],
 ["",""],
 ["70/30 bolme","Cekirdek 100 vaka: 70 gelistirme + 30 bagimsiz test. Bolme KURAL BAZLIDIR:"],
 ["","ayni mevzuat kural kimligine sahip vakalar HER ZAMAN ayni tarafta tutulur; kural sizintisi = 0 (kod ile dogrulandi)."],
 ["","Ek kume bolmeye dahil degildir."],
 ["",""],
 ["DOGRULAMA DURUMU","Hicbir vaka henuz bagimsiz uzman tarafindan dogrulanmamistir."],
 ["","Tum vakalar 'Ic kontrol tamamlandi - uzman dogrulamasi BEKLIYOR' durumundadir."],
 ["","Basvuru formu: 'uzman dogrulamasi bulunmayan kayitlar ayrica etiketlenecek ve kesin altin standart olarak sunulmayacaktir.'"],
 ["","Uzman incelemesi yapildikca Cekirdek_100 ve Ek_Kume sayfalarindaki Dogrulayan / Dogrulama Tarihi sutunlari doldurulmalidir."],
 ["",""],
 ["TELIF NOTU","Cosmetic and Toiletry Formulations Vol.2 (E.W. Flick, Noyes Publications, 1992) telifli bir eserdir."],
 ["","O kaynaktan esinlenen vakalarin kokeni 'Sentetik (literatur esinli)' olarak isaretlenmistir; acik lisansla yayimlanabilir."],
 ["","Sisterna (2025) ve Schill+Seilacher (2020) formulasyon rehberleri tedarikci tarafindan serbestce dagitilan dokumanlardir;"],
 ["","yine de yayin oncesi tedarikciden yazili kullanim izni alinmasi onerilir. Her vakanin KAYNAK sutununda sayfa numarasi verilmistir."],
 ["",""],
 ["Karakter seti","Hucre icerikleri ASCII'dir (Turkce karakter yok). Mevcut 100 vaka ile tutarlilik icin korunmustur."],
 ["",""],
 ["SAYFALAR","Cekirdek_100 / Ek_Kume_17 / Ozet_Dagilim / Kural_Envanteri / Kaynak_Kunyesi / Hesap_Izlenebilirlik / Veri_Sozlugu"],
]
tablo(ws,["Alan","Icerik"],sat,[26,150],"TEST KUMESI KUNYESI VE KULLANIM NOTU")

# ---------------- Cekirdek + Ek
BAS=["Vaka Kodu","Kategori Kodu","Dosya Adi","Vaka Tanimi (yalnizca indekste)","Urun Adi (dosyada yazan)","Test Kategorisi","Kategori Aciklamasi","Alt Senaryo","Ilgili Is Paketi",
 "Koken","Veri Seti Bolumu","Yetki Alani","Urun Kategorisi","Durulanan","Uygulama Bolgesi","Hedef Yas Grubu",
 "Urun Formu","Degerlendirme Tarihi","Beklenen Karar","Ilgili Mevzuat / Kural ID","Beklenen Karar Gerekcesi",
 "Kaynak ve Sayfa","Formul Toplami","Dogrulama Durumu","Dogrulayan","Dogrulama Tarihi","Kesin Altin Standart mi?","SHA-256"]
GEN=[11,13,13,60,34,10,40,34,16,34,22,11,20,10,14,13,14,14,22,30,70,70,14,44,16,16,46,66]
def satirla(lst):
    return [[v["kod"],v["kkod"],v["dosya"],v["ad_tanimlayici"],v["ad"],v["kat"],KAT_AD.get(v["kat"],""),v["alt"],IP.get(v["kat"],""),
      v["koken"],v["bol"],v["yetki"],v["ukat"],v["dur"],v["blg"],v["yas"],v["frm"],v["deg"],
      v["kar"],v["kid"],v["ger"],v["kayn"],v["top"],v["dog_durum"],v["dog_kisi"],v["dog_tarih"],
      v["altin"],v["sha"]] for v in lst]
cek=[v for v in V if v["kat"] in CEK]; ekk=[v for v in V if v["kat"] not in CEK]
cek.sort(key=lambda v:v["kod"])
ekk.sort(key=lambda v:v["kod"])
tablo(wb.create_sheet("Cekirdek_100"),BAS,satirla(cek),GEN,
 "CEKIRDEK TEST KUMESI - 100 VAKA (Basvuru Formu Tablo 2 ile birebir)",
 "Dagilim: A=30 B=15 C=15 D=10 E=10 F=10 G=10 | Bolme: 70 gelistirme / 30 bagimsiz test, kural bazli, sizinti yok")
tablo(wb.create_sheet("Ek_Kume_100"),BAS,satirla(ekk),GEN,
 "EK KUME - 100 VAKA (Basvuru formunda yer almayan, ekip tarafindan eklenen kategoriler)",
 "Bu vakalar cekirdek 100'e DAHIL DEGILDIR ve 70/30 bolmeye girmez. Sonuc raporunda ayri raporlanir.")

# ---------------- Ozet dagilim (DOLU)
sat=[]
for k in CEK+["A-ek","C-ek","D-ek","H","I","J"]:
    g=[v for v in V if v["kat"]==k]
    if not g: continue
    c=collections.Counter(v["kar"] for v in g); b=collections.Counter(v["bol"] for v in g)
    kural=len(set(str(v["kid"]) for v in g))
    sat.append([k,KAT_AD[k],len(g),f"{len(g)}/100" if k in CEK else "ek",
      c["uygun"],c["uygun_degil"],c["uzman_incelemesi_gerekli"],
      b["Gelistirme (%70)"],b["Bagimsiz Test (%30)"],kural,round(len(g)/kural,2)])
tc=[v for v in V if v["kat"] in CEK]
c=collections.Counter(v["kar"] for v in tc); b=collections.Counter(v["bol"] for v in tc)
sat.append(["CEKIRDEK","TOPLAM (forma birebir)",len(tc),"100/100",c["uygun"],c["uygun_degil"],
  c["uzman_incelemesi_gerekli"],b["Gelistirme (%70)"],b["Bagimsiz Test (%30)"],
  len(set(str(v['kid']) for v in tc)),round(len(tc)/len(set(str(v['kid']) for v in tc)),2)])
te=[v for v in V if v["kat"] not in CEK]
c=collections.Counter(v["kar"] for v in te)
sat.append(["EK","TOPLAM (ek kume)",len(te),"-",c["uygun"],c["uygun_degil"],c["uzman_incelemesi_gerekli"],0,0,
  len(set(str(v['kid']) for v in te)),round(len(te)/len(set(str(v['kid']) for v in te)),2)])
sat.append(["GENEL","TUM DOSYALAR",len(V),"-",
  sum(1 for v in V if v["kar"]=="uygun"),sum(1 for v in V if v["kar"]=="uygun_degil"),
  sum(1 for v in V if v["kar"]=="uzman_incelemesi_gerekli"),b["Gelistirme (%70)"],b["Bagimsiz Test (%30)"],
  len(set(str(v['kid']) for v in V)),round(len(V)/len(set(str(v['kid']) for v in V)),2)])
tablo(wb.create_sheet("Ozet_Dagilim"),
 ["Kategori","Aciklama","Vaka Sayisi","Form Hedefi","uygun","uygun degil","uzman incelemesi",
  "Gelistirme (%70)","Bagimsiz Test (%30)","Ayri Kural Sayisi","Vaka/Kural"],
 sat,[12,56,13,13,10,13,18,18,20,18,12],"TEST KUMESI DAGILIM OZETI")

# ---------------- Kural envanteri
kr=collections.defaultdict(lambda: dict(cek=0,ek=0,kat=set(),vaka=[]))
for v in V:
    for p in str(v["kid"]).replace("(","/").split("/"):
        p=p.strip()
        if p.upper().startswith(("ANNEX","INPUT","CARRYOVER","BABY","EYE","MUCOSAL","AEROSOL","ANHYDROUS","UNCERTAINTY")):
            d=kr[p]; d["kat"].add(v["kat"]); d["vaka"].append(v["kod"])
            if v["kat"] in CEK: d["cek"]+=1
            else: d["ek"]+=1
sat=[[k,d["cek"],d["ek"],d["cek"]+d["ek"],", ".join(sorted(d["kat"])),", ".join(d["vaka"][:14])+(" ..." if len(d["vaka"])>14 else ""),
      ("EVET" if k.upper().startswith("ANNEX") and k.split("-")[-1].isdigit() else "HAYIR - satir numarasi eklenmelidir")]
     for k,d in sorted(kr.items(), key=lambda x:(-x[1]["cek"]-x[1]["ek"], x[0]))]
tablo(wb.create_sheet("Kural_Envanteri"),
 ["Kural / Senaryo Kimligi","Cekirdek","Ek","Toplam","Kategoriler","Vakalar","Mevzuat satirina baglanmis mi?"],
 sat,[40,11,8,10,18,80,42],"MEVZUAT KURAL ENVANTERI",
 "'HAYIR' isaretli satirlar bir eke isaret ediyor ancak satir numarasi tasimiyor; IP1 kural kutuphanesi tamamlandikca netlestirilmelidir.")

# ---------------- Kaynak kunyesi (SAYFA NUMARALARI)
KAYN=[
 ["Sisterna B.V.","Formulation Guide 2025","Tedarikci formulasyon rehberi - serbest dagitim",
  "ME.019 s.9 | ME.016 s.11 | ME.017 s.13 | ME.018 s.15 | CoE.008 s.19 | CoE.009 s.21 | CoE.010 s.23 | "
  "CE.007 s.27 | CE.006 s.29 | CE.005 s.31 | GE.006 s.35 | GE.014 s.37 | GE.015 s.39 | SE.008 s.43 | "
  "SE.009 s.45 | SE.011 s.47 | MC.013 s.51 | MC.011 s.53 | AS.006 s.57 | AS.013 s.59 | AS.012 s.61 | "
  "AS.009 s.63 | AS.004 s.65","Toplam 66 sayfa. Yayin oncesi tedarikci izni onerilir."],
 ["Schill+Seilacher GmbH","Formulation Guide Personal Care (KHM 03.2020)","Tedarikci formulasyon rehberi - serbest dagitim",
  "Creamy Foam s.4 | Clear Facial Cleansing Gel s.5 | Facial Scrub s.6 | Ecocert Micellar Water s.7 | "
  "Foaming Shave Gel s.8 | Liquid Hand Soap s.10 | Ultra Light Body Lotion s.11 | Sun Cream NEW s.12 | "
  "Sunscreen Mineral UV s.13 | Baby Bubble Bath s.14 | Natural Baby Cleansing Gel s.15 | "
  "All Green Thickened Shampoo s.16 | 2in1 Conditioner Shampoo s.17 | Repair & Glossy Shampoo s.18 | "
  "Hair Freshener s.19 | Toothpaste s.20 | Mouth Wash s.21 | Deo Roll-On Fast Drying s.22 | "
  "Deo Roll-On Perfect Polyfix s.23 | Deodorant Stick s.24 | Deodorant Pump Spray s.25 | "
  "Antiperspirant Spray s.26 | Deodorant Foot Gel s.27 | Hand Sanitizer s.28 | Wet Wipe Solution s.29 | "
  "Intimate Wash Gel s.30 | Depilatory Cream s.31 | Dog Shampoo s.32","Toplam 34 sayfa. 'Dog Shampoo' (s.32) kozmetik urun degildir, kullanilmamistir."],
 ["Cargill Beauty","Formulasyon dokumanlari (M022 M030 M032 M038 M040 M041 L058 L065 S020 S024 F14)","Tedarikci formulasyon dokumanlari",
  "Her vaka kendi dokuman kodu ve revizyon tarihi ile belgelenmistir (Kaynak sutununa bakiniz)",""],
 ["Innospec","Formulation Guide 2025 (S0284 S0293 S0295 S0299 H0166)","Tedarikci formulasyon rehberi",
  "Her vaka kendi formul kodu ile belgelenmistir","" ],
 ["E.W. Flick","Cosmetic and Toiletry Formulations, 2nd ed., Vol.2, Noyes Publications, 1992","TELIFLI ESER - yeniden yayimlanamaz",
  "s.39 | s.44 | s.103 | s.118 | s.236 | s.262 | s.381 | s.564 | s.683 | s.726 | s.744 | s.767 | s.768 | s.859 | s.996",
  "ISBN 0-8155-1306-2. Telif uyarisi s.ii. Bu kaynaktan gelen vakalar 'Sentetik (literatur esinli)' olarak isaretlenmis, oranlar yeniden olusturulmustur."],
 ["AB Komisyonu","Safety Gate (RAPEX) bildirimi SR/03529/26","Resmi piyasa gozetimi kaydi - kamuya acik",
  "s.1-2 (Cekya, yururluk 02.11.2026, BMHCA iceren yuz kremi)",
  "Nicel formulasyon bilgisi icermez; basvuru formu geregi nicel altin standart sayilmaz."],
 ["T.C. Saglik Bakanligi TITCK","Kozmetik Urunlerde Kullanilan Parfum Alerjenlerinin Etiketlenmesine Iliskin Kilavuz (KUD-KLVZ-57, 11.06.2026)",
  "Resmi kilavuz","Madde 8 s.4 | Madde 9 s.4 | Ek-1 s.5 | Ek-3 ornek senaryolar s.9-10",
  "G kategorisindeki 10 vakanin tamaminin kural temeli bu kilavuzdur."],
 ["Mevzuat Bilgi Sistemi","Kozmetik Urunler Yonetmeligi (konsolide) - Ek II, III, IV, V, VI","Birincil mevzuat kaynagi",
  "Ek II s.1666 (BMHCA) | Ek III s.69-92, 157, 325, 327-350 (alerjenler) | Ek V s.1,3,4,12,12a,29,32,34,35 | Ek VI s.4,8,10,22,27,27a,30",
  "Tum sinir degerleri bu konsolide metinden dogrulanmistir."],
 ["AB Resmi Gazetesi","Regulation (EC) No 1223/2009 konsolide metni (18.05.2026) ve Reg. (EU) 2023/1545","Birincil AB mevzuat kaynagi",
  "F kategorisi (AB-TR farki) vakalarinin karsilastirma temeli","" ],
]
tablo(wb.create_sheet("Kaynak_Kunyesi"),
 ["Kaynak Sahibi","Dokuman","Niteligi / Lisans Durumu","Kullanilan Sayfalar","Not"],
 KAYN,[26,66,46,110,90],"KAYNAK KUNYESI VE SAYFA ATIFLARI",
 "Sonuc raporunun kaynakca bolumu bu tablodan uretilmelidir.")

# ---------------- Hesap izlenebilirlik
sat=[[h["kod"],h["kat"],h["inci"],h["kaynak_sayisi"],h["C_min"],h["C_max"],
      ("EVET" if h["C_max"]>h["C_min"] else "Hayir"),h["kaynak_tipleri"],h["satir_tipleri"],h["adimlar"]]
     for h in sorted(HES,key=lambda x:(x["kod"],-x["kaynak_sayisi"],x["inci"])) if h["kaynak_sayisi"]>=2 or h["C_max"]>h["C_min"]]
tablo(wb.create_sheet("Hesap_Izlenebilirlik"),
 ["Vaka Kodu","Kategori","INCI","Kaynak Sayisi","C(i) min %","C(i) max %","Belirsizlik araligi var mi?",
  "Kaynak Tipleri","Satir Tipleri","Hesap Adimlari  C(i) = SUM[ H(j) x B(i,j) / 100 ]"],
 sat,[12,10,46,13,13,13,24,34,24,120],"HESAP IZLENEBILIRLIK - CARRY-OVER VE BELIRSIZLIK",
 "Tum degerler vaka dosyalarindan KOD ile hesaplanmistir, elle girilmemistir. Yalnizca >=2 kaynakli veya belirsizlik araligi olan INCI satirlari listelenir.")

# ---------------- Veri sozlugu
SOZ=[
 ["Vaka Kodu","GF-nnn","Benzersiz vaka kimligi"],
 ["Test Kategorisi","A-G","Basvuru formu Tablo 2 kategorileri (cekirdek kume)"],
 ["Test Kategorisi","C-ek, D-ek, H, I","Forma ek, ekip tarafindan eklenen kategoriler (ek kume)"],
 ["Beklenen Karar","uygun / uygun_degil / uzman_incelemesi_gerekli","Referans karar etiketi - motorun uretmesi beklenen cikti"],
 ["Veri Seti Bolumu","Gelistirme (%70) / Bagimsiz Test (%30)","KURAL BAZLI bolme; ayni kural kimligi hep ayni tarafta"],
 ["Koken","Gercek (...)","Tedarikci rehberinden alinan, kaynagi ve sayfasi belgelenen formulasyon"],
 ["Koken","Sentetik (...)","Mevzuat veya kilavuz temelli, proje ekibince olusturulan formulasyon"],
 ["Koken","Sentetik (literatur esinli)","Telifli bir eserden senaryo esini; oranlar yeniden olusturulmustur"],
 ["Dogrulama Durumu","Ic kontrol tamamlandi - uzman dogrulamasi BEKLIYOR","Bagimsiz uzman incelemesi henuz yapilmamistir"],
 ["Kesin Altin Standart mi?","Hayir","Uzman onayi alinana kadar hicbir vaka kesin altin standart degildir (basvuru formu geregi)"],
 ["","",""],
 ["--- VAKA DOSYASI SUTUNLARI ---","",""],
 ["Bolum 1 - Urun Bilgileri","13 alan","Urun kimligi, kategori, durulanan/durulanmayan, yas grubu, tarih"],
 ["Bolum 2 - Formul","Formuldeki yuzde (%) = H(j)","Ham maddenin bitmis urundeki yuzdesi"],
 ["Bolum 3 - Ham Madde Icerikleri","Ham madde icindeki yuzde (%) = B(i,j)","INCI bileseninin ham madde icindeki yuzdesi"],
 ["","Ham madde icindeki yuzde - MAX (%)","Tedarikci bir aralik beyan ettiyse ust sinir; en kotu durum hesabi icin"],
 ["Bilesim durumu","tam / kismi / beyan_edilmemis","Bolum 3 toplami %100 ise tam; eksikse kismi; hic satir yoksa beyan_edilmemis"],
 ["Kaynak tipi","kasitli_bilesen","Formule bilerek eklenen bilesen"],
 ["Kaynak tipi","parfum_aroma_karisimi","Parfum veya aroma karisimi icinden gelen"],
 ["Kaynak tipi","dogal_kompleks_madde","Ucucu yag, bitki ekstresi vb. icinden gelen"],
 ["Kaynak tipi","safsizlik_kalinti","Safsizlik, uretim sureci veya ambalajdan gecen"],
 ["Satir tipi","bilesim","Ham maddenin bilesim toplamina dahil edilen satir (toplam %100 olmali)"],
 ["Satir tipi","alerjen_beyani","Alerjen beyan satiri - bilesim toplamina DAHIL EDILMEZ (cift sayim onlenir)"],
 ["","",""],
 ["--- MOTOR KURALLARI ---","",""],
 ["Carry-over","C(i) = SUM[ H(j) x B(i,j) / 100 ]","Ayni INCI'nin birden cok ham maddeden gelen toplam katkisi"],
 ["En kotu durum","B belirsizse MAX kullanilir","C(i)max sinirin altindaysa uygun; ustundeyse uzman incelemesi / TDS talebi"],
 ["Sinir karsilastirmasi","C(i) <= sinir","Azami konsantrasyon DAHILDIR; motor '<' degil '<=' kullanmalidir (GF-102 ve GF-105 bu kurali test eder)"],
 ["Tuz-asit donusumu","'asit olarak' ifadesi","Molar donusum gerekir (orn. potasyum sorbat x 0,7464 = sorbik asit)"],
 ["Alerjen esigi","durulanmayan %0,001 / durulanan %0,01","Esik asilirsa urun bilesenleri listesinde belirtilmelidir"],
 ["Alerjen istisnasi","Madde 22(1)(f)","Alerjen dogrudan kozmetik bilesen olarak eklendiyse konsantrasyondan BAGIMSIZ etiketlenir (GF-109)"],
 ["Gruplanmis alerjen","Ek III h sutunu","Toplam esigi asarsa tekil adlar yerine grup adi yazilir (GF-115, GF-116)"],
 ["Yasakli madde","Ek II","Esik degeri yoktur; varligin tespiti tek basina uygunsuzluk olusturur (GF-117)"],
]
tablo(wb.create_sheet("Veri_Sozlugu"),["Alan / Kavram","Deger","Aciklama"],SOZ,[40,54,110],"VERI SOZLUGU VE MOTOR KURALLARI")

p=os.path.join(CIK,"00_INDEKS_v4.0.xlsx"); wb.save(p)
print("yazildi:",p)
