# Rappelz96 FaceandMore CreationTool – Yeni başlayanlar için eğitim

> Çeviri asistan tarafından yapılmıştır, anadili konuşanlarca kontrol edilmemiştir. Kaynak: [TUTORIAL_en.md](TUTORIAL_en.md). Anlatılan sürüm: **0.69.0 (beta)**.

Program, fotoğraflardan PES 2021 / Football Life (Windows) için yüzler oluşturur.

> **Önemli**: **kendi PES yüz klasörlerinize** (yüzler ve saç stilleri) ihtiyacınız var. Oyun dosyaları, `Player.bin` ve fotoğraflar pakete dahil değildir. Program **oyun klasörüne asla dokunmaz**: bitmiş yüzleri siz kopyalarsınız. Önce yedek alın.

## 1. Kurulum
1. GitHub'daki **Releases** bölümünden tam Windows paketini indirin ve **klasörün tamamını** yazma iznin olan bir yere çıkarın («Program Files» içine değil).
2. `Rappelz96-FaceandMoreCreationTool.exe` veya `Start_FaceForge.bat` dosyasını başlatın. Python kurmanız gerekmez.
3. Her yeni beta için **yeni bir klasör** kullanın.

## 2. İlk başlatma
**Ayarlar**'ı açın; sihirbaz adım adım yol gösterir: yüz klasörleri, **çıktı klasörü**, `Player.bin` (isteğe bağlı), yüz paketleri (ne kadar çoksa öneriler o kadar iyi), performans (CPU/GPU), dil ve tema (**Cyber Blue** dahil). **Ana sayfa** son yüzleri ve projeleri, son dışa aktarmaları ve bir tanılama gösterir.

## 3. Fotoğraftan yüz oluşturma
1. **Fotoğraflar** sayfası: fotoğrafları listeye sürükleyin.
2. **Oyuncu kimliğini** (klasör adı) ve adı girin.
3. İyi fotoğraf: karşıdan, eşit ışık, büyük yüz, ağız kapalı. Profil fotoğrafları yardımcı olur.
4. Fotoğraf üzerinde **kılavuz çizgiler**: oval, göz hattı, orta eksen, üçlü bölmeler; eğim gösterilir.
5. **Oluştur** veya **Tümünü oluştur**'u başlatın; ilerleme ve kalan süre görünür. İlk yüz tamamlandıktan sonra kalan süre daha doğru olur; program yüz başına süreyi hatırlar.
6. Sonunda **uyarılar** listesi (ağız açık, saç stili belirsiz …) fotoğrafla neyin henüz uyuşmadığını gösterir.
Yüzler çıktı klasöründedir (kimlik başına bir klasör). **Çıktı klasörünü oku …** onları listeye geri getirir.

## 4. Rötuş (düzenleyici)
Bir yüze sağ tıklayın → rötuş. **Renk** ve **şekil** kaydırıcıları; **önce/sonra**; değerler **her zaman orijinale göre mutlaktır** (hiçbir şey birikmez; hepsi sıfır = orijinal). Yeniden kullanılabilir **profiller**; **Profili seçime uygula …** (sağ tık, birden çok yüz) ilerleme, rapor ve **Geri al** ile. Rötuş fırçası, otomatik leke düzeltme, ten tonu eşitleme. Şekil değişikliklerinden sonra **gözleri** kontrol edin.

## 5. 3D penceresi
Sol tuş: döndür; sağ: kaydır; tekerlek: yakınlaştır. Görünümler (önden/sol/sağ/üstten) sağ üstte, araç çubuğu altta. Karşılaştırma kutusu kayıtlı durumu gösterir. Parçalar ayrı (kafa derisi, saç, sakal). **Saç / sakal ayarı**: küçük, sınırlı düzeltmeler (±5 mm, %95–105, ±5°). Heykel fırçası: **Kopya kaydet**; orijinal üzerine yazılmaz.

## 6. Gözler
**Yükseklik (X)**: pozitif = **yukarı**; **derinlik (Y)**: pozitif = **geriye** – *oyunda doğrulandı*. **Mesafe (Z)**: her göz için zıt yönde – *görüntülerden çıkarıldı*. 0,005 adım zaten net görünür; bağla, yansıt, ortalama, geri al/yinele (Ctrl+Z / Ctrl+Y), tanılama ve beş görünümlü **3D görünüm** penceresi. Kaydetmeden önce `face.fpk` yedeklenir.

## 7. Doku stüdyosu
Doku listesi, küçük resim şeridi, RGBA/RGB/R/G/B/A kanalları ham (yorumsuz), önce/sonra kaydırıcısı, **PNG dışa aktar** ve **PNG'yi kopyaya içe aktar** (yalnızca aynı boyut; orijinal dokunulmaz kalır). *Oyunda doğrulandı: içe aktarılan doku görünür.* Yeniden yazma hafif sıkıştırma gürültüsü ekler.

## 8. Miniface stüdyosu
Miniface oyuncunun küçük resmidir (kadro, oyuncu kartı). Bir fotoğraf seçin, yakınlaştırma ve kaydırmayı ayarlayın, `player_<ID>.dds` olarak kaydedin (256×256, DXT5); eskisi `.backup` olur. *Biçim, yol ve saydamlık oyunda doğrulandı.* Bir modda: `common\render\symbol\player\<ID>.dds`.

## 9. Varlıklar, projeler, takımlar
**Varlıklar**: yüz ve saç stillerine göz atın (arama, kategoriler, renk filtresi, favoriler). **Projeler**: sürümlü kayıt, arşivler. **Takım ata …**: kimliği ve adı siz yazarsınız; dışa aktarmada takım başına bir klasör oluşabilir.

## 10. Dışa aktarma
Klasör veya ZIP, bir düzenle (A–D). Her dışa aktarmadan önce **denetim** bozuk yüzleri, eksik dokuları, yinelenen veya geçersiz kimlikleri ve mevcut hedefleri arar: **hatalar** durdurur, **notlar** sorar; değiştirilen hedef `.backup` klasörü olarak kalır. Sonra klasörü **siz** oyunun moduna kopyalarsınız, örn. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, ve oyuncu ekranını yeniden açarsınız.

## 11. Güncellemeler
**Ayarlar → Güncellemeler**: ara, internetten veya ZIP'ten kur; kurulumdan önce yedek, geri yükleme mümkün. Bu bir beta: önemli yüzleri ayrıca saklayın.

## 12. Bir şey ters giderse
Yüz ≠ fotoğraf: uyarıları okuyun, daha iyi fotoğraf, düzenleyicide düzeltin. Lekeler: otomatik düzeltme/fırça. Saç stili: Varlıklar'da başka seçim. Gözler: küçük adımlar + 3D görünüm. Dışa aktarma durdu: denetim listesini giderin. Oyunda hiçbir şey değişmiyor: doğru mod klasörü? doğru kimlik? Oyuncu ekranını yeniden açın.

## 13. Oyunda neler doğrulandı (0.69.0, bir yüz)
**Doğrulandı**: göz eksenleri X ve Y, doku içe aktarma, miniface dosyası. **Test edildi, oyunda doğrulanmadı**: geri kalanı. **Henüz değil**: saç yansıtma.

## 14. Sürüm 0.68'deki yenilikler

- **Saç değişimi:** Başka bir yüzün saçını (istersen sakalını da) senin yüzüne aktarır. Saç rengi seçilebilir, renk seçiciyle serbestçe de. „Önce / sonra“ görünümü değiştirir, iyi ayarları ön ayar olarak kaydedersin. „Vericinin sakalını al“ kapalıyken dolgun sakal bile kalmaz.
- **Cildi eşitle:** 3D çalışma alanındaki „Cildi eşitle …“ düğmesi kaş ve göz kapaklarındaki cilt tonunu, parlaklığı ve rengi eşitler, 3D kafada önizleme gösterir ve sonucu bir kopyaya yazar.
- **Saç / sakalı otomatik uydurma:** „Otomatik uydur (1 tık)“ düğmesi kaydırıcıları senin yerine ayarlar. Ctrl+Z ile geri al.
- **Karşılaştırma görünümü:** Fotoğraf ve yüz üst üste ya da yan yana konabilir. Ayrıca bir değişikliğin yüzde ne yaptığını önce / sonra olarak gösterir.
- **Fotoğraftan cilt:** Kaş ve göz kapaklarındaki parlaklık ve turuncu tonlar oluşturma sırasında azaltılır, renk de cildin geri kalanına uydurulur.
- **Denetim durumu:** Oyunda doğrulandı: kaş ve göz kapaklarında cilt parlaklığı ve rengi, dolgun sakallı ve sakalsız saç değişimi. Yalnızca denendi, oyunda görülmedi: Cildi eşitle, otomatik uydurma, karşılaştırma görünümü, saç değişimi ön ayarları.

## 15. Sürüm 0.69’daki yenilikler

- **Karşılaştırma görünümünde uyum:** tek bir değer kafanın fotoğrafa ne kadar uyduğunu gösterir; ayrıca kemik yapısı (elmacık kemikleri, alın, çene, burun sırtı), yüz üçte birleri ve simetri.
- **Daha uygun kafa arama:** önce en yakın ten rengi, sonra biçim. “Temel kafa olarak kullan” onu yeni yüzler için temel yapar.
- **Fotoğraftan yüze:** bıyık ve çene sakalı tanınır, cilt ince gözenekler alır, soluk kaşlar güçlenir. Fotoğraftaki sakal rengi yalnızca kendi sakal dokusu olan vericiler için geçerlidir.
- **Doğrulama durumu:** oyunda görüldü: uygun ten rengiyle kafa arama. Yalnızca test edildi: gözenekler, kaşlar, sakal rengi, yeni ölçüm noktaları.

## 16. 0.69.1 sürümündeki yenilikler

- **Daha net 3B görünüm:** döndürmeyi bıraktığında görüntü arka planda iki aşamada daha büyük olarak yeniden çizilir. Ayarlar → Performans bölümünde „3B görünüm“ seç: Hızlı, Dengeli veya En yüksek kalite.
- **Ekran kartı:** `moderngl` paketiyle ekran kartı 3B görüntüyü çizmeye yardım eder; yoksa işlemci otomatik kullanılır. „CPU“ veya „Enerji tasarrufu“ modu ekran kartını kapatır.
- **Saç modeli önizlemesi:** 3B penceresinde „Saçı değiştir“ ile bir kategori seç (Kısa, Orta, Uzun, Çok hacim, At kuyruğu/topuz, Sıfır, Saçsız, Sakal), önizlemelere bak ve bir saç modelini yüzüne koy. „Saç modeli klasörü ekle …“ kategorileri doldurur.
- **İlerleme ve Tamam:** önizlemeler yüklenirken ve saç modeli hesaplanırken pencerede ve 3B sayfasının durum çubuğunda bir çubuk ilerlemeyi gösterir. „Tamam“ seçilen saç modelini bir kopyaya yazar ve pencereyi kapatır; orijinal değişmez.
- **Yüz düzenleyicide takım:** „Temel“ kartına takım kimliğini ve adını yaz, „Al“ düğmesine tıkla – işaretli yüzler için geçerlidir. „Oyuncu ara“ penceresinde takım oyuncu kimliğinin yanındadır; „Takım“ sütununa çift tıklamak „Takım ata“ penceresini açar.
- **3B penceresinde komutlar ve yardım:** „Yardım ve komutlar“ düğmesi her zaman görünür. Örneğin „daha sıcak cilt“, „daha büyük kulaklar“, „daha geniş ağız“, „gözler yakın“, „cildi eşle“ veya „saçı değiştir“ yaz. „Otomatik uyarla“ tek tıkla, seçim olmadan da çalışır.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Cilt tonunu fotoğrafa uydur** / **Kaşları yumuşat** (varsayılan açık): oluşturmadan sonra ten rengi fotoğrafa göre ölçülüp ayarlanır, fazla koyu kaşlar yumuşatılır.
- **Cildi yumuşat** / **Göz çevresini dengele** (varsayılan kapalı): yüksek kontrastlı fotoğraflar için; cilt lekelerini ve göz altı halkalarını yumuşatır.
- **Sakal, saç, ışık:** yüz, saç vericisinin tam sakalını yalnızca fotoğrafın kendisinde sakal varsa alır; bıyık ve çene sakalı fotoğraftan gelir. Uzun açık renk saç artık koyulaştırılmaz. Cilt tonu eşitlenirken fotoğrafın ışığı ve gölgesi korunur.
- **8 saç modelinden en iyisini seç (daha uzun sürer):** Otomatik saçta araç 8 seçenek oluşturur (yüz başına yaklaşık 4 dakika) ve en uygununu tutar.
- **Seçenekleri karşılaştır** – yüz düzenleyicide: tüm seçenekleri fotoğraftan farklı olan yönleriyle gösterir. “Bunu kullan” yüzü o saçla yeniden oluşturur.

## 18. 0.71 sürümündeki yenilikler

- Otomatik: temel kafanın alnına boyanmış saç telleri kaldırılır. Açık sarı, saçın açık kısmından ölçülür.
- **Kaliteyi denetle** (Face Editor): dosyaların eksiksiz olup olmadığını, fotoğraftan neyin farklı olduğunu ve ne yapabileceğinizi gösterir. Oyundaki görünümü doğrulamaz.
- Varyant penceresi karşılaştırma için önce fotoğrafınızı gösterir.

## 19. 0.72 sürümündeki yenilikler

- Saç modeli seçimi: fotoğrafınızda yoksa, sarkan örgü veya tutamları olan vericiler elenir.

## 20. 0.73 sürümündeki yenilikler

- Ekran kartıyla 3B görünüm çok daha hızlıdır ve döndürürken net kalır. Kart yoksa eskisi gibi çalışır.

## 21. 0.74 sürümündeki yenilikler

- Güncellemeden sonra bir pencere yenilikleri gösterir (İngilizce); yardımdan (F1) yeniden açılır. Oradaki bir düğme hata bildirimi için sistem bilgisini kopyalar.

## 22. 0.75 sürümündeki yenilikler

- “Dışa aktarma” sayfasında oyuna artık yalnızca “Oyuna kur” düğmesi kurar: değiştirilen dosyaları saklar, geri alabilir ve sider.ini içindeki eksik satırı eklemeyi önerir.
- İki kez bulunan düğmeler kaldırıldı: kenar çubuğunu, üst başlığı ve F1 tuşunu kullanın.
- Güncellemeler en fazla 12 saatte bir aranır; yeni sürüm sağ altta bir düğme olarak görünür.
- Alçak pencerelerde düzen daha sıkıdır; böylece daha az kaydırılır.

## 23. 0.76 sürümündeki yenilikler

- Yüz paketi penceresi kayıtlı listeyi hemen gösterir ve değişiklikleri çok daha hızlı denetler. “Yeni paketleri şimdi tara” istendiğinde yeniden denetler.

## 24. 0.77 sürümündeki yenilikler

- Ayarlarda artık bir “Performans profili” var. Otomatik seçim bilgisayarınıza uyar; 3D görünümü veya önbelleği kendiniz değiştirirseniz değerleriniz korunur. Oluşturulan yüzler her profilde aynıdır.

## 25. 0.78 sürümündeki yenilikler

- Küçük veya ölçeklenmiş ekranlarda pencereler ve 3D araçları artık sığıyor: düğmeler ikinci satıra geçiyor, yüksek sütunlar kaydırılabiliyor.

## 26. 0.79 sürümündeki yenilikler

- Bir işlemden sonra durum çubuğu tamamlandığını veya başarısız olduğunu, sayım yapılabilen yerlerde yüzdeyi de gösterir. Oyuna kurulumda ilerleme çubuğu var.

## 27. 0.80 sürümündeki yenilikler

- İletişim ve araç pencereleri bıraktığınız yerde açılır; boyutu değiştirilebilenler boyutunu da korur.

## 28. 0.81 sürümündeki yenilikler

- “Tek tıkla Face” (başlangıç sayfası ve fotoğraf çubuğu): fotoğrafları seçin, hazır yüzleri alın. Oyuna hiçbir şey yüklenmez.
- Çok karanlık veya sıcak renk tonlu fotoğraflar ve yüzün bir tarafındaki sert gölgeler, renkler okunmadan önce dengelenir; fotoğraf dosyanız değişmez.

## 29. 0.82 sürümündeki yenilikler

- 3D çalışma alanında “Hair Studio” sekmesi var: yüz kitaplığınızdan bir saç modeli seçin, rengi, konumu ve boyutu ayarlayın, şablon olarak saklayın ve “Kopyaya yaz” ile kaydedin. Ekran kartı olmadan baş artık çok daha akıcı dönüyor.

## 30. 0.83 sürümündeki yenilikler

- FLAME seçeneğiyle fotoğraftaki gülümseme veya açık ağız baş şeklinden kısmen çıkarılır.

## 31. 0.84 sürümündeki yenilikler

- Oyuncular dosya adından daha iyi tanınır. Durum sütunu belirsiz ve birden çok sonucu gösterir; oyuncuyu seçmek için çift tıklayın, program bunu hatırlar. „Facepack'teki kendi saç stili“ ile o oyuncunun yüzündeki saç stili, kullanılabiliyorsa alınır. Fotoğrafınızdan daha eski olabilir.

## 32. 0.85 sürümündeki yenilikler

- Toplu işlem: alt klasörler takımdır. Önizleme neyin oluşturulacağını gösterir; takım atayabilir, fotoğraf hariç tutabilir ve oyuncu seçebilirsiniz. Yüzler çıktı/takım/ID konumuna gider; mevcut olanlar atlanır. 3D: „Kamera“ sekmesinde kaydırıcılar ve tuş listesi var.
- „Kamera“ sekmesinde: ışığı serbestçe çevirin (malzeme önizlemesi), fotoğrafı köşede gösterin veya „Ön“ görünümde yarı saydam olarak kafanın üzerine bindirin.

## 33. 0.86 sürümündeki yenilikler

- Toplu işlem önizlemesi her fotoğrafın kontrolünü gösterir ve ardından bir rapor çıkar (metin dosyası olarak da kaydedilir). „Kamera“ sekmesinde yan görünüm için yan fotoğraf seçip dört kaydırıcıyla hizalayabilirsiniz.

## 34. 0.87 sürümündeki yenilikler

- Lig klasörleri: lig/takım/fotoğraf. Önizlemede fotoğraf değiştirebilir, rapordan başarısızları yeniden oluşturabilirsiniz. 3B'de „Önce | Sonra“ iki durumu gösterir, yan fotoğraf fareyle sürüklenir.

## 35. 0.87.1 sürümündeki yenilikler

- Fotoğraf kontrolünün nedenleri kendi dilinizde görünür. Işık listesi „Özel ışık“ gösterir, „Başka fotoğraf“ ile seçilen resim yüzle birlikte hatırlanır ve tuş listesi döndürme ile eğmeyi ayırır.

## 36. 0.88 sürümündeki yenilikler

- **Tema:** Grafit (premium koyu).
- **3D Workspace:** Büyük görünüm (F), Yüze yaklaş (G).
- **Fotoğraf araçları:** Aynala, Düzelt, Kırp (çerçeve sürükleyin), Parlaklık, Kontrast, Keskinlik; Gözleri ve ağzı düzelt. Bir kopya kaydedilir; asıl dosya değişmez.
- **Duraklat:** Duraklatıldı. “Sürdür” sıradaki yüzü oluşturur.
- **Minifaces denetle:** Miniface olmayanlar; Birden çok oyuncuda aynı resim.
- **Yüzleri karşılaştır:** İki ile dört arasında yüz seçin.
- **Varlıklar:** Sağ tık: favori. Kullanmak için kutucuğu önizlemeye veya “Face Editor” üzerine sürükleyin.

## 37. 0.89 sürümündeki yenilikler

- **Hair Studio:** Yeni saç modeli kategorileri: Crew Cut, French Crop, Textured Crop, Ortadan ayrık, Yandan ayrık, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kıvırcık, Dalgalı.
- Atamak için bir saç modeline tıkla ve “Kendi kategorim” alanından seç. Yeni kategoriler sen atayana kadar boştur; her saç modeline bir tane. Varlık tarayıcısında ve saç değiştirmede de geçerlidir.
- Kısa, orta ve uzun artık saç uzunluğuna göre belirleniyor; sakal sayılmaz. Varlık tarayıcısında kitaplığı bir kez yeniden tara.
- “Çok kısa” yeniden saç modeli buluyor, fotoğraflardan oluştururken de.
- **Saç stili kitaplığı:** Kategoriler solda, saç modelleri sade bir kafada, önden veya arkadan görünüm, üç boyut. Tek tıkla model senin yüzünde görünür; yalnızca bir kopyaya yazılır.
- Saç değiştirme: bazı uzun saçlı kafalarda kısa saç modelinden sonra ensede artık leke kalmıyor.
- Birçok saç modeli artık stile göre önceden sıralı (görsellere bakılarak yapılan öneri). Kendi seçiminiz her zaman önceliklidir.
- Boş kategoriler artık gösterilmiyor.
- Arka plandaki paket denetimi, hiçbir şey değişmediyse artık 1. sayfaya atlamıyor.
- Kitaplığın okunması artık ana pencerenin altında da görünüyor.
- Stil kategorisinde resmin altındaki «?», stilin yalnızca bir öneri olduğunu gösterir.
- Hair Studio’da saç düzenleyici: mevcut saç modellerini uzunluk, doku, hacim, ayrım ve yanlara göre süzer.

## 38. 0.90 sürümündeki yenilikler

- **⚡ Tek tıkla Face …** ◀
- **Face Editor:** Fotoğraf ekle ▾ · Fotoğrafı düzenle ▾
- **Ana pencere:** Otomatik (ekran) ⛶
- **Fotoğraf yanda** → 3D Workspace
- **Kırışıklık / yaş**, kabartma olarak da (oyunda kontrol edin) → Cildi eşitle
- **Damlalık: görselden ten rengi …** → Cildi eşitle
- **Saç modelini aynala** → Saç stili kitaplığı
- **Önizlemeleri sil** → Performans ve donanım
- **ZIP’ten yüz paketi içe aktar …**
- **Panodaki resmi yapıştır (Ctrl+V)**
- **Blender’da düzenle:** Blender yüz ve saçla açılır. Biçimlendirip Ctrl+S ile kaydedin. Nokta eklemeyin veya silmeyin.
- **Blender’da düzenle:** Aktarılmadı – yüz olduğu gibi kalıyor: Bir nesne eksik veya yeniden adlandırılmış; Yüzeyler veya noktaların sırası değişmiş. Yüz bu arada değişti. Lütfen Blender’da yeniden açın.
- **+1:** Aynı saç modeli şunlarda da var
- **Saç modeli olarak kullanılamaz:** Assets içindeki bu filtre bu yüzleri gösterir; nedeni görmek için birine tıklayın.
- Bazı kafalar diğerlerinden farklı yapılmıştır. Kafa derisi uymazsa saç modeli sunulmaz; nedeni filtrede yazar.
- **Saç modeli kitaplığı bağla:** Dosyalar yerinde kalır; hiçbir şey kopyalanmaz.
- **Saç bandını kaldır:** Saç modelini programın kendisi seçtiğinde fotoğrafa göre aynalar ve saç bandını atlar.
- **Yalnızca bıyık:** Sakalı alırken yalnızca bıyığı ya da yalnızca çene ve yanak sakalını da alabilirsiniz (yalnızca kendi 3D parçaları olan sakallarda).
- **Hazır ayarlar (programla gelen):** Programla gelen şablonlar yalnızca sayı içerir, saç modeli içermez. Özgün model yoksa klasörlerinizdeki en benzeri seçilir, uygun yoksa hiçbiri. İlk arama birkaç dakika sürebilir.
- Saç modelindeki göz parçaları değiştirirken atlanır. Yüz kendi gözlerini korur.
- **Önce ve sonra yan yana:** Saç modeli kitaplığında ok tuşları modeller arasında gezinir.
- **Kayıpsız kaydetme:** Bir doku kaydedilirken yalnızca değişen 4×4 bloklar yeniden hesaplanır; gerisi aynı kalır.
- Bir doku kaydedilmeden önce program biçimi, çözünürlüğü, dosya boyutunu ve değişen alanın oranını gösterir.
- Doku Stüdyosunda UV çizgileri, modellerin doku üzerinde nerede olduğunu ve kaç üçgenin dışarıda kaldığını gösterir.
- Katman Stüdyosu katmanları yüz ve doku başına hatırlar ve bir dahaki sefere yeniden gösterir; facepack değişmeden kalır.
- **Keskin görüntü:** Sonraki açılıştan itibaren geçerlidir. Windows ölçeklendirmesi %125 veya %150 iken metin keskinleşir; resimler oransal olarak daha küçük görünür.
- Aynı anda birkaç görev çalışırken alt bilgi her birini ayrı gösterir; yüz oluşturma durdurulabilir.
- **Bitince bilgisayarı kapat:** durdurma düğmesinin yanındaki onay kutusu. Oluşturmadan sonra bilgisayar 60 saniyelik geri sayımın ardından kapanır; “Kapatma” iptal eder. Durdurursan açık kalır. Kutu her açılışta işaretsizdir.
- Toplu mod → **Tüm takım**
- **Birden çok klasör:** İlk klasörden sonra “Tüm takım”, bir klasör daha eklenip eklenmeyeceğini sorar. Birden çok klasörde, alt klasörü olmayan bir klasör kendi adını taşıyan ayrı bir takımdır.
- **Aynı anda birkaç yüz:** Birden çok yüz oluşturulurken bellek ve işlemci yeterliyse aynı anda en çok 4 tanesi yapılır. “8 içinden en iyi”, enerji tasarrufu ve projelerde geçerli değildir.
- **Kulüp klasörü:** Takımı olan bir yüz (takım ID/adını girin, “Kullan”) `çıktı\<ad>` klasörüne, aksi halde doğrudan çıktıya oluşturulur. Daha önce oluşturulanlar taşınmaz.
- **Takım görselleri:** “Tüm takım” sonrasında takım klasöründe her oyuncu için bir görsel ve tümünü gösteren `squad_overview.png` içeren `Screenshots` bulunur (sonucun işlenmesi gerekir).
- **Saç seçimi:** Kafa koruyucular ve saç bantları artık otomatik seçilmiyor; rasta ve örgüler yalnızca başka hiçbir şey uymadığında veya oyuncunun kendi kafasında varsa. Saç penceresinde istediğin modeli seçebilirsin.
- **Gözler:** Kafa fotoğrafa uyarlanırken iki göz de ortadan aynı uzaklıkta, aynı yükseklik ve derinlikte kalır; böylece oyuncu oyunda şaşı görünmez. Daha önce yapılan yüzleri yeniden oluştur.
- **Kalite raporu:** “Dışa aktar” sayfasında “Kalite raporu” seçili (yoksa tüm) yüzleri kontrol eder: dosyalar, dokular, mini yüzler, fotoğraftan sapmalar, takımlar ve hedef. Yalnızca tıkladığınız değişir.
- **Takım klasöründe ne kalsın?** “Tüm takım” başlatılırken oyuncu klasörleri ve “Screenshots” dışında klasörde ne kalacağını seçersiniz. Silme yalnızca tamamen başarılı oluşturmadan sonra yapılır.
- “Kalite raporu” ağları ve gözleri de denetler, 3D'de gözleri ve saçı işaretler ve gözleri yedekle düzeltir. Dışa aktarmadan önce hatalar yeniden gösterilir.
- Başka vericiden sakal (ID, boş = yok) („Sakalı resimden seç“) Bıyık · Çene sakalı · Tam sakal: „Tümünde ara“. „Fotoğrafa uygun“. Tüm sakal / Yalnızca bıyık / Yalnızca çene ve yanak.
- Fotoğrafla uyum: 100 üzerinden 0–100.
- Otomatik iyileştir (birkaç dk).
- **Kadro özeti:** Düzenleyiciyi açmak için bir yüze tıklayın. Düzeltilmesi gerekenler başta.
- **Eksik bulucu:** Ad veya ID, takım ve istenirse güç içeren CSV listesi. ID yoksa ad Player.bin içinde aranır. Çift tıklama görsel aramayı açar.
- **Yüz paketi oluştur:** ZIP; oyun dosyalarını, mini yüzleri, bir önizleme resmini, oyuncu listesini ve Almanca ile İngilizce kılavuzu içerir. Fotoğraflar dahil değildir.
- **Takımları al**
- **Daha fazla fotoğraf:** Önden iki ila dört fotoğraf baş şeklini iyileştirir. Hepsi aynı oyuncuyu göstermelidir.
