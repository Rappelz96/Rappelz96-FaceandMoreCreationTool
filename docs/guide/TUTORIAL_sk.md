# Rappelz96 FaceandMore CreationTool – Návod pre začiatočníkov

> Preklad vytvoril asistent, rodení hovoriaci ho nekontrolovali. Predloha: [TUTORIAL_en.md](TUTORIAL_en.md). Popísaná verzia: **0.69.0 (beta)**.

Program vytvára z fotografií tváre pre PES 2021 / Football Life (Windows).

> **Dôležité**: potrebujete **vlastné priečinky s tvárami PES** (tváre a účesy). Herné súbory, `Player.bin` ani fotografie nie sú súčasťou. Program **sa nikdy nedotýka priečinka hry**: hotové tváre si skopírujete sami. Najprv urobte zálohu.

## 1. Inštalácia
1. Stiahnite úplný balík pre Windows v časti **Releases** na GitHube a rozbaľte **celý priečinok** na miesto, kam smiete zapisovať (nie do «Program Files»).
2. Spustite `Rappelz96-FaceandMoreCreationTool.exe` alebo `Start_FaceForge.bat`. Python inštalovať netreba.
3. Pre každú novú betu použite **nový priečinok**.

## 2. Prvé spustenie
Otvorte **Nastavenia**; sprievodca vás prevedie: priečinky s tvárami, **výstupný priečinok**, `Player.bin` (voliteľne), balíky tvárí (čím viac, tým lepšie návrhy), výkon (CPU/GPU), jazyk a motív (aj **Cyber Blue**). **Úvodná stránka** ukazuje posledné tváre a projekty, posledné exporty a diagnostiku.

## 3. Vytvorenie tváre z fotografie
1. Stránka **Fotky**: presuňte fotky do zoznamu.
2. Zadajte **ID hráča** (názov priečinka) a meno.
3. Dobrá fotka: spredu, rovnomerné svetlo, veľká tvár, zavreté ústa. Pomáhajú aj profilové fotky.
4. **Pomocné čiary** cez fotku: ovál, línia očí, stredová os, tretiny; zobrazí sa náklon.
5. Spustite **Vytvoriť** alebo **Vytvoriť všetko**; vidno priebeh a zostávajúci čas. Po prvej hotovej tvári je zostávajúci čas presnejší; program si pamätá čas na jednu tvár.
6. Na konci zoznam **upozornení** (otvorené ústa, neistý účes …) ukáže, čo ešte nezodpovedá fotke.
Tváre sú vo výstupnom priečinku (jeden priečinok na ID). **Načítať výstupný priečinok …** ich vráti do zoznamu.

## 4. Úpravy (editor)
Pravé tlačidlo na tvári → úpravy. Posuvníky **farby** a **tvaru**; **pred/po**; hodnoty sú **vždy absolútne od originálu** (nič sa nesčíta; všetko na nule = originál). Opakovane použiteľné **profily**; **Použiť profil na výber …** (pravé tlačidlo, viac tvárí) s priebehom, hlásením a **Späť**. Retušovací štetec, automatická oprava škvŕn, zjednotenie odtieňa pleti. Po zmene tvaru skontrolujte **oči**.

## 5. 3D okno
Ľavé tlačidlo: otáčanie; pravé: posun; koliesko: zoom. Pohľady (spredu/vľavo/vpravo/zhora) vpravo hore, panel nástrojov dole. Políčko porovnania ukazuje uložený stav. Časti osobitne (pokožka hlavy, vlasy, fúzy). **Upraviť vlasy / fúzy**: malé obmedzené úpravy (±5 mm, 95–105 %, ±5°). Sochársky štetec: **Uložiť kópiu**; originál sa neprepisuje.

## 6. Oči
**Výška (X)**: kladná = **hore**; **hĺbka (Y)**: kladná = **dozadu** – *potvrdené v hre*. **Vzdialenosť (Z)**: opačne pre každé oko – *odvodené z obrázkov*. Krok 0,005 je už dobre viditeľný; prepojiť, zrkadliť, priemer, späť/znova (Ctrl+Z / Ctrl+Y), diagnostika a okno **3D pohľad** s piatimi pohľadmi. Pred uložením sa vytvorí záloha `face.fpk`.

## 7. Štúdio textúr
Zoznam textúr, pás náhľadov, kanály RGBA/RGB/R/G/B/A surovo (bez výkladu), posuvník pred/po, **export PNG** a **import PNG do kópie** (len rovnaká veľkosť; originál zostane nedotknutý). *Potvrdené v hre: importovaná textúra sa objaví.* Prepísanie pridá ľahký šum kompresie.

## 8. Štúdio miniface
Miniface je malý obrázok hráča (zostava, karta hráča). Vyberte fotku, nastavte zoom a posun a uložte `player_<ID>.dds` (256×256, DXT5); starý súbor sa uloží ako `.backup`. *Formát, cesta a priehľadnosť potvrdené v hre.* V móde: `common\render\symbol\player\<ID>.dds`.

## 9. Zdroje, projekty, tímy
**Zdroje**: prehliadanie tvárí a účesov (hľadanie, kategórie, farebný filter, obľúbené). **Projekty**: ukladanie s verziami, archívy. **Priradiť tím …**: ID a názov zadávate sami; pri exporte môže vzniknúť priečinok na tím.

## 10. Export
Priečinok alebo ZIP, s rozložením (A–D). Pred každým exportom **kontrola** hľadá poškodené tváre, chýbajúce textúry, duplicitné alebo neplatné ID a existujúce ciele: **chyby** zastavia, **upozornenia** sa pýtajú; nahradený cieľ zostane ako priečinok `.backup`. Potom **vy** priečinok skopírujete do módu hry, napr. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, a znova otvoríte obrazovku hráča.

## 11. Aktualizácie
**Nastavenia → Aktualizácie**: hľadať, inštalovať z webu alebo zo ZIP; záloha pred inštaláciou, obnova možná. Je to beta: dôležité tváre ukladajte osobitne.

## 12. Keď niečo nejde
Tvár ≠ fotka: prečítajte upozornenia, lepšia fotka, oprava v editore. Škvrny: automatická oprava/štetec. Účes: iná voľba v Zdrojoch. Oči: malé kroky + 3D pohľad. Export zastavený: vyriešte zoznam kontroly. V hre sa nič nemení: správny priečinok módu? správne ID? Znova otvorte obrazovku hráča.

## 13. Čo je v hre overené (0.69.0, jedna tvár)
**Potvrdené**: osi očí X a Y, import textúr, súbor miniface. **Testované, v hre neoverené**: zvyšok. **Zatiaľ nie**: zrkadlenie vlasov.

## 14. Novinky vo verzii 0.68

- **Výmena vlasov:** Prenesie vlasy (a podľa želania aj bradu) inej tváre na tvoju tvár. Farbu vlasov možno zvoliť, aj voľne nástrojom na výber farby. „Pred / po“ prepína zobrazenie a dobré nastavenia uložíš ako predvoľbu. Keď je „Prevziať bradu darcu“ vypnuté, nezostane ani plná brada.
- **Zjednotiť pleť:** V 3D pracovnom priestore je tlačidlo „Zjednotiť pleť …“. Vyrovná odtieň, lesk a farbu na obočí a viečkach, ukáže náhľad na 3D hlave a výsledok zapíše do kópie.
- **Automatické prispôsobenie vlasov / brady:** Tlačidlo „Upraviť automaticky (1 klik)“ nastaví posuvníky za teba. Späť cez Ctrl+Z.
- **Porovnanie:** Fotografiu a tvár možno položiť na seba alebo vedľa seba. Ako „pred / po“ ukáže aj to, čo zmena na tvári spôsobila.
- **Pleť z fotografií:** Lesk a oranžové tóny na obočí a viečkach sa pri tvorbe zmierňujú a farba sa zladí so zvyškom pleti.
- **Stav overenia:** V hre potvrdené: lesk a farba pleti na obočí a viečkach, výmena vlasov s plnou bradou aj bez nej. Len otestované, v hre nevidené: Zjednotiť pleť, automatické prispôsobenie, porovnanie, predvoľby výmeny vlasov.

## 15. Novinky vo verzii 0.69

- **Zhoda v porovnávacom zobrazení:** jedna hodnota ukazuje, ako dobre hlava sedí na fotografii; osobitne kostná štruktúra (lícne kosti, čelo, brada, chrbát nosa), tretiny tváre a symetria.
- **Hľadanie lepšie sediacej hlavy:** najprv najbližší odtieň pleti, potom tvar. „Použiť ako základnú hlavu“ ju nastaví pre nové tváre.
- **Foto na tvár:** rozpoznajú sa fúzy a briadka, pokožka dostane jemné póry, bledé obočie zosilnie. Farba brady z fotografie platí iba pre darcov s vlastnou textúrou brady.
- **Stav overenia:** vo hre videné: hľadanie hlavy s vhodným odtieňom pleti. Iba testované: póry, obočie, farba brady, nové merané body.

## 16. Novinky vo verzii 0.69.1

- **Ostrejšie 3D zobrazenie:** keď prestaneš otáčať, obraz sa na pozadí v dvoch krokoch prekreslí väčší. V Nastavenia → Výkon vyber „3D zobrazenie“: Rýchle, Vyvážené alebo Najvyššia kvalita.
- **Grafická karta:** s balíkom `moderngl` pomáha grafická karta kresliť 3D obraz; inak automaticky beží procesor. Režim „CPU“ alebo „Úspora energie“ grafickú kartu vypne.
- **Ukážka účesov:** v 3D okne „Vymeniť vlasy“ vyber kategóriu (Krátke, Stredné, Dlhé, Veľký objem, Chvost/drdol, Na ježka, Bez vlasov, Brada), pozri si ukážky a nasaď účes na tvár. „Pridať priečinok s účesmi …“ kategórie doplní.
- **Priebeh a OK:** pri načítaní ukážok a výpočte účesu ukazuje priebeh lišta v okne aj v stavovom riadku 3D stránky. „OK“ zapíše vybraný účes do kópie a okno zavrie; originál sa nemení.
- **Tím v editore tvárí:** v karte „Základ“ napíš ID a názov tímu a klikni na „Prevziať“ – platí pre označené tváre. V „Hľadať hráča“ je tím vedľa ID hráča; dvojklik na stĺpec „Tím“ otvorí „Priradiť tím“.
- **Príkazy a pomoc v 3D okne:** tlačidlo „Pomoc a príkazy“ je vždy viditeľné. Napíš napr. „teplejšia pleť“, „väčšie uši“, „širšie ústa“, „oči bližšie“, „zladiť pleť“ alebo „vymeniť vlasy“. „Prispôsobiť automaticky“ funguje jedným kliknutím aj bez výberu.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Prispôsobiť odtieň pleti fotke** / **Zjemniť obočie** (predvolene zapnuté): po zostavení sa odtieň pleti zmeria podľa fotky a upraví, príliš tmavé obočie sa zjemní.
- **Vyhladiť pleť** / **Vyrovnať kruhy okolo očí** (predvolene vypnuté): pre kontrastné fotky; vyhladí škvrny na pleti a tmavé kruhy pod očami.
- **Brada, vlasy, svetlo:** tvár dostane plnú bradu darcu účesu len vtedy, keď ju ukazuje samotná fotka; fúzy a briadka pochádzajú z fotky. Dlhé svetlé vlasy sa už nestmavujú. Vyrovnanie pleti zachováva svetlo a tiene z fotky.
- **Vybrať najlepší z 8 účesov (trvá dlhšie):** Pri automatickom účese nástroj zostaví 8 variantov (asi 4 minúty na tvár) a ponechá najlepší.
- **Porovnať varianty** – v editore tváre: ukáže všetky varianty s tým, čo sa líši od fotky. „Použiť túto“ zostaví tvár znova s týmto účesom.

## 18. Novinky vo verzii 0.71

- Automaticky: pramene vlasov namaľované na čele základnej hlavy sa odstránia. Svetlá blond sa meria zo svetlej časti vlasov.
- **Skontrolovať kvalitu** (Face Editor): ukáže, či sú súbory úplné, čo sa líši od fotky a čo môžete urobiť. Nepotvrdzuje vzhľad v hre.
- Okno variantov zobrazuje ako prvú vašu fotku na porovnanie.

## 19. Novinky vo verzii 0.72

- Výber účesu: darcovia s visiacimi vrkočmi alebo prameňmi sa vyradia, ak na vašej fotke žiadne nie sú.

## 20. Novinky vo verzii 0.73

- S grafickou kartou je 3D zobrazenie oveľa rýchlejšie a pri otáčaní zostáva ostré. Bez nej funguje ako predtým.

## 21. Novinky vo verzii 0.74

- Po aktualizácii okno ukáže novinky (po anglicky); znova ho otvoríte v pomocníkovi (F1). Tlačidlo tam skopíruje údaje o systéme pre hlásenie chýb.

## 22. Novinky vo verzii 0.75

- Na stránke „Export“ už do hry inštaluje iba tlačidlo „Nainštalovať do hry“: nahradené súbory zálohuje, vie krok vrátiť a ponúkne doplnenie chýbajúceho riadka do sider.ini.
- Dvojité tlačidlá boli odstránené: použite bočný panel, hlavičku a F1.
- Aktualizácie sa hľadajú najviac raz za 12 hodín; nová verzia sa zobrazí ako tlačidlo vpravo dole.
- V nízkych oknách je rozloženie úspornejšie, aby sa menej posúvalo.

## 23. Novinky vo verzii 0.76

- Okno balíkov tvárí hneď zobrazí uložený zoznam a zmeny hľadá oveľa rýchlejšie. „Vyhľadať nové balíky“ skontroluje všetko znova na požiadanie.

## 24. Novinky vo verzii 0.77

- V nastaveniach je nový „Profil výkonu“. Automatická voľba sa riadi vaším počítačom; ak 3D zobrazenie alebo vyrovnávaciu pamäť zmeníte sami, vaše hodnoty zostanú. Hotové tváre sú pri všetkých profiloch rovnaké.

## 25. Novinky vo verzii 0.78

- Na malých alebo zväčšených obrazovkách sa teraz okná aj 3D nástroje zmestia: tlačidlá sa presunú do druhého riadku a vysoké stĺpce sa dajú posúvať.

## 26. Novinky vo verzii 0.79

- Po akcii stavový riadok ukáže, či skončila, alebo zlyhala, a kde sa počíta, aj percentá. Inštalácia do hry má ukazovateľ priebehu.

## 27. Novinky vo verzii 0.80

- Dialógy a okná nástrojov sa otvárajú tam, kde ste ich nechali; okná s voliteľnou veľkosťou si pamätajú aj veľkosť.

## 28. Novinky vo verzii 0.81

- „Face na 1 klik“ (úvodná stránka a lišta fotiek): vyberte fotky a získate hotové tváre. Do hry sa nič neinštaluje.
- Príliš tmavé alebo teplo sfarbené fotky a tvrdé tiene na jednej strane tváre sa pred rozpoznaním farieb vyrovnajú; súbor s fotkou sa nemení.

## 29. Novinky vo verzii 0.82

- V 3D pracovnej ploche je karta „Hair Studio“: vyberte účes z knižnice tvárí, nastavte farbu, polohu a veľkosť, uložte ako šablónu a zapíšte pomocou „Zapísať do kópie“. Bez grafickej karty sa hlava otáča oveľa plynulejšie.

## 30. Novinky vo verzii 0.83

- S voľbou FLAME sa úsmev alebo otvorené ústa na fotke sčasti odstránia z tvaru hlavy.

## 31. Novinky vo verzii 0.84

- Hráči sa z názvu súboru rozpoznávajú lepšie. Stĺpec stavu ukazuje neisté a nejednoznačné zhody; dvojklikom hráča vyberiete a program si to zapamätá. S voľbou „Vlastný účes z facepacku“ sa použije účes z tváre tohto hráča, ak je použiteľný. Môže byť starší ako vaša fotka.

## 32. Novinky vo verzii 0.85

- Dávkový režim: podpriečinky sú tímy. Náhľad ukáže, čo sa vytvorí; môžete nastaviť tímy, vyradiť fotky a vybrať hráčov. Tváre sa uložia do výstup/tím/ID; existujúce sa preskočia. 3D: karta „Kamera“ má posuvníky a zoznam klávesov.
- Na karte „Kamera“: voľne otáčajte svetlom (náhľad materiálu), zobrazte fotku v rohu alebo ju v pohľade „Spredu“ polopriehľadne priložte cez hlavu.

## 33. Novinky vo verzii 0.86

- Náhľad dávky ukazuje kontrolu každej fotky a po dávke sa zobrazí správa (uloží sa aj ako textový súbor). Na karte „Kamera“ možno pre bočný pohľad vybrať bočnú fotku a zarovnať ju štyrmi posuvníkmi.

## 34. Novinky vo verzii 0.87

- Priečinky líg: liga/tím/fotka. V náhľade možno vymeniť fotku a zo správy znova zostaviť neúspešné. V 3D ukazuje „Pred | Po“ oba stavy a bočnú fotku možno ťahať myšou.

## 35. Novinky vo verzii 0.87.1

- Dôvody kontroly fotky sú vo vašom jazyku. Zoznam svetiel ukazuje „Vlastné svetlo“, fotka vybraná cez „Iná fotka“ sa pri tvári pamätá a zoznam klávesov rozlišuje otočenie a náklon.

## 36. Novinky vo verzii 0.88

- **Téma:** Grafit (prémiový tmavý).
- **3D Workspace:** Veľké zobrazenie (F), Na tvár (G).
- **Nástroje fotky:** Zrkadliť, Vyrovnať, Orezať (potiahnite rámček), Jas, Kontrast, Ostrosť; Opraviť oči a ústa. Uloží sa kópia; originál ostane bez zmeny.
- **Pozastaviť:** Pozastavené. „Pokračovať“ zostaví ďalšiu tvár.
- **Skontrolovať minifaces:** Bez minifacu; Rovnaký obrázok u viacerých hráčov.
- **Porovnať tváre:** Vyberte dve až štyri tváre.
- **Zdroje:** Pravé tlačidlo: obľúbené. Potiahnutím dlaždice na náhľad alebo na „Face Editor“ ju použijete.

## 37. Novinky vo verzii 0.89

- **Hair Studio:** Nové kategórie účesov: Crew Cut, French Crop, Textured Crop, Cestička v strede, Cestička na boku, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kučeravé, Vlnité.
- Priradenie: klikni na účes a vyber v poli „Vlastná kategória“. Nové kategórie sú prázdne, kým nič nepriradíš; jedna na účes. Platia aj v prehliadači assetov a pri výmene vlasov.
- Krátke, stredne dlhé a dlhé sa po novom určujú podľa dĺžky vlasov; brada sa nepočíta. V prehliadači assetov knižnicu raz znova načítaj.
- „Veľmi krátke“ opäť nachádza účesy, aj pri tvorbe z fotiek.
- **Knižnica účesov:** Kategórie vľavo, účesy na neutrálnej hlave, pohľad spredu alebo zozadu, tri veľkosti. Jedno kliknutie ukáže účes na tvojej tvári; zapisuje sa až do kópie.
- Výmena vlasov: pri niektorých dlhovlasých hlavách už po krátkom účese nezostáva škvrna na zátylku.
- Mnohé účesy sú už vopred zaradené podľa štýlu (návrh odhadnutý z obrázkov). Vaša voľba má vždy prednosť.
- Prázdne kategórie sa už nezobrazujú.
- Kontrola balíkov na pozadí už nevracia zoznam na 1. stranu, keď sa nič nezmenilo.
- Načítanie knižnice vidno teraz aj v dolnom riadku hlavného okna.
- Otáznik pod obrázkom v kategórii štýlu znamená, že ide len o návrh.
- Editor vlasov v Hair Studiu: filtruje existujúce účesy podľa dĺžky, textúry, objemu, cestičky a bokov.

## 38. Novinky vo verzii 0.90

- **⚡ Face na 1 klik …** ◀
- **Face Editor:** Pridať fotky ▾ · Upraviť fotku ▾
- **Hlavné okno:** Automaticky (obrazovka) ⛶
- **Fotka vedľa** → 3D Workspace
- **Vrásky / starnutie**, aj ako reliéf (overiť v hre) → Zjednotiť pleť
- **Kvapkadlo: tón z obrázka …** → Zjednotiť pleť
- **Zrkadliť účes** → Knižnica účesov
- **Vymazať náhľady** → Výkon a hardvér
- **Importovať balík tvárí zo ZIP …**
- **Vložiť obrázok zo schránky (Ctrl+V)**
- **Upraviť v Blenderi:** Blender sa otvorí s tvárou a vlasmi. Tvarujte a uložte Ctrl+S. Body nepridávajte ani nemažte.
- **Upraviť v Blenderi:** Neprevzaté – tvár zostáva bez zmeny: Objekt chýba alebo bol premenovaný; Zmenili sa plochy alebo poradie bodov. Tvár sa medzitým zmenila. Otvorte ju v Blenderi znova.
- **+1:** Rovnaký účes aj u
- **Nedá sa použiť ako účes:** Tento filter v Assets zobrazí tieto tváre; po kliknutí sa ukáže dôvod.
- Niektoré hlavy sú postavené inak než ostatné. Ak vlasová pokožka nesedí, účes sa neponúka; filter uvádza dôvod.
- **Pripojiť knižnicu účesov:** Súbory zostávajú, kde sú; nič sa nekopíruje.
- **Odstrániť čelenku:** Keď program vyberá účes sám, zrkadlí ho podľa fotky a vynechá čelenku.
- **Len fúzy:** Pri prevzatí brady možno vziať aj len fúzy alebo len bradu na brade a lícach (len pri bradách s vlastnými 3D dielmi).
- **Predvoľby (súčasť programu):** Priložené šablóny obsahujú len čísla, nie účes. Ak originál chýba, vyberie sa najpodobnejší z vašich priečinkov, alebo žiadny, ak nič nesedí. Prvé hľadanie môže trvať niekoľko minút.
- Časti očí v modeli vlasov sa pri výmene vynechajú. Tvári zostanú jej vlastné oči.
- **Pred a po vedľa seba:** V knižnici účesov sa medzi účesmi pohybujete šípkami.
- **Bezstratové ukladanie:** pri ukladaní textúry sa prepočítajú iba zmenené bloky 4×4; zvyšok zostáva bez zmeny.
- Pred uložením textúry program zobrazí formát, rozlíšenie, veľkosť súboru a podiel zmenenej plochy.
- V Textúrovom štúdiu ukazujú UV línie, kde modely na textúre ležia a koľko trojuholníkov je mimo nej.
- Štúdio vrstiev si pamätá vrstvy pre každú tvár a textúru a nabudúce ich znova zobrazí; facepack zostáva bez zmeny.
- **Ostré zobrazenie:** Platí od ďalšieho spustenia. Pri mierke Windows 125 alebo 150 % je text ostrý; obrázky pôsobia pomerne menšie.
- Ak beží viac úloh naraz, päta zobrazí každú zvlášť; zastaviť možno vytváranie tvárí.
- **Potom vypnúť počítač:** začiarkavacie pole vedľa tlačidla na zastavenie. Po vytvorení sa počítač po 60 sekundách odpočtu vypne; „Nevypínať“ to zruší. Po zastavení zostane zapnutý. Po každom spustení je pole vypnuté.
- Dávkový režim → **Celý tím**
- **Viac priečinkov:** Po prvom priečinku sa „Celý tím“ spýta, či pridať ďalší. Pri viacerých priečinkoch je priečinok bez podpriečinkov samostatný tím s názvom priečinka.
- **Viac tvárí naraz:** Pri vytváraní viacerých tvárí vznikajú až 4 súčasne, ak stačí pamäť a procesor. Neplatí pre „najlepší z 8“, úsporu energie a projekty.
- **Priečinok klubu:** Tvár s tímom (zadajte ID/názov tímu, „Použiť“) sa vytvorí do `výstup\<názov>`, inak priamo do výstupu. Hotové tváre sa nepresúvajú.
- **Obrázky tímu:** Po „Celý tím“ je v priečinku tímu `Screenshots` s obrázkom každého hráča a `squad_overview.png` so všetkými (vyžaduje vykreslenie výsledku).
- **Výber účesu:** Chrániče hlavy a čelenky sa už nevyberajú automaticky; dredy a vrkôčiky len keď nič iné nesedí alebo ich má vlastná hlava hráča. V okne účesov si môžeš vybrať ktorýkoľvek.
- **Oči:** Pri prispôsobení fotke zostávajú obe oči rovnako ďaleko od stredu, v rovnakej výške aj hĺbke, aby hráč v hre neškúlil. Skôr vytvorené tváre vytvor znova.
- **Správa o kvalite:** V časti „Export“ skontroluje „Správa o kvalite“ vybrané (inak všetky) tváre: súbory, textúry, minitváre, rozdiely oproti fotke, tímy a cieľ exportu. Mení sa len to, na čo kliknete.
- **Čo má zostať v priečinku tímu?** Pri spustení „Celý tím“ vyberiete, čo v priečinku zostane okrem priečinkov hráčov a „Screenshots“. Maže sa len po úplne úspešnom vytvorení.
- „Správa o kvalite“ kontroluje aj siete a oči, v 3D označí oči a vlasy a opraví oči so zálohou. Pred exportom sa chyby ukážu znova.
- Brada od iného darcu (ID, prázdne = žiadna) („Vybrať bradu podľa obrázka“) Fúzy · Briadka · Plnofúz: „Prehľadať všetko“. „Podľa fotky“. Celá brada / Len fúzy / Len brada a líca.
- Zhoda s fotkou: 0–100 zo 100.
- Automaticky vylepšiť (niekoľko min).
- **Prehľad kádra:** Kliknutím na tvár otvoríte editor. Čo potrebuje prácu, je prvé.
- **Hľadač medzier:** CSV zoznam s menom alebo ID, tímom a prípadne hodnotením. Bez ID sa meno hľadá v Player.bin. Dvojklik otvorí hľadanie obrázkov.
- **Vytvoriť balík tvárí:** ZIP obsahuje herné súbory, minitváre, náhľad, zoznam hráčov a návod v nemčine a angličtine. Fotky v ňom nie sú.
- **Prevziať tímy**
- **Ďalšie fotky:** Dve až štyri fotky spredu zlepšia tvar hlavy. Všetky musia ukazovať toho istého hráča.
