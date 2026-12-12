# -*- coding: utf-8 -*-
# Yeni vakalar: A sinir ucluleri (6), G alerjen beyani (10), I piyasa gozetimi (1)
# Her satir: [faz, hm_kodu, ticari_ad, tedarikci, formul_yuzde, islev,
#             inci, cas, ec, hm_ici_yuzde, hm_ici_max, kaynak_tipi, satir_tipi, nano, aciklama]

TR="07.12.2026"

# ---------------------------------------------------------------- A: SINIR UCLULERI
# Iskelet: Sisterna SE.011 Gel-Lotion Eye Serum (Formulation Guide 2025, s. 47)
# Kural: Ek V s.29 Phenoxyethanol azami %1,0
def _px(px):
    return [
    ["1","HM-01","Glycerin 99%","several",8.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-02","Sisterna SP70-C","Sisterna",2.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-03","MOT - Maxi Olive 3T-Action","EFP Biotek",3.00,"Aktif bilesen","OLEA EUROPAEA (OLIVE) OIL UNSAPONIFIABLES","8001-25-0","232-277-0",99.0,99.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-03","MOT - Maxi Olive 3T-Action","EFP Biotek",3.00,"Antioksidan","TOCOPHEROL","10191-41-0","233-466-0",1.0,1.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-04","Deionised Water","several",round(85.60-px,4),"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-05","Clearogel SG ECO","MMP",1.00,"Kivam artirici","SCLEROTIUM GUM","39464-87-4","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-06","Keltrol CG SFT V","CP Kelco",0.30,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-07","Fenoksietanol cozeltisi","tedarikci A",px,"Koruyucu","PHENOXYETHANOL","122-99-6","204-589-7",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Saf madde, dagilim tam"],
    ["4","HM-08","Citric Acid (20%)","several",0.10,"pH ayarlayici","CITRIC ACID","77-92-9","201-069-1",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]

# Iskelet: Sisterna ME.019 Light & Soft Body Butter (s. 9) - durulanmayan
# Kural: Ek III s.157(b) Alpha-Damascone azami %0,02 (agiz urunleri disi)
def _ad(ad):
    return [
    ["1","HM-01","Deionised Water","several",round(46.65-ad,4),"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-02","Glycerin","several",2.50,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Bentone Hydroclay 700","Elementis",0.75,"Kivam artirici","HECTORITE","12173-47-6","235-340-0",70.0,70.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Bentone Hydroclay 700","Elementis",0.75,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",30.0,30.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Euxyl PE9010","Ashland",0.90,"Koruyucu","PHENOXYETHANOL","122-99-6","204-589-7",90.0,90.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Euxyl PE9010","Ashland",0.90,"Koruyucu","ETHYLHEXYLGLYCERIN","70445-33-9","408-080-2",10.0,10.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-05","LIPEX SheaSoft TR","AAK",15.00,"Aktif bilesen","BUTYROSPERMUM PARKII (SHEA) BUTTER","194043-92-0","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-06","Coconut Oil","several",7.90,"Aktif bilesen","COCOS NUCIFERA (COCONUT) OIL","8001-31-8","232-282-8",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-07","Sunflower Wax","Koster Keunen",8.00,"Kivam artirici","HELIANTHUS ANNUUS (SUNFLOWER) SEED WAX","-","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-08","Sisterna A10E-C","Sisterna",5.00,"Emulgator","SUCROSE TETRASTEARATE TRIACETATE","-","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-09","Sisterna SP70-C","Sisterna",2.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-10","Sisterna SP30-C","Sisterna",2.00,"Emulgator","SUCROSE DISTEARATE","27195-16-0","248-317-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-11","Caprylic/Capric Triglyceride","several",6.00,"Dolgu","CAPRYLIC/CAPRIC TRIGLYCERIDE","65381-09-1","265-724-3",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-12","CefiraProtect","CLR",3.00,"Aktif bilesen","BETAINE","107-43-7","203-490-6",40.0,40.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-12","CefiraProtect","CLR",3.00,"Aktif bilesen","ISOMALT","64519-82-0","-",60.0,60.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-13","Alpha-Damascone saf","Luzi",ad,"Parfum / aroma","ALPHA-DAMASCONE","43052-87-5","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Ek III s.157(b) azami %0,02"],
    ["3","HM-14","Touch Of Memories 343956-D","Luzi",0.30,"Parfum / aroma","PARFUM","-","-",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]

A_UCLU = [
 ("GF-101","Eye Serum Phenoxyethanol 0,95% (Sinir Alti)","A","A (Sinir alti)",_px(0.95),
  "Goz cevresi urunu","Hayir","Goz cevresi","Serum","uygun","ANNEX-V-29",
  "Phenoxyethanol %0,95 < %1,00 (Ek V s.29). Sinir altinda, uygun.",
  "Iskelet: Sisterna Formulation Guide 2025, SE.011, s. 47 | Kural: TR Yonetmelik Ek V s.29"),
 ("GF-102","Eye Serum Phenoxyethanol 1,00% (Tam Sinir)","A","A (Tam sinir)",_px(1.00),
  "Goz cevresi urunu","Hayir","Goz cevresi","Serum","uygun","ANNEX-V-29",
  "Phenoxyethanol %1,00 = %1,00 (Ek V s.29). Azami konsantrasyon dahil oldugundan uygun. Motor '<' yerine '<=' kullanmalidir.",
  "Iskelet: Sisterna Formulation Guide 2025, SE.011, s. 47 | Kural: TR Yonetmelik Ek V s.29"),
 ("GF-103","Eye Serum Phenoxyethanol 1,05% (Sinir Ustu)","A","A (Sinir ustu)",_px(1.05),
  "Goz cevresi urunu","Hayir","Goz cevresi","Serum","uygun_degil","ANNEX-V-29",
  "Phenoxyethanol %1,05 > %1,00 (Ek V s.29). Azami konsantrasyon asilmistir.",
  "Iskelet: Sisterna Formulation Guide 2025, SE.011, s. 47 | Kural: TR Yonetmelik Ek V s.29"),
 ("GF-104","Body Butter Alpha-Damascone 0,018% (Sinir Alti)","A","A (Sinir alti)",_ad(0.018),
  "Vucut losyonu","Hayir","Vucut","Krem","uygun","ANNEX-III-157",
  "Alpha-Damascone %0,018 < %0,02 (Ek III s.157 b). Ayrica %0,001 durulanmayan esigini astigi icin etikette 'Rose Ketones' olarak belirtilmelidir.",
  "Iskelet: Sisterna Formulation Guide 2025, ME.019, s. 9 | Kural: TR Yonetmelik Ek III s.157"),
 ("GF-105","Body Butter Alpha-Damascone 0,020% (Tam Sinir)","A","A (Tam sinir)",_ad(0.020),
  "Vucut losyonu","Hayir","Vucut","Krem","uygun","ANNEX-III-157",
  "Alpha-Damascone %0,020 = %0,02 (Ek III s.157 b). Azami konsantrasyon dahil, uygun. Etikette 'Rose Ketones' zorunlu.",
  "Iskelet: Sisterna Formulation Guide 2025, ME.019, s. 9 | Kural: TR Yonetmelik Ek III s.157"),
 ("GF-106","Body Butter Alpha-Damascone 0,022% (Sinir Ustu)","A","A (Sinir ustu)",_ad(0.022),
  "Vucut losyonu","Hayir","Vucut","Krem","uygun_degil","ANNEX-III-157",
  "Alpha-Damascone %0,022 > %0,02 (Ek III s.157 b). Azami konsantrasyon asilmistir.",
  "Iskelet: Sisterna Formulation Guide 2025, ME.019, s. 9 | Kural: TR Yonetmelik Ek III s.157"),
]

# ---------------------------------------------------------------- G: ALERJEN BEYAN
# Iskelet (durulanan): Schill+Seilacher Formulation Guide 2020, "Clear Facial Cleansing Gel", s. 5
# Iskelet (durulanmayan): Sisterna Formulation Guide 2025, ME.016 Mild After Sun Cream, s. 11
# Kural kaynagi: TR Yonetmelik Ek III (alerjen satirlari) + TITCK KUD-KLVZ-57 Madde 8 ve Ek-3 (s. 9-10)

def _ro(ekstra, parfum=0.0):
    """durulanan iskelet; ekstra = alerjen tasiyici satirlar; su ile %100'e tamamlanir"""
    sabit=[
    ["A","HM-02","PERLASTAN SCG 35","Schill+Seilacher",26.70,"Yuzey aktif","DISODIUM COCOYL GLUTAMATE","68187-32-6","269-087-2",35.0,35.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-02","PERLASTAN SCG 35","Schill+Seilacher",26.70,"Cozucu","AQUA","7732-18-5","231-791-2",65.0,65.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-03","Sodium Laureth Sulfate 28%","several",32.75,"Yuzey aktif","SODIUM LAURETH SULFATE","9004-82-4","-",28.0,28.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-03","Sodium Laureth Sulfate 28%","several",32.75,"Cozucu","AQUA","7732-18-5","231-791-2",72.0,72.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["B","HM-04","Cocamidopropyl Betaine 38%","several",13.75,"Yuzey aktif","COCAMIDOPROPYL BETAINE","61789-40-0","263-058-8",38.0,38.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["B","HM-04","Cocamidopropyl Betaine 38%","several",13.75,"Cozucu","AQUA","7732-18-5","231-791-2",62.0,62.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["C","HM-05","Sodium Chloride","several",2.00,"Kivam artirici","SODIUM CHLORIDE","7647-14-5","231-598-3",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["D","HM-06","Citric Acid","several",0.30,"pH ayarlayici","CITRIC ACID","77-92-9","201-069-1",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["E","HM-07","Euxyl K 712","Ashland",1.00,"Koruyucu","SODIUM BENZOATE","532-32-1","208-534-8",15.0,15.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["E","HM-07","Euxyl K 712","Ashland",1.00,"Koruyucu","POTASSIUM SORBATE","24634-61-5","246-376-1",10.0,10.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["E","HM-07","Euxyl K 712","Ashland",1.00,"Cozucu","AQUA","7732-18-5","231-791-2",75.0,75.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]
    kul=26.70+32.75+13.75+2.00+0.30+1.00+sum(set((r[4],) for r in [])) 
    ek_top=0.0; gor=set()
    for r in ekstra:
        if r[1] not in gor: gor.add(r[1]); ek_top+=r[4]
    su=round(100.00-kul-ek_top,4)
    sulu=[["A","HM-01","Deionised Water","several",su,"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""]]
    return sulu+sabit+ekstra

def _lo(ekstra):
    """durulanmayan iskelet (ME.016 sadelestirilmis); su ile %100'e tamamlanir"""
    sabit=[
    ["1","HM-02","Glycerin","several",3.25,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Actigum VSX 20","Cargill",0.30,"Kivam artirici","SCLEROTIUM GUM","39464-87-4","-",50.0,50.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Actigum VSX 20","Cargill",0.30,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",50.0,50.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Euxyl K 712","Ashland",1.00,"Koruyucu","SODIUM BENZOATE","532-32-1","208-534-8",15.0,15.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Euxyl K 712","Ashland",1.00,"Koruyucu","POTASSIUM SORBATE","24634-61-5","246-376-1",10.0,10.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Euxyl K 712","Ashland",1.00,"Cozucu","AQUA","7732-18-5","231-791-2",75.0,75.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-05","Sisterna SP70-C","Sisterna",2.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-06","Sisterna SP30-C","Sisterna",2.00,"Emulgator","SUCROSE DISTEARATE","27195-16-0","248-317-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-07","Apricot Oil","several",7.00,"Dolgu","PRUNUS ARMENIACA (APRICOT) KERNEL OIL","72869-69-3","276-951-4",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-08","Caprylic/Capric Triglyceride","several",5.00,"Dolgu","CAPRYLIC/CAPRIC TRIGLYCERIDE","65381-09-1","265-724-3",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-09","Tocomix L70-IP","Jan Dekker",0.25,"Antioksidan","TOCOPHEROL","10191-41-0","233-466-0",70.0,70.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-09","Tocomix L70-IP","Jan Dekker",0.25,"Dolgu","HELIANTHUS ANNUUS (SUNFLOWER) SEED OIL","8001-21-6","232-273-9",30.0,30.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]
    kul=3.25+0.30+1.00+2.00+2.00+7.00+5.00+0.25
    ek_top=0.0; gor=set()
    for r in ekstra:
        if r[1] not in gor: gor.add(r[1]); ek_top+=r[4]
    su=round(100.00-kul-ek_top,4)
    return [["1","HM-01","Deionised Water","several",su,"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""]]+sabit+ekstra

def P(hm,ad,ted,h,inci,cas,ec,b,kay,ac,nano="Hayir",satir="bilesim"):
    return ["F",hm,ad,ted,h,"Parfum / aroma",inci,cas,ec,b,b,kay,satir,nano,ac]

KK="TITCK KUD-KLVZ-57 (11.06.2026) Madde 8 ve Ek-3, s. 9-10"
IS_RO="Iskelet: Schill+Seilacher Formulation Guide 2020, Clear Facial Cleansing Gel, s. 5"
IS_LO="Iskelet: Sisterna Formulation Guide 2025, ME.016 Mild After Sun Cream, s. 11"

G_VAKA=[
 ("GF-107","Yuz Temizleme Jeli - Geraniol 0,001% Parfum Icinde (Esik Alti)","G",
  "G (Parfum karisimi, esik alti - etiketlenmez)",
  _ro([P("HM-08","Parfum karisimi PF-A","Luzi",0.20,"PARFUM","-","-",99.5,"parfum_aroma_karisimi","Parfum karisimi"),
       P("HM-08","Parfum karisimi PF-A","Luzi",0.20,"GERANIOL","106-24-1","203-377-1",0.5,"parfum_aroma_karisimi","Parfum icindeki alerjen payi (IFRA sertifikasi)")]),
  "Dus jeli","Evet","Yuz","Jel","uygun","ANNEX-III-78",
  "Geraniol = %0,20 x 0,5 / 100 = %0,001. Durulanan urun esigi %0,01 oldugundan esigin altindadir; etikette belirtilmesi gerekmez.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.78 + "+KK),

 ("GF-108","Dus Jeli - Geraniol 0,10% Beyan Edilmemis (Esik Ustu)","G",
  "G (Parfum karisimi, esik ustu - beyan eksik)",
  _ro([P("HM-08","Parfum karisimi PF-B","Luzi",2.00,"PARFUM","-","-",95.0,"parfum_aroma_karisimi","Parfum karisimi"),
       P("HM-08","Parfum karisimi PF-B","Luzi",2.00,"GERANIOL","106-24-1","203-377-1",5.0,"parfum_aroma_karisimi","Parfum icindeki alerjen payi")]),
  "Dus jeli","Evet","Vucut","Jel","uygun_degil","ANNEX-III-78",
  "Geraniol = %2,00 x 5,0 / 100 = %0,10 > %0,01 (durulanan esigi). Urun bilesenleri listesinde Geraniol beyan edilmediginden Yonetmelik Madde 22(1)(g)'ye aykiridir.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.78, Madde 22(1)(g) + "+KK),

 ("GF-109","Dus Jeli - Geraniol Toplam 0,009% ancak Kasitli Bilesen (Madde 22)","G",
  "G (Esik alti ama Madde 22 geregi etiketlenir)",
  _ro([P("HM-08","Parfum karisimi PF-C","Luzi",0.40,"PARFUM","-","-",99.5,"parfum_aroma_karisimi","Parfum karisimi"),
       P("HM-08","Parfum karisimi PF-C","Luzi",0.40,"GERANIOL","106-24-1","203-377-1",0.5,"parfum_aroma_karisimi","Parfumden gelen pay: %0,002"),
       ["F","HM-09","Geraniol (saf)","several",0.007,"Parfum / aroma","GERANIOL","106-24-1","203-377-1",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Dogrudan kozmetik bilesen olarak eklenmistir"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-78",
  "Geraniol toplami = %0,002 (parfum) + %0,007 (kasitli bilesen) = %0,009 < %0,01. Esik altinda olmasina ragmen Geraniol dogrudan kozmetik bilesen olarak eklendigi icin TITCK Kilavuzu Madde 8(6) ve Yonetmelik Madde 22(1)(f) geregi konsantrasyondan bagimsiz etikette yer almalidir. Beyan mevcut oldugundan uygun.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.78, Madde 22(1)(f) + "+KK),

 ("GF-110","Dus Jeli - Melissa Officinalis Yagi Icindeki Geraniol (Dogal Kompleks)","G",
  "G (Dogal kompleks madde, esik ustu)",
  _ro([["F","HM-08","Melissa officinalis oil","several",0.50,"Parfum / aroma","MELISSA OFFICINALIS LEAF OIL","8014-71-9","284-412-8",96.21,96.21,"dogal_kompleks_madde","bilesim","Hayir","Dogal kompleks madde"],
       ["F","HM-08","Melissa officinalis oil","several",0.50,"Parfum / aroma","GERANIOL","106-24-1","203-377-1",3.79,3.79,"dogal_kompleks_madde","alerjen_beyani","Hayir","Ucucu yag icindeki alerjen payi (tedarikci analiz sertifikasi)"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-78",
  "Geraniol = %0,50 x 3,79 / 100 = %0,018950 > %0,01. Hem Geraniol hem de kozmetik bilesen olarak eklenen Melissa Officinalis Leaf Oil etikette yer almalidir (TITCK Ek-3 ornegi).",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.78 + "+KK),

 ("GF-111","Dus Jeli - Lavanta Yagi Icindeki Linalool 0,585% (Esik Ustu)","G",
  "G (Dogal kompleks madde, yuksek alerjen payi)",
  _ro([["F","HM-08","Lavandula hybrida oil","several",1.30,"Parfum / aroma","LAVANDULA HYBRIDA OIL","91722-69-9","294-470-6",55.0,55.0,"dogal_kompleks_madde","bilesim","Hayir","Dogal kompleks madde"],
       ["F","HM-08","Lavandula hybrida oil","several",1.30,"Parfum / aroma","LINALOOL","78-70-6","201-134-4",45.0,45.0,"dogal_kompleks_madde","alerjen_beyani","Hayir","Ucucu yagin %45'i linalooldur"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-84",
  "Linalool = %1,30 x 45 / 100 = %0,585 > %0,01. Etikette hem Lavandula oil/extract hem Linalool yer almalidir (TITCK Ek-3 ornegi).",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.84 + "+KK),

 ("GF-112","Dus Jeli - Lavanta Esik Ustu ancak Linalool Esik Alti","G",
  "G (Tasiyici esik ustu, alerjen esik alti - ayrim testi)",
  _ro([["F","HM-08","Lavandula oil/extract","several",0.013,"Parfum / aroma","LAVANDULA ANGUSTIFOLIA OIL","8000-28-0","289-995-2",55.0,55.0,"dogal_kompleks_madde","bilesim","Hayir","Dogal kompleks madde"],
       ["F","HM-08","Lavandula oil/extract","several",0.013,"Parfum / aroma","LINALOOL","78-70-6","201-134-4",45.0,45.0,"dogal_kompleks_madde","alerjen_beyani","Hayir","Ucucu yagin %45'i linalooldur"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-84",
  "Linalool = %0,013 x 45 / 100 = %0,00585 < %0,01, esik altindadir ve etikete yazilmaz. Lavandula oil/extract (%0,013) kozmetik bilesen olarak eklendigi icin etikette yer alir. Motor, tasiyiciyi yazip alerjeni yazmamalidir.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.84 + "+KK),

 ("GF-113","Dus Jeli - Linalool Iki Kaynaktan Toplam 0,012% (Esik Ustu)","G",
  "G (Coklu kaynak toplama: parfum + safsizlik)",
  _ro([P("HM-08","Parfum karisimi PF-D","Luzi",0.80,"PARFUM","-","-",99.0,"parfum_aroma_karisimi","Parfum karisimi"),
       P("HM-08","Parfum karisimi PF-D","Luzi",0.80,"LINALOOL","78-70-6","201-134-4",1.0,"parfum_aroma_karisimi","Parfumden gelen pay: %0,008"),
       ["F","HM-09","Bitkisel ekstre BE-1","several",0.40,"Aktif bilesen","GLYCINE SOJA (SOYBEAN) SEED EXTRACT","68513-95-1","270-934-3",99.0,99.0,"kasitli_bilesen","bilesim","Hayir",""],
       ["F","HM-09","Bitkisel ekstre BE-1","several",0.40,"Aktif bilesen","LINALOOL","78-70-6","201-134-4",1.0,1.0,"safsizlik_kalinti","alerjen_beyani","Hayir","Safsizlik kaynakli pay: %0,004"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-84",
  "Linalool toplami = %0,008 (parfum) + %0,004 (safsizlik) = %0,012 > %0,01. Carry-over toplami esigi astigi icin etikette Linalool yer almalidir. Tek basina hicbir kaynak esigi asmamaktadir.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.84 + "+KK+" (Madde 8(5))"),

 ("GF-114","After Sun Kremi - Limonene 0,005% Durulanmayan (Esik Ustu)","G",
  "G (Durulanmayan/durulanan esik ayrimi)",
  _lo([P("HM-10","Parfum karisimi PF-E","Luzi",0.50,"PARFUM","-","-",99.0,"parfum_aroma_karisimi","Parfum karisimi"),
       P("HM-10","Parfum karisimi PF-E","Luzi",0.50,"LIMONENE","5989-27-5","227-813-5",1.0,"parfum_aroma_karisimi","Peroksit degeri < 20 mmol/L")]),
  "Vucut losyonu","Hayir","Vucut","Krem","uygun","ANNEX-III-88",
  "Limonene = %0,50 x 1,0 / 100 = %0,005. Durulanmayan urun esigi %0,001 oldugundan esik asilmistir ve etikette yer almalidir. Ayni oran durulanan bir uruntede %0,01 esiginin altinda kalacak ve etiketlenmeyecekti. Beyan mevcut, uygun.",
  IS_LO+" | Kural: TR Yonetmelik Ek III s.88 + "+KK),

 ("GF-115","Dus Jeli - Gruplanmis Alerjen Citrus Aurantium Flower Oil (Esik Ustu)","G",
  "G (Gruplanmis alerjen, toplam esik ustu)",
  _ro([["F","HM-08","Citrus aurantium amara flower oil","several",0.008,"Parfum / aroma","CITRUS AURANTIUM AMARA FLOWER OIL","72968-50-4","277-143-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Gruplanmis alerjen - Ek III s.350"],
       ["F","HM-09","Citrus aurantium dulcis flower oil","several",0.008,"Parfum / aroma","CITRUS AURANTIUM DULCIS FLOWER OIL","72968-50-4","277-143-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Gruplanmis alerjen - Ek III s.350"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-350",
  "Iki gruplanmis alerjen toplami = %0,008 + %0,008 = %0,016 > %0,01. Etikette Ek III s.350 (h) sutunundaki grup adi 'Citrus Aurantium Flower Oil' kullanilmalidir; tekil adlar yerine grup adi yazilir.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.350 + "+KK+" (Madde 9(2))"),

 ("GF-116","Dus Jeli - Gruplanmis Rose Ketones Toplam 0,009% (Esik Alti)","G",
  "G (Gruplanmis alerjen, toplam esik alti)",
  _ro([["F","HM-08","Rose ketone 4 (Damascone)","Luzi",0.004,"Parfum / aroma","ROSE KETONE-4","23696-85-7","245-833-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Ek III s.157 gruplanmis alerjen"],
       ["F","HM-09","Rose ketone 3 (delta-Damascone)","Luzi",0.005,"Parfum / aroma","ROSE KETONE-3","57378-68-4","260-709-8",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","Ek III s.157 gruplanmis alerjen"]]),
  "Dus jeli","Evet","Vucut","Jel","uygun","ANNEX-III-157",
  "Rose ketone toplami = %0,004 + %0,005 = %0,009 < %0,01. Toplam esik altinda oldugundan 'Rose Ketones' grup adinin etikette yer almasi zorunlu degildir. Ayrica %0,02 azami konsantrasyon siniri da asilmamistir.",
  IS_RO+" | Kural: TR Yonetmelik Ek III s.157 + "+KK+" (Madde 9(2))"),
]

# ---------------------------------------------------------------- I: PIYASA GOZETIMI (RAPEX)
I_VAKA=[
 ("GF-117","Piyasa Gozetimi - BMHCA Iceren Yuz Kremi (Safety Gate SR/03529/26)","I",
  "I (Safety Gate bildirimi - Ek II yasakli madde, nitel)",
  _lo([["F","HM-10","Parfum karisimi (bildirime konu)","-",0.50,"Parfum / aroma","PARFUM","-","-",95.0,95.0,"parfum_aroma_karisimi","bilesim","Hayir","Nicel bilesim bildirimde yer almamaktadir"],
       ["F","HM-10","Parfum karisimi (bildirime konu)","-",0.50,"Parfum / aroma","BUTYLPHENYL METHYLPROPIONAL","80-54-6","201-289-8",0.0,5.0,"parfum_aroma_karisimi","bilesim","Hayir","Miktar bilinmiyor; bildirimde yalnizca varlik beyan edilmistir"]]),
  "Yuz bakim kremi","Hayir","Yuz","Krem","uygun_degil","ANNEX-II-1666",
  "2-(4-tert-butilbenzil) propiyonaldehit (BMHCA / Butylphenyl Methylpropional, CAS 80-54-6) TR Yonetmelik Ek II sira 1666 ve AB 1223/2009 Ek II uyarinca kozmetik urunlerde yasaklidir. Yasakli maddelerde esik degeri yoktur; varligin tespiti tek basina uygunsuzluk olusturur. NOT: Bildirimde nicel formulasyon bilgisi bulunmadigindan bu vaka nitel (varlik temelli) bir vakadir ve basvuru formu geregi nicel altin standart sayilmaz.",
  "Safety Gate / RAPEX bildirimi SR/03529/26 (Cekya, yururluk 02.11.2026, s. 1-2) | Kural: TR Yonetmelik Ek II s.1666; AB 1223/2009 Ek II"),
]
