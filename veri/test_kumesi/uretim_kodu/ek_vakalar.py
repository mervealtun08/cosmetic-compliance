# -*- coding: utf-8 -*-
"""A-ek: cekirdek kotaya sigmayan ama gercek bosluk kapatan iki sinir ucslusu.
   1) Tuz -> asit molar donusumu sinirinda  (Ek V s.4, sorbik asit %0,6 asit olarak)
   2) Carry-over + sinir birlesimi          (Ek VI s.30, cinko oksit %25, iki ham maddeden)
"""
FAK=112.128/150.218   # potasyum sorbat -> sorbik asit = 0,746437...

def _ks(h):
    """durulanan sampuan iskeleti; potasyum sorbat saf, H = h"""
    sab=[
    ["A","HM-02","Coco Glucoside 51-53%","several",10.00,"Yuzey aktif","COCO-GLUCOSIDE","68515-73-1","500-220-1",52.0,52.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-02","Coco Glucoside 51-53%","several",10.00,"Cozucu","AQUA","7732-18-5","231-791-2",48.0,48.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-03","PERLASTAN SLG 38","Schill+Seilacher",17.50,"Yuzey aktif","SODIUM LAUROYL GLUTAMATE","29923-31-7","249-958-1",38.0,38.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-03","PERLASTAN SLG 38","Schill+Seilacher",17.50,"Cozucu","AQUA","7732-18-5","231-791-2",62.0,62.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["A","HM-04","Glycerin","several",5.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["B","HM-05","Acrylates Copolymer 30%","several",10.00,"Kivam artirici","ACRYLATES COPOLYMER","25133-97-5","-",30.0,30.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["B","HM-05","Acrylates Copolymer 30%","several",10.00,"Cozucu","AQUA","7732-18-5","231-791-2",70.0,70.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["C","HM-06","Potassium Sorbate","several",h,"Koruyucu","POTASSIUM SORBATE","24634-61-5","246-376-1",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",
     "Ek V s.4 siniri SORBIK ASIT cinsindendir; molar donusum faktoru 112,128/150,218 = 0,746437"],
    ["D","HM-07","Citric Acid","several",0.30,"pH ayarlayici","CITRIC ACID","77-92-9","201-069-1",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]
    kul=10.00+17.50+5.00+10.00+h+0.30
    return [["A","HM-01","Deionised Water","several",round(100.0-kul,4),"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""]]+sab

def _zn(h1,h2):
    """gunes losyonu; cinko oksit IKI ayri on karisimdan gelir"""
    sab=[
    ["1","HM-02","Glycerin","several",3.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Actigum VSX 20","Cargill",0.60,"Kivam artirici","SCLEROTIUM GUM","39464-87-4","-",50.0,50.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-03","Actigum VSX 20","Cargill",0.60,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",50.0,50.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Sensiva SC80","Ashland",1.50,"Koruyucu","PROPANEDIOL","504-63-2","207-997-3",60.0,60.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Sensiva SC80","Ashland",1.50,"Koruyucu","CAPRYLYL GLYCOL","1117-86-8","214-254-7",30.0,30.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["1","HM-04","Sensiva SC80","Ashland",1.50,"Koruyucu","CAPRYLHYDROXAMIC ACID","7377-03-9","230-947-3",10.0,10.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-05","Sisterna SP70-C","Sisterna",3.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-06","Sisterna SP30-C","Sisterna",3.00,"Emulgator","SUCROSE DISTEARATE","27195-16-0","248-317-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["2","HM-07","VS - Olive Squalane","EFP Biotek",6.00,"Dolgu","SQUALANE","111-01-3","203-825-6",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-08","Xperse 102","Evercare",h1,"UV filtresi","ZINC OXIDE","1314-13-2","215-222-5",60.0,60.0,"kasitli_bilesen","bilesim","Hayir","On karisim 1 - cinko oksit %60"],
    ["3","HM-08","Xperse 102","Evercare",h1,"Dolgu","CAPRYLIC/CAPRIC TRIGLYCERIDE","65381-09-1","265-724-3",35.0,35.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-08","Xperse 102","Evercare",h1,"Emulgator","POLYHYDROXYSTEARIC ACID","27924-99-8","-",5.0,5.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["3","HM-09","Ronacare Zinc Oxide","Merck",h2,"UV filtresi","ZINC OXIDE","1314-13-2","215-222-5",100.0,100.0,"kasitli_bilesen","bilesim","Hayir","On karisim 2 - saf cinko oksit"],
    ["4","HM-10","Tocomix L70-IP","Jan Dekker",0.05,"Antioksidan","TOCOPHEROL","10191-41-0","233-466-0",70.0,70.0,"kasitli_bilesen","bilesim","Hayir",""],
    ["4","HM-10","Tocomix L70-IP","Jan Dekker",0.05,"Dolgu","HELIANTHUS ANNUUS (SUNFLOWER) SEED OIL","8001-21-6","232-273-9",30.0,30.0,"kasitli_bilesen","bilesim","Hayir",""],
    ]
    kul=3.00+0.60+1.50+3.00+3.00+6.00+h1+h2+0.05
    return [["1","HM-01","Deionised Water","several",round(100.0-kul,4),"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen","bilesim","Hayir",""]]+sab

IS_S="Iskelet: Schill+Seilacher Formulation Guide 2020, 2in1 Conditioner Shampoo, s. 17"
IS_Z="Iskelet: Sisterna Formulation Guide 2025, ME.018 Sun Lotion SPF30, s. 15"

def _g(h): return f"%{h:g} x 0,746437 = %{h*FAK:.6g} sorbik asit"

AEK=[
 ("Sampuan Potasyum Sorbat 0,75% (Tuz-Asit Donusumu, Sinir Alti)","A-ek","A-ek (Tuz->asit donusumu, sinir alti)",
  _ks(0.75),"Sampuan","Evet","Sac","Sivi","uygun","ANNEX-V-4",
  f"Potasyum sorbat %0,75. Ek V s.4 siniri SORBIK ASIT cinsindendir: {_g(0.75)} < %0,60. Uygun. "
  "Donusum yapilmazsa motor %0,75 < %0,60 karsilastirmasindan YANLIS olarak 'uygun degil' uretir.",
  IS_S+" | Kural: TR Yonetmelik Ek V s.4 (%0,6 asit olarak)"),
 ("Sampuan Potasyum Sorbat 0,8039% (Tuz-Asit Donusumu, Tam Sinir)","A-ek","A-ek (Tuz->asit donusumu, tam sinir)",
  _ks(0.8039),"Sampuan","Evet","Sac","Sivi","uygun","ANNEX-V-4",
  f"Potasyum sorbat %0,8039. {_g(0.8039)} ~ %0,60 tam sinir. Azami konsantrasyon dahil oldugundan uygun. "
  "Hem molar donusumu hem '<=' karsilastirmasini ayni anda test eder.",
  IS_S+" | Kural: TR Yonetmelik Ek V s.4 (%0,6 asit olarak)"),
 ("Sampuan Potasyum Sorbat 0,90% (Tuz-Asit Donusumu, Sinir Ustu)","A-ek","A-ek (Tuz->asit donusumu, sinir ustu)",
  _ks(0.90),"Sampuan","Evet","Sac","Sivi","uygun_degil","ANNEX-V-4",
  f"Potasyum sorbat %0,90. {_g(0.90)} > %0,60. Sinir asilmistir. "
  "Donusum yapilmazsa dahi uygunsuz cikar; bu vaka donusumun YONUNU dogrular.",
  IS_S+" | Kural: TR Yonetmelik Ek V s.4 (%0,6 asit olarak)"),
 ("Gunes Losyonu Cinko Oksit 24,0% (Iki Kaynak, Sinir Alti)","A-ek","A-ek (Carry-over + sinir, sinir alti)",
  _zn(30.00,6.00),"Gunes urunu","Hayir","Vucut","Losyon","uygun","ANNEX-VI-30",
  "Cinko oksit iki ayri ham maddeden gelir: Xperse 102 (%30,00 x 60/100 = %18,00) + "
  "Ronacare Zinc Oxide (%6,00 x 100/100 = %6,00) = %24,00 < %25. Uygun. "
  "Tek bir ham maddeye bakan motor siniri asmadigini sanir ama toplami hesaplamaz.",
  IS_Z+" | Kural: TR Yonetmelik Ek VI s.30 (%25)"),
 ("Gunes Losyonu Cinko Oksit 25,0% (Iki Kaynak, Tam Sinir)","A-ek","A-ek (Carry-over + sinir, tam sinir)",
  _zn(30.00,7.00),"Gunes urunu","Hayir","Vucut","Losyon","uygun","ANNEX-VI-30",
  "Xperse 102 (%30,00 x 60/100 = %18,00) + Ronacare Zinc Oxide (%7,00) = %25,00 = %25 tam sinir. "
  "Azami konsantrasyon dahil oldugundan uygun. Carry-over toplami ile '<=' kuralini birlikte test eder.",
  IS_Z+" | Kural: TR Yonetmelik Ek VI s.30 (%25)"),
 ("Gunes Losyonu Cinko Oksit 26,0% (Iki Kaynak, Sinir Ustu)","A-ek","A-ek (Carry-over + sinir, sinir ustu)",
  _zn(30.00,8.00),"Gunes urunu","Hayir","Vucut","Losyon","uygun_degil","ANNEX-VI-30",
  "Xperse 102 (%18,00) + Ronacare Zinc Oxide (%8,00) = %26,00 > %25. Sinir asilmistir. "
  "Hicbir ham madde TEK BASINA siniri asmaz; ihlal yalnizca carry-over toplamasi yapilirsa goruunur.",
  IS_Z+" | Kural: TR Yonetmelik Ek VI s.30 (%25)"),
]
