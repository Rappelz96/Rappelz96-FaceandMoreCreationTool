# Rappelz96 FaceandMore CreationTool – Veiledning for nybegynnere

> Oversatt av assistenten, ikke gjennomgått av morsmålsbrukere. Mal: [TUTORIAL_en.md](TUTORIAL_en.md). Beskrevet versjon: **0.69.0 (beta)**.

Programmet lager ansikter til PES 2021 / Football Life (Windows) ut fra bilder.

> **Viktig**: du trenger **dine egne PES-ansiktsmapper** (ansikter og frisyrer). Spillfiler, `Player.bin` og bilder følger ikke med. Programmet **rører aldri spillmappen**: ferdige ansikter kopierer du selv. Ta en sikkerhetskopi først.

## 1. Installasjon
1. Last ned den komplette Windows-pakken under **Releases** på GitHub, og pakk ut **hele mappen** et sted du har skrivetilgang (ikke «Program Files»).
2. Start `Rappelz96-FaceandMoreCreationTool.exe` eller `Start_FaceForge.bat`. Python trengs ikke.
3. Bruk en **ny mappe** for hver ny beta.

## 2. Første oppstart
Åpne **Innstillinger**; veiviseren leder deg: ansiktsmapper, **utdatamappe**, `Player.bin` (valgfritt), ansiktspakker (flere gir bedre forslag), ytelse (CPU/GPU), språk og tema (også **Cyber Blue**). **Startsiden** viser siste ansikter og prosjekter, siste eksporter og en diagnose.

## 3. Lage et ansikt fra et bilde
1. Siden **Bilder**: dra bilder inn i listen.
2. Skriv inn **spiller-ID** (mappenavn) og navn.
3. Godt bilde: forfra, jevnt lys, stort ansikt, lukket munn. Profilbilder hjelper.
4. **Hjelpelinjer** over bildet: oval, øyelinje, midtakse, tredjedeler; helningen vises.
5. Start **Opprett** eller **Opprett alle**; fremdrift og gjenstående tid vises. Etter det første ferdige ansiktet blir gjenstående tid mer nøyaktig; programmet husker tiden per ansikt.
6. Til slutt viser listen med **merknader** (åpen munn, usikker frisyre …) hva som ikke stemmer med bildet ennå.
Ansiktene ligger i utdatamappen (én mappe per ID). **Les inn utdatamappe …** henter dem tilbake.

## 4. Etterarbeid (editor)
Høyreklikk på et ansikt → etterarbeid. Glidere for **farge** og **form**; **før/etter**; verdiene er **alltid absolutte fra originalen** (ingenting summeres; alt på null = original). Gjenbrukbare **profiler**; **Bruk profil på utvalget …** (høyreklikk, flere ansikter) med fremdrift, rapport og **Angre**. Retusjeringspensel, automatisk flekkretting, jevnere hudtone. Sjekk **øynene** etter formendringer.

## 5. 3D-vinduet
Venstre museknapp: roter; høyre: flytt; hjul: zoom. Visninger (foran/venstre/høyre/ovenfra) øverst til høyre, verktøylinje nederst. Sammenligningsboksen viser lagret tilstand. Deler hver for seg (hodebunn, hår, skjegg). **Tilpass hår / skjegg**: små, begrensede justeringer (±5 mm, 95–105 %, ±5°). Skulpturpensel: **Lagre kopi**; originalen overskrives ikke.

## 6. Øynene
**Høyde (X)**: positiv = **opp**; **dybde (Y)**: positiv = **bakover** – *bekreftet i spillet*. **Avstand (Z)**: motsatt for hvert øye – *utledet fra bilder*. Steg på 0,005 synes allerede tydelig; koble, speil, gjennomsnitt, angre/gjør om (Ctrl+Z / Ctrl+Y), diagnose og et **3D-visning**-vindu med fem visninger. Før lagring tas en sikkerhetskopi av `face.fpk`.

## 7. Teksturstudio
Teksturliste, miniatyrstrimmel, kanalene RGBA/RGB/R/G/B/A rå (uten tolkning), før/etter-glider, **eksporter PNG** og **importer PNG til en kopi** (bare samme størrelse; originalen forblir urørt). *Bekreftet i spillet: en importert tekstur vises.* Omskriving gir lett komprimeringsstøy.

## 8. Minifacestudio
Miniface er spillerens lille bilde (lagoppstilling, spillerkort). Velg et bilde, still inn zoom og forskyvning og lagre `player_<ID>.dds` (256×256, DXT5); den gamle blir `.backup`. *Format, sti og gjennomsiktighet bekreftet i spillet.* I en mod: `common\render\symbol\player\<ID>.dds`.

## 9. Ressurser, prosjekter, lag
**Ressurser**: bla gjennom ansikter og frisyrer (søk, kategorier, fargefilter, favoritter). **Prosjekter**: lagring med versjoner, arkiver. **Tildel lag …**: ID og navn skriver du selv; ved eksport kan det lages én mappe per lag.

## 10. Eksport
Mappe eller ZIP, med en layout (A–D). Før hver eksport kontrollerer **eksportsjekken** ødelagte ansikter, manglende teksturer, doble eller ugyldige ID-er og eksisterende mål: **feil** stopper, **merknader** spør; et erstattet mål beholdes som `.backup`-mappe. Deretter kopierer **du** mappen til spillets mod, f.eks. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, og åpner spillerskjermen på nytt.

## 11. Oppdateringer
**Innstillinger → Oppdateringer**: søk, installer fra nettet eller ZIP; sikkerhetskopi før installasjon, gjenoppretting mulig. Dette er en beta: lagre viktige ansikter separat.

## 12. Hvis noe går galt
Ansikt ≠ bilde: les merknadene, bedre bilde, rett i editoren. Flekker: automatisk retting/pensel. Frisyre: annet valg under Ressurser. Øyne: små steg + 3D-visning. Eksport stoppet: ta tak i sjekklisten. Ingenting endres i spillet: riktig modmappe? riktig ID? Åpne spillerskjermen på nytt.

## 13. Hva er verifisert i spillet (0.69.0, ett ansikt)
**Bekreftet**: øyeaksene X og Y, teksturimport, miniface-filen. **Testet, ikke verifisert i spillet**: resten. **Ennå ikke**: speiling av hår.

## 14. Nytt i versjon 0.68

- **Hårbytte:** Overfører håret (og om ønsket skjegget) fra et annet ansikt til ditt. Hårfargen kan velges, også fritt med fargevelgeren. «Før / etter» bytter visning, og gode innstillinger lagrer du som forhåndsinnstilling. Er «Ta med donorens skjegg» av, blir selv fullskjegg borte.
- **Tilpass huden:** I 3D-arbeidsområdet finnes knappen «Tilpass huden …». Den jevner ut hudtone, glans og farge på bryn og øyelokk, viser forhåndsvisning på 3D-hodet og skriver resultatet til en kopi.
- **Tilpass hår / skjegg automatisk:** Knappen «Tilpass automatisk (1 klikk)» stiller inn glidebryterne for deg. Angre med Ctrl+Z.
- **Sammenligningsvisning:** Foto og ansikt kan legges oppå hverandre eller side om side. Den viser også som før / etter hva en endring gjorde med ansiktet.
- **Hud fra bilder:** Glans og oransje toner på bryn og øyelokk dempes når et ansikt lages, og fargen tilpasses resten av huden.
- **Status for kontrollen:** Bekreftet i spillet: hudglans og farge på bryn og øyelokk, hårbytte med og uten fullskjegg. Bare testet, ikke sett i spillet: Tilpass huden, automatisk tilpasning, sammenligningsvisning, forhåndsinnstillinger for hårbytte.

## 15. Nytt i versjon 0.69

- **Pasform i sammenligningsvisningen:** én verdi viser hvor godt hodet passer til bildet; adskilt beinstrukturen (kinnben, panne, hake, neseryg), ansiktets tredjedeler og symmetrien.
- **Søk etter bedre passende hode:** først nærmeste hudtone, så formen. «Bruk som basishode» setter det som basis for nye ansikter.
- **Bilde til ansikt:** bart og haketstore gjenkjennes, huden får fine porer, bleke bryn blir kraftigere. Skjeggfargen fra bildet gjelder bare donorer med egen skjeggtekstur.
- **Teststatus:** sett i spillet: hodesøk med passende hudtone. Bare testet: porer, bryn, skjeggfarge, nye målepunkter.

## 16. Nytt i versjon 0.69.1

- **Skarpere 3D-visning:** når du slutter å dreie, tegnes bildet på nytt i bakgrunnen i to trinn, større. Under Innstillinger → Ytelse velger du «3D-visning»: Rask, Balansert eller Høyeste kvalitet.
- **Grafikkort:** med pakken `moderngl` hjelper grafikkortet til med å tegne 3D-bildet; ellers brukes prosessoren automatisk. Modusen «CPU» eller «Strømsparing» slår av grafikkortet.
- **Frisyreforhåndsvisning:** i 3D-vinduet «Bytt hår» velger du en kategori (Kort, Middels, Langt, Mye volum, Hestehale/knute, Raggkort, Uten hår, Skjegg), ser forhåndsvisninger og setter en frisyre på ansiktet. «Legg til frisyremappe …» fyller kategoriene.
- **Innlasting og OK:** mens forhåndsvisninger lastes og en frisyre beregnes, viser en linje i vinduet og i statuslinjen på 3D-siden fremdriften. «OK» skriver den valgte frisyren til en kopi og lukker vinduet; originalen endres ikke.
- **Lag i ansiktsredigereren:** i kortet «Grunnlag» skriver du lag-ID og lagnavn og klikker «Ta med» – gjelder de markerte ansiktene. I «Finn spiller» står laget ved siden av spiller-ID-en; dobbeltklikk på kolonnen «Lag» åpner «Tildel lag».
- **Kommandoer og hjelp i 3D-vinduet:** knappen «Hjelp og kommandoer» er alltid synlig. Skriv f.eks. «varmere hud», «større ører», «bredere munn», «øyne nærmere», «tilpass hud» eller «bytt hår». «Tilpass automatisk» virker med ett klikk, også uten markering.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Tilpass hudtone til fotoet** / **Demp øyenbryn** (på som standard): etter bygging måles hudtonen mot bildet og justeres, og for mørke øyenbryn dempes.
- **Jevn ut huden** / **Jevn ut ringer rundt øynene** (av som standard): for kontrastrike bilder; jevner ut hudflekker og mørke ringer under øynene.
- **Skjegg, hår, lys:** ansiktet får bare frisyredonorens helskjegg når bildet selv viser et; bart og hakeskjegg kommer fra bildet. Langt lyst hår blir ikke lenger gjort mørkt. Utjevning av huden beholder lys og skygge fra bildet.
- **Velg den beste av 8 frisyrer (tar lengre tid):** Med automatisk frisyre bygger verktøyet 8 varianter (ca. 4 minutter per ansikt) og beholder den beste.
- **Sammenlign varianter** – i ansiktsredigereren: viser alle varianter med hva som avviker fra bildet. «Bruk denne» bygger ansiktet på nytt med den frisyren.

## 18. Nytt i versjon 0.71

- Automatisk: hårstrå malt på pannen til basishodet fjernes. Lys blond måles fra den lyse delen av håret.
- **Sjekk kvaliteten** (Face Editor): viser om filene er komplette, hva som avviker fra bildet og hva du kan gjøre. Det bekrefter ikke utseendet i spillet.
- Variantvinduet viser bildet ditt først til sammenligning.

## 19. Nytt i versjon 0.72

- Valg av frisyre: donorer med hengende fletter eller hårstrå utelates når bildet ditt ikke viser noen.

## 20. Nytt i versjon 0.73

- Med skjermkort er 3D-visningen mye raskere og holder seg skarp under dreiing. Uten virker den som før.

## 21. Nytt i versjon 0.74

- Etter en oppdatering viser et vindu nyhetene (på engelsk); åpne det igjen fra hjelpen (F1). En knapp der kopierer systeminfo til feilrapporter.

## 22. Nytt i versjon 0.75

- På siden «Eksport» er det nå bare knappen «Installer i spillet» som installerer i spillet: den tar vare på det som erstattes, kan angre og tilbyr å legge til den manglende linjen i sider.ini.
- Doble knapper er fjernet: bruk sidefeltet, topplinjen og F1.
- Det søkes etter oppdateringer høyst hver 12. time; en ny versjon vises som en knapp nede til høyre.
- I lave vinduer er oppsettet tettere, slik at du må rulle mindre.

## 23. Nytt i versjon 0.76

- Vinduet med ansiktspakker viser den lagrede listen med en gang og søker mye raskere etter endringer. «Søk etter nye pakker nå» søker på nytt når du vil.

## 24. Nytt i versjon 0.77

- Innstillingene har nå en «Ytelsesprofil». Automatisk valg følger PC-en din; endrer du 3D-visningen eller hurtiglageret selv, beholdes verdiene dine. Ferdige ansikter er like med alle profiler.

## 25. Nytt i versjon 0.78

- På små eller skalerte skjermer får vinduer og 3D-verktøy nå plass: knapper flyttes til en ny linje, og høye kolonner kan rulles.

## 26. Nytt i versjon 0.79

- Etter en handling viser statuslinjen om den ble fullført eller feilet, med prosent der noe telles. Installasjon i spillet har en fremdriftslinje.

## 27. Nytt i versjon 0.80

- Dialoger og verktøyvinduer åpnes der du forlot dem; vinduer som kan skaleres, husker også størrelsen.

## 28. Nytt i versjon 0.81

- «Face med 1 klikk» (startsiden og bildelinjen): velg bilder og få ferdige ansikter. Ingenting installeres i spillet.
- For mørke eller varmtonede bilder og harde skygger på den ene siden av ansiktet jevnes ut før fargene leses; bildefilen endres ikke.

## 29. Nytt i versjon 0.82

- 3D-arbeidsområdet har fanen «Hair Studio»: velg en frisyre fra ansiktsbiblioteket, still inn farge, plassering og størrelse, lagre som mal og skriv med «Skriv til en kopi». Uten grafikkort roterer hodet nå mye jevnere.

## 30. Nytt i versjon 0.83

- Med FLAME-valget fjernes et smil eller en åpen munn på bildet delvis fra hodeformen.

## 31. Nytt i versjon 0.84

- Spillere gjenkjennes bedre ut fra filnavnet. Statuskolonnen viser usikre og flertydige treff; dobbeltklikk for å velge spilleren, og programmet husker det. Med „Egen frisyre fra facepacken“ brukes frisyren fra spillerens ansikt hvis den kan brukes. Den kan være eldre enn bildet ditt.

## 32. Nytt i versjon 0.85

- Batchmodus: undermapper er lag. En forhåndsvisning viser hva som bygges; du kan sette lag, utelate bilder og velge spillere. Ansikter lagres i utdata/lag/ID; eksisterende hoppes over. 3D: fanen „Kamera“ har glidere og viser alle taster.
- I fanen „Kamera“: drei lyset fritt (materialvisning), vis bildet i hjørnet eller legg det halvgjennomsiktig over hodet i visningen „Forfra“.

## 33. Nytt i versjon 0.86

- Forhåndsvisningen av batchen viser fotosjekken for hvert bilde, og etterpå kommer en rapport (også lagret som tekstfil). I fanen „Kamera“ kan du velge et sidebilde til en sidevisning og justere det med fire glidere.

## 34. Nytt i versjon 0.87

- Ligamapper: liga/lag/bilde. I forhåndsvisningen kan du bytte et bilde, og fra rapporten bygge de mislykkede på nytt. I 3D viser „Før | Etter“ begge tilstander, og sidebildet kan dras med musen.

## 35. Nytt i versjon 0.87.1

- Begrunnelsene fra fotosjekken vises på ditt språk. Lyslisten viser „Eget lys“, bildet valgt med „Annet bilde“ huskes ved ansiktet, og tastelisten skiller mellom dreining og helling.

## 36. Nytt i versjon 0.88

- **Tema:** Grafitt (premium mørk).
- **3D Workspace:** Stor visning (F), Zoom til ansiktet (G).
- **Fotoverktøy:** Speilvend, Rett opp, Beskjær (dra en ramme), Lysstyrke, Kontrast, Skarphet; Rett øyne og munn. En kopi lagres; originalen endres ikke.
- **Pause:** Satt på pause. «Fortsett» bygger neste ansikt.
- **Sjekk minifaces:** Uten miniface; Samme bilde for flere spillere.
- **Sammenlign ansikter:** Velg to til fire ansikter.
- **Ressurser:** Høyreklikk: favoritt. Dra en flis til forhåndsvisningen eller «Face Editor» for å bruke den.

## 37. Nytt i versjon 0.89

- **Hair Studio:** Nye frisyrekategorier: Crew Cut, French Crop, Textured Crop, Midtskill, Sideskill, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Krøllete, Bølgete.
- Tildel: klikk på en frisyre og velg under «Egen kategori». De nye kategoriene er tomme til du tildeler; én per frisyre. De gjelder også i ressursleseren og ved bytte av hår.
- Kort, halvlangt og langt bestemmes nå av hårlengden; skjegget teller ikke. Les inn biblioteket på nytt én gang i ressursleseren.
- «Kortklipt» finner frisyrer igjen, også når du bygger fra bilder.
- **Frisyrebibliotek:** Kategorier til venstre, frisyrer på et nøytralt hode, visning forfra eller bakfra, tre størrelser. Ett klikk viser frisyren på ansiktet ditt; det skrives først til en kopi.
- Bytte hår: noen hoder med langt hår får ikke lenger en flekk i nakken etter en kort frisyre.
- Mange frisyrer er nå forhåndssortert etter stil (forslag vurdert ut fra bilder). Ditt eget valg går alltid foran.
- Tomme kategorier vises ikke lenger.
- Bakgrunnssjekken av pakker hopper ikke lenger til side 1 når ingenting er endret.
- Innlesing av biblioteket vises nå også nederst i hovedvinduet.
- Et spørsmålstegn under bildet i en stilkategori betyr at stilen bare er et forslag.
- Håreditor i Hair Studio: filtrerer eksisterende frisyrer etter lengde, tekstur, volum, skill og sider.

## 38. Nytt i versjon 0.90

- **⚡ Face med 1 klikk …** ◀
- **Face Editor:** Legg til bilder ▾ · Rediger bilde ▾
- **Hovedvindu:** Automatisk (skjerm) ⛶
- **Foto ved siden av** → 3D Workspace
- **Rynker / alder**, også som relieff (sjekk i spillet) → Tilpass huden
- **Pipette: hudtone fra bilde …** → Tilpass huden
- **Speilvend frisyre** → Frisyrebibliotek
- **Slett forhåndsvisninger** → Ytelse og maskinvare
- **Importer ansiktspakke fra ZIP …**
- **Lim inn bilde fra utklippstavlen (Ctrl+V)**
- **Rediger i Blender:** Blender åpnes med ansikt og hår. Form og lagre med Ctrl+S. Ikke legg til eller slett punkter.
- **Rediger i Blender:** Ikke overført – ansiktet er uendret: Et objekt mangler eller har fått nytt navn; Flater eller rekkefølgen på punktene er endret. Ansiktet er endret i mellomtiden. Åpne det i Blender på nytt.
- **+1:** Samme frisyre også hos
- **Kan ikke brukes som frisyre:** Dette filteret under Assets viser disse ansiktene; klikk på ett for å se årsaken.
- Noen hoder er bygd opp annerledes enn de andre. Passer ikke hodebunnen, tilbys ikke frisyren; filteret oppgir årsaken.
- **Koble til et frisyrebibliotek:** Filene blir der de er; ingenting kopieres.
- **Fjern pannebånd:** Når programmet selv velger frisyren, speilvendes den etter bildet og pannebåndet utelates.
- **Kun bart:** Når skjegget tas over, kan du også ta bare barten eller bare skjegget på hake og kinn (kun skjegg med egne 3D-deler).
- **Forhåndsinnstillinger (medfølger):** Medfølgende maler inneholder bare tall, ingen frisyre. Mangler originalen, velges den mest like fra mappene dine, eller ingen hvis ingenting passer. Det første søket kan ta noen minutter.
- Øyedeler i hårmodellen utelates ved bytte. Ansiktet beholder sine egne øyne.
- **Før og etter side om side:** I frisyrebiblioteket blar piltastene gjennom frisyrene.
- **Tapsfri lagring:** Når en tekstur lagres, beregnes bare de endrede 4×4-blokkene på nytt; resten forblir uendret.
- Før en tekstur lagres, viser programmet format, oppløsning, filstørrelse og andelen endret område.
- I teksturstudioet viser UV-linjene hvor modellene ligger på teksturen, og hvor mange trekanter som ligger utenfor.
- Lagstudioet husker lagene per ansikt og tekstur og viser dem igjen neste gang; facepacken forblir uendret.
- **Skarp visning:** Gjelder fra neste oppstart. Ved 125 eller 150 % Windows-skalering blir teksten skarp; bilder virker forholdsvis mindre.
- Kjører flere oppgaver samtidig, viser bunnteksten hver for seg; bygging av ansikter kan stoppes.
- **Slå av etterpå:** avkryssingsboks ved siden av stoppknappen. Etter byggingen slås PC-en av etter 60 sekunders nedtelling; «Ikke slå av» avbryter. Etter stopp blir den stående på. Boksen er av ved hver programstart.
- Batchmodus → **Hele laget**
- **Flere mapper:** Etter den første mappen spør «Hele laget» om en til skal legges til. Med flere mapper er en mappe uten undermapper et eget lag med mappens navn.
- **Flere ansikter samtidig:** Når flere ansikter bygges, lages opptil 4 samtidig hvis minne og prosessor strekker til. Ikke med «beste av 8», strømsparing eller i prosjekter.
- **Klubbmappe:** Et ansikt med lag (skriv inn lag-ID/navn, «Bruk») bygges i `utdata\<navn>`, ellers rett i utdatamappen. Allerede bygde flyttes ikke.
- **Lagbilder:** Etter «Hele laget» har lagets mappe `Screenshots` med ett bilde per spiller og `squad_overview.png` med alle (krever rendering av resultatet).
- **Valg av frisyre:** Hodebeskyttelse og hårbånd velges ikke lenger automatisk; dreadlocks og fletter bare når ingenting annet passer eller spillerens eget hode har dem. I frisyrevinduet kan du velge hvilken som helst.
- **Øyne:** Når hodet tilpasses bildet, holdes begge øynene like langt fra midten, i samme høyde og dybde, så spilleren ikke skjeler i spillet. Lag tidligere ansikter på nytt.
- **Kvalitetsrapport:** Under «Eksport» sjekker «Kvalitetsrapport» valgte (ellers alle) ansikter: filer, teksturer, miniansikter, avvik fra bildet, lag og eksportmål. Bare det du klikker på, endres.
- **Hva skal bli i lagmappen?** Når du starter «Hele laget», velger du hva som blir i mappen i tillegg til spillermappene og «Screenshots». Det slettes bare etter en helt vellykket bygging.
- «Kvalitetsrapport» sjekker også mesh og øyne, ringer inn øyne og hår i 3D og retter øynene med sikkerhetskopi. Feil vises igjen før eksport.
- Skjegg fra en annen donor (ID, tom = ingen) („Velg skjegg etter bilde“) Bart · Hakeskjegg · Helskjegg: „Søk i alt“. „Passer til bildet“. Hele skjegget / Kun bart / Kun hake og kinn.
- Samsvar med bildet: 0–100 av 100.
- Forbedre automatisk (flere min).
- **Troppsoversikt:** Klikk på et ansikt for å åpne editoren. Det som trenger arbeid, står først.
- **Finn manglende:** CSV-liste med navn eller ID, lag og eventuelt styrke. Uten ID søkes navnet i Player.bin. Dobbeltklikk åpner bildesøket.
- **Lag facepack:** ZIP-filen inneholder spillfilene, miniansikter, et bilde, spillerlisten og veiledning på tysk og engelsk. Bilder av spillerne følger ikke med.
- **Overta lag**
- **Flere bilder:** To til fire bilder forfra forbedrer hodeformen. Alle må vise samme spiller.
