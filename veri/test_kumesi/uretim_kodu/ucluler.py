# -*- coding: utf-8 -*-
"""18 dogrulanmis sinir ucslusu = 54 vaka. Her uclu farkli bir GIRIS BICIMI kullanir:
   saf  -> tek ham madde, B=100
   on   -> on karisim icinde, B<100  (B(i,j) hesabi gerekir)
   coklu-> iki ayri ham maddeden      (carry-over toplamasi gerekir)
"""
# (ek, sira, INCI, CAS, EC, limit, giris_bicimi, islev)
KURAL=[
 ("V","15","DIBROMOHEXAMIDINE ISETHIONATE","93856-83-8","299-116-4",0.10,"saf","Koruyucu"),
 ("V","19","HEXETIDINE","141-94-6","205-513-5",0.10,"on","Koruyucu"),
 ("V","22","DICHLOROBENZYL ALCOHOL","1777-82-8","217-210-5",0.15,"coklu","Koruyucu"),
 ("V","26","CHLOROXYLENOL","88-04-0","201-793-8",0.50,"saf","Koruyucu"),
 ("V","27","IMIDAZOLIDINYL UREA","39236-46-9","254-372-6",0.60,"on","Koruyucu"),
 ("V","30","METHENAMINE","100-97-0","202-905-8",0.15,"coklu","Koruyucu"),
 ("V","33","DMDM HYDANTOIN","6440-58-0","229-222-8",0.60,"saf","Koruyucu"),
 ("V","37","BROMOCHLOROPHENE","15435-29-7","239-446-8",0.10,"on","Koruyucu"),
 ("V","38","O-CYMEN-5-OL","3228-02-2","221-761-7",0.10,"coklu","Koruyucu"),
 ("V","46","DIAZOLIDINYL UREA","78491-02-8","278-928-2",0.50,"saf","Koruyucu"),
 ("V","50","CHLORPHENESIN","104-29-0","203-192-6",0.30,"on","Koruyucu"),
 ("V","60","HYDROXYETHOXYPHENYL BUTANONE","569646-79-3","-",0.70,"coklu","Koruyucu"),
 ("VI","8","BUTYL METHOXYDIBENZOYLMETHANE","70356-09-1","274-581-6",5.00,"saf","UV filtresi"),
 ("VI","12","ETHYLHEXYL METHOXYCINNAMATE","5466-77-3","226-775-7",10.00,"on","UV filtresi"),
 ("VI","15","ETHYLHEXYL TRIAZONE","88122-99-0","402-070-1",5.00,"coklu","UV filtresi"),
 ("VI","18","4-METHYLBENZYLIDENE CAMPHOR","38102-62-4","253-242-6",4.00,"saf","UV filtresi"),
 ("VI","20","ETHYLHEXYL SALICYLATE","118-60-5","204-263-4",5.00,"on","UV filtresi"),
 ("VI","21","ETHYLHEXYL DIMETHYL PABA","21245-02-3","244-289-3",8.00,"coklu","UV filtresi"),
]
IS_KREM="Iskelet: Sisterna Formulation Guide 2025, CoE.008 Las Vegas Protection Cream, s. 19"
IS_GUN="Iskelet: Sisterna Formulation Guide 2025, ME.018 Sun Lotion SPF30, s. 15"

def _taban(ek):
    if ek=="V":
        return ([["1","HM-02","Glycerin","several",3.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,"kasitli_bilesen"],
                 ["1","HM-03","Keltrol CG-SFT","CP Kelco",0.30,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",100.0,"kasitli_bilesen"],
                 ["2","HM-04","CCT Oil","several",8.00,"Dolgu","CAPRYLIC/CAPRIC TRIGLYCERIDE","65381-09-1","265-724-3",100.0,"kasitli_bilesen"],
                 ["2","HM-05","Dermofeel GSC","Dr. Straetmans",2.00,"Emulgator","GLYCERYL STEARATE CITRATE","-","-",100.0,"kasitli_bilesen"],
                 ["2","HM-06","Cetearyl Alcohol","several",2.00,"Emulgator","CETEARYL ALCOHOL","67762-27-0","267-008-6",100.0,"kasitli_bilesen"],
                 ["2","HM-07","Sisterna SP70-C","Sisterna",2.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,"kasitli_bilesen"],
                 ["3","HM-08","Disodium EDTA","several",0.10,"Diger","DISODIUM EDTA","139-33-3","205-358-3",100.0,"kasitli_bilesen"]],
                "Yuz bakim kremi","Hayir","Yuz","Krem",IS_KREM)
    return ([["1","HM-02","Glycerin","several",3.00,"Nemlendirici","GLYCERIN","56-81-5","200-289-5",100.0,"kasitli_bilesen"],
             ["1","HM-03","Actigum VSX 20","Cargill",0.60,"Kivam artirici","XANTHAN GUM","11138-66-2","234-394-2",100.0,"kasitli_bilesen"],
             ["1","HM-04","Sensiva SC80","Ashland",1.50,"Koruyucu","PROPANEDIOL","504-63-2","207-997-3",100.0,"kasitli_bilesen"],
             ["2","HM-05","Sisterna SP70-C","Sisterna",3.00,"Emulgator","SUCROSE STEARATE","25168-73-4","246-705-9",100.0,"kasitli_bilesen"],
             ["2","HM-06","VS - Olive Squalane","EFP Biotek",6.00,"Dolgu","SQUALANE","111-01-3","203-825-6",100.0,"kasitli_bilesen"],
             ["2","HM-07","Lipex PreAct","AAK",3.00,"Dolgu","CANOLA OIL","120962-03-0","-",100.0,"kasitli_bilesen"],
             ["2","HM-08","Jojoba Oil","several",6.00,"Dolgu","SIMMONDSIA CHINENSIS (JOJOBA) SEED OIL","61789-91-1","263-060-9",100.0,"kasitli_bilesen"]],
            "Gunes urunu","Hayir","Vucut","Losyon",IS_GUN)

def kur(ek,inci,cas,eco,C,bicim,islev):
    """C = bitmis urundeki hedef konsantrasyon. Giris bicimine gore H ve B secilir."""
    taban,ukat,dur,blg,frm,isk=_taban(ek)
    rows=[]; aciklama=""
    if bicim=="saf":
        H=C; rows=[["4","HM-20","%s (saf)"%inci.title(),"tedarikci A",round(H,6),islev,inci,cas,eco,100.0,100.0,"kasitli_bilesen"]]
        aciklama=f"Tek ham maddeden, saf halde: H=%{H:g}, B=%100 -> C=%{C:g}"
    elif bicim=="on":
        B=25.0; H=C/ (B/100.0)
        rows=[["4","HM-20","On karisim PX-25","tedarikci B",round(H,6),islev,inci,cas,eco,B,B,"kasitli_bilesen"],
              ["4","HM-20","On karisim PX-25","tedarikci B",round(H,6),"Cozucu","PROPYLENE GLYCOL","57-55-6","200-338-0",100.0-B,100.0-B,"kasitli_bilesen"]]
        aciklama=f"On karisim icinde: H=%{H:g}, B=%{B:g} -> C = {H:g} x {B:g}/100 = %{C:g}"
    else:
        C1=C*0.60; C2=C*0.40; B1=40.0; H1=C1/(B1/100.0); H2=C2
        rows=[["4","HM-20","On karisim QX-40","tedarikci C",round(H1,6),islev,inci,cas,eco,B1,B1,"kasitli_bilesen"],
              ["4","HM-20","On karisim QX-40","tedarikci C",round(H1,6),"Cozucu","AQUA","7732-18-5","231-791-2",100.0-B1,100.0-B1,"kasitli_bilesen"],
              ["5","HM-21","%s (saf)"%inci.title(),"tedarikci A",round(H2,6),islev,inci,cas,eco,100.0,100.0,"kasitli_bilesen"]]
        aciklama=(f"IKI ayri ham maddeden: QX-40 ({H1:.6g} x {B1:g}/100 = %{C1:.6g}) + "
                  f"saf madde (%{H2:.6g}) = %{C:g}. Tek ham maddeye bakan motor ihlali goremez.")
    kul=sum(x[4] for x in taban)
    gor=set(); ek_t=0.0
    for r in rows:
        if r[1] not in gor: gor.add(r[1]); ek_t+=r[4]
    su=round(100.0-kul-ek_t,6)
    tam=[["1","HM-01","Deionised Water","several",su,"Cozucu","AQUA","7732-18-5","231-791-2",100.0,100.0,"kasitli_bilesen"]]
    for t in taban: tam.append(t[:9]+[t[9],t[9],t[10]])
    tam+=rows
    # 15 sutuna tamamla: [faz,hm,ad,ted,h,islev,inci,cas,ec,b,bmax,kay,satir,nano,ac]
    return [r[:12]+["bilesim","Hayir",""] for r in tam], ukat,dur,blg,frm,isk,aciklama

UCLU=[]
for ek,sira,inci,cas,eco,lim,bicim,islev in KURAL:
    for etiket,carpan,karar in [("Sinir alti",0.90,"uygun"),("Tam sinir",1.00,"uygun"),("Sinir ustu",1.10,"uygun_degil")]:
        C=round(lim*carpan,6)
        rows,ukat,dur,blg,frm,isk,ac=kur(ek,inci,cas,eco,C,bicim,islev)
        kid=f"ANNEX-{ek}-{sira}"
        ad=f"{inci.title()} %{C:g} ({etiket})"
        krs = "<" if carpan<1 else ("=" if carpan==1 else ">")
        ger=(f"{inci.title()} bitmis urunde %{C:g}. Ek {ek} s.{sira} azami konsantrasyon %{lim:g}; "
             f"%{C:g} {krs} %{lim:g}. " +
             ("Azami konsantrasyon DAHILDIR, bu nedenle uygundur; motor '<' degil '<=' kullanmalidir. " if carpan==1 else "") +
             ac)
        UCLU.append((ad,"A-ek",f"A-ek ({etiket} / giris bicimi: {bicim})",rows,ukat,dur,blg,frm,karar,kid,ger,
                     isk+f" | Kural: TR Yonetmelik Ek {ek} s.{sira} (%{lim:g})"))
