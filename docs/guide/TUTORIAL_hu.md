# Rappelz96 FaceandMore CreationTool – Útmutató kezdőknek

> A fordítást az asszisztens készítette, anyanyelvi beszélők nem ellenőrizték. Minta: [TUTORIAL_en.md](TUTORIAL_en.md). Leírt verzió: **0.69.0 (béta)**.

A program fényképekből készít arcokat a PES 2021 / Football Life (Windows) játékhoz.

> **Fontos**: szükséged van a **saját PES arcmappáidra** (arcok és frizurák). Játékfájlokat, `Player.bin`-t és fényképeket nem tartalmaz. A program **soha nem nyúl a játék mappájához**: a kész arcokat te másolod be. Előbb készíts biztonsági mentést.

## 1. Telepítés
1. Töltsd le a teljes Windows-csomagot a GitHub **Releases** részéről, és csomagold ki **az egész mappát** olyan helyre, ahová írhatsz (ne a «Program Files» alá).
2. Indítsd az `Rappelz96-FaceandMoreCreationTool.exe` vagy a `Start_FaceForge.bat` fájlt. Pythont nem kell telepíteni.
3. Minden új bétához használj **új mappát**.

## 2. Első indítás
Nyisd meg a **Beállításokat**; a varázsló végigvezet: arcmappák, **kimeneti mappa**, `Player.bin` (opcionális), arccsomagok (minél több, annál jobb a javaslat), teljesítmény (CPU/GPU), nyelv és téma (a **Cyber Blue** is). A **kezdőlap** mutatja a legutóbbi arcokat és projekteket, az utolsó exportokat és egy diagnosztikát.

## 3. Arc készítése fényképből
1. **Fotók** oldal: húzd a képeket a listába.
2. Add meg a **játékos azonosítóját** (mappanév) és a nevet.
3. Jó kép: szemből, egyenletes fény, nagy arc, csukott száj. Profilképek is segítenek.
4. **Segédvonalak** a képen: ovális, szemvonal, középtengely, harmadok; a dőlés is látszik.
5. Indítsd a **Létrehozás** vagy az **Összes létrehozása** gombot; a haladás és a hátralévő idő látszik. Az első elkészült arc után a hátralévő idő pontosabb; a program megjegyzi az arconkénti időt.
6. A végén a **figyelmeztetések** listája (nyitott száj, bizonytalan frizura …) megmutatja, mi nem egyezik még a fényképpel.
Az arcok a kimeneti mappában vannak (azonosítónként egy mappa). A **Kimeneti mappa beolvasása …** visszahozza őket a listába.

## 4. Utómunka (szerkesztő)
Jobb kattintás egy arcon → utómunka. **Szín** és **forma** csúszkák; **előtte/utána**; az értékek **mindig az eredetihez viszonyított abszolút értékek** (semmi nem adódik össze; minden nulla = eredeti). Újra felhasználható **profilok**; **Profil alkalmazása a kijelölésre …** (jobb kattintás, több arc) haladással, jelentéssel és **Visszavonással**. Retusáló ecset, automatikus foltjavítás, bőrtónus-kiegyenlítés. Formaváltoztatás után ellenőrizd a **szemeket**.

## 5. 3D ablak
Bal gomb: forgatás; jobb: mozgatás; kerék: nagyítás. Nézetek (elölről/balról/jobbról/felülről) jobb felül, eszköztár alul. Az összehasonlító négyzet a mentett állapotot mutatja. Részek külön (fejbőr, haj, szakáll). **Haj / szakáll igazítása**: kis, korlátozott módosítások (±5 mm, 95–105 %, ±5°). Szobrász ecset: **Másolat mentése**; az eredeti nem íródik felül.

## 6. A szemek
**Magasság (X)**: pozitív = **felfelé**; **mélység (Y)**: pozitív = **hátrafelé** – *a játékban megerősítve*. **Távolság (Z)**: szemenként ellentétes – *képekből következtetve*. A 0,005-ös lépés már jól látszik; összekapcsolás, tükrözés, átlag, visszavonás/ismétlés (Ctrl+Z / Ctrl+Y), diagnosztika és öt nézetes **3D nézet** ablak. Mentés előtt biztonsági másolat készül a `face.fpk` fájlról.

## 7. Textúrastúdió
Textúralista, bélyegkép-sáv, RGBA/RGB/R/G/B/A csatornák nyersen (értelmezés nélkül), előtte/utána csúszka, **PNG exportálása** és **PNG importálása másolatba** (csak azonos méret; az eredeti érintetlen marad). *A játékban megerősítve: az importált textúra megjelenik.* Az újraírás enyhe tömörítési zajt ad.

## 8. Minifacestúdió
A miniface a játékos kis képe (felállás, játékoskártya). Válassz fényképet, állítsd a nagyítást és az eltolást, és mentsd a `player_<ID>.dds` fájlt (256×256, DXT5); a régi `.backup` lesz. *Formátum, útvonal és átlátszóság a játékban megerősítve.* Modban: `common\render\symbol\player\<ID>.dds`.

## 9. Erőforrások, projektek, csapatok
**Erőforrások**: arcok és frizurák böngészése (keresés, kategóriák, színszűrő, kedvencek). **Projektek**: mentés verziókkal, archívumok. **Csapat hozzárendelése …**: az azonosítót és a nevet te írod be; exportkor csapatonként egy mappa készülhet.

## 10. Export
Mappa vagy ZIP, elrendezéssel (A–D). Minden export előtt az **exportellenőrzés** keresi a sérült arcokat, hiányzó textúrákat, ismétlődő vagy érvénytelen azonosítókat és a meglévő célokat: a **hibák** megállítják, a **megjegyzések** rákérdeznek; a lecserélt cél `.backup` mappaként megmarad. Ezután **te** másolod a mappát a játék modjába, pl. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, és újra megnyitod a játékosképernyőt.

## 11. Frissítések
**Beállítások → Frissítések**: keresés, telepítés a netről vagy ZIP-ből; telepítés előtt biztonsági mentés, visszaállítás lehetséges. Ez béta: a fontos arcokat mentsd külön.

## 12. Ha valami nem működik
Arc ≠ kép: olvasd el a megjegyzéseket, jobb kép, javítás a szerkesztőben. Foltok: automatikus javítás/ecset. Frizura: más választás az Erőforrásokban. Szemek: kis lépések + 3D nézet. Az export megállt: oldd meg az ellenőrzőlistát. A játékban semmi nem változik: jó modmappa? jó azonosító? Nyisd meg újra a játékosképernyőt.

## 13. Mi van a játékban ellenőrizve (0.69.0, egy arc)
**Megerősítve**: a szemek X és Y tengelye, textúraimport, a miniface fájl. **Tesztelve, a játékban nem ellenőrizve**: a többi. **Még nem**: haj tükrözése.

## 14. Újdonságok a 0.68-as verzióban

- **Hajcsere:** Egy másik arc haját (kívánságra a szakállát is) átviszi a te arcodra. A hajszín választható, szabadon is a színválasztóval. Az „Előtte / utána” váltja a nézetet, a jó beállításokat előbeállításként mentheted. Ha a „Donor szakállának átvétele” ki van kapcsolva, teljes szakáll sem marad.
- **Bőr kiegyenlítése:** A 3D munkaterületen a „Bőr kiegyenlítése …” gomb kiegyenlíti a bőrtónust, a fényt és a színt a szemöldökön és a szemhéjon, előnézetet mutat a 3D fejen, és az eredményt másolatba írja.
- **Haj / szakáll automatikus igazítása:** Az „Automatikus igazítás (1 kattintás)” gomb helyetted állítja be a csúszkákat. Visszavonás: Ctrl+Z.
- **Összehasonlító nézet:** A fotó és az arc egymásra vagy egymás mellé tehető. „Előtte / utána” módban azt is mutatja, mit változtatott egy módosítás az arcon.
- **Bőr fotókból:** A szemöldökön és a szemhéjon a fény és a narancsos tónusok létrehozáskor csillapodnak, a szín pedig illeszkedik a többi bőrhöz.
- **Az ellenőrzés állása:** A játékban megerősítve: bőrfény és szín a szemöldökön és szemhéjon, hajcsere teljes szakállal és anélkül. Csak tesztelve, a játékban nem látva: Bőr kiegyenlítése, automatikus igazítás, összehasonlító nézet, a hajcsere előbeállításai.

## 15. Újdonságok a 0.69-es verzióban

- **Illeszkedés az összehasonlító nézetben:** egy érték mutatja, mennyire illik a fej a fotóhoz; külön a csontszerkezet (arccsont, homlok, áll, orrnyereg), az arc harmadai és a szimmetria.
- **Jobban illő fej keresése:** először a legközelebbi bőrtónus, aztán az alak. A „Alapfejként használ” új arcok alapjává teszi.
- **Fotóból arc:** a bajusz és az állszakáll felismerése, a bőr finom pórusokat kap, a halvány szemöldök erősebb lesz. A fotó szakállszíne csak saját szakálltextúrával rendelkező donoroknál érvényes.
- **Ellenőrzés állapota:** játékban látott: fejkeresés megfelelő bőrtónussal. Csak tesztelt: pórusok, szemöldök, szakállszín, új mérési pontok.

## 16. Újdonságok a 0.69.1 verzióban

- **Élesebb 3D nézet:** ha abbahagyod a forgatást, a kép a háttérben két lépésben nagyobban újrarajzolódik. Beállítások → Teljesítmény: válaszd a „3D nézet” opciót: Gyors, Kiegyensúlyozott vagy Legjobb minőség.
- **Videókártya:** a `moderngl` csomaggal a videókártya segít a 3D kép rajzolásában; egyébként automatikusan a processzor dolgozik. A „CPU” vagy „Energiatakarékos” mód kikapcsolja a videókártyát.
- **Frizura-előnézet:** a 3D ablak „Haj cseréje” funkciójában válassz kategóriát (Rövid, Közepes, Hosszú, Nagy volumen, Copf/kontyfrizura, Zéró, Kopasz, Szakáll), nézd az előnézeteket, és tedd a frizurát az arcodra. A „Frizuramappa hozzáadása …” feltölti a kategóriákat.
- **Betöltés és OK:** az előnézetek betöltésekor és a frizura kiszámításakor egy sáv az ablakban és a 3D oldal állapotsorában mutatja az előrehaladást. Az „OK” a választott frizurát másolatba írja és bezárja az ablakot; az eredeti nem változik.
- **Csapat az arcszerkesztőben:** az „Alap” kártyán írd be a csapat azonosítóját és nevét, majd kattints az „Átvétel” gombra – a kijelölt arcokra érvényes. A „Játékos keresése” ablakban a csapat a játékosazonosító mellett áll; a „Csapat” oszlopra duplán kattintva megnyílik a „Csapat hozzárendelése”.
- **Parancsok és súgó a 3D ablakban:** a „Súgó és parancsok” gomb mindig látszik. Írd be pl. „melegebb bőr”, „nagyobb fülek”, „szélesebb száj”, „szemek közelebb”, „bőr illesztése” vagy „haj cseréje”. Az „Automatikus igazítás” egy kattintással, kijelölés nélkül is működik.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Bőrtónus igazítása a fotóhoz** / **Szemöldök enyhítése** (alapból bekapcsolva): az elkészítés után a bőrtónust a fényképhez mérve igazítja, a túl sötét szemöldököt tompítja.
- **Bőr simítása** / **Szemkörnyék kiegyenlítése** (alapból kikapcsolva): kontrasztos fényképekhez; simítja a bőrfoltokat és a sötét karikákat.
- **Szakáll, haj, fény:** az arc csak akkor kapja meg a donor teljes szakállát, ha maga a fénykép is mutat ilyet; a bajusz és az állszakáll a fényképről jön. A hosszú világos haj már nem sötétül el. A bőrtónus kiegyenlítése megtartja a fénykép fényeit és árnyékait.
- **A legjobb kiválasztása 8 frizurából (tovább tart):** Automatikus frizuránál az eszköz 8 változatot készít (arconként kb. 4 perc), és a legjobbat tartja meg.
- **Változatok összehasonlítása** – az arcszerkesztőben: megmutatja az összes változatot azzal, mi tér el a fényképtől. A „Ezt használom” ezzel a frizurával építi újra az arcot.

## 18. Újdonságok a 0.71-es verzióban

- Automatikus: az alapfej homlokára festett hajtincsek eltűnnek. A világos szőkét a haj világos részéből méri.
- **Minőség ellenőrzése** (Face Editor): megmutatja, teljesek-e a fájlok, mi tér el a fotótól, és mit tehet. A játékbeli megjelenést nem igazolja.
- A változatok ablaka elsőként a fotóját mutatja összehasonlításhoz.

## 19. Újdonságok a 0.72-es verzióban

- Frizuraválasztás: a lelógó fonatos vagy tincses donorok kimaradnak, ha a fotóján nincs ilyen.

## 20. Újdonságok a 0.73-as verzióban

- Videokártyával a 3D nézet sokkal gyorsabb, és forgatás közben is éles marad. Anélkül a korábbi módon működik.

## 21. Újdonságok a 0.74-es verzióban

- Frissítés után egy ablak mutatja az újdonságokat (angolul); a súgóból (F1) újra megnyitható. Ott egy gomb a rendszeradatokat másolja hibajelentéshez.

## 22. Újdonságok a 0.75-ös verzióban

- A(z) „Exportálás” oldalon már csak a „Telepítés a játékba” gomb telepít a játékba: elmenti a lecserélt fájlokat, visszavonható, és felajánlja a sider.ini hiányzó sorának beírását.
- A kétszer szereplő gombok megszűntek: használd az oldalsávot, a fejlécet és az F1 billentyűt.
- A program legfeljebb 12 óránként keres frissítést; az új verzió gombként jelenik meg jobbra lent.
- Alacsony ablakban az elrendezés tömörebb, hogy kevesebbet kelljen görgetni.

## 23. Újdonságok a 0.76-ös verzióban

- Az arccsomagok ablaka azonnal megjeleníti az elmentett listát, és sokkal gyorsabban keresi a változásokat. A(z) „Új csomagok keresése most” kérésre újra ellenőriz.

## 24. Újdonságok a 0.77-ös verzióban

- A beállításokban mostantól van „Teljesítményprofil”. Az automatikus választás a számítógépedhez igazodik; ha te módosítod a 3D-nézetet vagy a gyorsítótárat, a saját értékeid megmaradnak. A kész arcok minden profilban azonosak.

## 25. Újdonságok a 0.78-ös verzióban

- Kis vagy nagyított képernyőn az ablakok és a 3D-eszközök most már elférnek: a gombok új sorba kerülnek, a magas oszlopok görgethetők.

## 26. Újdonságok a 0.79-ös verzióban

- Egy művelet után az állapotsor megmutatja, sikerült-e, és ahol van mit számolni, százalékot is. A játékba telepítésnél folyamatjelző látható.

## 27. Újdonságok a 0.80-ös verzióban

- A párbeszéd- és eszközablakok ott nyílnak meg, ahol hagyta őket; az átméretezhetők a méretüket is megjegyzik.

## 28. Újdonságok a 0.81-es verzióban

- „Face 1 kattintással” (kezdőlap és fotósáv): válassz fotókat, és kész arcokat kapsz. A játékba semmi nem települ.
- A túl sötét vagy meleg színárnyalatú fotókat és az arc egyik oldalán lévő kemény árnyékot a program a színek leolvasása előtt kiegyenlíti; a fotófájl nem változik.

## 29. Újdonságok a 0.82-es verzióban

- A 3D munkaterületen „Hair Studio” fül van: válasszon frizurát az arckönyvtárból, állítsa be a színt, helyzetet és méretet, mentse sablonként, és írja ki az „Írás másolatba” gombbal. Videokártya nélkül a fej most sokkal gördülékenyebben forog.

## 30. Újdonságok a 0.83-as verzióban

- A FLAME beállítással a fotón látható mosoly vagy nyitott száj részben kikerül a fejformából.

## 31. A 0.84-es verzió újdonságai

- A program jobban felismeri a játékosokat a fájlnévből. Az állapot oszlop jelzi a bizonytalan és többértelmű találatokat; dupla kattintással kiválaszthatod a játékost, és a program megjegyzi. A „Saját frizura a facepackből“ beállítással a játékos arcának frizurája kerül be, ha használható. Régebbi lehet, mint a fotód.

## 32. A 0.85-ös verzió újdonságai

- Kötegelt mód: az almappák csapatok. Előnézet mutatja, mi készül; csapatot állíthatsz, fotókat zárhatsz ki és játékost választhatsz. Az arcok a kimenet/csapat/ID helyre kerülnek; a meglévők kimaradnak. 3D: a „Kamera” fülön csúszkák és a billentyűk listája van.
- A „Kamera” fülön: forgasd szabadon a fényt (anyagnézet), mutasd a fotót a sarokban, vagy vetítsd félig átlátszóan a fejre az „Elölről” nézetben.

## 33. A 0.86-os verzió újdonságai

- A köteg előnézete megmutatja minden fotó ellenőrzését, a köteg után pedig jelentés jelenik meg (szövegfájlként is mentve). A „Kamera” fülön oldalnézethez oldalfotót választhatsz, és négy csúszkával igazíthatod.

## 34. A 0.87-es verzió újdonságai

- Ligamappák: liga/csapat/fotó. Az előnézetben fotót cserélhetsz, a jelentésből újraépítheted a sikerteleneket. 3D-ben az „Előtte | Utána” mindkét állapotot mutatja, az oldalfotó egérrel húzható.

## 35. A 0.87.1-es verzió újdonságai

- A fotóellenőrzés indokai a saját nyelveden jelennek meg. A fénylista „Egyéni fény” feliratot mutat, a „Másik fotó” képét az arc megjegyzi, a billentyűlista pedig külön jelzi a forgatást és a döntést.

## 36. A 0.88-es verzió újdonságai

- **Téma:** Grafit (prémium sötét).
- **3D Workspace:** Nagy nézet (F), Az arcra (G).
- **Fotóeszközök:** Tükrözés, Kiegyenesítés, Vágás (húzzon keretet), Fényerő, Kontraszt, Élesség; Szemek és száj javítása. Másolat mentődik; az eredeti változatlan marad.
- **Szünet:** Szüneteltetve. A „Folytatás” a következő arcot építi.
- **Minifaces ellenőrzése:** Miniface nélkül; Azonos kép több játékosnál.
- **Arcok összehasonlítása:** Válasszon ki kettő–négy arcot.
- **Eszközök:** Jobb kattintás: kedvenc. Használathoz húzza a csempét az előnézetre vagy a „Face Editor” elemre.

## 37. A 0.89-es verzió újdonságai

- **Hair Studio:** Új frizurakategóriák: Crew Cut, French Crop, Textured Crop, Középső választék, Oldalválaszték, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Göndör, Hullámos.
- Hozzárendelés: kattints egy frizurára, és válassz a(z) „Saját kategória” mezőben. Az új kategóriák üresek, amíg nem rendelsz hozzá; frizuránként egy. Az eszközböngészőben és a hajcserénél is érvényesek.
- A rövid, félhosszú és hosszú mostantól a haj hossza alapján dől el; a szakáll nem számít. Az eszközböngészőben olvasd be egyszer újra a könyvtárat.
- A „Rövidre nyírt” újra talál frizurákat, fotóból építéskor is.
- **Frizurakönyvtár:** Kategóriák bal oldalt, frizurák semleges fejen, elöl- vagy hátulnézet, három méret. Egy kattintás a te arcodon mutatja a frizurát; csak másolatba ír.
- Hajcsere: néhány hosszú hajú fejen rövid frizura után már nem marad folt a tarkón.
- Sok frizura már stílus szerint elő van válogatva (képek alapján becsült javaslat). A saját választásod mindig elsőbbséget élvez.
- Az üres kategóriák már nem jelennek meg.
- A csomagok háttérellenőrzése már nem ugrik az 1. oldalra, ha semmi sem változott.
- A könyvtár beolvasása már a főablak alsó sorában is látszik.
- Stíluskategóriában a kép alatti kérdőjel azt jelzi, hogy a besorolás csak javaslat.
- Hajszerkesztő a Hair Studióban: a meglévő frizurákat hossz, textúra, dússág, választék és oldalak szerint szűri.

## 38. A 0.90-es verzió újdonságai

- **⚡ Face 1 kattintással …** ◀
- **Face Editor:** Fotók hozzáadása ▾ · Fotó szerkesztése ▾
- **Főablak:** Automatikus (képernyő) ⛶
- **Fotó mellette** → 3D Workspace
- **Ráncok / öregedés**, domborzatként is (játékban ellenőrizni) → Bőr kiegyenlítése
- **Pipetta: bőrtónus képről …** → Bőr kiegyenlítése
- **Frizura tükrözése** → Frizurakönyvtár
- **Előnézetek törlése** → Teljesítmény és hardver
- **Arccsomag importálása ZIP-ből …**
- **Kép beillesztése a vágólapról (Ctrl+V)**
- **Szerkesztés Blenderben:** A Blender az arccal és hajjal nyílik meg. Formázza, majd mentse Ctrl+S-sel. Ne adjon hozzá és ne töröljön pontokat.
- **Szerkesztés Blenderben:** Nem került átvételre – az arc változatlan: Egy objektum hiányzik vagy átnevezték; Megváltoztak a lapok vagy a pontok sorrendje. Az arc időközben megváltozott. Nyissa meg újra a Blenderben.
- **+1:** Ugyanez a frizura itt is
- **Frizuraként nem használható:** Az Assets ezen szűrője ezeket az arcokat mutatja; kattintson egyre az ok megtekintéséhez.
- Egyes fejek másképp épülnek fel, mint a többi. Ha a fejbőr nem illik, a frizura nem választható; a szűrő megadja az okot.
- **Frizurakönyvtár csatolása:** A fájlok a helyükön maradnak; semmi sem másolódik.
- **Fejpánt eltávolítása:** Ha a program maga választja a frizurát, a fotóhoz igazítva tükrözi, és elhagyja a fejpántot.
- **Csak bajusz:** A szakáll átvételekor csak a bajusz vagy csak az állon és arcon lévő szakáll is választható (csak saját 3D-részekkel rendelkező szakállnál).
- **Sablonok (mellékelt):** A mellékelt sablonok csak számokat tartalmaznak, frizurát nem. Ha az eredeti hiányzik, a mappáidból a leghasonlóbb kerül kiválasztásra, vagy egy sem, ha semmi nem illik. Az első keresés néhány percig tarthat.
- A hajmodellben lévő szemrészek csere közben kimaradnak. Az arc megtartja a saját szemét.
- **Előtte és utána egymás mellett:** A frizuratárban a nyílbillentyűkkel lehet lapozni a frizurák között.
- **Veszteségmentes mentés:** Textúra mentésekor csak a módosított 4×4-es blokkok számítódnak újra; a többi változatlan marad.
- Textúra mentése előtt a program megmutatja a formátumot, a felbontást, a fájlméretet és a módosított terület arányát.
- A textúrastúdióban az UV-vonalak megmutatják, hol fekszenek a modellek a textúrán, és hány háromszög esik kívülre.
- A rétegstúdió arconként és textúránként megjegyzi a rétegeket, és legközelebb újra megmutatja őket; a facepack változatlan marad.
- **Éles megjelenítés:** A következő indítástól érvényes. 125 vagy 150 %-os Windows-nagyításnál a szöveg éles lesz; a képek arányaiban kisebbnek hatnak.
- Ha egyszerre több feladat fut, a lábléc mindegyiket külön mutatja; az arckészítés leállítható.
- **Utána leállítás:** jelölőnégyzet a leállító gomb mellett. Az elkészítés után a gép 60 másodperces visszaszámlálást követően leáll; a „Ne álljon le” megszakítja. Megállítás után bekapcsolva marad. A négyzet minden indításkor üres.
- Kötegelt mód → **Teljes csapat**
- **Több mappa:** Az első mappa után a „Teljes csapat” megkérdezi, hozzáad-e még egyet. Több mappa esetén az almappák nélküli mappa önálló csapat a mappa nevével.
- **Több arc egyszerre:** Több arc készítésekor akár 4 is készülhet egyszerre, ha a memória és a processzor engedi. A „8-ból a legjobb”, az energiatakarékos mód és a projektek esetén nem.
- **Klubmappa:** A csapattal rendelkező arc (csapat-ID/név megadása, „Használat”) a `kimenet\<név>` mappába készül, különben közvetlenül a kimenetbe. A már elkészültek nem kerülnek át.
- **Csapatképek:** A „Teljes csapat” után a csapat mappájában a `Screenshots` játékosonként egy képet és a `squad_overview.png` mindenkit tartalmaz (az eredmény renderelése kell hozzá).
- **Frizuraválasztás:** A fejvédőt és a hajpántot a program már nem választja automatikusan; raszta és fonat csak akkor, ha semmi más nem illik, vagy a játékos saját fején is van. A frizuraablakban bármelyiket kiválaszthatod.
- **Szemek:** A fotóhoz igazításkor mindkét szem ugyanolyan távol marad a középtől, azonos magasságban és mélységben, hogy a játékos ne kancsalítson a játékban. A korábbi arcokat készítsd el újra.
- **Minőségjelentés:** Az „Exportálás” oldalon a „Minőségjelentés” a kijelölt (egyébként az összes) arcot ellenőrzi: fájlok, textúrák, miniarcok, eltérések a fotótól, csapatok és exportcél. Csak az változik, amire rákattintasz.
- **Mi maradjon a csapat mappájában?** A „Teljes csapat” indításakor kiválasztod, mi maradjon a mappában a játékosmappákon és a „Screenshots” mappán kívül. Törlés csak teljesen sikeres elkészítés után történik.
- A „Minőségjelentés” a hálókat és szemeket is ellenőrzi, 3D-ben bekarikázza a szemet és hajat, és mentéssel javítja a szemeket. Exportálás előtt a hibák újra megjelennek.
- Szakáll másik donortól (ID, üres = nincs) („Szakáll választása kép alapján“) Bajusz · Kecskeszakáll · Teljes szakáll: „Keresés mindenben“. „A fotóhoz illő“. Teljes szakáll / Csak bajusz / Csak áll és arc.
- Egyezés a fotóval: 0–100 / 100.
- Automatikus javítás (több perc).
- **Keretáttekintés:** Kattints egy arcra a szerkesztő megnyitásához. A javítandók vannak elöl.
- **Hiánykereső:** CSV-lista névvel vagy ID-vel, csapattal és igény szerint értékeléssel. ID nélkül a nevet a Player.bin-ben keresi. Dupla kattintás: képkeresés.
- **Arccsomag készítése:** A ZIP a játékfájlokat, miniarcokat, egy képet, a játékoslistát és német és angol útmutatót tartalmaz. Fotók nincsenek benne.
- **Csapatok átvétele**
- **További fotók:** Két–négy szemből készült fotó javítja a fej alakját. Mindegyiken ugyanaz a játékos legyen.
