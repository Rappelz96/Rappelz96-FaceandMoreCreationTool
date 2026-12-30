# Rappelz96 FaceandMore CreationTool – Handleiding voor beginners

> Vertaling door de assistent, niet gecontroleerd door moedertaalsprekers. Referentieversie: [TUTORIAL_en.md](TUTORIAL_en.md). Beschreven stand: **0.69.0 (bèta)**.

Het programma maakt gezichten voor PES 2021 / Football Life (Windows) op basis van foto's.

> **Belangrijk**: je hebt **je eigen PES-gezichtsmappen** nodig (gezichten en kapsels). Spelbestanden, `Player.bin` en foto's zitten er niet bij. Het programma **raakt je spelmap nooit aan**: klare gezichten kopieer je zelf. Maak eerst een back-up.

## 1. Installatie
1. Download het volledige Windows-pakket onder **Releases** op GitHub en pak **de hele map** uit op een plek waar je mag schrijven (niet in «Program Files»).
2. Start `Rappelz96-FaceandMoreCreationTool.exe` of `Start_FaceForge.bat`. Python hoef je niet te installeren.
3. Gebruik voor een nieuwe bèta een **nieuwe map**.

## 2. Eerste start
Open **Instellingen**; de assistent helpt stap voor stap: gezichtsmappen, **uitvoermap**, `Player.bin` (optioneel), gezichtspakketten (hoe meer, hoe beter de suggesties), prestaties (CPU/GPU), taal en thema (ook **Cyber Blue**). De **startpagina** toont recente gezichten en projecten, laatste exports en een diagnose.

## 3. Een gezicht maken van een foto
1. Pagina **Foto's**: sleep foto's naar de lijst.
2. Vul de **speler-ID** (mapnaam) en de naam in.
3. Goede foto: van voren, gelijkmatig licht, gezicht groot, mond dicht. Zijfoto's helpen.
4. **Hulplijnen** over de foto: ovaal, ooglijn, middenlijn, derden; de scheefstand wordt getoond.
5. Start **Maken** of **Alles maken**; voortgang en resterende tijd staan onderaan. Na het eerste voltooide gezicht wordt de resterende tijd nauwkeuriger; het programma onthoudt de tijd per gezicht.
6. Aan het eind toont de lijst met **meldingen** (mond open, kapsel onzeker…) wat nog niet bij de foto past.
Gezichten staan in de uitvoermap (één map per ID). **Uitvoermap inlezen …** haalt ze terug in de lijst.

## 4. Bijwerken (editor)
Rechtsklik op een gezicht → bijwerken. Schuifregelaars voor **kleur** en **vorm**; **voor/na**; waarden zijn **altijd absoluut vanaf het origineel** (niets telt op; alles op nul = origineel). Herbruikbare **profielen**; **Profiel toepassen op selectie …** (rechtsklik, meerdere gezichten) met voortgang, rapport en **Ongedaan maken**. Retoucheerpenseel, automatisch vlekken herstellen, huidtint gelijktrekken. Controleer de **ogen** na vormwijzigingen.

## 5. 3D-venster
Linkermuisknop: draaien; rechts: verschuiven; wiel: zoomen. Aanzichten (voor/links/rechts/boven) rechtsboven, werkbalk onderaan. Het vergelijkvakje toont de opgeslagen stand. Delen apart (hoofdhuid, haar, baard). **Haar / baard aanpassen**: kleine, begrensde correcties (±5 mm, 95–105 %, ±5°). Sculptpenseel: **Kopie opslaan**; het origineel wordt niet overschreven.

## 6. De ogen
**Hoogte (X)**: positief = **omhoog**; **diepte (Y)**: positief = **naar achteren** – *in het spel bevestigd*. **Afstand (Z)**: tegengesteld voor elk oog – *afgeleid uit beelden*. Stap 0,005 is al duidelijk zichtbaar; koppelen, spiegelen, gemiddelde, ongedaan maken/opnieuw (Ctrl+Z / Ctrl+Y), diagnose en een **3D-aanzicht**-venster met vijf aanzichten. Voor het opslaan wordt een back-up van `face.fpk` gemaakt.

## 7. Texturenstudio
Lijst met texturen, strook met miniaturen, kanalen RGBA/RGB/R/G/B/A ruw (zonder duiding), voor/na-schuif, **PNG exporteren** en **PNG importeren in een kopie** (alleen dezelfde grootte; het origineel blijft intact). *In het spel bevestigd: een geïmporteerde textuur verschijnt.* Opnieuw schrijven geeft lichte compressieruis.

## 8. Minifacestudio
De miniface is het kleine spelersbeeld (opstelling, spelerskaart). Kies een foto, stel zoom en verschuiving in en sla `player_<ID>.dds` op (256×256, DXT5); de oude wordt `.backup`. *Formaat, pad en transparantie in het spel bevestigd.* In een mod: `common\render\symbol\player\<ID>.dds`.

## 9. Assets, projecten, teams
**Assets**: gezichten en kapsels bekijken (zoeken, categorieën, kleurfilter, favorieten). **Projecten**: opslaan met versies, archieven. **Team toewijzen …**: ID en naam typ je zelf; bij export kan er één map per team ontstaan.

## 10. Exporteren
Map of ZIP, met een indeling (A t/m D). Voor elke export controleert de **exportcontrole** op kapotte gezichten, ontbrekende texturen, dubbele of ongeldige ID's en bestaande doelen: **fouten** stoppen, **opmerkingen** vragen bevestiging; een vervangen doel blijft als `.backup`-map staan. Daarna kopieer **jij** de map naar de mod van het spel, bv. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, en open je het spelersscherm opnieuw.

## 11. Updates
**Instellingen → Updates**: zoeken, installeren via internet of ZIP; back-up vóór installatie, herstellen mogelijk. Dit is een bèta: bewaar belangrijke gezichten apart.

## 12. Als iets misgaat
Gezicht ≠ foto: lees de meldingen, betere foto, corrigeer in de editor. Vlekken: automatisch herstel/penseel. Kapsel: andere keuze bij Assets. Ogen: kleine stappen + 3D-aanzicht. Export stopt: werk de lijst van de controle af. Niets verandert in het spel: juiste modmap? juiste ID? Open het spelersscherm opnieuw.

## 13. Wat in het spel is gecontroleerd (0.69.0, één gezicht)
**Bevestigd**: ooghoogte X en diepte Y, textuurimport, miniface-bestand. **Getest, niet in het spel gecontroleerd**: de rest. **Nog niet**: haar spiegelen.

## 14. Nieuw in versie 0.68

- **Haar wisselen:** Zet het haar (en op wens de baard) van een ander gezicht op jouw gezicht. De haarkleur is te kiezen, ook vrij met de kleurkiezer. „Voor / na” schakelt de weergave om en goede instellingen bewaar je als voorinstelling. Staat „Baard van de donor meenemen” uit, dan blijft ook een volle baard weg.
- **Huid gelijktrekken:** In de 3D-werkruimte staat de knop „Huid gelijktrekken …”. Die egaliseert huidtint, glans en kleur op wenkbrauwen en oogleden, toont een voorbeeld op het 3D-hoofd en schrijft het resultaat naar een kopie.
- **Haar / baard automatisch aanpassen:** De knop „Automatisch aanpassen (1 klik)” stelt de schuifregelaars voor je in. Ongedaan maken met Ctrl+Z.
- **Vergelijkingsweergave:** Foto en gezicht kunnen over elkaar of naast elkaar worden gelegd. Ze toont ook als voor / na wat een wijziging met het gezicht deed.
- **Huid uit foto’s:** Glans en oranje tinten op wenkbrauwen en oogleden worden bij het maken gedempt en de kleur wordt afgestemd op de rest van de huid.
- **Stand van de controle:** In het spel bevestigd: huidglans en kleur op wenkbrauwen en oogleden, haar wisselen met en zonder volle baard. Alleen getest, niet in het spel gezien: Huid gelijktrekken, automatisch aanpassen, vergelijkingsweergave, voorinstellingen van het haar wisselen.

## 15. Nieuw in versie 0.69

- **Pasvorm in de vergelijkingsweergave:** één waarde toont hoe goed het hoofd bij de foto past; apart de botstructuur (jukbeenderen, voorhoofd, kin, neusrug), de gezichtsderden en de symmetrie.
- **Beter passend hoofd zoeken:** eerst de dichtstbijzijnde huidtint, dan de vorm. „Als basishoofd gebruiken” stelt het in als basis voor nieuwe gezichten.
- **Foto naar gezicht:** snor en sikje worden herkend, de huid krijgt fijne poriën, bleke wenkbrauwen worden sterker. De baardkleur uit de foto geldt alleen voor donoren met een eigen baardtextuur.
- **Teststand:** in het spel gezien: hoofdzoektocht met passende huidtint. Alleen getest: poriën, wenkbrauwen, baardkleur, nieuwe meetpunten.

## 16. Nieuw in versie 0.69.1

- **Scherpere 3D-weergave:** als je stopt met draaien, wordt het beeld op de achtergrond in twee stappen groter opnieuw getekend. Kies in Instellingen → Prestaties „3D-weergave”: Snel, Gebalanceerd of Hoogste kwaliteit.
- **Grafische kaart:** met het pakket `moderngl` helpt de grafische kaart het 3D-beeld te tekenen; anders wordt automatisch de processor gebruikt. De modus „CPU” of „Energiebesparing” schakelt de grafische kaart uit.
- **Kapselvoorbeeld:** kies in het 3D-venster „Haar wisselen” een categorie (Kort, Halflang, Lang, Veel volume, Staart/knot, Stoppelkop, Kaal, Baard), bekijk voorbeelden en zet een kapsel op je gezicht. „Kapselmap toevoegen …” vult de categorieën.
- **Voortgang en OK:** tijdens het laden van voorbeelden en het berekenen van een kapsel toont een balk in het venster en in de statusbalk van de 3D-pagina de voortgang. „OK” schrijft het gekozen kapsel in een kopie en sluit het venster; het origineel blijft ongewijzigd.
- **Team in de gezichtseditor:** typ in de kaart „Basis” de team-ID en teamnaam en klik op „Overnemen” – dit geldt voor de gemarkeerde gezichten. In „Speler zoeken” staat het team naast de speler-ID; dubbelklik op de kolom „Team” opent „Team toewijzen”.
- **Commando’s en hulp in het 3D-venster:** de knop „Hulp en commando’s” is altijd zichtbaar. Typ bijv. „warmere huid”, „grotere oren”, „bredere mond”, „ogen dichterbij”, „huid afstemmen” of „haar wisselen”. „Automatisch aanpassen” werkt met één klik, ook zonder selectie.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Huidtint aan de foto aanpassen** / **Wenkbrauwen verzachten** (standaard aan): na het bouwen wordt de huidtint aan de foto gemeten en aangepast, te donkere wenkbrauwen worden verzacht.
- **Huid gladstrijken** / **Kringen om de ogen verzachten** (standaard uit): voor contrastrijke foto’s; maakt huidvlekken en donkere kringen rustiger.
- **Baard, haar, licht:** het gezicht krijgt de volle baard van de kapseldonor alleen als de foto er zelf een toont; snor en kinbaard komen uit de foto. Lang licht haar wordt niet meer donker gemaakt. Het egaliseren van de huid behoudt het licht en de schaduw van de foto.
- **Kies het beste van 8 kapsels (duurt langer):** Met automatisch kapsel bouwt de tool 8 varianten (ongeveer 4 minuten per gezicht) en houdt de beste.
- **Varianten vergelijken** – in de gezichtseditor: toont alle varianten met wat afwijkt van de foto. “Deze gebruiken” bouwt het gezicht opnieuw met dat kapsel.

## 18. Nieuw in versie 0.71

- Automatisch: haarslierten die op het voorhoofd van het basishoofd zijn geschilderd, worden verwijderd. Lichtblond wordt gemeten in het lichte deel van het haar.
- **Kwaliteit controleren** (Face Editor): toont of de bestanden compleet zijn, wat afwijkt van de foto en wat je kunt doen. Het bevestigt niet het uiterlijk in het spel.
- Het variantenvenster toont eerst je foto ter vergelijking.

## 19. Nieuw in versie 0.72

- Kapselkeuze: donors met hangende vlechten of slierten vallen af wanneer je foto die niet toont.

## 20. Nieuw in versie 0.73

- Met een grafische kaart is de 3D-weergave veel sneller en blijft ze scherp tijdens het draaien. Zonder werkt ze als voorheen.

## 21. Nieuw in versie 0.74

- Na een update toont een venster wat nieuw is (in het Engels); opnieuw te openen via Help (F1). Daar kopieert een knop systeeminfo voor foutmeldingen.

## 22. Nieuw in versie 0.75

- Op de pagina “Export” installeert nu alleen de knop “In het spel installeren” in het spel: hij bewaart wat wordt vervangen, kan ongedaan maken en biedt aan de ontbrekende regel in sider.ini te zetten.
- Dubbele knoppen zijn verdwenen: gebruik de zijbalk, de kopregel en F1.
- Er wordt hooguit om de 12 uur naar updates gezocht; een nieuwe versie verschijnt als knop rechtsonder.
- In lage vensters is de indeling compacter, zodat je minder hoeft te scrollen.

## 23. Nieuw in versie 0.76

- Het venster met gezichtspakketten toont meteen de opgeslagen lijst en zoekt veel sneller naar wijzigingen. "Nu naar nieuwe packs zoeken" controleert opnieuw wanneer je wilt.

## 24. Nieuw in versie 0.77

- De instellingen hebben nu een "Prestatieprofiel". De automatische keuze volgt je pc; wijzig je zelf de 3D-weergave of de cache, dan blijven je waarden staan. Gemaakte gezichten zijn bij elk profiel gelijk.

## 25. Nieuw in versie 0.78

- Op kleine of vergrote schermen passen vensters en 3D-gereedschappen nu: knoppen gaan naar een tweede regel en hoge kolommen kun je scrollen.

## 26. Nieuw in versie 0.79

- Na een actie toont de statusregel of ze gelukt of mislukt is, met een percentage waar geteld wordt. Installeren in het spel heeft een voortgangsbalk.

## 27. Nieuw in versie 0.80

- Dialogen en gereedschapsvensters openen waar je ze liet; aanpasbare vensters onthouden ook hun grootte.

## 28. Nieuw in versie 0.81

- "Face met 1 klik" (startpagina en fotobalk): kies foto’s en krijg kant-en-klare gezichten. Er wordt niets in het spel geïnstalleerd.
- Te donkere of warm getinte foto’s en harde schaduwen aan één kant van het gezicht worden gecorrigeerd voordat de kleuren worden gelezen; je fotobestand blijft ongewijzigd.

## 29. Nieuw in versie 0.82

- De 3D-werkruimte heeft het tabblad „Hair Studio”: kies een kapsel uit je gezichtenbibliotheek, stel kleur, positie en grootte in, bewaar het als sjabloon en schrijf het met „Naar een kopie schrijven”. Zonder grafische kaart draait het hoofd nu veel soepeler.

## 30. Nieuw in versie 0.83

- Met de FLAME-optie wordt een glimlach of open mond op de foto deels uit de hoofdvorm gehaald.

## 31. Nieuw in versie 0.84

- Spelers worden beter herkend aan de bestandsnaam. De statuskolom toont onzekere en dubbelzinnige treffers; dubbelklik om de speler te kiezen en het programma onthoudt dat. Met „Eigen kapsel uit het facepack“ wordt het kapsel van het gezicht van die speler gebruikt, als het bruikbaar is. Het kan ouder zijn dan je foto.

## 32. Nieuw in versie 0.85

- Batchmodus: submappen zijn teams. Een voorbeeld toont wat gebouwd wordt; je kunt teams instellen, foto's uitsluiten en spelers kiezen. Gezichten komen in uitvoer/team/ID; bestaande worden overgeslagen. 3D: het tabblad „Camera” heeft schuifregelaars en alle toetsen.
- Op het tabblad „Camera”: draai het licht vrij (materiaalweergave), toon de foto in de hoek of leg hem in de weergave „Voor” halftransparant over het hoofd.

## 33. Nieuw in versie 0.86

- Het batchvoorbeeld toont de fotocontrole van elke foto en na de batch volgt een rapport (ook als tekstbestand opgeslagen). Op het tabblad „Camera” kun je voor een zijaanzicht een zijfoto kiezen en met vier schuifregelaars uitlijnen.

## 34. Nieuw in versie 0.87

- Competitiemappen: competitie/team/foto. In het voorbeeld kun je een foto vervangen en vanuit het rapport mislukte opnieuw bouwen. In 3D toont „Voor | Na” beide standen en de zijfoto versleep je met de muis.

## 35. Nieuw in versie 0.87.1

- De redenen van de fotocontrole verschijnen in jouw taal. De lichtlijst toont „Eigen licht”, een via „Andere foto” gekozen beeld wordt bij het gezicht onthouden en de toetsenlijst onderscheidt draaien en kantelen.

## 36. Nieuw in versie 0.88

- **Thema:** Grafiet (premium donker).
- **3D Workspace:** Grote weergave (F), Op het gezicht (G).
- **Fotogereedschap:** Spiegelen, Rechtzetten, Bijsnijden (sleep een kader), Helderheid, Contrast, Scherpte; Ogen en mond corrigeren. Er wordt een kopie opgeslagen; het origineel blijft ongewijzigd.
- **Pauze:** Gepauzeerd. „Hervatten” bouwt het volgende gezicht.
- **Minifaces controleren:** Zonder miniface; Dezelfde afbeelding bij meerdere spelers.
- **Gezichten vergelijken:** Selecteer twee tot vier gezichten.
- **Assets:** Rechtsklik: favoriet. Sleep een tegel op het voorbeeld of op „Face Editor” om hem te gebruiken.

## 37. Nieuw in versie 0.89

- **Hair Studio:** Nieuwe kapselcategorieën: Crew Cut, French Crop, Textured Crop, Middenscheiding, Zijscheiding, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Krullend, Golvend.
- Toewijzen: klik op een kapsel en kies bij „Eigen categorie”. De nieuwe categorieën zijn leeg tot je toewijst; één per kapsel. Ze gelden ook in de assetbrowser en bij haar wisselen.
- Kort, halflang en lang worden nu bepaald door de haarlengte; de baard telt niet mee. Lees de bibliotheek één keer opnieuw in de assetbrowser.
- „Kortgeschoren” vindt weer kapsels, ook bij het bouwen uit foto’s.
- **Kapselbibliotheek:** Categorieën links, kapsels op een neutraal hoofd, aanzicht van voren of achteren, drie groottes. Eén klik toont het kapsel op jouw gezicht; er wordt pas in een kopie geschreven.
- Haar wisselen: sommige hoofden met lang haar houden na een kort kapsel geen lap meer in de nek.
- Veel kapsels zijn nu al op stijl voorgesorteerd (voorstel op basis van afbeeldingen). Je eigen keuze gaat altijd voor.
- Lege categorieën worden niet meer getoond.
- De pakketcontrole op de achtergrond springt niet meer naar pagina 1 als er niets is veranderd.
- Het inlezen van de bibliotheek is nu ook onderin het hoofdvenster te zien.
- In een stijlcategorie betekent een ‘?’ onder de afbeelding dat de stijl alleen een voorstel is.
- Haareditor in Hair Studio: filtert bestaande kapsels op lengte, textuur, volume, scheiding en zijkanten.

## 38. Nieuw in versie 0.90

- **⚡ Face met 1 klik …** ◀
- **Face Editor:** Foto's toevoegen ▾ · Foto bewerken ▾
- **Hoofdvenster:** Automatisch (scherm) ⛶
- **Foto ernaast** → 3D Workspace
- **Rimpels / leeftijd**, ook als reliëf (in het spel controleren) → Huid gelijktrekken
- **Pipet: huidtint uit afbeelding …** → Huid gelijktrekken
- **Kapsel spiegelen** → Kapselbibliotheek
- **Voorbeelden verwijderen** → Prestaties en hardware
- **Gezichtenpakket uit ZIP importeren …**
- **Afbeelding van klembord plakken (Ctrl+V)**
- **Bewerken in Blender:** Blender opent met gezicht en haar. Vorm en sla op met Ctrl+S. Voeg geen punten toe en verwijder er geen.
- **Bewerken in Blender:** Niet overgenomen – het gezicht blijft zoals het is: Een object ontbreekt of is hernoemd; Vlakken of de volgorde van de punten zijn gewijzigd. Het gezicht is intussen gewijzigd. Open het opnieuw in Blender.
- **+1:** Zelfde kapsel ook bij
- **Niet bruikbaar als kapsel:** Dit filter onder Assets toont deze gezichten; klik er een aan om de reden te lezen.
- Sommige hoofden zijn anders opgebouwd dan de rest. Past de hoofdhuid niet, dan wordt het kapsel niet aangeboden; het filter noemt de reden.
- **Kapselbibliotheek koppelen:** De bestanden blijven waar ze zijn; er wordt niets gekopieerd.
- **Haarband verwijderen:** Kiest het programma zelf het kapsel, dan spiegelt het dit passend bij de foto en laat het een haarband weg.
- **Alleen snor:** Bij het overnemen van de baard kun je ook alleen de snor of alleen de baard op kin en wangen nemen (alleen bij baarden met eigen 3D-delen).
- **Voorinstellingen (meegeleverd):** Meegeleverde sjablonen bevatten alleen getallen, geen kapsel. Ontbreekt het origineel, dan wordt het meest gelijkende uit jouw mappen gekozen, of geen als niets past. De eerste zoekactie kan enkele minuten duren.
- Oogdelen in een haarmodel worden bij het wisselen weggelaten. Het gezicht houdt zijn eigen ogen.
- **Voor en na naast elkaar:** In de kapselbibliotheek blader je met de pijltjestoetsen door de kapsels.
- **Verliesvrij opslaan:** bij het opslaan van een textuur worden alleen de gewijzigde 4×4-blokken opnieuw berekend; de rest blijft ongewijzigd.
- Voordat een textuur wordt opgeslagen, toont het programma formaat, resolutie, bestandsgrootte en het aandeel gewijzigd gebied.
- In de Textuurstudio tonen de UV-lijnen waar de modellen op de textuur liggen en hoeveel driehoeken erbuiten vallen.
- De Lagenstudio onthoudt de lagen per gezicht en textuur en toont ze de volgende keer weer; het facepack blijft ongewijzigd.
- **Scherpe weergave:** Geldt vanaf de volgende start. Bij 125 of 150 % Windows-schaling wordt de tekst scherp; afbeeldingen lijken verhoudingsgewijs kleiner.
- Lopen er meerdere taken tegelijk, dan toont de voettekst elke apart; het bouwen van gezichten kun je stoppen.
- **Daarna afsluiten:** vakje naast de stopknop. Na het maken sluit de pc af na een aftelling van 60 seconden; “Niet afsluiten” annuleert. Na stoppen blijft de pc aan. Het vakje staat bij elke start uit.
- Batchmodus → **Heel team**
- **Meerdere mappen:** Na de eerste map vraagt „Heel team” of er nog een bij moet. Bij meerdere mappen is een map zonder submappen een eigen team met de mapnaam.
- **Meerdere gezichten tegelijk:** Bij het bouwen van meerdere gezichten worden er tot 4 tegelijk gemaakt als geheugen en processor dat toelaten. Niet bij „beste van 8”, energiebesparing of in projecten.
- **Clubmap:** Een gezicht met team (team-ID/naam invullen, „Gebruiken”) wordt gebouwd in `uitvoer\<naam>`, anders direct in de uitvoer. Al gebouwde gezichten worden niet verplaatst.
- **Teamafbeeldingen:** Na „Heel team” bevat de teammap `Screenshots` met een afbeelding per speler en `squad_overview.png` met allemaal (vereist het renderen van het resultaat).
- **Kapselkeuze:** Hoofdbeschermers en haarbanden worden niet meer automatisch gekozen; dreadlocks en vlechten alleen als niets anders past of het eigen hoofd van de speler ze heeft. In het kapselvenster kun je elk kapsel kiezen.
- **Ogen:** Bij het aanpassen aan de foto blijven beide ogen even ver van het midden, op dezelfde hoogte en diepte, zodat de speler in het spel niet scheel kijkt. Maak eerder gemaakte gezichten opnieuw.
- **Kwaliteitsrapport:** Op ‘Exporteren’ controleert ‘Kwaliteitsrapport’ de geselecteerde (anders alle) gezichten: bestanden, texturen, minifaces, afwijkingen van de foto, teams en exportdoel. Alleen wat jij aanklikt verandert.
- **Wat moet in de teammap blijven?** Bij het starten van ‘Heel team’ kies je wat naast de spelersmappen en ‘Screenshots’ in de map blijft. Verwijderd wordt alleen na een volledig geslaagde bouw.
- Het ‘Kwaliteitsrapport’ controleert ook meshes en ogen, omcirkelt ogen en haar in 3D en corrigeert ogen met back-up. Voor het exporteren worden fouten opnieuw getoond.
- Baard van een andere donor (ID, leeg = geen) („Baard op beeld kiezen“) Snor · Kinbaard · Volle baard: „Alles doorzoeken“. „Passend bij de foto“. Hele baard / Alleen snor / Alleen kin en wangen.
- Overeenkomst met de foto: 0–100 van 100.
- Automatisch verbeteren (enkele min.).
- **Selectie-overzicht:** Klik op een gezicht om de editor te openen. Wat werk nodig heeft, staat vooraan.
- **Gatenzoeker:** CSV-lijst met naam of ID, team en eventueel sterkte. Zonder ID wordt de naam in Player.bin gezocht. Dubbelklik opent de afbeeldingenzoeker.
- **Facepack maken:** De ZIP bevat de spelbestanden, minigezichten, een afbeelding, de spelerslijst en uitleg in het Duits en Engels. Foto’s zitten er niet in.
- **Teams overnemen**
- **Meer foto’s:** Twee tot vier foto’s van voren verbeteren de hoofdvorm. Alle moeten dezelfde speler tonen.
