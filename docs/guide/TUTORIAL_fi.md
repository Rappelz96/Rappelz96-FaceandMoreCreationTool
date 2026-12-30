# Rappelz96 FaceandMore CreationTool – Opas aloittelijoille

> Avustajan tekemä käännös, äidinkielisten tarkistamaton. Pohja: [TUTORIAL_en.md](TUTORIAL_en.md). Kuvattu versio: **0.69.0 (beta)**.

Ohjelma luo kasvoja PES 2021 / Football Life -peliin (Windows) valokuvista.

> **Tärkeää**: tarvitset **omat PES-kasvokansiosi** (kasvot ja kampaukset). Pelitiedostoja, `Player.bin`-tiedostoa tai valokuvia ei ole mukana. Ohjelma **ei koskaan koske pelikansioon**: valmiit kasvot kopioit itse. Tee ensin varmuuskopio.

## 1. Asennus
1. Lataa täysi Windows-paketti GitHubin **Releases**-osiosta ja pura **koko kansio** paikkaan, johon saat kirjoittaa (ei «Program Files»).
2. Käynnistä `Rappelz96-FaceandMoreCreationTool.exe` tai `Start_FaceForge.bat`. Pythonia ei tarvitse asentaa.
3. Käytä jokaiselle uudelle betalle **uutta kansiota**.

## 2. Ensimmäinen käynnistys
Avaa **Asetukset**; ohjattu toiminto opastaa: kasvokansiot, **tulostekansio**, `Player.bin` (valinnainen), kasvopaketit (mitä enemmän, sitä parempia ehdotuksia), suorituskyky (CPU/GPU), kieli ja teema (myös **Cyber Blue**). **Aloitussivu** näyttää viimeisimmät kasvot ja projektit, viimeiset viennit ja diagnoosin.

## 3. Kasvojen luominen valokuvasta
1. **Kuvat**-sivu: vedä kuvat luetteloon.
2. Kirjoita **pelaajan ID** (kansion nimi) ja nimi.
3. Hyvä kuva: edestä, tasainen valo, iso kasvo, suu kiinni. Profiilikuvat auttavat.
4. **Apuviivat** kuvan päällä: soikio, silmälinja, keskiakseli, kolmannekset; kallistus näytetään.
5. Käynnistä **Luo** tai **Luo kaikki**; eteneminen ja jäljellä oleva aika näkyvät. Ensimmäisen valmiin kasvon jälkeen jäljellä oleva aika tarkentuu; ohjelma muistaa keston kasvoa kohti.
6. Lopuksi **huomautusten** luettelo (suu auki, epävarma kampaus …) kertoo, mikä ei vielä vastaa kuvaa.
Kasvot ovat tulostekansiossa (yksi kansio per ID). **Lue tulostekansio …** tuo ne takaisin luetteloon.

## 4. Jälkikäsittely (editori)
Napsauta kasvoja hiiren oikealla → jälkikäsittely. **Väri**- ja **muoto**-liukusäätimet; **ennen/jälkeen**; arvot ovat **aina absoluuttisia alkuperäiseen nähden** (mikään ei kasaannu; kaikki nollassa = alkuperäinen). Uudelleenkäytettävät **profiilit**; **Käytä profiilia valintaan …** (oikea painike, useita kasvoja) etenemisellä, raportilla ja **Kumoa**-toiminnolla. Retusointisivellin, automaattinen läikkien korjaus, ihonsävyn tasaus. Tarkista **silmät** muotomuutosten jälkeen.

## 5. 3D-ikkuna
Vasen painike: kierrä; oikea: siirrä; rulla: zoomaus. Näkymät (edestä/vasen/oikea/ylhäältä) oikealla ylhäällä, työkalurivi alhaalla. Vertailuruutu näyttää tallennetun tilan. Osat erikseen (päänahka, hiukset, parta). **Sovita hiukset / parta**: pienet, rajatut säädöt (±5 mm, 95–105 %, ±5°). Veistosivellin: **Tallenna kopio**; alkuperäistä ei ylikirjoiteta.

## 6. Silmät
**Korkeus (X)**: positiivinen = **ylös**; **syvyys (Y)**: positiivinen = **taaksepäin** – *vahvistettu pelissä*. **Etäisyys (Z)**: vastakkainen kummallekin silmälle – *päätelty kuvista*. 0,005 askel näkyy jo selvästi; linkitä, peilaa, keskiarvo, kumoa/tee uudelleen (Ctrl+Z / Ctrl+Y), diagnoosi ja **3D-näkymä**-ikkuna viidellä näkymällä. Ennen tallennusta tehdään varmuuskopio `face.fpk`-tiedostosta.

## 7. Tekstuuristudio
Tekstuuriluettelo, pikkukuvakaista, kanavat RGBA/RGB/R/G/B/A raakoina (ilman tulkintaa), ennen/jälkeen-liukusäädin, **vie PNG** ja **tuo PNG kopioon** (vain sama koko; alkuperäinen pysyy koskemattomana). *Vahvistettu pelissä: tuotu tekstuuri näkyy.* Uudelleenkirjoitus lisää hieman pakkauskohinaa.

## 8. Minifacestudio
Miniface on pelaajan pieni kuva (kokoonpano, pelaajakortti). Valitse kuva, säädä zoomaus ja siirto ja tallenna `player_<ID>.dds` (256×256, DXT5); vanha tallentuu nimellä `.backup`. *Muoto, polku ja läpinäkyvyys vahvistettu pelissä.* Modissa: `common\render\symbol\player\<ID>.dds`.

## 9. Resurssit, projektit, joukkueet
**Resurssit**: selaa kasvoja ja kampauksia (haku, luokat, värisuodatin, suosikit). **Projektit**: tallennus versioilla, arkistot. **Määritä joukkue …**: ID:n ja nimen kirjoitat itse; viennissä voi syntyä kansio joukkuetta kohti.

## 10. Vienti
Kansio tai ZIP, asettelulla (A–D). Ennen jokaista vientiä **vientitarkistus** etsii rikkinäisiä kasvoja, puuttuvia tekstuureja, kaksoiskappale- tai virheellisiä ID:itä ja olemassa olevia kohteita: **virheet** pysäyttävät, **huomautukset** kysyvät; korvattu kohde säilyy `.backup`-kansiona. Sitten **sinä** kopioit kansion pelin modiin, esim. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, ja avaat pelaajanäkymän uudelleen.

## 11. Päivitykset
**Asetukset → Päivitykset**: hae, asenna verkosta tai ZIP-tiedostosta; varmuuskopio ennen asennusta, palautus mahdollinen. Tämä on beta: säilytä tärkeät kasvot erikseen.

## 12. Jos jokin menee pieleen
Kasvot ≠ kuva: lue huomautukset, parempi kuva, korjaa editorissa. Läikät: automaattinen korjaus/sivellin. Kampaus: toinen valinta Resursseissa. Silmät: pienet askeleet + 3D-näkymä. Vienti pysähtyi: käy tarkistuslista läpi. Pelissä ei muutu mikään: oikea modikansio? oikea ID? Avaa pelaajanäkymä uudelleen.

## 13. Mikä on vahvistettu pelissä (0.69.0, yhdet kasvot)
**Vahvistettu**: silmien akselit X ja Y, tekstuurituonti, miniface-tiedosto. **Testattu, ei vahvistettu pelissä**: loput. **Ei vielä**: hiusten peilaus.

## 14. Uutta versiossa 0.68

- **Hiusten vaihto:** Siirtää toisen kasvon hiukset (halutessasi myös parran) sinun kasvoillesi. Hiusten värin voi valita, myös vapaasti värinvalitsimella. „Ennen / jälkeen“ vaihtaa näkymää ja hyvät asetukset tallennetaan esiasetukseksi. Kun „Ota luovuttajan parta mukaan“ on pois, ei jää täysipartaakaan.
- **Tasaa iho:** 3D-työtilassa on painike „Tasaa iho …“. Se tasaa ihon sävyn, kiillon ja värin kulmissa ja silmäluomissa, näyttää esikatselun 3D-päässä ja kirjoittaa tuloksen kopioon.
- **Hiusten / parran automaattinen sovitus:** Painike „Sovita automaattisesti (1 klikkaus)“ asettaa liukusäätimet puolestasi. Kumoa Ctrl+Z.
- **Vertailunäkymä:** Valokuvan ja kasvot voi asettaa päällekkäin tai vierekkäin. Se näyttää myös ennen / jälkeen -tavalla, mitä muutos teki kasvoille.
- **Iho valokuvista:** Kiilto ja oranssit sävyt kulmissa ja silmäluomissa vaimennetaan luotaessa, ja väri sovitetaan muuhun ihoon.
- **Tarkistuksen tila:** Pelissä vahvistettu: ihon kiilto ja väri kulmissa ja silmäluomissa, hiusten vaihto täysipartaisena ja ilman. Vain testattu, ei nähty pelissä: Tasaa iho, automaattinen sovitus, vertailunäkymä, hiusten vaihdon esiasetukset.

## 15. Uutta versiossa 0.69

- **Sopivuus vertailunäkymässä:** yksi arvo näyttää, kuinka hyvin pää sopii kuvaan; erikseen luurakenne (poskipäät, otsa, leuka, nenänvarsi), kasvojen kolmannekset ja symmetria.
- **Paremmin sopivan pään haku:** ensin lähin ihonsävy, sitten muoto. ”Käytä peruspäänä” asettaa sen uusien kasvojen pohjaksi.
- **Kuva kasvoiksi:** viikset ja leukaparta tunnistetaan, iho saa hienot huokoset ja vaaleat kulmakarvat vahvistuvat. Kuvan partaväri koskee vain luovuttajia, joilla on oma partatekstuuri.
- **Tarkistuksen tila:** pelissä nähty: pään haku sopivalla ihonsävyllä. Vain testattu: huokoset, kulmakarvat, partaväri, uudet mittapisteet.

## 16. Uutta versiossa 0.69.1

- **Terävämpi 3D-näkymä:** kun lopetat kääntämisen, kuva piirretään taustalla uudelleen suurempana kahdessa vaiheessa. Asetukset → Suorituskyky: valitse „3D-näkymä“: Nopea, Tasapainoinen tai Paras laatu.
- **Näytönohjain:** `moderngl`-paketin kanssa näytönohjain auttaa piirtämään 3D-kuvan; muuten käytetään automaattisesti suoritinta. Tila „CPU“ tai „Virransäästö“ kytkee näytönohjaimen pois.
- **Kampausten esikatselu:** 3D-ikkunassa „Vaihda hiukset“ valitse luokka (Lyhyt, Keskipitkä, Pitkä, Paljon tilavuutta, Poninhäntä/nuttura, Raakaleikkaus, Kalju, Parta), katso esikatselut ja laita kampaus kasvoillesi. „Lisää kampauskansio …“ täyttää luokkia.
- **Latauksen eteneminen ja OK:** esikatselujen latauksen ja kampauksen laskennan aikana palkki ikkunassa ja 3D-sivun tilarivillä näyttää etenemisen. „OK“ kirjoittaa valitun kampauksen kopioon ja sulkee ikkunan; alkuperäinen ei muutu.
- **Joukkue kasvoeditorissa:** „Perusta“-kortissa kirjoita joukkueen tunnus ja nimi ja napsauta „Ota käyttöön“ – koskee valittuja kasvoja. „Etsi pelaaja“ -ikkunassa joukkue on pelaajan tunnuksen vieressä; kaksoisnapsautus „Joukkue“-sarakkeessa avaa „Anna joukkue“.
- **Komennot ja ohje 3D-ikkunassa:** „Ohje ja komennot“ -painike näkyy aina. Kirjoita esim. „lämpimämpi iho“, „isommat korvat“, „leveämpi suu“, „silmät lähemmäs“, „sovita iho“ tai „vaihda hiukset“. „Sovita automaattisesti“ toimii yhdellä napsautuksella ilman valintaakin.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Sovita ihonsävy valokuvaan** / **Pehmennä kulmakarvoja** (oletuksena päällä): rakentamisen jälkeen ihon sävy mitataan kuvaa vasten ja säädetään, ja liian tummia kulmia pehmennetään.
- **Tasoita ihoa** / **Tasoita silmänympäryksiä** (oletuksena pois): kontrastikkaille kuville; tasoittaa ihon läiskiä ja tummia silmänalusia.
- **Parta, hiukset, valo:** kasvot saavat kampauksen luovuttajan täysparran vain, jos kuvassa itsessään on sellainen; viikset ja leukaparta tulevat kuvasta. Pitkiä vaaleita hiuksia ei enää tummenneta. Ihon tasoitus säilyttää kuvan valon ja varjot.
- **Valitse paras 8 kampauksesta (kestää kauemmin):** Automaattisella kampauksella työkalu rakentaa 8 vaihtoehtoa (noin 4 minuuttia kasvoja kohti) ja pitää parhaan.
- **Vertaa vaihtoehtoja** – kasvoeditorissa: näyttää kaikki vaihtoehdot ja huomautukset siitä, mikä poikkeaa kuvasta. ”Käytä tätä” rakentaa kasvot uudelleen sillä kampauksella.

## 18. Uutta versiossa 0.71

- Automaattisesti: peruspään otsaan maalatut hiussuortuvat poistetaan. Vaalea blondi mitataan hiusten vaaleasta osasta.
- **Tarkista laatu** (Face Editor): näyttää, ovatko tiedostot täydelliset, mikä poikkeaa kuvasta ja mitä voit tehdä. Se ei vahvista ulkonäköä pelissä.
- Versioikkuna näyttää ensin kuvasi vertailua varten.

## 19. Uutta versiossa 0.72

- Kampauksen valinta: luovuttajat, joilla on riippuvia lettejä tai suortuvia, jätetään pois, jos kuvassasi niitä ei ole.

## 20. Uutta versiossa 0.73

- Näytönohjaimella 3D-näkymä on paljon nopeampi ja pysyy terävänä käännettäessä. Ilman sitä se toimii kuten ennen.

## 21. Uutta versiossa 0.74

- Päivityksen jälkeen ikkuna näyttää uudistukset (englanniksi); sen saa uudelleen ohjeesta (F1). Siellä painike kopioi järjestelmätiedot vikailmoitusta varten.

## 22. Uutta versiossa 0.75

- Sivulla ”Vienti” peliin asentaa nyt vain painike ”Asenna peliin”: se varmuuskopioi korvatut tiedostot, osaa perua ja tarjoutuu lisäämään puuttuvan rivin sider.ini-tiedostoon.
- Kahteen kertaan olleet painikkeet on poistettu: käytä sivupalkkia, yläpalkkia ja F1-näppäintä.
- Päivityksiä haetaan enintään 12 tunnin välein; uusi versio näkyy painikkeena oikeassa alakulmassa.
- Matalissa ikkunoissa asettelu on tiiviimpi, jotta vieritystä tarvitaan vähemmän.

## 23. Uutta versiossa 0.76

- Kasvopakettien ikkuna näyttää heti tallennetun luettelon ja tarkistaa muutokset paljon nopeammin. ”Hae uudet paketit nyt” tarkistaa uudelleen pyydettäessä.

## 24. Uutta versiossa 0.77

- Asetuksissa on nyt ”Suorituskykyprofiili”. Automaattinen valinta seuraa tietokonettasi; jos muutat 3D-näkymää tai välimuistia itse, arvosi säilyvät. Valmiit kasvot ovat samat kaikilla profiileilla.

## 25. Uutta versiossa 0.78

- Pienillä tai skaalatuilla näytöillä ikkunat ja 3D-työkalut mahtuvat nyt: painikkeet siirtyvät toiselle riville ja korkeita sarakkeita voi vierittää.

## 26. Uutta versiossa 0.79

- Toiminnon jälkeen tilarivi näyttää, onnistuiko se vai epäonnistuiko, ja prosentin, kun jotain lasketaan. Peliin asennuksessa on edistymispalkki.

## 27. Uutta versiossa 0.80

- Valintaikkunat ja työkaluikkunat avautuvat siihen, mihin jätit ne; kokoa muutettavat säilyttävät myös kokonsa.

## 28. Uutta versiossa 0.81

- ”Face 1 napsautuksella” (aloitussivu ja valokuvapalkki): valitse kuvat ja saat valmiit kasvot. Peliin ei asenneta mitään.
- Liian tummat tai lämminsävyiset kuvat ja kovat varjot kasvojen toisella puolella tasoitetaan ennen värien lukemista; kuvatiedosto ei muutu.

## 29. Uutta versiossa 0.82

- 3D-työtilassa on ”Hair Studio” -välilehti: valitse kampaus kasvokirjastosta, säädä väri, paikka ja koko, tallenna malliksi ja kirjoita ”Kirjoita kopioon” -painikkeella. Ilman näytönohjainta pää pyörii nyt paljon sulavammin.

## 30. Uutta versiossa 0.83

- FLAME-valinnalla kuvassa näkyvä hymy tai avoin suu poistetaan osittain pään muodosta.

## 31. Uutta versiossa 0.84

- Pelaajat tunnistetaan tiedostonimestä paremmin. Tilasarake näyttää epävarmat ja moniselitteiset osumat; kaksoisnapsauta valitaksesi pelaajan, ja ohjelma muistaa sen. Valinnalla „Oma kampaus facepackista“ käytetään pelaajan kasvojen kampausta, jos se kelpaa. Se voi olla vanhempi kuin kuvasi.

## 32. Uutta versiossa 0.85

- Eräajo: alikansiot ovat joukkueita. Esikatselu näyttää, mitä luodaan; voit asettaa joukkueet, jättää kuvia pois ja valita pelaajat. Kasvot menevät kansioon tuloste/joukkue/ID; olemassa olevat ohitetaan. 3D: ”Kamera”-välilehdellä on liukusäätimet ja näppäinluettelo.
- ”Kamera”-välilehdellä: käännä valoa vapaasti (materiaalinäkymä), näytä kuva kulmassa tai aseta se puoliläpinäkyvänä pään päälle näkymässä ”Edestä”.

## 33. Uutta versiossa 0.86

- Erän esikatselu näyttää jokaisen kuvan tarkistuksen, ja erän jälkeen näytetään raportti (tallennetaan myös tekstitiedostona). ”Kamera”-välilehdellä voit valita sivukuvan sivunäkymään ja kohdistaa sen neljällä liukusäätimellä.

## 34. Uutta versiossa 0.87

- Liigakansiot: liiga/joukkue/kuva. Esikatselussa voit vaihtaa kuvan ja raportista luoda epäonnistuneet uudelleen. 3D:ssä ”Ennen | Jälkeen” näyttää molemmat tilat, ja sivukuvaa voi vetää hiirellä.

## 35. Uutta versiossa 0.87.1

- Kuvantarkistuksen syyt näkyvät omalla kielelläsi. Valolista näyttää ”Oma valo”, ”Toinen kuva” -valinta muistetaan kasvojen yhteydessä ja näppäinluettelo erottaa kierron ja kallistuksen.

## 36. Uutta versiossa 0.88

- **Teema:** Grafiitti (tumma premium).
- **3D Workspace:** Suuri näkymä (F), Kasvoihin (G).
- **Kuvatyökalut:** Peilaa, Suorista, Rajaa (vedä kehys), Kirkkaus, Kontrasti, Terävyys; Korjaa silmät ja suu. Tallennetaan kopio; alkuperäinen ei muutu.
- **Tauko:** Tauolla. ”Jatka” rakentaa seuraavat kasvot.
- **Tarkista minifacet:** Ilman minifacea; Sama kuva usealla pelaajalla.
- **Vertaa kasvoja:** Valitse kahdet–neljät kasvot.
- **Resurssit:** Hiiren oikea: suosikki. Käytä vetämällä ruutu esikatseluun tai ”Face Editoriin”.

## 37. Uutta versiossa 0.89

- **Hair Studio:** Uudet kampausluokat: Crew Cut, French Crop, Textured Crop, Keskijakaus, Sivujakaus, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kihara, Laineikas.
- Määritä: napsauta kampausta ja valitse kohdasta ”Oma luokka”. Uudet luokat ovat tyhjiä, kunnes määrität ne; yksi kampausta kohti. Ne toimivat myös resurssiselaimessa ja hiusten vaihdossa.
- Lyhyt, puolipitkä ja pitkä määräytyvät nyt hiusten pituuden mukaan; partaa ei lasketa. Lue kirjasto kerran uudelleen resurssiselaimessa.
- ”Siili” löytää taas kampauksia, myös rakennettaessa kuvista.
- **Kampauskirjasto:** Luokat vasemmalla, kampaukset neutraalissa päässä, näkymä edestä tai takaa, kolme kokoa. Yksi napsautus näyttää kampauksen kasvoillasi; vasta kopioon kirjoitetaan.
- Hiusten vaihto: joihinkin pitkätukkaisiin päihin ei lyhyen kampauksen jälkeen enää jää läikkää niskaan.
- Monet kampaukset on nyt valmiiksi lajiteltu tyylin mukaan (kuvista arvioitu ehdotus). Oma valintasi voittaa aina.
- Tyhjiä luokkia ei enää näytetä.
- Pakettien taustatarkistus ei enää hyppää sivulle 1, jos mikään ei ole muuttunut.
- Kirjaston luku näkyy nyt myös pääikkunan alarivillä.
- Kysymysmerkki kuvan alla tyyliluokassa tarkoittaa, että tyyli on vain ehdotus.
- Hiuseditori Hair Studiossa: suodattaa olemassa olevia kampauksia pituuden, rakenteen, tuuheuden, jakauksen ja sivujen mukaan.

## 38. Uutta versiossa 0.90

- **⚡ Face 1 napsautuksella …** ◀
- **Face Editor:** Lisää kuvia ▾ · Muokkaa kuvaa ▾
- **Pääikkuna:** Automaattinen (näyttö) ⛶
- **Kuva vieressä** → 3D Workspace
- **Rypyt / ikä**, myös kohokuviona (tarkista pelissä) → Tasaa iho
- **Pipetti: ihonsävy kuvasta …** → Tasaa iho
- **Peilaa kampaus** → Kampauskirjasto
- **Poista esikatselut** → Suorituskyky ja laitteisto
- **Tuo kasvopaketti ZIP-tiedostosta …**
- **Liitä kuva leikepöydältä (Ctrl+V)**
- **Muokkaa Blenderissä:** Blender avautuu kasvoineen ja hiuksineen. Muotoile ja tallenna Ctrl+S. Älä lisää tai poista pisteitä.
- **Muokkaa Blenderissä:** Ei siirretty – kasvot pysyvät ennallaan: Objekti puuttuu tai on nimetty uudelleen; Pintoja tai pisteiden järjestystä on muutettu. Kasvot ovat sillä välin muuttuneet. Avaa ne uudelleen Blenderissä.
- **+1:** Sama kampaus myös
- **Ei kelpaa kampaukseksi:** Tämä Assets-näkymän suodatin näyttää nämä kasvot; napsauta yhtä nähdäksesi syyn.
- Jotkin päät on rakennettu toisin kuin muut. Jos päänahka ei sovi, kampausta ei tarjota; suodatin kertoo syyn.
- **Liitä kampauskirjasto:** Tiedostot pysyvät paikoillaan; mitään ei kopioida.
- **Poista otsapanta:** Kun ohjelma valitsee kampauksen itse, se peilaa sen kuvan mukaiseksi ja jättää otsapannan pois.
- **Vain viikset:** Partaa siirrettäessä voit ottaa myös vain viikset tai vain leuka- ja poskiparran (vain parroissa, joilla on omat 3D-osat).
- **Esiasetukset (mukana):** Mukana tulevat mallit sisältävät vain lukuja, eivät kampausta. Jos alkuperäinen puuttuu, valitaan kansioistasi samankaltaisin, tai ei mitään, jos mikään ei sovi. Ensimmäinen haku voi kestää muutaman minuutin.
- Hiusmallissa olevat silmäosat jätetään vaihdossa pois. Kasvojen omat silmät säilyvät.
- **Ennen ja jälkeen vierekkäin:** Kampauskirjastossa nuolinäppäimillä selataan kampauksia.
- **Häviötön tallennus:** Tekstuuria tallennettaessa lasketaan uudelleen vain muuttuneet 4×4-lohkot; muu pysyy ennallaan.
- Ennen tekstuurin tallennusta ohjelma näyttää muodon, tarkkuuden, tiedostokoon ja muuttuneen alueen osuuden.
- Tekstuuristudiossa UV-viivat näyttävät, missä mallit ovat tekstuurilla ja montako kolmiota on sen ulkopuolella.
- Tasostudio muistaa tasot kasvoittain ja tekstuureittain ja näyttää ne ensi kerralla uudelleen; facepack pysyy ennallaan.
- **Terävä näyttö:** Voimaan seuraavasta käynnistyksestä. Windowsin 125 tai 150 %:n skaalauksella teksti on terävä; kuvat näyttävät suhteessa pienemmiltä.
- Kun useita tehtäviä on käynnissä, alatunniste näyttää jokaisen erikseen; kasvojen rakentamisen voi pysäyttää.
- **Sammuta lopuksi:** valintaruutu pysäytyspainikkeen vieressä. Luonnin jälkeen tietokone sammuu 60 sekunnin laskennan jälkeen; ”Älä sammuta” peruu. Pysäytyksen jälkeen kone jää päälle. Ruutu on tyhjä jokaisella käynnistyksellä.
- Erätila → **Koko joukkue**
- **Useita kansioita:** Ensimmäisen kansion jälkeen ”Koko joukkue” kysyy, lisätäänkö vielä toinen. Kun kansioita on useita, alikansioton kansio on oma joukkueensa, jonka nimi on kansion nimi.
- **Useita kasvoja kerralla:** Kun rakennetaan useita kasvoja, jopa 4 valmistuu samanaikaisesti, jos muisti ja suoritin riittävät. Ei toiminnossa ”paras 8:sta”, virransäästössä eikä projekteissa.
- **Seuran kansio:** Kasvot, joilla on joukkue (anna joukkueen ID/nimi, ”Käytä”), rakennetaan kansioon `tuloste\<nimi>`, muuten suoraan tulostekansioon. Jo rakennettuja ei siirretä.
- **Joukkueen kuvat:** ”Koko joukkue” jälkeen joukkueen kansiossa on `Screenshots`, jossa kuva jokaisesta pelaajasta ja `squad_overview.png` kaikista (vaatii tuloksen renderöinnin).
- **Kampauksen valinta:** Päänsuojia ja hiuspantoja ei enää valita automaattisesti; rastat ja letit vain, jos mikään muu ei sovi tai pelaajan omassa päässä on ne. Kampausikkunassa voit valita minkä tahansa.
- **Silmät:** Kun pää sovitetaan kuvaan, molemmat silmät pysyvät yhtä kaukana keskeltä, samalla korkeudella ja syvyydellä, jottei pelaaja näytä kierosilmäiseltä pelissä. Luo aiemmat kasvot uudelleen.
- **Laaturaportti:** ”Vienti”-sivulla ”Laaturaportti” tarkistaa valitut (muuten kaikki) kasvot: tiedostot, tekstuurit, minikuvat, erot kuvaan, joukkueet ja vientikohteen. Vain napsauttamasi muuttuu.
- **Mitä joukkueen kansioon jää?** Kun käynnistät ”Koko joukkueen”, valitset, mitä kansioon jää pelaajakansioiden ja ”Screenshots”-kansion lisäksi. Poisto tehdään vain täysin onnistuneen luonnin jälkeen.
- ”Laaturaportti” tarkistaa myös verkot ja silmät, ympyröi silmät ja hiukset 3D:ssä ja korjaa silmät varmuuskopiolla. Virheet näytetään uudelleen ennen vientiä.
- Parta toiselta luovuttajalta (ID, tyhjä = ei) („Valitse parta kuvasta“) Viikset · Leukaparta · Täysparta: „Hae kaikista“. „Kuvaan sopivat“. Koko parta / Vain viikset / Vain leuka ja posket.
- Vastaavuus kuvaan: 0–100 / 100.
- Paranna automaattisesti (useita min).
- **Joukkueen yleiskuva:** Napsauta kasvoja avataksesi editorin. Työtä vaativat ovat ensin.
- **Puuttuvien haku:** CSV-luettelo, jossa nimi tai ID, joukkue ja halutessa arvio. Ilman ID:tä nimi haetaan Player.binistä. Kaksoisnapsautus avaa kuvahaun.
- **Luo kasvopaketti:** ZIP sisältää pelitiedostot, minikasvot, kuvan, pelaajaluettelon ja ohjeet saksaksi ja englanniksi. Valokuvia ei ole mukana.
- **Ota joukkueet käyttöön**
- **Lisää kuvia:** Kahdesta neljään etukuvaa parantaa pään muotoa. Kaikissa on oltava sama pelaaja.
