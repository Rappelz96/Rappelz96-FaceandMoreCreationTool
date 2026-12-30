# Rappelz96 FaceandMore CreationTool – Pamācība iesācējiem

> Tulkojumu veicis asistents, dzimtās valodas pārstāvji to nav pārbaudījuši. Paraugs: [TUTORIAL_en.md](TUTORIAL_en.md). Aprakstītā versija: **0.69.0 (beta)**.

Programma no fotoattēliem veido sejas spēlei PES 2021 / Football Life (Windows).

> **Svarīgi**: nepieciešamas **jūsu pašu PES seju mapes** (sejas un frizūras). Spēles faili, `Player.bin` un fotoattēli nav iekļauti. Programma **nekad neskar spēles mapi**: gatavās sejas kopējat paši. Vispirms izveidojiet rezerves kopiju.

## 1. Instalēšana
1. Lejupielādējiet pilno Windows pakotni sadaļā **Releases** vietnē GitHub un izpakojiet **visu mapi** vietā, kur drīkstat rakstīt (ne «Program Files»).
2. Palaidiet `Rappelz96-FaceandMoreCreationTool.exe` vai `Start_FaceForge.bat`. Python instalēt nav jāvajag.
3. Katrai jaunai beta versijai izmantojiet **jaunu mapi**.

## 2. Pirmā palaišana
Atveriet **Iestatījumi**; vednis vada soli pa solim: seju mapes, **izvades mape**, `Player.bin` (neobligāti), seju pakotnes (jo vairāk, jo labāki ieteikumi), veiktspēja (CPU/GPU), valoda un motīvs (arī **Cyber Blue**). **Sākumlapa** rāda pēdējās sejas un projektus, pēdējos eksportus un diagnostiku.

## 3. Sejas izveide no fotoattēla
1. Lapa **Foto**: velciet fotoattēlus uz sarakstu.
2. Ievadiet **spēlētāja ID** (mapes nosaukums) un vārdu.
3. Labs foto: no priekšpuses, vienmērīgs apgaismojums, liela seja, aizvērta mute. Palīdz arī profila foto.
4. **Palīglīnijas** virs foto: ovāls, acu līnija, centrālā ass, trešdaļas; tiek rādīta slīpums.
5. Palaidiet **Izveidot** vai **Izveidot visu**; redzams progress un atlikušais laiks. Pēc pirmās pabeigtās sejas atlikušais laiks kļūst precīzāks; programma atceras vienas sejas ilgumu.
6. Beigās **piezīmju** saraksts (atvērta mute, nedroša frizūra …) parāda, kas vēl neatbilst foto.
Sejas atrodas izvades mapē (viena mape uz ID). **Nolasīt izvades mapi …** tās atgriež sarakstā.

## 4. Pēcapstrāde (redaktors)
Ar peles labo pogu uz sejas → pēcapstrāde. **Krāsas** un **formas** slīdņi; **pirms/pēc**; vērtības **vienmēr ir absolūtas attiecībā pret oriģinālu** (nekas nesummējas; viss uz nulli = oriģināls). Atkārtoti lietojami **profili**; **Lietot profilu atlasītajam …** (labā poga, vairākas sejas) ar progresu, atskaiti un **Atsaukt**. Retušēšanas ota, automātiska plankumu labošana, ādas toņa izlīdzināšana. Pēc formas maiņas pārbaudiet **acis**.

## 5. 3D logs
Kreisā poga: griezt; labā: pārvietot; ritenis: tālummaiņa. Skati (no priekšas/pa kreisi/pa labi/no augšas) augšā labajā pusē, rīkjosla apakšā. Salīdzināšanas lodziņš rāda saglabāto stāvokli. Daļas atsevišķi (galvas āda, mati, bārda). **Pielāgot matus / bārdu**: nelielas ierobežotas korekcijas (±5 mm, 95–105 %, ±5°). Skulptēšanas ota: **Saglabāt kopiju**; oriģināls netiek pārrakstīts.

## 6. Acis
**Augstums (X)**: pozitīvs = **uz augšu**; **dziļums (Y)**: pozitīvs = **atpakaļ** – *apstiprināts spēlē*. **Attālums (Z)**: pretēji katrai acij – *secināts no attēliem*. Solis 0,005 jau ir labi redzams; saistīt, spoguļot, vidējais, atsaukt/atkārtot (Ctrl+Z / Ctrl+Y), diagnostika un **3D skata** logs ar pieciem skatiem. Pirms saglabāšanas tiek izveidota `face.fpk` rezerves kopija.

## 7. Tekstūru studija
Tekstūru saraksts, sīktēlu josla, kanāli RGBA/RGB/R/G/B/A neapstrādāti (bez interpretācijas), pirms/pēc slīdnis, **eksportēt PNG** un **importēt PNG kopijā** (tikai tāds pats izmērs; oriģināls paliek neskarts). *Apstiprināts spēlē: importētā tekstūra parādās.* Pārrakstīšana pievieno vieglu saspiešanas troksni.

## 8. Miniface studija
Miniface ir spēlētāja mazais attēls (sastāvs, spēlētāja kartīte). Izvēlieties foto, iestatiet tālummaiņu un nobīdi un saglabājiet `player_<ID>.dds` (256×256, DXT5); vecais kļūst par `.backup`. *Formāts, ceļš un caurspīdīgums apstiprināti spēlē.* Modā: `common\render\symbol\player\<ID>.dds`.

## 9. Resursi, projekti, komandas
**Resursi**: seju un frizūru pārlūkošana (meklēšana, kategorijas, krāsu filtrs, izlase). **Projekti**: saglabāšana ar versijām, arhīvi. **Piešķirt komandu …**: ID un nosaukumu ievadāt paši; eksportējot var rasties mape uz komandu.

## 10. Eksports
Mape vai ZIP, ar izkārtojumu (A–D). Pirms katra eksporta **pārbaude** meklē bojātas sejas, trūkstošas tekstūras, dublētus vai nederīgus ID un esošus mērķus: **kļūdas** aptur, **piezīmes** jautā; aizstātais mērķis paliek kā `.backup` mape. Pēc tam **jūs** nokopējat mapi spēles modā, piem., `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, un no jauna atverat spēlētāja ekrānu.

## 11. Atjauninājumi
**Iestatījumi → Atjauninājumi**: meklēt, instalēt no tīmekļa vai no ZIP; rezerves kopija pirms instalēšanas, iespējama atjaunošana. Šī ir beta versija: svarīgās sejas glabājiet atsevišķi.

## 12. Ja kaut kas nedarbojas
Seja ≠ foto: izlasiet piezīmes, labāks foto, labojiet redaktorā. Plankumi: automātiska labošana/ota. Frizūra: cita izvēle Resursos. Acis: mazi soļi + 3D skats. Eksports apstājies: atrisiniet pārbaudes sarakstu. Spēlē nekas nemainās: pareiza moda mape? pareizs ID? Atveriet spēlētāja ekrānu vēlreiz.

## 13. Kas pārbaudīts spēlē (0.69.0, viena seja)
**Apstiprināts**: acu asis X un Y, tekstūru imports, miniface fails. **Pārbaudīts, spēlē neapstiprināts**: pārējais. **Vēl nē**: matu spoguļošana.

## 14. Jaunumi versijā 0.68

- **Matu maiņa:** Pārnes citas sejas matus (un, ja vēlies, bārdu) uz tavu seju. Matu krāsu var izvēlēties, arī brīvi ar krāsu atlasītāju. „Pirms / pēc“ pārslēdz skatu, bet labos iestatījumus saglabā kā sagatavi. Ja „Ņemt donora bārdu“ ir izslēgts, nepaliek arī pilna bārda.
- **Saskaņot ādu:** 3D darba vidē ir poga „Saskaņot ādu …“. Tā izlīdzina ādas toni, spīdumu un krāsu uz uzacīm un plakstiņiem, parāda priekšskatījumu uz 3D galvas un ieraksta rezultātu kopijā.
- **Matu / bārdas automātiska pielāgošana:** Poga „Pielāgot automātiski (1 klikšķis)“ iestata slīdņus tavā vietā. Atcelt ar Ctrl+Z.
- **Salīdzināšanas skats:** Fotogrāfiju un seju var novietot vienu virs otras vai blakus. Tas arī parāda kā „pirms / pēc“, ko izmaiņa ir izdarījusi sejai.
- **Āda no fotogrāfijām:** Spīdums un oranži toņi uz uzacīm un plakstiņiem veidošanas laikā tiek mīkstināti, un krāsa tiek saskaņota ar pārējo ādu.
- **Pārbaudes stāvoklis:** Spēlē apstiprināts: ādas spīdums un krāsa uz uzacīm un plakstiņiem, matu maiņa ar pilnu bārdu un bez tās. Tikai pārbaudīts, spēlē neredzēts: Saskaņot ādu, automātiskā pielāgošana, salīdzināšanas skats, matu maiņas sagataves.

## 15. Jaunumi versijā 0.69

- **Atbilstība salīdzināšanas skatā:** viena vērtība rāda, cik labi galva der fotogrāfijai; atsevišķi kaulu struktūra (vaigu kauli, piere, zods, deguna mugura), sejas trešdaļas un simetrija.
- **Labāk piemērotas galvas meklēšana:** vispirms tuvākais ādas tonis, tad forma. „Izmantot kā bāzes galvu“ iestata to jaunu seju pamatam.
- **Foto uz seju:** tiek atpazīti ūsas un zoda bārdiņa, āda iegūst smalkas poras, bālie uzacis kļūst stiprākas. Bārdas krāsa no foto attiecas tikai uz donoriem ar savu bārdas tekstūru.
- **Pārbaudes stāvoklis:** spēlē redzēts: galvas meklēšana ar piemērotu ādas toni. Tikai pārbaudīts: poras, uzacis, bārdas krāsa, jauni mērpunkti.

## 16. Jaunumi versijā 0.69.1

- **Skaidrāks 3D skats:** kad pārtrauc griezt, attēls fonā divos posmos tiek uzzīmēts lielāks. Iestatījumi → Veiktspēja: izvēlies „3D skats“: Ātrs, Sabalansēts vai Augstākā kvalitāte.
- **Grafiskā karte:** ar pakotni `moderngl` grafiskā karte palīdz zīmēt 3D attēlu; citādi automātiski tiek izmantots procesors. Režīms „CPU“ vai „Enerģijas taupīšana“ izslēdz grafisko karti.
- **Frizūru priekšskatījums:** 3D logā „Mainīt matus“ izvēlies kategoriju (Īsi, Vidēji, Gari, Liels apjoms, Zirgaste/mezgls, Īsi apcirpti, Bez matiem, Bārda), apskati priekšskatījumus un uzliec frizūru uz sejas. „Pievienot frizūru mapi …“ aizpilda kategorijas.
- **Progress un OK:** kamēr tiek ielādēti priekšskatījumi un aprēķināta frizūra, josla logā un 3D lapas statusa joslā rāda progresu. „OK“ ieraksta izvēlēto frizūru kopijā un aizver logu; oriģināls nemainās.
- **Komanda seju redaktorā:** kartītē „Pamats“ ieraksti komandas ID un nosaukumu un noklikšķini „Pārņemt“ – attiecas uz atzīmētajām sejām. Logā „Meklēt spēlētāju“ komanda ir blakus spēlētāja ID; dubultklikšķis uz kolonnas „Komanda“ atver „Piešķirt komandu“.
- **Komandas un palīdzība 3D logā:** poga „Palīdzība un komandas“ vienmēr ir redzama. Ieraksti, piemēram, „siltāka āda“, „lielākas ausis“, „platāka mute“, „acis tuvāk“, „saskaņot ādu“ vai „mainīt matus“. „Pielāgot automātiski“ darbojas ar vienu klikšķi arī bez atlases.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Pielāgot ādas toni fotogrāfijai** / **Mīkstināt uzacis** (pēc noklusējuma ieslēgts): pēc izveides ādas tonis tiek izmērīts pēc foto un pielāgots, pārāk tumšas uzacis tiek mīkstinātas.
- **Izlīdzināt ādu** / **Izlīdzināt acu apvidu** (pēc noklusējuma izslēgts): kontrastainiem foto; nogludina ādas plankumus un tumšos lokus zem acīm.
- **Bārda, mati, gaisma:** seja saņem donora pilno bārdu tikai tad, ja tā redzama pašā foto; ūsas un zoda bārdiņa nāk no foto. Gari gaiši mati vairs netiek aptumšoti. Izlīdzinot ādu, saglabājas foto gaisma un ēnas.
- **Izvēlēties labāko no 8 frizūrām (aizņem ilgāk):** Ar automātisku frizūru rīks izveido 8 variantus (apmēram 4 minūtes vienai sejai) un patur labāko.
- **Salīdzināt variantus** – sejas redaktorā: parāda visus variantus ar piezīmēm, kas atšķiras no foto. “Izmantot šo” izveido seju no jauna ar šo frizūru.

## 18. Jaunumi versijā 0.71

- Automātiski: uz pamata galvas pieres uzzīmētās matu šķipsnas tiek noņemtas. Gaišu blondu krāsu mēra matu gaišajā daļā.
- **Pārbaudīt kvalitāti** (Face Editor): parāda, vai faili ir pilnīgi, kas atšķiras no foto un ko varat darīt. Tas neapstiprina izskatu spēlē.
- Variantu logā vispirms redzams jūsu foto salīdzināšanai.

## 19. Jaunumi versijā 0.72

- Frizūras izvēle: donori ar nokarenām bizēm vai šķipsnām tiek izlaisti, ja jūsu foto to nav.

## 20. Jaunumi versijā 0.73

- Ar grafikas karti 3D skats ir daudz ātrāks un griežot paliek ass. Bez tās tas darbojas kā līdz šim.

## 21. Jaunumi versijā 0.74

- Pēc atjaunināšanas logs parāda jaunumus (angļu valodā); to var atkal atvērt no palīdzības (F1). Tur poga nokopē sistēmas datus kļūdu ziņojumiem.

## 22. Jaunumi versijā 0.75

- Lapā „Eksports“ spēlē tagad instalē tikai poga „Instalēt spēlē“: tā saglabā aizstātos failus, ļauj atsaukt un piedāvā ierakstīt trūkstošo rindu failā sider.ini.
- Dubultās pogas ir noņemtas: izmantojiet sānjoslu, galveni un F1.
- Atjauninājumi tiek meklēti ne biežāk kā reizi 12 stundās; jauna versija parādās kā poga apakšā pa labi.
- Zemos logos izkārtojums ir blīvāks, lai mazāk būtu jāritina.

## 23. Jaunumi versijā 0.76

- Seju paku logs uzreiz parāda saglabāto sarakstu un daudz ātrāk meklē izmaiņas. „Meklēt jaunas pakas tagad“ pēc pieprasījuma pārbauda vēlreiz.

## 24. Jaunumi versijā 0.77

- Iestatījumos tagad ir „Veiktspējas profils“. Automātiskā izvēle pielāgojas jūsu datoram; ja paši maināt 3D skatu vai kešatmiņu, jūsu vērtības saglabājas. Izveidotās sejas visos profilos ir vienādas.

## 25. Jaunumi versijā 0.78

- Mazos vai palielinātos ekrānos logi un 3D rīki tagad ietilpst: pogas pārceļas uz otru rindu, un augstas kolonnas var ritināt.

## 26. Jaunumi versijā 0.79

- Pēc darbības statusa josla parāda, vai tā pabeigta vai neizdevās, un procentus, ja ir ko skaitīt. Instalējot spēlē, redzama norises josla.

## 27. Jaunumi versijā 0.80

- Dialogi un rīku logi atveras tur, kur tos atstājāt; maināma izmēra logi saglabā arī izmēru.

## 28. Jaunumi versijā 0.81

- „Face ar 1 klikšķi” (sākumlapa un fotoattēlu josla): izvēlies fotoattēlus un saņem gatavas sejas. Spēlē nekas netiek instalēts.
- Pārāk tumši vai silta toņa fotoattēli un asas ēnas vienā sejas pusē tiek izlīdzināti pirms krāsu nolasīšanas; fotoattēla fails netiek mainīts.

## 29. Jaunumi versijā 0.82

- 3D darbvietā ir cilne „Hair Studio”: izvēlieties frizūru no seju bibliotēkas, iestatiet krāsu, pozīciju un izmēru, saglabājiet kā veidni un ierakstiet ar „Ierakstīt kopijā”. Bez grafikas kartes galva tagad griežas daudz vienmērīgāk.

## 30. Jaunumi versijā 0.83

- Ar FLAME opciju smaids vai atvērta mute fotoattēlā daļēji tiek izņemta no galvas formas.

## 31. Jaunumi 0.84 versijā

- Spēlētāji tiek labāk atpazīti pēc faila nosaukuma. Statusa kolonna rāda nedrošas un neviennozīmīgas atbilstības; ar dubultklikšķi izvēlieties spēlētāju, programma to atcerēsies. Ar „Paša frizūra no facepack“ tiek izmantota šī spēlētāja sejas frizūra, ja tā ir derīga. Tā var būt vecāka par jūsu foto.

## 32. Jaunumi 0.85 versijā

- Pakešu režīms: apakšmapes ir komandas. Priekšskatījums rāda, kas tiks veidots; varat iestatīt komandas, izslēgt foto un izvēlēties spēlētājus. Sejas nonāk izvade/komanda/ID; esošās tiek izlaistas. 3D: cilnē „Kamera“ ir slīdņi un taustiņu saraksts.
- Cilnē „Kamera“: brīvi grieziet gaismu (materiāla priekšskatījums), rādiet foto stūrī vai skatā „Priekšpuse“ uzlieciet to puscaurspīdīgi virs galvas.

## 33. Jaunumi 0.86 versijā

- Pakešu priekšskatījums rāda katra foto pārbaudi, un pēc paketes parādās atskaite (saglabāta arī teksta failā). Cilnē „Kamera“ sānskatam var izvēlēties sānu foto un salāgot to ar četriem slīdņiem.

## 34. Jaunumi 0.87 versijā

- Līgu mapes: līga/komanda/foto. Priekšskatījumā var nomainīt foto, bet no atskaites atkārtoti veidot neizdevušos. 3D „Pirms | Pēc“ rāda abus stāvokļus, un sānu foto var vilkt ar peli.

## 35. Jaunumi 0.87.1 versijā

- Foto pārbaudes iemesli redzami jūsu valodā. Gaismas sarakstā ir „Sava gaisma“, ar „Cits foto“ izvēlētais attēls tiek atcerēts pie sejas, un taustiņu saraksts atšķir pagriešanu un sasvēršanu.

## 36. Jaunumi 0.88 versijā

- **Dizains:** Grafīts (tumša premium).
- **3D Workspace:** Lielais skats (F), Uz seju (G).
- **Foto rīki:** Spoguļot, Iztaisnot, Apgriezt (velciet rāmi), Spilgtums, Kontrasts, Asums; Labot acis un muti. Tiek saglabāta kopija; oriģināls netiek mainīts.
- **Pauze:** Apturēts. “Turpināt” veido nākamo seju.
- **Pārbaudīt minifaces:** Bez miniface; Viens attēls vairākiem spēlētājiem.
- **Salīdzināt sejas:** Atlasiet divas līdz četras sejas.
- **Resursi:** Labais klikšķis: izlase. Velciet flīzi uz priekšskatījumu vai “Face Editor”, lai to izmantotu.

## 37. Jaunumi 0.89 versijā

- **Hair Studio:** Jaunas frizūru kategorijas: Crew Cut, French Crop, Textured Crop, Celiņš pa vidu, Celiņš sānos, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Cirtaini, Viļņaini.
- Piešķiršana: noklikšķini uz frizūras un izvēlies laukā „Sava kategorija“. Jaunās kategorijas ir tukšas, līdz tās piešķir; viena katrai frizūrai. Tās darbojas arī resursu pārlūkā un matu maiņā.
- Īsi, vidēji un gari tagad tiek noteikti pēc matu garuma; bārda netiek skaitīta. Resursu pārlūkā vienreiz ielasi bibliotēku no jauna.
- „Ļoti īsa“ atkal atrod frizūras, arī veidojot no fotoattēliem.
- **Frizūru bibliotēka:** Kategorijas pa kreisi, frizūras uz neitrālas galvas, skats no priekšas vai aizmugures, trīs izmēri. Viens klikšķis parāda frizūru uz tavas sejas; ierakstīts tiek tikai kopijā.
- Matu maiņa: dažām galvām ar gariem matiem pēc īsas frizūras pakausī vairs nepaliek pleķis.
- Daudzas frizūras tagad ir iepriekš sašķirotas pēc stila (ieteikums pēc attēliem). Jūsu izvēle vienmēr ir noteicošā.
- Tukšas kategorijas vairs netiek rādītas.
- Paku pārbaude fonā vairs neatgriež 1. lapā, ja nekas nav mainījies.
- Bibliotēkas nolasīšana tagad redzama arī galvenā loga apakšā.
- Jautājuma zīme zem attēla stila kategorijā nozīmē, ka stils ir tikai ieteikums.
- Matu redaktors Hair Studio: filtrē esošās frizūras pēc garuma, tekstūras, apjoma, celiņa un sāniem.

## 38. Jaunumi 0.90 versijā

- **⚡ Face ar 1 klikšķi …** ◀
- **Face Editor:** Pievienot foto ▾ · Rediģēt foto ▾
- **Galvenais logs:** Automātiski (ekrāns) ⛶
- **Foto blakus** → 3D Workspace
- **Grumbas / vecums**, arī kā reljefs (pārbaudīt spēlē) → Saskaņot ādu
- **Pipete: ādas tonis no attēla …** → Saskaņot ādu
- **Spoguļot frizūru** → Frizūru bibliotēka
- **Dzēst priekšskatījumus** → Veiktspēja un aparatūra
- **Importēt seju paku no ZIP …**
- **Ielīmēt attēlu no starpliktuves (Ctrl+V)**
- **Rediģēt Blender:** Blender atveras ar seju un matiem. Veidojiet un saglabājiet ar Ctrl+S. Nepievienojiet un nedzēsiet punktus.
- **Rediģēt Blender:** Nav pārņemts – seja paliek nemainīta: Trūkst objekta vai tas pārdēvēts; Mainītas skaldnes vai punktu secība. Seja pa to laiku ir mainījusies. Atveriet to Blender vēlreiz.
- **+1:** Tāda pati frizūra arī
- **Nevar izmantot kā frizūru:** Šis filtrs sadaļā Assets parāda šīs sejas; noklikšķiniet uz sejas, lai redzētu iemeslu.
- Dažas galvas ir veidotas citādi nekā pārējās. Ja galvas āda neder, frizūra netiek piedāvāta; filtrs norāda iemeslu.
- **Piesaistīt frizūru bibliotēku:** Faili paliek savā vietā; nekas netiek kopēts.
- **Noņemt galvas saiti:** Kad programma pati izvēlas frizūru, tā to spoguļo atbilstoši fotoattēlam un izlaiž galvas saiti.
- **Tikai ūsas:** Pārņemot bārdu, var paņemt tikai ūsas vai tikai zoda un vaigu bārdu (tikai bārdām ar savām 3D daļām).
- **Sagataves (iekļauts):** Iekļautajās veidnēs ir tikai skaitļi, nevis frizūra. Ja oriģināla nav, no jūsu mapēm izvēlas līdzīgāko vai nevienu, ja nekas neder. Pirmā meklēšana var aizņemt dažas minūtes.
- Matu modelī esošās acu daļas nomaiņā tiek izlaistas. Seja saglabā savas acis.
- **Pirms un pēc blakus:** Frizūru bibliotēkā ar bulttaustiņiem var pārlūkot frizūras.
- **Saglabāšana bez zudumiem:** saglabājot tekstūru, no jauna tiek aprēķināti tikai mainītie 4×4 bloki; pārējais paliek nemainīgs.
- Pirms tekstūras saglabāšanas programma parāda formātu, izšķirtspēju, faila lielumu un mainītā laukuma daļu.
- Tekstūru studijā UV līnijas rāda, kur modeļi atrodas uz tekstūras un cik trīsstūru ir ārpus tās.
- Slāņu studija atceras slāņus katrai sejai un tekstūrai un nākamreiz tos atkal parāda; facepack paliek nemainīgs.
- **Ass attēlojums:** Spēkā no nākamās palaišanas. Pie Windows mērogošanas 125 vai 150 % teksts kļūst ass; attēli šķiet samērā mazāki.
- Ja vienlaikus notiek vairāki uzdevumi, kājenē redzams katrs atsevišķi; apturēt var seju veidošanu.
- **Pēc tam izslēgt datoru:** izvēles rūtiņa blakus apturēšanas pogai. Pēc izveides dators izslēdzas pēc 60 sekunžu atskaites; „Neizslēgt“ to atceļ. Pēc apturēšanas tas paliek ieslēgts. Katrā palaišanā rūtiņa ir tukša.
- Pakešu režīms → **Visa komanda**
- **Vairākas mapes:** Pēc pirmās mapes “Visa komanda” jautā, vai pievienot vēl vienu. Ja mapes ir vairākas, mape bez apakšmapēm ir atsevišķa komanda ar mapes nosaukumu.
- **Vairākas sejas vienlaikus:** Veidojot vairākas sejas, vienlaikus top līdz 4, ja atmiņa un procesors to ļauj. Ne ar “labākā no 8”, enerģijas taupīšanu vai projektos.
- **Kluba mape:** Seja ar komandu (ievadiet komandas ID/nosaukumu, “Izmantot”) tiek veidota mapē `izvade\<nosaukums>`, citādi tieši izvadē. Jau izveidotās netiek pārvietotas.
- **Komandas attēli:** Pēc “Visa komanda” komandas mapē ir `Screenshots` ar attēlu katram spēlētājam un `squad_overview.png` ar visiem (nepieciešama rezultāta renderēšana).
- **Frizūras izvēle:** Galvas aizsargus un matu lentes vairs neizvēlas automātiski; dredus un bizītes tikai tad, ja nekas cits neder vai tie ir spēlētāja paša galvai. Frizūru logā vari izvēlēties jebkuru.
- **Acis:** Pielāgojot galvu fotoattēlam, abas acis paliek vienādā attālumā no vidus, vienā augstumā un dziļumā, lai spēlētājs spēlē nešķielētu. Agrāk veidotās sejas izveido no jauna.
- **Kvalitātes atskaite:** Sadaļā „Eksports“ „Kvalitātes atskaite“ pārbauda atlasītās (citādi visas) sejas: failus, tekstūras, minisejas, atšķirības no foto, komandas un eksporta mērķi. Mainās tikai tas, uz kā noklikšķināt.
- **Kam jāpaliek komandas mapē?** Palaižot „Visa komanda“, izvēlaties, kas paliek mapē bez spēlētāju mapēm un „Screenshots“. Dzēš tikai pēc pilnībā veiksmīgas izveides.
- „Kvalitātes atskaite“ pārbauda arī tīklus un acis, 3D apvelk acis un matus un labo acis ar kopiju. Pirms eksporta kļūdas parāda vēlreiz.
- Bārda no cita donora (ID, tukšs = nav) („Izvēlēties bārdu pēc attēla“) Ūsas · Kazbārdiņa · Pilna bārda: „Meklēt visā“. „Atbilstoši foto“. Visa bārda / Tikai ūsas / Tikai zods un vaigi.
- Atbilstība fotoattēlam: 0–100 no 100.
- Uzlabot automātiski (vairākas min.).
- **Sastāva pārskats:** Klikšķis uz sejas atver redaktoru. Vispirms tās, kas jāuzlabo.
- **Trūkstošo meklētājs:** CSV saraksts ar vārdu vai ID, komandu un, ja vēlaties, vērtējumu. Bez ID vārdu meklē Player.bin. Dubultklikšķis atver attēlu meklēšanu.
- **Izveidot seju paku:** ZIP satur spēles failus, minisejas, attēlu, spēlētāju sarakstu un instrukciju vācu un angļu valodā. Fotoattēlu nav.
- **Pārņemt komandas**
- **Vairāk foto:** Divi līdz četri foto no priekšas uzlabo galvas formu. Visos jābūt vienam spēlētājam.
