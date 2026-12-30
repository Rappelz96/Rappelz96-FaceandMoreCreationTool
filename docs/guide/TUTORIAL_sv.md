# Rappelz96 FaceandMore CreationTool – Handledning för nybörjare

> Översatt av assistenten, inte granskad av modersmålstalare. Förlaga: [TUTORIAL_en.md](TUTORIAL_en.md). Beskriven version: **0.69.0 (beta)**.

Programmet skapar ansikten till PES 2021 / Football Life (Windows) utifrån foton.

> **Viktigt**: du behöver **egna PES-ansiktsmappar** (ansikten och frisyrer). Spelfiler, `Player.bin` och foton medföljer inte. Programmet **rör aldrig spelmappen**: färdiga ansikten kopierar du själv. Gör först en säkerhetskopia.

## 1. Installation
1. Hämta det kompletta Windows-paketet under **Releases** på GitHub och packa upp **hela mappen** på en plats där du får skriva (inte «Program Files»).
2. Starta `Rappelz96-FaceandMoreCreationTool.exe` eller `Start_FaceForge.bat`. Python behövs inte.
3. Använd en **ny mapp** för varje ny beta.

## 2. Första start
Öppna **Inställningar**; guiden leder dig: ansiktsmappar, **utdatamapp**, `Player.bin` (valfritt), ansiktspaket (fler ger bättre förslag), prestanda (CPU/GPU), språk och tema (även **Cyber Blue**). **Startsidan** visar senaste ansikten och projekt, senaste exporter och en diagnos.

## 3. Skapa ett ansikte från ett foto
1. Sidan **Foton**: dra foton till listan.
2. Ange **spelar-ID** (mappnamn) och namn.
3. Bra foto: framifrån, jämnt ljus, stort ansikte, stängd mun. Profilfoton hjälper.
4. **Hjälplinjer** över fotot: oval, ögonlinje, mittaxel, tredjedelar; lutningen visas.
5. Starta **Skapa** eller **Skapa alla**; förlopp och återstående tid visas. Efter det första färdiga ansiktet blir återstående tid mer exakt; programmet kommer ihåg tiden per ansikte.
6. Till slut visar listan med **anmärkningar** (öppen mun, osäker frisyr …) vad som ännu inte stämmer med fotot.
Ansiktena ligger i utdatamappen (en mapp per ID). **Läs in utdatamapp …** hämtar tillbaka dem.

## 4. Efterarbete (redigerare)
Högerklicka på ett ansikte → efterarbete. Reglage för **färg** och **form**; **före/efter**; värdena är **alltid absoluta från originalet** (inget adderas; allt på noll = original). Återanvändbara **profiler**; **Använd profil på markering …** (högerklick, flera ansikten) med förlopp, rapport och **Ångra**. Retuschpensel, automatisk fläckrättning, jämnare hudton. Kontrollera **ögonen** efter formändringar.

## 5. 3D-fönstret
Vänster musknapp: rotera; höger: flytta; hjul: zooma. Vyer (fram/vänster/höger/ovan) uppe till höger, verktygsfält nere. Jämförelserutan visar sparat läge. Delar separat (hårbotten, hår, skägg). **Anpassa hår / skägg**: små, begränsade justeringar (±5 mm, 95–105 %, ±5°). Skulpteringspensel: **Spara kopia**; originalet skrivs inte över.

## 6. Ögonen
**Höjd (X)**: positivt = **uppåt**; **djup (Y)**: positivt = **bakåt** – *bekräftat i spelet*. **Avstånd (Z)**: motsatt för varje öga – *härlett ur bilder*. Steg på 0,005 syns redan tydligt; länka, spegla, medelvärde, ångra/gör om (Ctrl+Z / Ctrl+Y), diagnos och ett **3D-vy**-fönster med fem vyer. Före sparning görs en säkerhetskopia av `face.fpk`.

## 7. Texturstudio
Texturlista, miniatyrremsa, kanalerna RGBA/RGB/R/G/B/A råa (utan tolkning), före/efter-reglage, **exportera PNG** och **importera PNG till en kopia** (bara samma storlek; originalet förblir orört). *Bekräftat i spelet: en importerad textur syns.* Omskrivning ger lätt komprimeringsbrus.

## 8. Minifacestudio
Miniface är spelarens lilla bild (laguppställning, spelarkort). Välj ett foto, ställ in zoom och förskjutning och spara `player_<ID>.dds` (256×256, DXT5); den gamla blir `.backup`. *Format, sökväg och transparens bekräftade i spelet.* I en mod: `common\render\symbol\player\<ID>.dds`.

## 9. Tillgångar, projekt, lag
**Tillgångar**: bläddra bland ansikten och frisyrer (sök, kategorier, färgfilter, favoriter). **Projekt**: sparande med versioner, arkiv. **Tilldela lag …**: ID och namn skriver du själv; vid export kan en mapp per lag skapas.

## 10. Export
Mapp eller ZIP, med en layout (A–D). Före varje export kontrollerar **exportkontrollen** trasiga ansikten, saknade texturer, dubbla eller ogiltiga ID och befintliga mål: **fel** stoppar, **anmärkningar** frågar; ett ersatt mål sparas som `.backup`-mapp. Sedan kopierar **du** mappen till spelets mod, t.ex. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, och öppnar spelarskärmen på nytt.

## 11. Uppdateringar
**Inställningar → Uppdateringar**: sök, installera från nätet eller ZIP; säkerhetskopia före installation, återställning möjlig. Detta är en beta: spara viktiga ansikten separat.

## 12. Om något går fel
Ansikte ≠ foto: läs anmärkningarna, bättre foto, rätta i redigeraren. Fläckar: automatisk rättning/pensel. Frisyr: annat val i Tillgångar. Ögon: små steg + 3D-vy. Export stoppad: åtgärda kontrollistan. Inget ändras i spelet: rätt modmapp? rätt ID? Öppna spelarskärmen igen.

## 13. Vad som är verifierat i spelet (0.69.0, ett ansikte)
**Bekräftat**: ögonaxlar X och Y, texturimport, miniface-filen. **Testat, ej verifierat i spelet**: resten. **Ännu inte**: spegling av hår.

## 14. Nytt i version 0.68

- **Hårbyte:** För över håret (och om du vill skägget) från ett annat ansikte till ditt. Hårfärgen kan väljas, även fritt med färgväljaren. ”Före / efter” växlar vyn och bra inställningar sparar du som förinställning. Är ”Ta med givarens skägg” avstängt blir även ett fullskägg borta.
- **Jämna ut huden:** I 3D-arbetsytan finns knappen ”Jämna ut huden …”. Den jämnar ut hudton, glans och färg på ögonbryn och ögonlock, visar en förhandsvisning på 3D-huvudet och skriver resultatet till en kopia.
- **Anpassa hår / skägg automatiskt:** Knappen ”Anpassa automatiskt (1 klick)” ställer in reglagen åt dig. Ångra med Ctrl+Z.
- **Jämförelsevy:** Foto och ansikte kan läggas över varandra eller sida vid sida. Den visar också som före / efter vad en ändring gjorde med ansiktet.
- **Hud från foton:** Glans och orange toner på ögonbryn och ögonlock dämpas när ett ansikte skapas, och färgen anpassas till resten av huden.
- **Kontrollens status:** Bekräftat i spelet: hudglans och färg på ögonbryn och ögonlock, hårbyte med och utan fullskägg. Bara testat, inte sett i spelet: Jämna ut huden, automatisk anpassning, jämförelsevy, förinställningar för hårbyte.

## 15. Nytt i version 0.69

- **Passning i jämförelsevyn:** ett värde visar hur väl huvudet passar fotot; separat benstrukturen (kindben, panna, haka, näsrygg), ansiktets tredjedelar och symmetrin.
- **Sök ett bättre passande huvud:** först närmaste hudton, sedan formen. ”Använd som basshuvud” sätter det som bas för nya ansikten.
- **Foto till ansikte:** mustasch och hakbit känns igen, huden får fina porer, bleka ögonbryn blir kraftigare. Skäggfärgen från fotot gäller bara donatorer med egen skäggtextur.
- **Teststatus:** sett i spelet: huvudsökning med passande hudton. Bara testat: porer, ögonbryn, skäggfärg, nya mätpunkter.

## 16. Nytt i version 0.69.1

- **Skarpare 3D-vy:** när du slutar vrida ritas bilden om i bakgrunden i två steg, större. Under Inställningar → Prestanda väljer du ”3D-vy”: Snabb, Balanserad eller Högsta kvalitet.
- **Grafikkort:** med paketet `moderngl` hjälper grafikkortet till att rita 3D-bilden; annars används processorn automatiskt. Läget ”CPU” eller ”Energisparläge” stänger av grafikkortet.
- **Förhandsvisning av frisyrer:** i 3D-fönstret ”Byt hår” väljer du en kategori (Kort, Medellångt, Långt, Mycket volym, Hästsvans/knut, Raggarkort, Utan hår, Skägg), tittar på förhandsvisningar och sätter en frisyr på ansiktet. ”Lägg till frisyrmapp …” fyller kategorierna.
- **Framsteg och OK:** medan förhandsvisningar läses in och en frisyr beräknas visar en stapel i fönstret och i statusraden på 3D-sidan framstegen. ”OK” skriver den valda frisyren till en kopia och stänger fönstret; originalet ändras inte.
- **Lag i ansiktsredigeraren:** i kortet ”Grund” skriver du lag-ID och lagnamn och klickar ”Ta över” – gäller de markerade ansiktena. I ”Sök spelare” står laget bredvid spelar-ID:t; dubbelklick på kolumnen ”Lag” öppnar ”Tilldela lag”.
- **Kommandon och hjälp i 3D-fönstret:** knappen ”Hjälp och kommandon” är alltid synlig. Skriv t.ex. ”varmare hud”, ”större öron”, ”bredare mun”, ”ögon närmare”, ”matcha hud” eller ”byt hår”. ”Anpassa automatiskt” fungerar med ett klick, även utan markering.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Anpassa hudtonen till fotot** / **Dämpa ögonbryn** (på som standard): efter bygget mäts hudtonen mot fotot och justeras, och för mörka ögonbryn dämpas.
- **Jämna ut huden** / **Jämna ut ringar runt ögonen** (av som standard): för kontrastrika foton; jämnar ut hudfläckar och mörka ringar under ögonen.
- **Skägg, hår, ljus:** ansiktet får frisyrdonatorns helskägg bara om fotot självt visar ett; mustasch och hakskägg kommer från fotot. Långt ljust hår görs inte längre mörkt. Utjämningen av huden behåller fotots ljus och skugga.
- **Välj den bästa av 8 frisyrer (tar längre tid):** Med automatisk frisyr bygger verktyget 8 varianter (cirka 4 minuter per ansikte) och behåller den bästa.
- **Jämför varianter** – i ansiktsredigeraren: visar alla varianter med vad som avviker från fotot. ”Använd denna” bygger om ansiktet med den frisyren.

## 18. Nytt i version 0.71

- Automatiskt: hårslingor målade på bashuvudets panna tas bort. Ljust blont mäts i den ljusa delen av håret.
- **Kontrollera kvaliteten** (Face Editor): visar om filerna är kompletta, vad som avviker från fotot och vad du kan göra. Det bekräftar inte utseendet i spelet.
- Variantfönstret visar först ditt foto som jämförelse.

## 19. Nytt i version 0.72

- Val av frisyr: donatorer med hängande flätor eller slingor väljs bort när ditt foto inte visar några.

## 20. Nytt i version 0.73

- Med grafikkort är 3D-vyn mycket snabbare och förblir skarp när den vrids. Utan fungerar den som tidigare.

## 21. Nytt i version 0.74

- Efter en uppdatering visar ett fönster nyheterna (på engelska); öppna det igen via hjälpen (F1). En knapp där kopierar systeminfo för felrapporter.

## 22. Nytt i version 0.75

- På sidan ”Export” är det nu bara knappen ”Installera i spelet” som installerar i spelet: den sparar det som ersätts, kan ångra och erbjuder att lägga till raden som saknas i sider.ini.
- Dubbla knappar är borttagna: använd sidofältet, sidhuvudet och F1.
- Uppdateringar söks högst var 12:e timme; en ny version visas som en knapp längst ned till höger.
- I låga fönster är layouten tätare så att du behöver rulla mindre.

## 23. Nytt i version 0.76

- Fönstret för ansiktspaket visar den sparade listan direkt och söker mycket snabbare efter ändringar. ”Sök nya paket nu” söker igen när du vill.

## 24. Nytt i version 0.77

- Inställningarna har nu en ”Prestandaprofil”. Det automatiska valet följer din dator; ändrar du själv 3D-vyn eller cachen behålls dina värden. Färdiga ansikten är likadana med alla profiler.

## 25. Nytt i version 0.78

- På små eller uppskalade skärmar får fönster och 3D-verktyg nu plats: knappar flyttas till en andra rad och höga kolumner kan rullas.

## 26. Nytt i version 0.79

- Efter en åtgärd visar statusraden om den lyckades eller misslyckades, med procent där något räknas. Installationen i spelet har en förloppsindikator.

## 27. Nytt i version 0.80

- Dialoger och verktygsfönster öppnas där du lämnade dem; fönster som kan ändras behåller även storleken.

## 28. Nytt i version 0.81

- ”Face med 1 klick” (startsidan och fotofältet): välj bilder och få färdiga ansikten. Inget installeras i spelet.
- För mörka eller varmtonade bilder och hårda skuggor på ena sidan av ansiktet jämnas ut innan färgerna läses av; din bildfil ändras inte.

## 29. Nytt i version 0.82

- 3D-arbetsytan har fliken ”Hair Studio”: välj en frisyr ur ansiktsbiblioteket, ställ in färg, läge och storlek, spara som mall och skriv med ”Skriv till en kopia”. Utan grafikkort snurrar huvudet nu mycket mjukare.

## 30. Nytt i version 0.83

- Med FLAME-valet tas ett leende eller en öppen mun på fotot delvis bort från huvudformen.

## 31. Nytt i version 0.84

- Spelare känns igen bättre utifrån filnamnet. Statuskolumnen visar osäkra och tvetydiga träffar; dubbelklicka för att välja spelaren så kommer programmet ihåg det. Med „Egen frisyr från facepacket“ används frisyren från spelarens ansikte om den går att använda. Den kan vara äldre än ditt foto.

## 32. Nytt i version 0.85

- Batchläge: undermappar är lag. En förhandsvisning visar vad som byggs; du kan ange lag, utesluta foton och välja spelare. Ansiktena hamnar i utdata/lag/ID; befintliga hoppas över. 3D: fliken ”Kamera” har reglage och visar alla tangenter.
- På fliken ”Kamera”: vrid ljuset fritt (materialvy), visa fotot i hörnet eller lägg det halvgenomskinligt över huvudet i vyn ”Framifrån”.

## 33. Nytt i version 0.86

- Förhandsvisningen av batchen visar fotokontrollen för varje foto och efteråt kommer en rapport (sparas även som textfil). På fliken ”Kamera” kan du välja ett sidofoto för en sidovy och passa in det med fyra reglage.

## 34. Nytt i version 0.87

- Ligamappar: liga/lag/foto. I förhandsvisningen kan du byta ett foto och från rapporten bygga de misslyckade igen. I 3D visar ”Före | Efter” båda lägena, och sidofotot kan dras med musen.

## 35. Nytt i version 0.87.1

- Fotokontrollens orsaker visas på ditt språk. Ljuslistan visar ”Eget ljus”, bilden som valts med ”Annat foto” sparas med ansiktet och tangentlistan skiljer på vridning och lutning.

## 36. Nytt i version 0.88

- **Tema:** Grafit (mörk premium).
- **3D Workspace:** Stor vy (F), Zooma på ansiktet (G).
- **Fotoverktyg:** Spegla, Räta upp, Beskär (dra en ram), Ljusstyrka, Kontrast, Skärpa; Korrigera ögon och mun. En kopia sparas; originalet ändras inte.
- **Pausa:** Pausad. ”Fortsätt” bygger nästa ansikte.
- **Kontrollera minifaces:** Utan miniface; Samma bild för flera spelare.
- **Jämför ansikten:** Välj två till fyra ansikten.
- **Resurser:** Högerklick: favorit. Dra en ruta till förhandsvisningen eller ”Face Editor” för att använda den.

## 37. Nytt i version 0.89

- **Hair Studio:** Nya frisyrkategorier: Crew Cut, French Crop, Textured Crop, Mittbena, Sidbena, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Lockigt, Vågigt.
- Tilldela: klicka på en frisyr och välj under ”Egen kategori”. De nya kategorierna är tomma tills du tilldelar; en per frisyr. De gäller också i resursläsaren och vid byte av hår.
- Kort, halvlångt och långt avgörs nu av hårets längd; skägget räknas inte. Läs in biblioteket på nytt en gång i resursläsaren.
- ”Mycket kort” hittar frisyrer igen, även när du bygger från foton.
- **Frisyrbibliotek:** Kategorier till vänster, frisyrer på ett neutralt huvud, vy framifrån eller bakifrån, tre storlekar. Ett klick visar frisyren på ditt ansikte; det skrivs först till en kopia.
- Byte av hår: vissa huvuden med långt hår får inte längre en fläck i nacken efter en kort frisyr.
- Många frisyrer är nu försorterade efter stil (förslag bedömt från bilder). Ditt eget val går alltid före.
- Tomma kategorier visas inte längre.
- Bakgrundskontrollen av paket hoppar inte längre till sida 1 när inget har ändrats.
- Inläsningen av biblioteket syns nu även längst ned i huvudfönstret.
- Ett frågetecken under bilden i en stilkategori betyder att stilen bara är ett förslag.
- Hårredigerare i Hair Studio: filtrerar befintliga frisyrer efter längd, textur, volym, bena och sidor.

## 38. Nytt i version 0.90

- **⚡ Face med 1 klick …** ◀
- **Face Editor:** Lägg till foton ▾ · Redigera foto ▾
- **Huvudfönster:** Automatiskt (skärm) ⛶
- **Foto bredvid** → 3D Workspace
- **Rynkor / ålder**, även som relief (kontrollera i spelet) → Jämna ut huden
- **Pipett: hudton från bild …** → Jämna ut huden
- **Spegla frisyren** → Frisyrbibliotek
- **Radera förhandsvisningar** → Prestanda och maskinvara
- **Importera ansiktspaket från ZIP …**
- **Klistra in bild från urklipp (Ctrl+V)**
- **Redigera i Blender:** Blender öppnas med ansikte och hår. Forma och spara med Ctrl+S. Lägg inte till eller ta bort punkter.
- **Redigera i Blender:** Inte överfört – ansiktet är oförändrat: Ett objekt saknas eller har bytt namn; Ytor eller punkternas ordning har ändrats. Ansiktet har ändrats under tiden. Öppna det i Blender igen.
- **+1:** Samma frisyr även hos
- **Kan inte användas som frisyr:** Det här filtret under Assets visar dessa ansikten; klicka på ett för att se orsaken.
- Vissa huvuden är uppbyggda annorlunda än övriga. Passar inte hårbotten erbjuds inte frisyren; filtret anger orsaken.
- **Länka ett frisyrbibliotek:** Filerna ligger kvar; inget kopieras.
- **Ta bort pannbandet:** När programmet själv väljer frisyren speglas den efter fotot och pannbandet utelämnas.
- **Endast mustasch:** När skägget tas över kan du även ta enbart mustaschen eller enbart skägget på haka och kinder (bara skägg med egna 3D-delar).
- **Förinställningar (medföljer):** Medföljande mallar innehåller bara siffror, ingen frisyr. Saknas originalet väljs den mest lika från dina mappar, eller ingen om inget passar. Den första sökningen kan ta några minuter.
- Ögondelar i hårmodellen utelämnas vid byte. Ansiktet behåller sina egna ögon.
- **Före och efter bredvid varandra:** I frisyrbiblioteket bläddrar piltangenterna bland frisyrerna.
- **Förlustfri sparning:** när en textur sparas beräknas bara de ändrade 4×4-blocken om; resten förblir oförändrat.
- Innan en textur sparas visar programmet format, upplösning, filstorlek och andelen ändrad yta.
- I texturstudion visar UV-linjerna var modellerna ligger på texturen och hur många trianglar som hamnar utanför.
- Lagerstudion kommer ihåg lagren per ansikte och textur och visar dem igen nästa gång; facepacket förblir oförändrat.
- **Skarp visning:** Gäller från nästa start. Vid 125 eller 150 % Windows-skalning blir texten skarp; bilder ser förhållandevis mindre ut.
- När flera uppgifter körs samtidigt visar sidfoten var och en; bygget av ansikten kan stoppas.
- **Stäng av efteråt:** kryssruta bredvid stoppknappen. Efter skapandet stängs datorn av efter 60 sekunders nedräkning; ”Stäng inte av” avbryter. Efter stopp förblir den på. Rutan är avmarkerad vid varje programstart.
- Batchläge → **Hela laget**
- **Flera mappar:** Efter den första mappen frågar ”Hela laget” om en till ska läggas till. Med flera mappar är en mapp utan undermappar ett eget lag med mappens namn.
- **Flera ansikten samtidigt:** När flera ansikten byggs görs upp till 4 samtidigt om minne och processor räcker. Inte med ”bästa av 8”, energisparläge eller i projekt.
- **Klubbmapp:** Ett ansikte med lag (ange lag-ID/namn, ”Använd”) byggs i `utdata\<namn>`, annars direkt i utdatamappen. Redan byggda flyttas inte.
- **Lagbilder:** Efter ”Hela laget” har lagets mapp `Screenshots` med en bild per spelare och `squad_overview.png` med alla (kräver rendering av resultatet).
- **Val av frisyr:** Huvudskydd och hårband väljs inte längre automatiskt; dreadlocks och flätor bara när inget annat passar eller spelarens eget huvud har dem. I frisyrfönstret kan du välja vilken som helst.
- **Ögon:** När huvudet anpassas till fotot hålls båda ögonen lika långt från mitten, i samma höjd och djup, så att spelaren inte skelar i spelet. Bygg om tidigare ansikten.
- **Kvalitetsrapport:** Under ”Export” kontrollerar ”Kvalitetsrapport” valda (annars alla) ansikten: filer, texturer, miniansikten, avvikelser från fotot, lag och exportmål. Bara det du klickar på ändras.
- **Vad ska vara kvar i lagmappen?** När ”Hela laget” startas väljer du vad som blir kvar i mappen utöver spelarmapparna och ”Screenshots”. Radering sker bara efter ett helt lyckat bygge.
- ”Kvalitetsrapport” kontrollerar även nät och ögon, ringar in ögon och hår i 3D och rättar ögonen med kopia. Fel visas igen före export.
- Skägg från en annan donator (ID, tomt = inget) („Välj skägg efter bild“) Mustasch · Hakskägg · Helskägg: „Sök i allt“. „Passar fotot“. Hela skägget / Endast mustasch / Endast haka och kinder.
- Överensstämmelse med fotot: 0–100 av 100.
- Förbättra automatiskt (flera min).
- **Truppöversikt:** Klicka på ett ansikte för att öppna redigeraren. Det som behöver arbete kommer först.
- **Hitta luckor:** CSV-lista med namn eller ID, lag och eventuellt styrka. Utan ID söks namnet i Player.bin. Dubbelklick öppnar bildsökningen.
- **Skapa facepack:** ZIP-filen innehåller spelfilerna, miniansikten, en bild, spelarlistan och anvisningar på tyska och engelska. Foton ingår inte.
- **Överta lag**
- **Fler foton:** Två till fyra foton framifrån förbättrar huvudets form. Alla måste visa samma spelare.
