# Elle doğrulama bulguları

Her bulgu kök nedeninde (betikte) düzeltilir; aynı türden tüm kurallar birlikte düzelir.

## Açık bulgular (son durum)

- **EU-V-12a** (elle eklenmiş alanlı): Diğer koşullar — not: Güzel olan kısım. Toplam %0,8 kuralı bu sefer grubun üyeleriyle gelmiş (V-12, V-12a) ve "butil + propilparaben toplamı ≤ %0,14" koşulu da yazılmış. TR-27'de eksik olan buydu, burada çözülmüş.

Sorun 1: "asit olarak" ibaresi grup kurallarında görünmüyor. Kaynakta hem %0,14 hem %0,8 için "(as acid)" yazıyor. Panel, Sınırlar satırında bunu gösteriyor ama iki grup toplamında göstermiyor. Bu hesabı değiştirir: sodyum ve potasyum tuzları asit eşdeğerine çevrilmeden %0,8 ile karşılaştırılırsa sonuç kayar. Ham JSON'da iki group_total_max öğesinde basis alanına bakın. Yoksa bu bir hata.

Sorun 2: aynı koşul iki yerde. "Bebek bezi bölgesinde kullanılmaz" koşulu hem Diğer koşullar'ın üçüncü maddesinde yapılandırılmış hem de "Elle eklenmiş alanlar" altında "Yapılandırılamayan koşul" olarak duruyor. İkisi birden doğru olamaz. Motor ikinci kaydı görürse, koşul zaten yapılandırılmış olsa bile kuralı "uzman incelemesi gerekli"ye atabilir. — **eksik (işaretli)**; kök neden: Tekil/karisim toplam sinirlari karmasik; bebek bezi kosulu bilerek elle kontrole birakildi; düzeltme: elle
- **EU-V-56** (elle eklenmiş alanlı): Diğer koşullar, Etiket uyarıları — not: Diğer koşullar: (13) dipnotu ("vücudun büyük bölümüne uygulanan her ürün") yapılandırılmamış, yalnızca body_lotion/body_cream yazılmış; unrepresentable_conditions içinde yapılandırılmış koşullar tekrar ediyor.
Etiket: (11) ve (12) dipnotları ("yalnızca 3 yaş altı çocuklarca kullanılabilecek ürünler") required_when'de yok; uyarı tüm durulanmayan ürünlere uygulanıyor. structuring "complete" fazla iddialı. — **YANLIŞ BİLGİ**; kök neden: Elle duzenlenmis dosyada bende ozgu dislamalar genel kapsama yazilmis; düzeltme: D8
- **TR-III-43** (simetri-grubu S1): Sınırlar (değer, alt bent, ürün), Etiket uyarıları — not: Sınırlar: group_total_max kaydında üye listesi yok ("Flor bileşikleri" serbest metin); hangi Ek III kayıtlarının gruba dahil olduğu belirtilmemiş, toplam hesaplanamaz.
Etiket: üç ayrı hüküm tek label_warning'de birleşmiş. Koşul yapılandırılmamış (diş macunu, F %0,1–0,15, "kontrendike" ibaresi varsa muaf). Uyarı tüm ağız ürünlerine uygulanıyor. structuring "complete" ile notlardaki "ELLE KONTROL" çelişiyor.
- **TR-V-23** (simetri-grubu S6): Diğer koşullar — not: Diğer koşullar: safsızlık adı satır sonu bölünmesinden bozulmuş ("Tetrak loroazoksibenzen" → "Tetrakloroazoksibenzen"; "4'- Tetrakloroazobenzen" fazla boşluk). Değerler (<1 ppm) doğru. (6) dipnotu (koruyucu dışı kullanım için Ek III-100) kurala bağlanmamış. Kimlik adında "3,4- diklorofenil" boşluk artığı.
- **TR-V-1** (simetri-grubu S7): Sınırlar (değer, alt bent, ürün) — not: Sınırlar: değerler ve "asit olarak" esası doğru. "Ağız bakım ürünleri hariç durulanan ürünler" için applies_to = unmapped_scope; %2,5 hiçbir ürüne uygulanamaz. rinse_off_products + excludes oral_products olarak eşlenmeli. (Betik partial olarak işaretlemiş.)

## Kapanan bulgular (ilk turda ✗, yeniden kontrolde ✓)

- EU-II-532: **YANLIŞ BİLGİ**; kök neden: Ek II madde adindaki safsizlik esigi ('> 0,1 % w/w Butadiene') yapilandirilmiyor; yasak kosulsuz gorunuyor; düzeltme: D1
- EU-II-570: **YANLIŞ BİLGİ**; kök neden: Ek II safsizlik esigi yapilandirilmiyor; düzeltme: D1
- TR-II-522: **YANLIŞ BİLGİ**; kök neden: Ek II safsizlik esigi ('a/a cinsinden % 0,1'den fazla') yapilandirilmiyor; düzeltme: D1
- TR-II-477: **YANLIŞ BİLGİ**; kök neden: Ek II safsizlik esigi yapilandirilmiyor; düzeltme: D1
- TR-II-824: **YANLIŞ BİLGİ**; kök neden: Ek II DMSO ekstresi esigi yapilandirilmiyor; düzeltme: D1
- TR-II-909: **YANLIŞ BİLGİ**; kök neden: Ek II rafinasyon gecmisi istisnasi yapilandirilmiyor; düzeltme: D1
- TR-II-894: **YANLIŞ BİLGİ**; kök neden: Ek II rafinasyon gecmisi istisnasi yapilandirilmiyor; düzeltme: D1
- TR-II-862: **YANLIŞ BİLGİ**; kök neden: Ek II DMSO ekstresi esigi yapilandirilmiyor; düzeltme: D1
- TR-II-902: **YANLIŞ BİLGİ**; kök neden: Ek II rafinasyon gecmisi istisnasi yapilandirilmiyor; düzeltme: D1
- EU-III-102: **eksik (işaretli)**; kök neden: Etiketsiz ama satir satir eslesen f/g sutunlari; urun tipleri sozlukte yok; düzeltme: D5, D3
- EU-III-49: **eksik (işaretli)**; kök neden: 'Antidandruff shampoos' sozlukte yok (unmapped_scope); düzeltme: D3
- EU-III-157: **eksik (işaretli)**; kök neden: '(a) Oral products (b) Other products' kapsami unmapped_scope; düzeltme: D2
- EU-III-151a: **eksik (işaretli)**; kök neden: 'in the ether' kalibi taninmadi (yalniz 'in the ester' vardi); düzeltme: D6
- EU-III-320: **eksik (işaretli)**; kök neden: Kaynakta iki INCI ayni paragrafta; ayrac yok; düzeltme: D7
- TR-III-286: **eksik (işaretli)**; kök neden: 'tek basina veya toplam konsantrasyon' kalibi taninmadi; düzeltme: D6
- TR-III-73: **eksik (işaretli)**; kök neden: 'a) Agiz urunleri b) Diger urunler' kapsami unmapped_scope; düzeltme: D2
- TR-III-245: **eksik (işaretli)**; kök neden: TR INCI bolunmedi (satir sonu tireleri AB ile harf karsilastirmasini bozdu); düzeltme: D7
- EU-IV-130: **eksik (işaretli)**; kök neden: 'free from chromate ion' kalibi taninmadi; düzeltme: D6
- TR-V-39: **YANLIŞ BİLGİ**; kök neden: Word satir kaydirmasi: bilesen adlari kelime ortasindan bolunup CAS'lara dagitildi; '(3:1 oraninda karisim)' esasi taninmadi; düzeltme: D7, D6
- TR-V-16: **eksik (işaretli)**; kök neden: '(Civa- Hg)' esas bicimi ve TR grup toplami taninmadi; düzeltme: D6
- TR-VI-32: **eksik (işaretli)**; kök neden: TR INCI'de satir sonu bosluklari; 'Nitrozlastirici ajanlarla' ve 'nitrozamin' yazim cesitleri taninmadi; düzeltme: D7, D6
- TR-III-50: **eksik (işaretli)**; kök neden: Tek parcada iki deger (bilerek yapilandirilmadi); atom orani kosullari; düzeltme: elle
- EU-III-17: **eksik (işaretli)**; kök neden: 'Rust inhibitor' islev ifadesi; 'secondary and/or tertiary amines ... nitrosamines' kalibi taninmadi; düzeltme: D6
- TR-III-197: **eksik (işaretli)**; kök neden: 'Sabun', 'Kepek onleyici sampuan' sozlukte yok; düzeltme: D3
- EU-III-375: **eksik (işaretli)**; kök neden: 'Face and hand products' tek bir applies_to degerine sigmadi; düzeltme: D4
- TR-III-322: **eksik (işaretli)**; kök neden: 'Otobronzan urunler' sozlukte yok; düzeltme: D3
- TR-III-306: **YANLIŞ BİLGİ**; kök neden: Word satir kaydirmasi: CAS'siz INCI satirlari onceki bilesene birlesti, bir oge yinelendi; duz INCI bolunmedi; ppm kosulu taninmadi; düzeltme: D7, D6
- EU-V-23: **YANLIŞ BİLGİ**; kök neden: 'with the exception of mouthwash' tum agiz urunlerine genellestirildi (sozlukte mouthwash yok); safsizlik ve 6 yas alti dis macunu kosullari ayristirilmadi; düzeltme: D3, D6
