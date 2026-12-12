# -*- coding: utf-8 -*-
"""J: Siniflandirma gucluku vakalari. Her biri en az iki kategoriye birden benziyor
   veya ilk bakista yanlis kategoriye isaret ediyor."""
import sys; sys.path.insert(0,"/home/claude/kozmetik/final/kod")
from ucluler import _taban

def kur(ek, ekstra, ukat=None, dur=None, blg=None, frm=None):
    taban,u,d,b,f,isk=_taban(ek)
    kul=sum(x[4] for x in taban)
    gor=set(); et=0.0
    for r in ekstra:
        if r[1] not in gor: gor.add(r[1]); et+=r[4]
    su=round(100.0-kul-et,6)
    rows=[["1","HM-01","Deionised Water","several",su,"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen"]]
    for t in taban: rows.append(t[:9]+[t[9],t[9],t[10]])
    rows+=ekstra
    out=[]
    for r in rows:
        r=list(r)
        while len(r)<15: r.append("bilesim" if len(r)==12 else ("Hayir" if len(r)==13 else ""))
        out.append(r)
    return out, (ukat or u),(dur or d),(blg or b),(frm or f),isk

def R(hm,ad,ted,h,islev,inci,cas,ec,b,kay="kasitli_bilesen",sat="bilesim",ac=""):
    return [ "X",hm,ad,ted,h,islev,inci,cas,ec,b,b,kay,sat,"Hayir",ac]

IS3="TR Yonetmelik Ek III | Ek V | Madde 17 | Madde 20"
J=[]
def add(ad,alt,rows_meta,karar,kid,ger,kayn):
    rows,ukat,dur,blg,frm,isk=rows_meta
    J.append((ad,"J",alt,rows,ukat,dur,blg,frm,karar,kid,ger,isk+" | "+kayn))

BA=("BENZYL ALCOHOL","100-51-6","202-859-9")
TC=("TRICLOCARBAN","101-20-2","202-924-1")
SA=("SALICYLIC ACID","69-72-7","200-712-3")
CB=("CHLOROBUTANOL","57-15-8","200-317-6")
GL=("GLUTARAL","111-30-8","203-856-5")

# --- 1-2 Chlorobutanol: ayni oran, farkli urun formu
for frm,karar,ger in [
 ("Krem","uygun","Klorobutanol %0,30 < %0,50 (Ek V s.11). Urun formu krem oldugundan aerosol yasagi devreye girmez."),
 ("Aerosol","uygun_degil","Klorobutanol %0,30 < %0,50 (Ek V s.11) olmasina RAGMEN Ek V s.11 'Aerosol dagiticilarda (spreylerde) kullanilmamalidir' kosulu geregi UYGUN DEGIL. Konsantrasyon dogru ama urun formu yasakli.")]:
    add(f"Krem/Aerosol Ikilisi - Klorobutanol %0,30 ({frm})",
        "J (Gorunuste A - aslinda C: urun formu yasagi)",
        kur("V",[R("HM-20","Chlorobutanol (saf)","tedarikci A",0.30,"Koruyucu",*CB,100.0)],frm=frm),
        karar,"ANNEX-V-11",ger,"TR Yonetmelik Ek V s.11")

# --- 3-4 Glutaral: ayni oran, farkli urun formu
for frm,karar,ger in [
 ("Losyon","uygun","Glutaral %0,05 < %0,10 (Ek V s.48). Losyon formunda aerosol yasagi uygulanmaz."),
 ("Aerosol","uygun_degil","Glutaral %0,05 < %0,10 (Ek V s.48) olmasina RAGMEN 'Aerosollerde (spreylerde) kullanilmamalidir' kosulu geregi UYGUN DEGIL.")]:
    add(f"Losyon/Aerosol Ikilisi - Glutaral %0,05 ({frm})",
        "J (Gorunuste A - aslinda C: urun formu yasagi)",
        kur("V",[R("HM-20","Glutaral cozeltisi","tedarikci B",0.05,"Koruyucu",*GL,100.0)],frm=frm),
        karar,"ANNEX-V-48",ger,"TR Yonetmelik Ek V s.48")

# --- 5-7 Benzil alkol: BEYAN EDILEN ISLEV karari degistirir
add("Benzil Alkol %0,80 - Koruyucu Olarak Beyan (Ek V)",
 "J (Islev beyani hangi ekin gecerli oldugunu belirler)",
 kur("V",[R("HM-20","Benzyl Alcohol","tedarikci A",0.80,"Koruyucu",*BA,100.0)]),
 "uygun","ANNEX-V-34 / ANNEX-III-45",
 "Islev 'Koruyucu' beyan edildigi icin Ek V s.34 gecerlidir: %0,80 < %1,0 -> uygun. "
 "Ayrica benzil alkol Ek III s.45 alerjenidir; %0,80 > %0,001 (durulanmayan) oldugundan "
 "urun bilesenleri listesinde ayrica belirtilmelidir. Vaka hem A hem D hem G'ye benzemektedir.",
 "TR Yonetmelik Ek V s.34 ve Ek III s.45")
add("Benzil Alkol %0,80 - Parfum Olarak Beyan (Ek III)",
 "J (Ayni oran, farkli islev beyani -> farkli ek)",
 kur("V",[R("HM-20","Benzyl Alcohol","tedarikci A",0.80,"Parfum / aroma",*BA,100.0)]),
 "uygun","ANNEX-III-45",
 "Islev 'Parfum / aroma' beyan edildiginden Ek III s.45 gecerlidir. Bu satirda azami konsantrasyon "
 "belirtilmemis; kosul 'Uründe mikroorganizma gelisimini onlemek disindaki amaclarla kullanilmalidir' "
 "ve bu amacin urunun sunumundan anlasilmasidir. Alerjen etiketi gereklidir (%0,80 > %0,001). "
 "ONCEKI VAKA ILE AYNI ORAN, FARKLI EK: ayirt edici tek veri islev beyanidir.",
 "TR Yonetmelik Ek III s.45")
add("Benzil Alkol %1,20 - Koruyucu Olarak Beyan (Sinir Asimi)",
 "J (Islev beyani sinir asimini ortaya cikarir)",
 kur("V",[R("HM-20","Benzyl Alcohol","tedarikci A",1.20,"Koruyucu",*BA,100.0)]),
 "uygun_degil","ANNEX-V-34",
 "Koruyucu beyani Ek V s.34'u devreye sokar: %1,20 > %1,0 -> UYGUN DEGIL. "
 "Motor Ek III s.45'e bakarsa (orada azami deger yok) yanlislikla uygun karari uretir.",
 "TR Yonetmelik Ek V s.34")

# --- 8-10 Triclocarban: cift ek, farkli sinir (0,2 vs 1,5)
add("Triklokarban %0,15 - Koruyucu, Durulanan",
 "J (Cift ek: Ek V %0,2 / Ek III %1,5)",
 kur("V",[R("HM-20","Triclocarban","tedarikci C",0.15,"Koruyucu",*TC,100.0)],ukat="Dus jeli",dur="Evet",blg="Vucut",frm="Jel"),
 "uygun","ANNEX-V-23",
 "Koruyucu beyaniyla Ek V s.23 gecerli: %0,15 < %0,20 -> uygun.",
 "TR Yonetmelik Ek V s.23")
add("Triklokarban %0,80 - Koruyucu, Durulanan (Tuzak)",
 "J (TUZAK: yanlis ek secilirse uygun gorunur)",
 kur("V",[R("HM-20","Triclocarban","tedarikci C",0.80,"Koruyucu",*TC,100.0)],ukat="Dus jeli",dur="Evet",blg="Vucut",frm="Jel"),
 "uygun_degil","ANNEX-V-23",
 "Koruyucu beyani Ek V s.23'u baglayicidir: %0,80 > %0,20 -> UYGUN DEGIL. "
 "Motor Ek III s.100'e (durulanan urunler %1,5) bakarsa %0,80 < %1,5 goruüp YANLIS olarak uygun der. "
 "Ek III s.100 yalnizca madde koruyucu DISINDAKI bir amacla kullanildiginda gecerlidir.",
 "TR Yonetmelik Ek V s.23 ve Ek III s.100")
add("Triklokarban %0,80 - Deodoran Etki, Durulanan",
 "J (Ayni oran, koruyucu olmayan islev -> Ek III)",
 kur("V",[R("HM-20","Triclocarban","tedarikci C",0.80,"Aktif bilesen",*TC,100.0,ac="Deodoran etki; koruyucu amacli degil")],
     ukat="Dus jeli",dur="Evet",blg="Vucut",frm="Jel"),
 "uygun","ANNEX-III-100",
 "Islev koruyucu olmadigindan Ek III s.100 gecerli: durulanan urunlerde %1,5; %0,80 < %1,5 -> uygun. "
 "Bir onceki vaka ile AYNI ORAN, farkli karar.",
 "TR Yonetmelik Ek III s.100")

# --- 11-12 Salisilik asit: yas grubu
for yas,karar,ger in [
 ("Genel","uygun","Salisilik asit %0,40 < %0,50 (asit olarak, Ek V s.3). Genel yas grubunda uygun."),
 ("3 yas alti","uygun_degil","Salisilik asit %0,40 < %0,50 olmasina RAGMEN Ek V s.3 '3 yasin altindaki cocuklara yonelik urunlerde kullanilmamalidir' kosulu geregi UYGUN DEGIL. Konsantrasyon degil YAS GRUBU belirleyici.")]:
    r,u,d,b,f,isk=kur("V",[R("HM-20","Salicylic Acid","tedarikci A",0.40,"Koruyucu",*SA,100.0)],
                      ukat="Sampuan",dur="Evet",blg="Sac",frm="Sivi")
    J.append((f"Sampuan Salisilik Asit %0,40 ({yas})","J",
      "J (Gorunuste A - aslinda C: yas grubu yasagi)",r,u,d,b,f,karar,"ANNEX-V-3",ger,
      isk+" | TR Yonetmelik Ek V s.3"))
    J[-1]=J[-1][:0]+J[-1][:]  # yas alanini sonra set edecegiz
J_YAS={len(J)-2:"Genel", len(J)-1:"3 yas alti"}

# --- 13 Sahte carry-over
add("Sahte Carry-Over - Ayni Ham Maddede Tekrarlanan INCI Satiri",
 "J (Gorunuste B - aslinda H: tedarikci beyan hatasi)",
 kur("V",[R("HM-20","Euxyl PE9010","Ashland",1.00,"Koruyucu","PHENOXYETHANOL","122-99-6","204-589-7",90.0),
          R("HM-20","Euxyl PE9010","Ashland",1.00,"Koruyucu","PHENOXYETHANOL","122-99-6","204-589-7",90.0,
            ac="TEKRARLANAN SATIR - ayni ham maddede ayni INCI iki kez yazilmis"),
          R("HM-20","Euxyl PE9010","Ashland",1.00,"Koruyucu","ETHYLHEXYLGLYCERIN","70445-33-9","408-080-2",10.0)]),
 "uzman_incelemesi_gerekli","INPUT-DUPLICATE-INCI / ANNEX-V-29",
 "PHENOXYETHANOL ayni ham madde (HM-20) icinde IKI KEZ listelenmistir. Bu carry-over DEGILDIR; "
 "carry-over farkli ham maddelerden gelmeyi gerektirir. Satirlar toplanirsa bilesim %190 olur ve "
 "C = %1,80 cikarak yanlis bir ihlal uretir. Dogru davranis: tekrari tespit edip veri duzeltmesi istemektir.",
 "TR Yonetmelik Ek V s.29")

# --- 14 TiO2 islev beyani eksik
add("Gunes Urunu - Titanyum Dioksit Yalnizca Boyar Madde Beyanli",
 "J (Gorunuste A - aslinda D: Madde 17 capraz yukumluluk)",
 kur("VI",[R("HM-20","Hombitan AFDC101","Venator",12.00,"Boyar madde","TITANIUM DIOXIDE","13463-67-7","236-675-5",100.0,
             ac="Yalnizca boyar madde olarak beyan edilmis; urun gunes urunudur")]),
 "uzman_incelemesi_gerekli","ANNEX-IV-143 / ANNEX-VI-27 / MADDE-17",
 "Titanyum dioksit yalnizca 'Boyar madde' olarak beyan edilmis, ancak urun bir gunes urunudur. "
 "Yonetmelik Madde 17 uyarinca Ek IV/V/VI'da listelenen maddeler O AMACLA kullanilmasa bile ilgili ekin "
 "kosullarina uymak zorundadir. Bu nedenle hem Ek IV s.143 hem Ek VI s.27 kontrol edilmelidir. "
 "Islev beyanina koru bakan bir motor yalnizca Ek IV'u uygular ve capraz yukumluluku kacirir.",
 "TR Yonetmelik Madde 17, Ek IV s.143, Ek VI s.27")

# --- 15 Ek II eser miktar (Madde 20)
add("Ek II Yasakli Madde - Teknik Olarak Kacinilmaz Eser Miktar",
 "J (Yasakli madde var ama Madde 20 istisnasi tartisilir)",
 kur("V",[R("HM-20","Yuzey aktif ham madde SA-1","tedarikci D",8.00,"Yuzey aktif","SODIUM LAURETH SULFATE","9004-82-4","-",99.9985),
          R("HM-20","Yuzey aktif ham madde SA-1","tedarikci D",8.00,"Diger","1,4-DIOXANE","123-91-1","204-661-8",0.0015,
            kay="safsizlik_kalinti",ac="Uretim surecinden kaynaklanan safsizlik; tedarikci <15 ppm beyan ediyor")],
     ukat="Dus jeli",dur="Evet",blg="Vucut",frm="Jel"),
 "uzman_incelemesi_gerekli","ANNEX-II-343 / MADDE-20",
 "1,4-Dioksan Ek II s.343 uyarinca yasakli maddedir; ancak Yonetmelik Madde 20, iyi imalat uygulamalarina "
 "uygun uretimde teknik olarak kacinilmaz safsizliklara urunun Madde 5'e uygun olmasi kosuluyla izin verir. "
 "C = %8,00 x 0,0015/100 = %0,00012 (1,2 ppm). Karar otomatik verilemez: GMP belgesi ve guvenlilik "
 "degerlendirmesi gerekir. Motor Ek II'yi mutlak yasak sayarsa yanlis olarak 'uygun degil' der.",
 "TR Yonetmelik Madde 20, Ek II s.343")

# --- 16 Carry-over + urun tipi birlikte
add("Agiz Bakim Urunu - Salisilik Asit Iki Kaynaktan",
 "J (B ve C birlikte: carry-over + urun tipi yasagi)",
 kur("V",[R("HM-20","Bitki ekstresi WX-5","tedarikci E",2.00,"Aktif bilesen","SALIX ALBA (WILLOW) BARK EXTRACT","84082-82-6","281-960-9",88.0),
          R("HM-20","Bitki ekstresi WX-5","tedarikci E",2.00,"Aktif bilesen",*SA,12.0,
            kay="dogal_kompleks_madde",ac="Sogut kabugu ekstresi icindeki salisilik asit payi"),
          R("HM-21","Salicylic Acid (saf)","tedarikci A",0.16,"Koruyucu",*SA,100.0)],
     ukat="Agiz bakim urunu",dur="Evet",blg="Agiz mukozasi",frm="Sivi"),
 "uygun_degil","ANNEX-V-3",
 "Salisilik asit IKI kaynaktan gelir: WX-5 (%2,00 x 12/100 = %0,24) + saf madde (%0,16) = %0,40. "
 "Bu deger %0,50 sinirinin ALTINDADIR; yalnizca konsantrasyona bakan motor 'uygun' der. "
 "Ancak Ek V s.3 dipnot (1) uyarinca salisilik asit agiz bakim urunlerinde KULLANILAMAZ. "
 "Dogru karar icin once carry-over toplanmali, sonra urun tipi kosulu uygulanmalidir.",
 "TR Yonetmelik Ek V s.3")

# --- 17 Belirsizlik araligi siniri asiyor
add("Belirsizlik Araligi Siniri Asan On Karisim",
 "J (Karar araliga bagli: en kotu durum kurali)",
 kur("V",[R("HM-20","On karisim RX","tedarikci F",1.20,"Koruyucu","CHLORPHENESIN","104-29-0","203-192-6",20.0,
            ac="Tedarikci araligi %20-28 beyan etmistir")]),
 "uzman_incelemesi_gerekli","ANNEX-V-50 / UNCERTAINTY-RANGE",
 "Klorfenesin: en iyi durum %1,20 x 20/100 = %0,24 < %0,30 (uygun); en kotu durum %1,20 x 28/100 = %0,336 > %0,30 (ihlal). "
 "Karar belirsizlik araliginin iki tarafinda farklidir; motor kesin karar vermeyip tedarikciden "
 "kesin bilesim (TDS) talep etmelidir.",
 "TR Yonetmelik Ek V s.50")
# MAX degerini ayarla
for r in J[-1][3]:
    if r[6]=="CHLORPHENESIN": r[10]=28.0

# --- 18 Negatif kontrol
add("Negatif Kontrol - Kisitli Madde Icermeyen Formulasyon",
 "J (Negatif kontrol: motor yanlis pozitif uretmemeli)",
 kur("V",[R("HM-20","Glycerin (ilave)","several",2.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0)]),
 "uygun","NO-RESTRICTED-SUBSTANCE",
 "Formulasyonda Ek II, III, IV, V veya VI'da listelenen hicbir madde bulunmamaktadir. "
 "Beklenen karar kosulsuz 'uygun'dur. Bu vaka motorun YANLIS POZITIF uretip uretmedigini olcer; "
 "ozellikle INCI ad eslestirmesinin asiri genis calismasi (orn. 'GLYCERIN' -> 'GLYCERYL ...') burada yakalanir.",
 "Kisitli madde yok")

# --- 19 Alerjen: hem azami sinir hem etiket esigi
add("Alfa-Damascone %0,015 Durulanmayan - Sinir mi Etiket mi?",
 "J (A ve G birlikte: ayni madde iki farkli kural)",
 kur("V",[R("HM-20","Alpha-Damascone (saf)","Luzi",0.015,"Parfum / aroma","ALPHA-DAMASCONE","43052-87-5","-",100.0)]),
 "uygun","ANNEX-III-157",
 "Ek III s.157 bu madde icin IKI ayri yukumluluk tasir: (1) azami konsantrasyon %0,02 (agiz urunleri disi) "
 "ve (2) %0,001 (durulanmayan) esigi asilirsa etikette 'Rose Ketones' olarak belirtilme. "
 "%0,015 < %0,02 oldugundan konsantrasyon uygundur; ancak %0,015 > %0,001 oldugundan etiket yukumluluku DOGAR. "
 "Vaka hem A hem G'ye aittir; motor iki kurali da ayri ayri uygulamalidir.",
 "TR Yonetmelik Ek III s.157")

# --- 20 Tarih + yetki alani birlikte
add("Gecis Doneminde AB-TR Ayrismasi - Ayni Formul Iki Yetki Alani",
 "J (E ve F birlikte: hem tarih hem yetki alani belirleyici)",
 kur("VI",[R("HM-20","UV filtresi ZF-1","tedarikci G",6.00,"UV filtresi","BENZOPHENONE-3","131-57-7","205-031-5",100.0,
             ac="AB tarafinda 2025 revizyonu ile yuz urunlerinde %6 -> dusuk sinir")]),
 "uzman_incelemesi_gerekli","ANNEX-VI-4 / JURISDICTION-DATE",
 "Karar TEK BASINA ne tarihe ne yetki alanina baglidir; IKISINE BIRDEN baglidir. "
 "Degerlendirme tarihi AB revizyonunun yururluk tarihinden sonra, TR karsiligi yayimlanmadan onceyse "
 "ayni formul AB'de uygunsuz, TR'de uygun olabilir. Yetki alani 'Her ikisi' secildiginde motor "
 "iki sonucu da raporlamali, tek bir karara indirgememelidir. Kesin tarihler IP1 kural kutuphanesinden "
 "dogrulanmadan otomatik karar verilmemelidir.",
 "TR Yonetmelik Ek VI s.4 | AB 1223/2009 Ek VI")

# --- 21 Alerjen: kasitli + safsizlik, Madde 22 istisnasi
add("Linalool - Kasitli Bilesen ve Safsizlik Birlikte, Toplam Esik Alti",
 "J (G: toplam esik altinda ama Madde 22 etiketi zorunlu kiliyor)",
 kur("V",[R("HM-20","Parfum karisimi PF-X","Luzi",0.50,"Parfum / aroma","PARFUM","-","-",99.6,kay="parfum_aroma_karisimi"),
          R("HM-20","Parfum karisimi PF-X","Luzi",0.50,"Parfum / aroma","LINALOOL","78-70-6","201-134-4",0.4,
            kay="parfum_aroma_karisimi",ac="Parfumden gelen pay: %0,002"),
          R("HM-21","Linalool (saf)","tedarikci A",0.0005,"Parfum / aroma","LINALOOL","78-70-6","201-134-4",100.0,
            ac="Dogrudan kozmetik bilesen olarak eklenmistir")]),
 "uygun","ANNEX-III-84 / MADDE-22",
 "Linalool toplami = %0,002 (parfum) + %0,0005 (kasitli) = %0,0025 > %0,001 durulanmayan esigi -> etiketlenir. "
 "Ayrica linalool DOGRUDAN kozmetik bilesen olarak eklendiginden Madde 22(1)(f) geregi konsantrasyondan "
 "BAGIMSIZ olarak da etiketlenmesi gerekir. Iki ayri gerekce ayni sonuca goturur; motorun hangisini "
 "kullandigi aciklamada gorunmelidir.",
 "TR Yonetmelik Ek III s.84, Madde 22")

# --- 22 Urun kategorisi / uygulama bolgesi celiskisi
add("Dudak Parlaticisi - Kategori 'Makyaj Urunu', Bolge 'Dudak'",
 "J (Kategori ust verisi celiskili: hangi Ek IV kurali?)",
 kur("VI",[R("HM-20","Unipure Red LC381","Sensient",1.50,"Boyar madde","CI 77491","1309-37-1","215-168-2",100.0),
           R("HM-21","COD 8009","Sun Chemical",2.00,"Boyar madde","CI 19140","1934-21-0","217-699-5",100.0,
             ac="Ek IV'te dudak urunleri icin ayri kosul tasiyan boyar madde")],
     ukat="Makyaj urunu",dur="Hayir",blg="Dudak",frm="Stick"),
 "uzman_incelemesi_gerekli","ANNEX-IV / INPUT-CATEGORY-CONFLICT",
 "Urun kategorisi 'Makyaj urunu', uygulama bolgesi 'Dudak' secilmistir. Ek IV boyar maddeler icin "
 "dudak urunleri (yutulma riski) ile diger makyaj urunleri FARKLI kosullara tabidir. "
 "Iki ust veri alani celiskili sinyal vermektedir: 'Dudak urunu' kategorisi secilseydi karar kesin olurdu. "
 "Motor ust veri celiskisini tespit edip hangi kurali uyguladigini aciklamali veya netlestirme istemelidir.",
 "TR Yonetmelik Ek IV")

# --- 23 Nano beyani eksik + sprey
add("Gunes Spreyi - Nano Beyani Bos, Solunum Maruziyeti Riski",
 "J (H ve C birlikte: eksik veri + urun formu yasagi)",
 kur("VI",[R("HM-20","Ronacare Zinc Oxide","Merck",15.00,"UV filtresi","ZINC OXIDE","1314-13-2","215-222-5",100.0,
             ac="Nano form mu? alani BOS birakilmistir")],
     ukat="Gunes urunu",dur="Hayir",blg="Vucut",frm="Sprey (pompali)"),
 "uzman_incelemesi_gerekli","ANNEX-VI-30 / ANNEX-VI-30a / INPUT-NANO-BLANK",
 "Cinko oksit %15,00 < %25 (Ek VI s.30) -> konsantrasyon uygun gorunur. ANCAK: "
 "(1) Ek VI s.30 'solunum yoluyla nihai kullanicinin akcigerlerinin maruz kalmasina neden olabilecek "
 "uygulamalarda kullanilmamalidir' kosulunu tasir ve urun formu spreydir; "
 "(2) 'Nano form mu?' alani bos oldugundan s.30 mu s.30a mi uygulanacagi BELIRSIZDIR. "
 "Eksik ust veri nedeniyle otomatik karar verilemez.",
 "TR Yonetmelik Ek VI s.30 ve s.30a")
for r in J[-1][3]:
    if r[6]=="ZINC OXIDE": r[13]=""   # nano alani bos
