# Rappelz96 FaceandMore CreationTool – Vejledning for begyndere

> Oversat af assistenten, ikke gennemgået af modersmålstalere. Forlæg: [TUTORIAL_en.md](TUTORIAL_en.md). Beskrevet version: **0.69.0 (beta)**.

Programmet laver ansigter til PES 2021 / Football Life (Windows) ud fra fotos.

> **Vigtigt**: du skal bruge **dine egne PES-ansigtsmapper** (ansigter og frisurer). Spilfiler, `Player.bin` og fotos følger ikke med. Programmet **rører aldrig spilmappen**: færdige ansigter kopierer du selv. Lav først en sikkerhedskopi.

## 1. Installation
1. Hent den komplette Windows-pakke under **Releases** på GitHub, og pak **hele mappen** ud et sted, du må skrive (ikke «Program Files»).
2. Start `Rappelz96-FaceandMoreCreationTool.exe` eller `Start_FaceForge.bat`. Python skal ikke installeres.
3. Brug en **ny mappe** til hver ny beta.

## 2. Første start
Åbn **Indstillinger**; guiden fører dig igennem: ansigtsmapper, **outputmappe**, `Player.bin` (valgfri), ansigtspakker (flere giver bedre forslag), ydelse (CPU/GPU), sprog og tema (også **Cyber Blue**). **Startsiden** viser seneste ansigter og projekter, seneste eksporter og en diagnose.

## 3. Lav et ansigt ud fra et foto
1. Siden **Fotos**: træk fotos ind i listen.
2. Skriv **spiller-ID** (mappenavn) og navn.
3. Godt foto: forfra, jævnt lys, stort ansigt, lukket mund. Profilfotos hjælper.
4. **Hjælpelinjer** over fotoet: oval, øjenlinje, midterakse, tredjedele; hældningen vises.
5. Start **Opret** eller **Opret alle**; forløb og resterende tid vises. Efter det første færdige ansigt bliver resttiden mere præcis; programmet husker tiden pr. ansigt.
6. Til sidst viser listen over **bemærkninger** (åben mund, usikker frisure …), hvad der endnu ikke passer til fotoet.
Ansigterne ligger i outputmappen (en mappe pr. ID). **Indlæs outputmappe …** henter dem tilbage.

## 4. Efterbehandling (editor)
Højreklik på et ansigt → efterbehandling. Skydere til **farve** og **form**; **før/efter**; værdierne er **altid absolutte fra originalen** (intet lægges sammen; alt på nul = original). Genbrugelige **profiler**; **Anvend profil på markering …** (højreklik, flere ansigter) med forløb, rapport og **Fortryd**. Retoucheringspensel, automatisk pletrettelse, ensartet hudtone. Tjek **øjnene** efter formændringer.

## 5. 3D-vinduet
Venstre museknap: drej; højre: flyt; hjul: zoom. Visninger (forfra/venstre/højre/oppefra) øverst til højre, værktøjslinje nederst. Sammenligningsfeltet viser den gemte tilstand. Dele hver for sig (hovedbund, hår, skæg). **Tilpas hår / skæg**: små, begrænsede justeringer (±5 mm, 95–105 %, ±5°). Skulpturpensel: **Gem kopi**; originalen overskrives ikke.

## 6. Øjnene
**Højde (X)**: positiv = **op**; **dybde (Y)**: positiv = **bagud** – *bekræftet i spillet*. **Afstand (Z)**: modsat for hvert øje – *udledt af billeder*. Trin på 0,005 kan allerede ses tydeligt; sammenkæd, spejl, gennemsnit, fortryd/gentag (Ctrl+Z / Ctrl+Y), diagnose og et **3D-visning**-vindue med fem visninger. Før lagring laves en sikkerhedskopi af `face.fpk`.

## 7. Teksturstudie
Teksturliste, miniaturestrimmel, kanalerne RGBA/RGB/R/G/B/A rå (uden fortolkning), før/efter-skyder, **eksportér PNG** og **importér PNG til en kopi** (kun samme størrelse; originalen forbliver urørt). *Bekræftet i spillet: en importeret tekstur vises.* Omskrivning giver let kompressionsstøj.

## 8. Minifacestudie
Miniface er spillerens lille billede (opstilling, spillerkort). Vælg et foto, indstil zoom og forskydning, og gem `player_<ID>.dds` (256×256, DXT5); den gamle bliver til `.backup`. *Format, sti og gennemsigtighed bekræftet i spillet.* I en mod: `common\render\symbol\player\<ID>.dds`.

## 9. Ressourcer, projekter, hold
**Ressourcer**: gennemse ansigter og frisurer (søgning, kategorier, farvefilter, favoritter). **Projekter**: gemning med versioner, arkiver. **Tildel hold …**: ID og navn skriver du selv; ved eksport kan der laves en mappe pr. hold.

## 10. Eksport
Mappe eller ZIP, med et layout (A–D). Før hver eksport kontrollerer **eksporttjekket** ødelagte ansigter, manglende teksturer, dobbelte eller ugyldige ID'er og eksisterende mål: **fejl** stopper, **bemærkninger** spørger; et erstattet mål gemmes som `.backup`-mappe. Derefter kopierer **du** mappen til spillets mod, f.eks. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, og åbner spillerskærmen igen.

## 11. Opdateringer
**Indstillinger → Opdateringer**: søg, installér fra nettet eller ZIP; sikkerhedskopi før installation, gendannelse mulig. Dette er en beta: gem vigtige ansigter separat.

## 12. Hvis noget går galt
Ansigt ≠ foto: læs bemærkningerne, bedre foto, ret i editoren. Pletter: automatisk rettelse/pensel. Frisure: andet valg under Ressourcer. Øjne: små trin + 3D-visning. Eksport stoppet: ret punkterne på tjeklisten. Intet ændrer sig i spillet: rigtig modmappe? rigtigt ID? Åbn spillerskærmen igen.

## 13. Hvad er verificeret i spillet (0.69.0, ét ansigt)
**Bekræftet**: øjenakser X og Y, teksturimport, miniface-filen. **Testet, ikke verificeret i spillet**: resten. **Endnu ikke**: spejling af hår.

## 14. Nyt i version 0.68

- **Hårskifte:** Overfører håret (og om ønsket skægget) fra et andet ansigt til dit ansigt. Hårfarven kan vælges, også frit med farvevælgeren. „Før / efter“ skifter visningen, gode indstillinger gemmer du som forudindstilling. Er „Tag donorens skæg med“ slået fra, bliver selv et fuldskæg væk.
- **Afstem huden:** I 3D-arbejdsområdet findes knappen „Afstem huden …“. Den udjævner hudtone, glans og farve på bryn og øjenlåg, viser en forhåndsvisning på 3D-hovedet og skriver resultatet til en kopi.
- **Tilpas hår / skæg automatisk:** Knappen „Tilpas automatisk (1 klik)“ indstiller skyderne for dig. Fortryd med Ctrl+Z.
- **Sammenligningsvisning:** Foto og ansigt kan lægges oven på hinanden eller side om side. Den viser også som før / efter, hvad en ændring har gjort ved ansigtet.
- **Hud fra fotos:** Glans og orange toner på bryn og øjenlåg dæmpes, når et ansigt laves, og farven afstemmes efter resten af huden.
- **Status for kontrollen:** Bekræftet i spillet: hudglans og farve på bryn og øjenlåg, hårskifte med og uden fuldskæg. Kun testet, ikke set i spillet: Afstem huden, automatisk tilpasning, sammenligningsvisning, forudindstillinger til hårskifte.

## 15. Nyt i version 0.69

- **Pasform i sammenligningsvisningen:** en værdi viser, hvor godt hovedet passer til fotoet, adskilt knoglestrukturen (kindben, pande, hage, næseryg), ansigtets tredjedele og symmetrien.
- **Søg et bedre passende hoved:** først den nærmeste hudtone, så formen. „Brug som basishoved“ sætter det som basis for nye ansigter.
- **Foto til ansigt:** overskæg og hagetot genkendes, huden får fine porer, blege bryn bliver kraftigere. Skægfarven fra fotoet gælder kun for donorer med egen skægtekstur.
- **Teststatus:** set i spillet: hovedsøgning med passende hudtone. Kun testet: porer, bryn, skægfarve, nye målepunkter.

## 16. Nyt i version 0.69.1

- **Skarpere 3D-visning:** når du holder op med at dreje, tegnes billedet i baggrunden igen større i to trin. Under Indstillinger → Ydelse vælger du „3D-visning“: Hurtig, Afbalanceret eller Højeste kvalitet.
- **Grafikkort:** med pakken `moderngl` hjælper grafikkortet med at tegne 3D-billedet; ellers bruges CPU’en automatisk. Tilstanden „CPU“ eller „Strømsparing“ slår grafikkortet fra.
- **Frisureforhåndsvisning:** i 3D-vinduet „Skift hår“ vælger du en kategori (Kort, Mellem, Lang, Meget volumen, Hestehale/knold, Skæg-klip, Uden hår, Skæg), ser forhåndsvisninger og sætter en frisure på dit ansigt. „Tilføj frisuremappe …“ fylder kategorierne op.
- **Indlæsning og OK:** mens forhåndsvisninger indlæses og en frisure beregnes, viser en bjælke i vinduet og i statuslinjen på 3D-siden fremdriften. „OK“ skriver den valgte frisure i en kopi og lukker vinduet; originalen ændres ikke.
- **Hold i ansigtseditoren:** i kortet „Grundlag“ skriver du hold-ID og holdnavn og klikker „Tag“ – det gælder de markerede ansigter. I „Find spiller“ står holdet ved siden af spiller-ID’et; dobbeltklik på kolonnen „Hold“ åbner „Tildel hold“.
- **Kommandoer og hjælp i 3D-vinduet:** knappen „Hjælp og kommandoer“ er altid synlig. Skriv fx „varmere hud“, „større ører“, „bredere mund“, „øjne tættere“, „match hud“ eller „skift hår“. „Tilpas automatisk“ virker med ét klik, også uden markering.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Tilpas hudtone til fotoet** / **Dæmp øjenbryn** (slået til som standard): efter bygningen måles hudtonen mod fotoet og justeres, og for mørke øjenbryn dæmpes.
- **Udglat huden** / **Udjævn ringe om øjnene** (slået fra som standard): til kontrastrige fotos; udjævner hudpletter og mørke rande under øjnene.
- **Skæg, hår, lys:** ansigtet får kun frisurdonorens fuldskæg, når fotoet selv viser et; overskæg og hageskæg kommer fra fotoet. Langt lyst hår bliver ikke længere gjort mørkt. Udjævning af huden bevarer fotoets lys og skygge.
- **Vælg den bedste af 8 frisurer (tager længere tid):** Med automatisk frisure bygger værktøjet 8 varianter (ca. 4 minutter pr. ansigt) og beholder den bedste.
- **Sammenlign varianter** – i ansigtseditoren: viser alle varianter med noter om, hvad der afviger fra fotoet. “Brug denne” bygger ansigtet igen med den frisure.

## 18. Nyt i version 0.71

- Automatisk: hårtotter malet på basishovedets pande fjernes. Lys blond måles fra den lyse del af håret.
- **Tjek kvaliteten** (Face Editor): viser, om filerne er komplette, hvad der afviger fra fotoet, og hvad du kan gøre. Det bekræfter ikke udseendet i spillet.
- Variantvinduet viser først dit foto til sammenligning.

## 19. Nyt i version 0.72

- Valg af frisure: donorer med hængende fletninger eller totter sorteres fra, når dit foto ikke viser nogen.

## 20. Nyt i version 0.73

- Med et grafikkort er 3D-visningen meget hurtigere og forbliver skarp under drejning. Uden virker den som før.

## 21. Nyt i version 0.74

- Efter en opdatering viser et vindue nyhederne (på engelsk); åbn det igen fra hjælpen (F1). En knap dér kopierer systeminfo til fejlrapporter.

## 22. Nyt i version 0.75

- På siden "Eksport" er det nu kun knappen "Installér i spillet", der installerer i spillet: den gemmer erstattede filer, kan fortryde og tilbyder at tilføje den manglende linje i sider.ini.
- Dobbelte knapper er fjernet: brug sidebjælken, topbjælken og F1.
- Der søges højst efter opdateringer hver 12. time; en ny version vises som en knap nederst til højre.
- I lave vinduer er opsætningen tættere, så der skal rulles mindre.

## 23. Nyt i version 0.76

- Vinduet med ansigtspakker viser straks den gemte liste og søger langt hurtigere efter ændringer. "Søg nye pakker nu" søger igen, når du vil.

## 24. Nyt i version 0.77

- Indstillingerne har nu en "Ydelsesprofil". Det automatiske valg følger din pc; ændrer du selv 3D-visningen eller cachen, beholdes dine værdier. Færdige ansigter er ens med alle profiler.

## 25. Nyt i version 0.78

- På små eller skalerede skærme passer vinduer og 3D-værktøjer nu: knapper flyttes til en ny linje, og høje kolonner kan rulles.

## 26. Nyt i version 0.79

- Efter en handling viser statuslinjen, om den lykkedes eller fejlede, og procent hvor der tælles. Installation i spillet har en statuslinje.

## 27. Nyt i version 0.80

- Dialoger og værktøjsvinduer åbner, hvor du forlod dem; vinduer, der kan skaleres, husker også størrelsen.

## 28. Nyt i version 0.81

- "Face med 1 klik" (startsiden og fotolinjen): vælg billeder og få færdige ansigter. Intet installeres i spillet.
- For mørke eller varmt farvede billeder og hårde skygger i den ene side af ansigtet udjævnes, før farverne aflæses; din billedfil ændres ikke.

## 29. Nyt i version 0.82

- 3D-arbejdsområdet har fanen „Hair Studio“: vælg en frisure fra dit ansigtsbibliotek, indstil farve, placering og størrelse, gem den som skabelon og skriv den med „Skriv til en kopi“. Uden grafikkort drejer hovedet nu meget mere jævnt.

## 30. Nyt i version 0.83

- Med FLAME slået til fjernes et smil eller en åben mund på fotoet delvist fra hovedformen.

## 31. Nyt i version 0.84

- Spillere genkendes bedre ud fra filnavnet. Statuskolonnen viser usikre og flertydige fund; dobbeltklik for at vælge spilleren, og programmet husker det. Med „Egen frisure fra facepacket“ bruges frisuren fra spillerens ansigt, hvis den kan bruges. Den kan være ældre end dit foto.

## 32. Nyt i version 0.85

- Batchtilstand: undermapper er hold. En forhåndsvisning viser, hvad der bygges; du kan sætte hold, udelade fotos og vælge spillere. Ansigter gemmes i output/hold/ID; eksisterende springes over. 3D: fanen „Kamera“ har skydere og viser alle taster.
- På fanen „Kamera“: drej lyset frit (materialevisning), vis fotoet i hjørnet, eller læg det halvgennemsigtigt over hovedet i visningen „Forfra“.

## 33. Nyt i version 0.86

- Batchens forhåndsvisning viser fotokontrollen for hvert foto, og bagefter kommer en rapport (også gemt som tekstfil). På fanen „Kamera“ kan du vælge et sidefoto til en sidevisning og justere det med fire skydere.

## 34. Nyt i version 0.87

- Ligamapper: liga/hold/foto. I forhåndsvisningen kan du skifte et foto, og fra rapporten kan du bygge de mislykkede igen. I 3D viser „Før | Efter“ begge tilstande, og sidefotoet kan trækkes med musen.

## 35. Nyt i version 0.87.1

- Fotokontrollens begrundelser vises på dit sprog. Lyslisten viser „Eget lys“, et billede valgt med „Andet foto“ huskes ved ansigtet, og tastlisten skelner mellem drejning og hældning.

## 36. Nyt i version 0.88

- **Tema:** Grafit (premium mørk).
- **3D Workspace:** Stor visning (F), Zoom på ansigtet (G).
- **Fotoværktøjer:** Spejlvend, Ret op, Beskær (træk en ramme), Lysstyrke, Kontrast, Skarphed; Ret øjne og mund. Der gemmes en kopi; originalen ændres ikke.
- **Pause:** Sat på pause. „Fortsæt“ bygger det næste ansigt.
- **Tjek minifaces:** Uden miniface; Samme billede for flere spillere.
- **Sammenlign ansigter:** Vælg to til fire ansigter.
- **Ressourcer:** Højreklik: favorit. Træk en flise til forhåndsvisningen eller „Face Editor“ for at bruge den.

## 37. Nyt i version 0.89

- **Hair Studio:** Nye frisurekategorier: Crew Cut, French Crop, Textured Crop, Midterskilning, Sideskilning, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Krøllet, Bølget.
- Tildel: klik på en frisure, og vælg under „Egen kategori“. De nye kategorier er tomme, indtil du tildeler; én pr. frisure. De virker også i asset-browseren og ved skift af hår.
- Kort, mellemlangt og langt bestemmes nu efter hårets længde; skægget tæller ikke. Indlæs biblioteket igen én gang i asset-browseren.
- „Meget kort“ finder igen frisurer, også når der bygges fra fotos.
- **Frisurebibliotek:** Kategorier til venstre, frisurer på et neutralt hoved, visning forfra eller bagfra, tre størrelser. Et klik viser frisuren på dit ansigt; der skrives først til en kopi.
- Skift af hår: nogle hoveder med langt hår får ikke længere en plet i nakken efter en kort frisure.
- Mange frisurer er nu forsorteret efter stil (forslag skønnet ud fra billeder). Dit eget valg går altid forud.
- Tomme kategorier vises ikke længere.
- Baggrundstjekket af pakker hopper ikke længere tilbage til side 1, når intet er ændret.
- Indlæsning af biblioteket ses nu også nederst i hovedvinduet.
- Et spørgsmålstegn under en frisure i en stilkategori betyder, at stilen kun er et forslag.
- Håreditor i Hair Studio: filtrerer eksisterende frisurer efter længde, struktur, volumen, skilning og sider.

## 38. Nyt i version 0.90

- **⚡ Face med 1 klik …** ◀
- **Face Editor:** Tilføj fotos ▾ · Rediger foto ▾
- **Hovedvindue:** Automatisk (skærm) ⛶
- **Foto ved siden af** → 3D Workspace
- **Rynker / alder**, også som relief (tjek i spillet) → Afstem huden
- **Pipette: hudtone fra billede …** → Afstem huden
- **Spejlvend frisure** → Frisurebibliotek
- **Slet forhåndsvisninger** → Ydelse og hardware
- **Importer ansigtspakke fra ZIP …**
- **Indsæt billede fra udklipsholderen (Ctrl+V)**
- **Rediger i Blender:** Blender åbner med ansigt og hår. Form og gem med Ctrl+S. Tilføj eller slet ikke punkter.
- **Rediger i Blender:** Ikke overført – ansigtet er uændret: Et objekt mangler eller er omdøbt; Flader eller punkternes rækkefølge er ændret. Ansigtet er ændret i mellemtiden. Åbn det i Blender igen.
- **+1:** Samme frisure også hos
- **Kan ikke bruges som frisure:** Dette filter under Assets viser disse ansigter; klik på et for at se årsagen.
- Nogle hoveder er bygget anderledes end de andre. Passer hovedbunden ikke, tilbydes frisuren ikke; filteret viser årsagen.
- **Tilknyt et frisurebibliotek:** Filerne bliver, hvor de er; intet kopieres.
- **Fjern pandebånd:** Når programmet selv vælger frisuren, spejlvendes den, så den passer til billedet, og pandebåndet udelades.
- **Kun overskæg:** Når skægget overtages, kan du også tage kun overskægget eller kun skægget på hage og kinder (kun skæg med egne 3D-dele).
- **Forudindstillinger (medfølger):** Medfølgende skabeloner indeholder kun tal, ingen frisure. Mangler originalen, vælges den mest lignende fra dine mapper, eller ingen, hvis intet passer. Den første søgning kan tage nogle minutter.
- Øjendele i hårmodellen udelades ved skift. Ansigtet beholder sine egne øjne.
- **Før og efter side om side:** I frisurebiblioteket bladrer piletasterne gennem frisurerne.
- **Tabsfri lagring:** Når en tekstur gemmes, beregnes kun de ændrede 4×4-blokke igen; resten forbliver uændret.
- Før en tekstur gemmes, viser programmet format, opløsning, filstørrelse og andelen af ændret område.
- I teksturstudiet viser UV-linjerne, hvor modellerne ligger på teksturen, og hvor mange trekanter der ligger udenfor.
- Lagstudiet husker lagene pr. ansigt og tekstur og viser dem igen næste gang; facepacken forbliver uændret.
- **Skarp visning:** Gælder fra næste start. Ved 125 eller 150 % Windows-skalering bliver teksten skarp; billeder virker forholdsvis mindre.
- Kører flere opgaver samtidig, viser sidefoden hver for sig; der er en stopknap til bygning af ansigter.
- **Luk computeren bagefter:** afkrydsningsfelt ved siden af stopknappen. Efter bygningen lukker computeren efter 60 sekunders nedtælling; „Luk ikke“ annullerer. Efter stop forbliver den tændt. Feltet er slået fra ved hver programstart.
- Batch-tilstand → **Hele holdet**
- **Flere mapper:** Efter den første mappe spørger „Hele holdet“, om der skal tilføjes en til. Med flere mapper er en mappe uden undermapper sit eget hold med mappens navn.
- **Flere ansigter på én gang:** Når flere ansigter bygges, laves op til 4 samtidig, hvis hukommelse og processor rækker. Ikke med „bedste af 8“, strømbesparelse eller i projekter.
- **Klubmappe:** Et ansigt med hold (indtast hold-ID/navn, „Brug“) bygges i `output\<navn>`, ellers direkte i outputmappen. Allerede byggede flyttes ikke.
- **Holdbilleder:** Efter „Hele holdet“ har holdets mappe `Screenshots` med et billede pr. spiller og `squad_overview.png` med alle (kræver rendering af resultatet).
- **Valg af frisure:** Hovedbeskyttelse og hårbånd vælges ikke længere automatisk; dreadlocks og fletninger kun, når intet andet passer, eller spillerens eget hoved har dem. I frisurevinduet kan du stadig vælge enhver frisure.
- **Øjne:** Når hovedet tilpasses fotoet, holdes begge øjne lige langt fra midten, i samme højde og dybde, så spilleren ikke skeler i spillet. Byg tidligere ansigter igen.
- **Kvalitetsrapport:** Under "Eksport" tjekker "Kvalitetsrapport" de valgte (ellers alle) ansigter: filer, teksturer, miniansigter, afvigelser fra fotoet, hold og eksportmål. Kun det, du klikker på, ændres.
- **Hvad skal blive i holdmappen?** Når "Hele holdet" startes, vælger du, hvad der bliver i holdmappen ud over spillermapperne og "Screenshots". Der slettes kun efter en helt vellykket bygning.
- "Kvalitetsrapport" tjekker også mesh og øjne, markerer øjne og hår i 3D og kan rette øjnene med sikkerhedskopi. Fejl vises igen før eksport.
- Skæg fra en anden donor (ID, tom = intet) („Vælg skæg efter billede“) Overskæg · Hageskæg · Fuldskæg: „Søg i det hele“. „Passer til fotoet“. Hele skægget / Kun overskæg / Kun hage og kinder.
- Overensstemmelse med fotoet: 0–100 af 100.
- Forbedr automatisk (flere min.).
- **Trupoversigt:** Klik på et ansigt for at åbne editoren. Det, der kræver arbejde, står først.
- **Find manglende:** CSV-liste med navn eller ID, hold og evt. styrke. Uden ID søges navnet i Player.bin. Dobbeltklik åbner billedsøgningen.
- **Opret facepack:** ZIP-filen indeholder spilfiler, miniansigter, et billede, spillerlisten og vejledning på tysk og engelsk. Fotos er ikke med.
- **Overtag hold**
- **Flere fotos:** To til fire fotos forfra forbedrer hovedets form. Alle skal vise samme spiller.
