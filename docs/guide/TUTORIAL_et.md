# Rappelz96 FaceandMore CreationTool – Juhend algajatele

> Tõlke tegi assistent, emakeelsed kõnelejad pole seda kontrollinud. Eeskuju: [TUTORIAL_en.md](TUTORIAL_en.md). Kirjeldatud versioon: **0.69.0 (beeta)**.

Programm loob fotodest nägusid mängule PES 2021 / Football Life (Windows).

> **Oluline**: vaja on **omaenda PES-i näokaustu** (näod ja soengud). Mängufaile, `Player.bin`-i ega fotosid kaasas ei ole. Programm **ei puuduta kunagi mängu kausta**: valmis näod kopeerid ise. Tee kõigepealt varukoopia.

## 1. Paigaldus
1. Laadi GitHubi **Releases**-jaotisest alla täielik Windowsi pakett ja paki **kogu kaust** lahti kohta, kuhu tohid kirjutada (mitte «Program Files»).
2. Käivita `Rappelz96-FaceandMoreCreationTool.exe` või `Start_FaceForge.bat`. Pythonit pole vaja paigaldada.
3. Iga uue beeta jaoks kasuta **uut kausta**.

## 2. Esmakäivitus
Ava **Seaded**; viisard juhatab samm-sammult: näokaustad, **väljundkaust**, `Player.bin` (valikuline), näopaketid (mida rohkem, seda paremad soovitused), jõudlus (CPU/GPU), keel ja teema (ka **Cyber Blue**). **Avaleht** näitab viimaseid nägusid ja projekte, viimaseid eksporte ja diagnostikat.

## 3. Näo loomine fotost
1. Leht **Fotod**: lohista fotod loendisse.
2. Sisesta **mängija ID** (kausta nimi) ja nimi.
3. Hea foto: eestvaates, ühtlane valgus, suur nägu, suu kinni. Abiks on ka profiilifotod.
4. **Abijooned** foto peal: ovaal, silmajoon, keskjoon, kolmandikud; kaldenurk kuvatakse.
5. Käivita **Loo** või **Loo kõik**; näha on edenemine ja järelejäänud aeg. Pärast esimest valmis nägu muutub järelejäänud aeg täpsemaks; programm jätab näo kohta kuluva aja meelde.
6. Lõpus näitab **märkuste** loend (suu lahti, ebakindel soeng …), mis fotoga veel ei sobi.
Näod asuvad väljundkaustas (üks kaust ID kohta). **Loe väljundkaust …** toob need loendisse tagasi.

## 4. Järeltöötlus (redaktor)
Paremklõps näol → järeltöötlus. **Värvi** ja **kuju** liugurid; **enne/pärast**; väärtused on **alati originaali suhtes absoluutsed** (miski ei summeeru; kõik nullis = originaal). Taaskasutatavad **profiilid**; **Rakenda profiil valikule …** (paremklõps, mitu nägu) edenemise, aruande ja **Võta tagasi** abil. Retušipintsel, automaatne laikude parandus, nahatooni ühtlustamine. Pärast kujumuudatusi kontrolli **silmi**.

## 5. 3D-aken
Vasak nupp: pööra; parem: liiguta; ratas: suumi. Vaated (eest/vasak/parem/ülalt) üleval paremal, tööriistariba all. Võrdlusruut näitab salvestatud seisu. Osad eraldi (peanahk, juuksed, habe). **Kohanda juukseid / habet**: väikesed piiratud korrektuurid (±5 mm, 95–105 %, ±5°). Skulptuuripintsel: **Salvesta koopia**; originaali üle ei kirjutata.

## 6. Silmad
**Kõrgus (X)**: positiivne = **üles**; **sügavus (Y)**: positiivne = **tahapoole** – *mängus kinnitatud*. **Vahe (Z)**: vastupidi kummagi silma puhul – *piltidelt tuletatud*. 0,005 samm on juba selgelt nähtav; seo, peegelda, keskmine, võta tagasi/tee uuesti (Ctrl+Z / Ctrl+Y), diagnostika ja viie vaatega **3D-vaate** aken. Enne salvestamist tehakse `face.fpk` varukoopia.

## 7. Tekstuuristuudio
Tekstuuriloend, pisipiltide riba, kanalid RGBA/RGB/R/G/B/A toorelt (tõlgendamata), enne/pärast liugur, **ekspordi PNG** ja **impordi PNG koopiasse** (ainult sama suurus; originaal jääb puutumata). *Mängus kinnitatud: imporditud tekstuur ilmub nähtavale.* Ümberkirjutamine lisab kerge pakkimismüra.

## 8. Minifacestuudio
Miniface on mängija väike pilt (koosseis, mängijakaart). Vali foto, seadista suum ja nihe ning salvesta `player_<ID>.dds` (256×256, DXT5); vana saab nimeks `.backup`. *Vorming, tee ja läbipaistvus mängus kinnitatud.* Modis: `common\render\symbol\player\<ID>.dds`.

## 9. Varad, projektid, meeskonnad
**Varad**: nägude ja soengute sirvimine (otsing, kategooriad, värvifilter, lemmikud). **Projektid**: salvestus versioonidega, arhiivid. **Määra meeskond …**: ID ja nime kirjutad ise; eksportimisel võib tekkida kaust meeskonna kohta.

## 10. Eksport
Kaust või ZIP, paigutusega (A–D). Enne iga eksporti otsib **kontroll** katkisi nägusid, puuduvaid tekstuure, topelt- või kehtetuid ID-sid ja olemasolevaid sihtkohti: **vead** peatavad, **märkused** küsivad; asendatud sihtkoht jääb `.backup`-kaustana alles. Seejärel kopeerid **sina** kausta mängu modi, nt `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, ja avad mängijaekraani uuesti.

## 11. Uuendused
**Seaded → Uuendused**: otsi, paigalda veebist või ZIP-ist; varukoopia enne paigaldust, taastamine võimalik. See on beeta: salvesta olulised näod eraldi.

## 12. Kui midagi ei tööta
Nägu ≠ foto: loe märkused, parem foto, paranda redaktoris. Laigud: automaatne parandus/pintsel. Soeng: teine valik Varades. Silmad: väikesed sammud + 3D-vaade. Eksport peatus: lahenda kontrollnimekiri. Mängus ei muutu miski: õige modi kaust? õige ID? Ava mängijaekraan uuesti.

## 13. Mis on mängus kontrollitud (0.69.0, üks nägu)
**Kinnitatud**: silmade teljed X ja Y, tekstuuri import, miniface-fail. **Testitud, mängus kontrollimata**: ülejäänu. **Veel mitte**: juuste peegeldamine.

## 14. Uut versioonis 0.68

- **Juuste vahetus:** Kannab teise näo juuksed (soovi korral ka habeme) sinu näole. Juuksevärvi saab valida, ka vabalt värvivalijaga. „Enne / pärast“ lülitab vaadet ja head seaded salvestad eelseadena. Kui „Võta doonori habe kaasa“ on väljas, ei jää ka täishabet.
- **Ühtlusta nahk:** 3D-tööalas on nupp „Ühtlusta nahk …“. See ühtlustab nahatooni, läike ja värvi kulmudel ja silmalaugudel, näitab eelvaadet 3D-peal ja kirjutab tulemuse koopiasse.
- **Juuste / habeme automaatne kohandamine:** Nupp „Kohanda automaatselt (1 klõps)“ seab liugurid sinu eest. Võta tagasi Ctrl+Z.
- **Võrdlusvaade:** Foto ja näo saab asetada üksteise peale või kõrvuti. Samuti näitab see „enne / pärast“, mida muudatus näole tegi.
- **Nahk fotodest:** Läige ja oranžid toonid kulmudel ja silmalaugudel vaigistatakse loomisel ning värv sobitatakse ülejäänud nahaga.
- **Kontrolli seis:** Mängus kinnitatud: naha läige ja värv kulmudel ja silmalaugudel, juuste vahetus täishabemega ja ilma. Ainult testitud, mängus nägemata: Ühtlusta nahk, automaatne kohandamine, võrdlusvaade, juuste vahetuse eelseaded.

## 15. Uut versioonis 0.69

- **Sobivus võrdlusvaates:** üks väärtus näitab, kui hästi pea fotole sobib; eraldi luustik (põsesarnad, laup, lõug, ninasild), näo kolmandikud ja sümmeetria.
- **Paremini sobiva pea otsimine:** kõigepealt lähim nahatoon, siis kuju. „Kasuta baaspeana“ määrab selle uute nägude aluseks.
- **Foto näoks:** tuvastatakse vurrud ja lõuasakk, nahk saab peened poorid, kahvatud kulmud muutuvad tugevamaks. Foto habemevärv kehtib ainult doonoritel, kellel on oma habemetekstuur.
- **Kontrolli seis:** mängus nähtud: pea otsing sobiva nahatooniga. Ainult testitud: poorid, kulmud, habemevärv, uued mõõtepunktid.

## 16. Uus versioonis 0.69.1

- **Teravam 3D-vaade:** kui lõpetad pööramise, renderdatakse pilt taustal kahes etapis suuremana uuesti. Seadetes → Jõudlus vali „3D-vaade“: Kiire, Tasakaalustatud või Parim kvaliteet.
- **Graafikakaart:** paketiga `moderngl` aitab graafikakaart 3D-pilti joonistada; muidu kasutatakse automaatselt protsessorit. Režiim „CPU“ või „Energiasääst“ lülitab graafikakaardi välja.
- **Soengute eelvaade:** 3D-aknas „Vaheta juuksed“ vali kategooria (Lühike, Keskmine, Pikk, Suur maht, Hobusesaba/krunn, Püstine, Ilma juukseteta, Habe), vaata eelvaateid ja pane soeng näole. „Lisa soengute kaust …“ täidab kategooriaid.
- **Laadimine ja OK:** eelvaadete laadimisel ja soengu arvutamisel näitab edenemist riba aknas ja 3D-lehe olekuribal. „OK“ kirjutab valitud soengu koopiasse ja sulgeb akna; originaal ei muutu.
- **Meeskond näoredaktoris:** kaardil „Alus“ sisesta meeskonna ID ja nimi ning klõpsa „Võta“ – kehtib märgitud nägudele. „Otsi mängijat“ aknas on meeskond mängija ID kõrval; topeltklõps veerul „Meeskond“ avab „Määra meeskond“.
- **Käsud ja abi 3D-aknas:** nupp „Abi ja käsud“ on alati nähtav. Kirjuta nt „soojem nahk“, „suuremad kõrvad“, „laiem suu“, „silmad lähemale“, „sobita nahk“ või „vaheta juuksed“. „Kohanda automaatselt“ töötab ühe klõpsuga ka ilma valikuta.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Sobita nahatoon fotoga** / **Pehmenda kulmud** (vaikimisi sees): pärast ehitamist mõõdetakse nahatooni foto järgi ja kohandatakse, liiga tumedaid kulme pehmendatakse.
- **Siluda nahk** / **Tasanda silmaalused** (vaikimisi väljas): kontrastsetele fotodele; silub nahalaike ja tasandab tumedad silmaalused.
- **Habe, juuksed, valgus:** nägu saab soengu doonori täishabeme ainult siis, kui foto ise seda näitab; vuntsid ja lõuahabe tulevad fotolt. Pikki heledaid juukseid enam ei tumendata. Nahatooni ühtlustamine säilitab foto valguse ja varjud.
- **Vali 8 soengu seast parim (võtab kauem):** Automaatse soengu korral ehitab tööriist 8 varianti (umbes 4 minutit näo kohta) ja jätab alles parima.
- **Võrdle variante** – näoredaktoris: näitab kõiki variante koos märkustega, mis fotost erineb. „Kasuta seda“ ehitab näo selle soenguga uuesti.

## 18. Uut versioonis 0.71

- Automaatne: baaspea otsmikule maalitud juuksesalgud eemaldatakse. Heledat blondi mõõdetakse juuste heledast osast.
- **Kontrolli kvaliteeti** (Face Editor): näitab, kas failid on täielikud, mis erineb fotost ja mida saad teha. See ei kinnita välimust mängus.
- Variantide aken näitab võrdluseks esimesena sinu fotot.

## 19. Uut versioonis 0.72

- Soengu valik: rippuvate patside või salkudega doonorid jäetakse välja, kui sinu fotol neid pole.

## 20. Uut versioonis 0.73

- Graafikakaardiga on 3D-vaade palju kiirem ja püsib pööramisel terav. Ilma kaardita töötab see nagu varem.

## 21. Uut versioonis 0.74

- Pärast uuendust näitab aken muudatusi (inglise keeles); selle saab uuesti avada abist (F1). Seal kopeerib nupp süsteemiinfo veateate jaoks.

## 22. Uut versioonis 0.75

- Lehel „Eksport“ paigaldab mängu nüüd ainult nupp „Paigalda mängu“: see varundab asendatud failid, oskab tagasi võtta ja pakub puuduva rea lisamist faili sider.ini.
- Topeltnupud on eemaldatud: kasuta külgriba, päist ja klahvi F1.
- Uuendusi otsitakse kõige rohkem iga 12 tunni järel; uus versioon kuvatakse nupuna all paremal.
- Madalates akendes on paigutus tihedam, et vähem kerida.

## 23. Uut versioonis 0.76

- Näopakkide aken näitab kohe salvestatud loendit ja otsib muudatusi palju kiiremini. „Otsi uusi pakke kohe“ kontrollib soovi korral uuesti.

## 24. Uut versioonis 0.77

- Seadetes on nüüd „Jõudlusprofiil“. Automaatne valik lähtub sinu arvutist; kui muudad 3D-vaadet või vahemälu ise, jäävad sinu väärtused alles. Valmis näod on iga profiiliga samad.

## 25. Uut versioonis 0.78

- Väikestel või suurendatud ekraanidel mahuvad aknad ja 3D-tööriistad nüüd ära: nupud liiguvad teisele reale ja kõrgeid veerge saab kerida.

## 26. Uut versioonis 0.79

- Pärast tegevust näitab olekuriba, kas see õnnestus või ebaõnnestus, ja loendamise korral ka protsenti. Mängu paigaldamisel on edenemisriba.

## 27. Uut versioonis 0.80

- Dialoogid ja tööriistaaknad avanevad seal, kuhu need jätsid; muudetava suurusega aknad jätavad meelde ka suuruse.

## 28. Uut versioonis 0.81

- „Face 1 klikiga“ (avaleht ja fotoriba): vali fotod ja saad valmis näod. Mängu ei paigaldata midagi.
- Liiga tumedad või sooja tooniga fotod ning tugevad varjud näo ühel küljel tasandatakse enne värvide lugemist; fotofail jääb muutmata.

## 29. Uut versioonis 0.82

- 3D-tööalal on vahekaart „Hair Studio“: vali näoteegist soeng, määra värv, asend ja suurus, salvesta mallina ja kirjuta nupuga „Kirjuta koopiasse“. Ilma graafikakaardita pöörleb pea nüüd palju sujuvamalt.

## 30. Uut versioonis 0.83

- FLAME-i valikuga eemaldatakse fotol olev naeratus või avatud suu osaliselt pea kujust.

## 31. Uut versioonis 0.84

- Mängijad tuvastatakse failinimest paremini. Olekuveerg näitab ebakindlaid ja mitmetähenduslikke vasteid; topeltklõpsuga valid mängija ja programm jätab selle meelde. Valikuga „Oma soeng facepack'ist“ kasutatakse selle mängija näo soengut, kui see on kasutatav. See võib olla sinu fotost vanem.

## 32. Uut versioonis 0.85

- Partiirežiim: alamkaustad on meeskonnad. Eelvaade näitab, mida luuakse; saad määrata meeskondi, fotosid välja jätta ja mängijaid valida. Näod lähevad väljund/meeskond/ID; olemasolevad jäetakse vahele. 3D: vahekaardil „Kaamera“ on liugurid ja klahvid.
- Vahekaardil „Kaamera“: pööra valgust vabalt (materjali eelvaade), näita fotot nurgas või aseta see eestvaates poolläbipaistvalt pea peale.

## 33. Uut versioonis 0.86

- Partii eelvaade näitab iga foto kontrolli ja pärast partiid ilmub aruanne (salvestatakse ka tekstifailina). Vahekaardil „Kaamera“ saad külgvaatele valida külgfoto ja joondada selle nelja liuguriga.

## 34. Uut versioonis 0.87

- Liigakaustad: liiga/meeskond/foto. Eelvaates saab fotot vahetada ja aruandest ebaõnnestunud uuesti luua. 3D-s näitab „Enne | Pärast“ mõlemat seisu ja külgfotot saab hiirega lohistada.

## 35. Uut versioonis 0.87.1

- Foto kontrolli põhjused kuvatakse sinu keeles. Valguse loend näitab „Oma valgus“, nupuga „Muu foto“ valitud pilt jääb näo juurde meelde ja klahvide loend eristab pööramist ja kallutamist.

## 36. Uut versioonis 0.88

- **Kujundus:** Grafiit (tume esmaklass).
- **3D Workspace:** Suur vaade (F), Näole (G).
- **Fototööriistad:** Peegelda, Sirgesta, Kärbi (lohista raam), Heledus, Kontrast, Teravus; Paranda silmad ja suu. Salvestatakse koopia; originaal jääb muutmata.
- **Paus:** Peatatud. „Jätka“ ehitab järgmise näo.
- **Kontrolli minifaces'e:** Ilma minifaceta; Sama pilt mitmel mängijal.
- **Võrdle nägusid:** Vali kaks kuni neli nägu.
- **Ressursid:** Paremklõps: lemmik. Kasutamiseks lohista paan eelvaatele või „Face Editorile“.

## 37. Uut versioonis 0.89

- **Hair Studio:** Uued soengukategooriad: Crew Cut, French Crop, Textured Crop, Keskel lahk, Küljelahk, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Lokkis, Laineline.
- Määramiseks klõpsa soengul ja vali väljal „Oma kategooria“. Uued kategooriad on tühjad, kuni sa need määrad; üks soengu kohta. Need kehtivad ka varade sirvijas ja juuste vahetamisel.
- Lühike, keskmine ja pikk määratakse nüüd juuste pikkuse järgi; habe ei loe. Loe teek varade sirvijas üks kord uuesti sisse.
- „Siilisoeng“ leiab jälle soenguid, ka fotodest ehitamisel.
- **Soengute teek:** Kategooriad vasakul, soengud neutraalsel peal, vaade eest või tagant, kolm suurust. Üks klõps näitab soengut sinu näol; kirjutatakse alles koopiasse.
- Juuste vahetus: mõnel pikkade juustega peal ei jää lühikese soengu järel enam kuklasse lappi.
- Paljud soengud on nüüd stiili järgi eelsorditud (soovitus piltide põhjal). Sinu enda valik on alati ülimuslik.
- Tühje kategooriaid enam ei näidata.
- Pakettide taustakontroll ei hüppa enam 1. lehele, kui midagi pole muutunud.
- Teegi lugemine on nüüd näha ka peaakna alumisel real.
- Küsimärk pildi all stiilikategoorias tähendab, et stiil on vaid soovitus.
- Juukseredaktor Hair Studios: filtreerib olemasolevaid soenguid pikkuse, tekstuuri, kohevuse, lahu ja külgede järgi.

## 38. Uut versioonis 0.90

- **⚡ Face 1 klikiga …** ◀
- **Face Editor:** Lisa fotod ▾ · Muuda fotot ▾
- **Põhiaken:** Automaatne (ekraan) ⛶
- **Foto kõrval** → 3D Workspace
- **Kortsud / vanus**, ka reljeefina (kontrolli mängus) → Ühtlusta nahk
- **Pipett: nahatoon pildilt …** → Ühtlusta nahk
- **Peegelda soeng** → Soengute teek
- **Kustuta eelvaated** → Jõudlus ja riistvara
- **Impordi näopakk ZIP-failist …**
- **Kleebi pilt lõikelaualt (Ctrl+V)**
- **Muuda Blenderis:** Blender avaneb näo ja juustega. Kujunda ja salvesta Ctrl+S. Ära lisa ega kustuta punkte.
- **Muuda Blenderis:** Üle ei võetud – nägu jääb samaks: Objekt puudub või on ümber nimetatud; Tahke või punktide järjekorda muudeti. Nägu on vahepeal muutunud. Ava see Blenderis uuesti.
- **+1:** Sama soeng ka
- **Ei sobi soenguks:** See filter Assets all näitab neid nägusid; põhjuse nägemiseks klõpsake näol.
- Mõned pead on üles ehitatud teisiti kui ülejäänud. Kui peanahk ei sobi, soengut ei pakuta; filter nimetab põhjuse.
- **Seo soengute kogu:** Failid jäävad oma kohale; midagi ei kopeerita.
- **Eemalda peapael:** Kui programm valib soengu ise, peegeldab ta selle foto järgi ja jätab peapaela välja.
- **Ainult vuntsid:** Habet üle võttes saab võtta ka ainult vuntsid või ainult lõua- ja põsehabeme (ainult oma 3D-osadega habemetel).
- **Eelseaded (kaasas):** Kaasas olevad mallid sisaldavad ainult arve, mitte soengut. Kui originaal puudub, valitakse sinu kaustadest kõige sarnasem või mitte ühtegi, kui miski ei sobi. Esimene otsing võib võtta paar minutit.
- Juuksemudelis olevad silmaosad jäetakse vahetamisel välja. Näole jäävad tema enda silmad.
- **Enne ja pärast kõrvuti:** Soengute kogus saab soenguid sirvida nooleklahvidega.
- **Kadudeta salvestamine:** Tekstuuri salvestamisel arvutatakse uuesti ainult muudetud 4×4 plokid; ülejäänu jääb muutmata.
- Enne tekstuuri salvestamist näitab programm vormingut, eraldusvõimet, faili suurust ja muudetud ala osakaalu.
- Tekstuuristuudios näitavad UV-jooned, kus mudelid tekstuuril asuvad ja mitu kolmnurka on väljaspool.
- Kihistuudio jätab kihid iga näo ja tekstuuri kohta meelde ja näitab neid järgmisel korral uuesti; facepack jääb muutmata.
- **Terav kuva:** Kehtib alates järgmisest käivitusest. Windowsi 125 või 150 % skaleerimisel on tekst terav; pildid paistavad võrdluses väiksemad.
- Kui mitu ülesannet töötab korraga, näitab jalus igaüht eraldi; peatada saab nägude loomist.
- **Pärast lülita arvuti välja:** märkeruut peatamisnupu kõrval. Pärast loomist lülitub arvuti 60-sekundilise loenduse järel välja; „Ära lülita välja“ tühistab. Pärast peatamist jääb arvuti tööle. Igal käivitamisel on ruut märkimata.
- Pakktöötlus → **Kogu meeskond**
- **Mitu kausta:** Pärast esimest kausta küsib „Kogu meeskond“, kas lisada veel üks. Mitme kausta korral on alamkaustadeta kaust omaette meeskond kausta nimega.
- **Mitu nägu korraga:** Mitme näo ehitamisel tehakse kuni 4 korraga, kui mälu ja protsessor lubavad. Mitte valikuga „parim 8-st“, energiasäästuga ega projektides.
- **Klubi kaust:** Meeskonnaga nägu (sisestage meeskonna ID/nimi, „Kasuta“) ehitatakse kausta `väljund\<nimi>`, muidu otse väljundisse. Juba ehitatuid ei teisaldata.
- **Meeskonna pildid:** Pärast „Kogu meeskond“ on meeskonna kaustas `Screenshots` ühe pildiga iga mängija kohta ja `squad_overview.png` kõigiga (vajab tulemuse renderdamist).
- **Soengu valik:** Peakaitset ja juuksepaela enam automaatselt ei valita; rastapatse ja patse ainult siis, kui miski muu ei sobi või mängija enda peal on need olemas. Soengute aknas saad valida ükskõik millise.
- **Silmad:** Pea sobitamisel fotoga jäävad mõlemad silmad keskelt sama kaugele, samale kõrgusele ja sügavusele, et mängija mängus ei kõõrdaks. Tee varasemad näod uuesti.
- **Kvaliteediaruanne:** Jaotises „Eksport“ kontrollib „Kvaliteediaruanne“ valitud (muidu kõiki) nägusid: faile, tekstuure, mininägusid, erinevusi fotost, meeskondi ja ekspordi sihtkohta. Muutub ainult see, millele klõpsad.
- **Mis peab meeskonna kausta jääma?** „Terve meeskond“ käivitamisel valid, mis jääb kausta lisaks mängijate kaustadele ja „Screenshots“-ile. Kustutatakse ainult täiesti eduka loomise järel.
- „Kvaliteediaruanne“ kontrollib ka võrke ja silmi, märgib 3D-s silmad ja juuksed ning parandab silmad varukoopiaga. Enne eksporti näidatakse vigu uuesti.
- Habe teiselt doonorilt (ID, tühi = puudub) („Vali habe pildi järgi“) Vuntsid · Lõuahabe · Täishabe: „Otsi kõigist“. „Foto järgi“. Kogu habe / Ainult vuntsid / Ainult lõug ja põsed.
- Vastavus fotoga: 0–100 / 100.
- Paranda automaatselt (mitu min).
- **Koosseisu ülevaade:** Klõps näol avab redaktori. Tööd vajavad näod on eespool.
- **Lünkade otsija:** CSV-nimekiri nime või ID-ga, meeskonna ja soovi korral hinnanguga. ID puudumisel otsitakse nime Player.bin-ist. Topeltklõps avab pildiotsingu.
- **Loo näopakk:** ZIP sisaldab mängufaile, mininägusid, pilti, mängijate nimekirja ning juhendit saksa ja inglise keeles. Fotosid ei lisata.
- **Võta meeskonnad üle**
- **Veel fotosid:** Kaks kuni neli eestvaates fotot parandavad pea kuju. Kõigil peab olema sama mängija.
