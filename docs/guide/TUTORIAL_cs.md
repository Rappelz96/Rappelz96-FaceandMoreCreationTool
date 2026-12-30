# Rappelz96 FaceandMore CreationTool – Návod pro začátečníky

> Překlad vytvořil asistent, rodilými mluvčími nebyl zkontrolován. Předloha: [TUTORIAL_en.md](TUTORIAL_en.md). Popsaná verze: **0.69.0 (beta)**.

Program vytváří z fotografií obličeje pro PES 2021 / Football Life (Windows).

> **Důležité**: potřebujete **vlastní složky s obličeji PES** (obličeje a účesy). Herní soubory, `Player.bin` ani fotografie nejsou součástí. Program **se nikdy nedotýká složky hry**: hotové obličeje si zkopírujete sami. Nejdřív si udělejte zálohu.

## 1. Instalace
1. Stáhněte úplný balíček pro Windows v části **Releases** na GitHubu a rozbalte **celou složku** na místo, kam smíte zapisovat (ne do «Program Files»).
2. Spusťte `Rappelz96-FaceandMoreCreationTool.exe` nebo `Start_FaceForge.bat`. Python instalovat nemusíte.
3. Pro každou novou betu použijte **novou složku**.

## 2. První spuštění
Otevřete **Nastavení**; průvodce vás provede: složky s obličeji, **výstupní složka**, `Player.bin` (volitelně), balíčky obličejů (čím více, tím lepší návrhy), výkon (CPU/GPU), jazyk a motiv (i **Cyber Blue**). **Úvodní stránka** ukazuje poslední obličeje a projekty, poslední exporty a diagnostiku.

## 3. Vytvoření obličeje z fotografie
1. Stránka **Fotky**: přetáhněte fotky do seznamu.
2. Zadejte **ID hráče** (název složky) a jméno.
3. Dobrá fotka: zepředu, rovnoměrné světlo, velký obličej, zavřená ústa. Pomáhají i profilové fotky.
4. **Pomocné čáry** přes fotku: ovál, linie očí, střední osa, třetiny; zobrazí se náklon.
5. Spusťte **Vytvořit** nebo **Vytvořit vše**; je vidět průběh a zbývající čas. Po prvním hotovém obličeji je zbývající čas přesnější; program si pamatuje dobu na jeden obličej.
6. Na konci seznam **upozornění** (otevřená ústa, nejistý účes …) ukáže, co ještě neodpovídá fotce.
Obličeje jsou ve výstupní složce (jedna složka na ID). **Načíst výstupní složku …** je vrátí do seznamu.

## 4. Úpravy (editor)
Pravé tlačítko na obličeji → úpravy. Posuvníky **barvy** a **tvaru**; **před/po**; hodnoty jsou **vždy absolutní od originálu** (nic se nesčítá; vše na nule = originál). Opakovaně použitelné **profily**; **Použít profil na výběr …** (pravé tlačítko, více obličejů) s průběhem, hlášením a **Zpět**. Retušovací štětec, automatická oprava skvrn, sjednocení odstínu pleti. Po změně tvaru zkontrolujte **oči**.

## 5. 3D okno
Levé tlačítko: otáčení; pravé: posun; kolečko: zoom. Pohledy (zepředu/vlevo/vpravo/shora) vpravo nahoře, panel nástrojů dole. Políčko srovnání ukazuje uložený stav. Části zvlášť (pokožka hlavy, vlasy, vousy). **Upravit vlasy / vousy**: malé omezené úpravy (±5 mm, 95–105 %, ±5°). Sochařský štětec: **Uložit kopii**; originál se nepřepisuje.

## 6. Oči
**Výška (X)**: kladná = **nahoru**; **hloubka (Y)**: kladná = **dozadu** – *potvrzeno ve hře*. **Vzdálenost (Z)**: opačně pro každé oko – *odvozeno z obrázků*. Krok 0,005 je už dobře vidět; propojit, zrcadlit, průměr, zpět/znovu (Ctrl+Z / Ctrl+Y), diagnostika a okno **3D pohled** s pěti pohledy. Před uložením se vytvoří záloha `face.fpk`.

## 7. Studio textur
Seznam textur, pás náhledů, kanály RGBA/RGB/R/G/B/A surově (bez výkladu), posuvník před/po, **export PNG** a **import PNG do kopie** (jen stejná velikost; originál zůstane nedotčen). *Potvrzeno ve hře: importovaná textura se objeví.* Přepsání přidá lehký šum komprese.

## 8. Studio minifaců
Miniface je malý obrázek hráče (sestava, karta hráče). Vyberte fotku, nastavte zoom a posun a uložte `player_<ID>.dds` (256×256, DXT5); starý soubor se uloží jako `.backup`. *Formát, cesta a průhlednost potvrzeny ve hře.* V modu: `common\render\symbol\player\<ID>.dds`.

## 9. Zdroje, projekty, týmy
**Zdroje**: procházení obličejů a účesů (hledání, kategorie, barevný filtr, oblíbené). **Projekty**: ukládání s verzemi, archivy. **Přiřadit tým …**: ID a název zadáváte sami; při exportu může vzniknout složka na tým.

## 10. Export
Složka nebo ZIP, s rozvržením (A–D). Před každým exportem **kontrola** hledá poškozené obličeje, chybějící textury, duplicitní či neplatná ID a existující cíle: **chyby** zastaví, **upozornění** se ptají; nahrazený cíl zůstane jako složka `.backup`. Potom **vy** složku zkopírujete do modu hry, např. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, a znovu otevřete obrazovku hráče.

## 11. Aktualizace
**Nastavení → Aktualizace**: hledat, instalovat z webu nebo ze ZIP; záloha před instalací, obnova možná. Je to beta: důležité obličeje ukládejte zvlášť.

## 12. Když něco nejde
Obličej ≠ fotka: přečtěte upozornění, lepší fotka, oprava v editoru. Skvrny: automatická oprava/štětec. Účes: jiná volba ve Zdrojích. Oči: malé kroky + 3D pohled. Export zastaven: vyřešte seznam kontroly. Ve hře se nic nemění: správná složka modu? správné ID? Znovu otevřete obrazovku hráče.

## 13. Co je ve hře ověřeno (0.69.0, jeden obličej)
**Potvrzeno**: osy očí X a Y, import textur, soubor miniface. **Testováno, ve hře neověřeno**: zbytek. **Zatím ne**: zrcadlení vlasů.

## 14. Novinky ve verzi 0.68

- **Výměna vlasů:** Přenese vlasy (a podle přání i vousy) jiného obličeje na tvůj obličej. Barvu vlasů lze zvolit, i volně v nástroji pro výběr barvy. „Před / po“ přepíná zobrazení, dobrá nastavení uložíš jako předvolbu. Když je „Převzít vousy dárce“ vypnuto, nezůstane ani plnovous.
- **Sjednotit pleť:** V 3D pracovním prostoru je tlačítko „Sjednotit pleť …“. Vyrovná odstín, lesk a barvu na obočí a víčkách, ukáže náhled na 3D hlavě a výsledek zapíše do kopie.
- **Automatické přizpůsobení vlasů / vousů:** Tlačítko „Upravit automaticky (1 klik)“ nastaví posuvníky za tebe. Zpět pomocí Ctrl+Z.
- **Porovnání:** Fotografii a obličej lze položit přes sebe nebo vedle sebe. Jako „před / po“ ukáže také, co změna na obličeji způsobila.
- **Pleť z fotografií:** Lesk a oranžové tóny na obočí a víčkách se při tvorbě zmírní a barva se sladí se zbytkem pleti.
- **Stav ověření:** Ve hře potvrzeno: lesk a barva pleti na obočí a víčkách, výměna vlasů s plnovousem i bez něj. Jen otestováno, ve hře neviděno: Sjednotit pleť, automatické přizpůsobení, porovnání, předvolby výměny vlasů.

## 15. Novinky ve verzi 0.69

- **Shoda v porovnávacím zobrazení:** jedna hodnota ukazuje, jak hlava sedí na fotografii, zvlášť kostní struktura (lícní kosti, čelo, brada, hřbet nosu), třetiny obličeje a symetrie.
- **Hledání lépe sedící hlavy:** nejdřív nejbližší odstín pleti, potom tvar. „Použít jako základní hlavu“ ji nastaví pro nové obličeje.
- **Foto na obličej:** rozpozná se knír a bradka, kůže dostane jemné póry, bledé obočí zesílí. Barva vousů z fotografie platí jen u dárců s vlastní texturou vousů.
- **Stav ověření:** ve hře viděno: hledání hlavy se vhodným odstínem pleti. Jen testováno: póry, obočí, barva vousů, nové měřicí body.

## 16. Novinky ve verzi 0.69.1

- **Ostřejší 3D zobrazení:** když přestaneš otáčet, obraz se na pozadí ve dvou krocích přerenderuje ve větším rozlišení. V Nastavení → Výkon zvol „3D zobrazení“: Rychlé, Vyvážené nebo Nejvyšší kvalita.
- **Grafická karta:** s balíčkem `moderngl` pomáhá grafická karta kreslit 3D obraz; jinak automaticky běží procesor. Režim „CPU“ nebo „Úspora energie“ grafickou kartu vypne.
- **Náhled účesů:** v 3D okně „Vyměnit vlasy“ vyber kategorii (Krátké, Střední, Dlouhé, Velký objem, Culík/drdol, Ježek, Bez vlasů, Vousy), prohlédni si náhledy a nasaď účes na obličej. „Přidat složku s účesy …“ kategorie doplní.
- **Průběh načítání a OK:** při načítání náhledů a výpočtu účesu ukazuje průběh lišta v okně i ve stavovém řádku 3D stránky. „OK“ zapíše vybraný účes do kopie a okno zavře; originál se nemění.
- **Tým v editoru obličejů:** v kartě „Základ“ napiš ID a název týmu a klikni na „Použít“ – platí pro označené obličeje. V „Hledat hráče“ je tým vedle ID hráče; dvojklik na sloupec „Tým“ otevře „Přiřadit tým“.
- **Příkazy a nápověda v 3D okně:** tlačítko „Nápověda a příkazy“ je vždy vidět. Napiš např. „teplejší pleť“, „větší uši“, „širší ústa“, „oči blíž“, „sladit pleť“ nebo „vyměnit vlasy“. „Přizpůsobit automaticky“ funguje jedním kliknutím i bez výběru.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Přizpůsobit odstín pleti fotce** / **Zjemnit obočí** (ve výchozím stavu zapnuto): po sestavení se odstín pleti změří podle fotky a upraví, příliš tmavé obočí se zjemní.
- **Vyhladit pleť** / **Vyrovnat kruhy kolem očí** (ve výchozím stavu vypnuto): pro kontrastní fotky; vyhladí skvrny na pleti a vyrovná tmavé kruhy pod očima.
- **Vousy, vlasy, světlo:** plnovous dárce účesu dostane obličej jen tehdy, když ho ukazuje sama fotka; knír a bradka pocházejí z fotky. Dlouhé světlé vlasy se už neztmavují. Vyrovnání pleti zachovává světlo a stíny z fotky.
- **Vybrat nejlepší z 8 účesů (trvá déle):** Při automatickém účesu nástroj sestaví 8 variant (asi 4 minuty na obličej) a ponechá nejlepší.
- **Porovnat varianty** – v editoru obličeje: ukáže všechny varianty s poznámkami, co se liší od fotky. „Použít tuto“ sestaví obličej znovu s tímto účesem.

## 18. Novinky ve verzi 0.71

- Automaticky: prameny vlasů namalované na čele základní hlavy se odstraní. Světlá blond se měří ze světlé části vlasů.
- **Zkontrolovat kvalitu** (Face Editor): ukáže, zda jsou soubory úplné, co se liší od fotky a co můžete udělat. Nepotvrzuje vzhled ve hře.
- Okno variant zobrazuje jako první vaši fotku pro porovnání.

## 19. Novinky ve verzi 0.72

- Výběr účesu: dárci s visícími copánky nebo prameny se vyřadí, pokud na vaší fotce žádné nejsou.

## 20. Novinky ve verzi 0.73

- S grafickou kartou je 3D zobrazení mnohem rychlejší a při otáčení zůstává ostré. Bez ní funguje jako dřív.

## 21. Novinky ve verzi 0.74

- Po aktualizaci okno ukáže novinky (anglicky); znovu ho otevřete v nápovědě (F1). Tlačítko tam zkopíruje údaje o systému pro hlášení chyb.

## 22. Novinky ve verzi 0.75

- Na stránce „Export“ instaluje do hry už jen tlačítko „Nainstalovat do hry“: nahrazené soubory zálohuje, umí krok vrátit a nabídne doplnění chybějícího řádku do sider.ini.
- Dvojitá tlačítka byla odstraněna: použijte postranní panel, horní lištu a F1.
- Aktualizace se hledají nejvýše jednou za 12 hodin; nová verze se ukáže jako tlačítko vpravo dole.
- V nízkých oknech je rozložení úspornější, aby se méně posouvalo.

## 23. Novinky ve verzi 0.76

- Okno balíčků tváří hned zobrazí uložený seznam a změny hledá mnohem rychleji. „Vyhledat nové balíčky“ zkontroluje vše znovu na požádání.

## 24. Novinky ve verzi 0.77

- V nastavení je nově „Profil výkonu“. Automatická volba se řídí vaším počítačem; změníte-li 3D zobrazení nebo mezipaměť sami, vaše hodnoty zůstanou. Hotové tváře jsou u všech profilů stejné.

## 25. Novinky ve verzi 0.78

- Na malých nebo zvětšených obrazovkách se nyní okna i 3D nástroje vejdou: tlačítka se přesunou na druhý řádek a vysoké sloupce lze posouvat.

## 26. Novinky ve verzi 0.79

- Po akci stavový řádek ukáže, zda skončila, nebo selhala, a kde se počítá, i procenta. Instalace do hry má ukazatel průběhu.

## 27. Novinky ve verzi 0.80

- Dialogy a okna nástrojů se otevírají tam, kde jste je nechali; okna s volitelnou velikostí si pamatují i velikost.

## 28. Novinky ve verzi 0.81

- „Face na 1 klik“ (úvodní stránka a lišta fotek): vyberte fotky a získáte hotové obličeje. Do hry se nic neinstaluje.
- Příliš tmavé nebo teple zabarvené fotky a tvrdé stíny na jedné straně obličeje se před rozpoznáním barev vyrovnají; soubor s fotkou se nemění.

## 29. Novinky ve verzi 0.82

- Ve 3D pracovní ploše je záložka „Hair Studio“: vyberte účes z knihovny obličejů, nastavte barvu, polohu a velikost, uložte jako šablonu a zapište pomocí „Zapsat do kopie“. Bez grafické karty se hlava otáčí mnohem plynuleji.

## 30. Novinky ve verzi 0.83

- S volbou FLAME se úsměv nebo otevřená ústa na fotce zčásti odstraní z tvaru hlavy.

## 31. Novinky ve verzi 0.84

- Hráči se z názvu souboru rozpoznávají lépe. Sloupec stavu ukazuje nejisté a nejednoznačné shody; dvojklikem hráče vyberete a program si to zapamatuje. S volbou „Vlastní účes z facepacku“ se použije účes z obličeje tohoto hráče, pokud je použitelný. Může být starší než vaše fotka.

## 32. Novinky ve verzi 0.85

- Dávkový režim: podsložky jsou týmy. Náhled ukáže, co se vytvoří; můžete nastavit týmy, vyřadit fotky a vybrat hráče. Obličeje se uloží do výstup/tým/ID; existující se přeskočí. 3D: karta „Kamera“ má posuvníky a seznam kláves.
- Na kartě „Kamera“: volně otáčejte světlem (náhled materiálu), zobrazte fotku v rohu nebo ji v pohledu „Zepředu“ poloprůhledně přiložte přes hlavu.

## 33. Novinky ve verzi 0.86

- Náhled dávky ukazuje kontrolu každé fotky a po dávce se zobrazí zpráva (uloží se i jako textový soubor). Na kartě „Kamera“ lze pro boční pohled vybrat boční fotku a srovnat ji čtyřmi posuvníky.

## 34. Novinky ve verzi 0.87

- Složky lig: liga/tým/fotka. V náhledu lze vyměnit fotku a ze zprávy znovu sestavit neúspěšné. Ve 3D ukazuje „Před | Po“ oba stavy vedle sebe a boční fotku lze táhnout myší.

## 35. Novinky ve verzi 0.87.1

- Důvody kontroly fotky jsou ve vašem jazyce. Seznam světel ukazuje „Vlastní světlo“, fotka vybraná přes „Jiná fotka“ se u obličeje pamatuje a seznam kláves rozlišuje otočení a náklon.

## 36. Novinky ve verzi 0.88

- **Vzhled:** Grafit (prémiový tmavý).
- **3D Workspace:** Velké zobrazení (F), Na obličej (G).
- **Nástroje fotky:** Zrcadlit, Srovnat, Oříznout (táhněte rámeček), Jas, Kontrast, Ostrost; Opravit oči a ústa. Uloží se kopie; originál zůstane beze změny.
- **Pozastavit:** Pozastaveno. „Pokračovat“ sestaví další obličej.
- **Zkontrolovat minifaces:** Bez minifacu; Stejný obrázek u více hráčů.
- **Porovnat obličeje:** Vyberte dva až čtyři obličeje.
- **Zdroje:** Pravé tlačítko: oblíbené. Přetažením dlaždice na náhled nebo na „Face Editor“ ji použijete.

## 37. Novinky ve verzi 0.89

- **Hair Studio:** Nové kategorie účesů: Crew Cut, French Crop, Textured Crop, Pěšinka uprostřed, Pěšinka na straně, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kudrnaté, Vlnité.
- Přiřazení: klikni na účes a vyber v poli „Vlastní kategorie“. Nové kategorie jsou prázdné, dokud nic nepřiřadíš; jedna na účes. Platí i v prohlížeči assetů a při výměně vlasů.
- Krátké, středně dlouhé a dlouhé se nově určují podle délky vlasů; vousy se nepočítají. V prohlížeči assetů knihovnu jednou znovu načti.
- „Velmi krátké“ opět nachází účesy, i při stavbě z fotek.
- **Knihovna účesů:** Kategorie vlevo, účesy na neutrální hlavě, pohled zepředu nebo zezadu, tři velikosti. Jedno kliknutí ukáže účes na tvém obličeji; zapisuje se až do kopie.
- Výměna vlasů: u některých dlouhovlasých hlav už po krátkém účesu nezůstává skvrna na zátylku.
- Mnoho účesů je už předem zařazeno podle stylu (návrh odhadnutý z obrázků). Vaše volba má vždy přednost.
- Prázdné kategorie se už nezobrazují.
- Kontrola balíků na pozadí už nevrací seznam na první stránku, když se nic nezměnilo.
- Načítání knihovny je nyní vidět i v dolním řádku hlavního okna.
- Otazník pod účesem v kategorii stylu znamená, že jde jen o návrh.
- Editor vlasů v Hair Studiu: filtruje existující účesy podle délky, textury, objemu, pěšinky a boků.

## 38. Novinky ve verzi 0.90

- **⚡ Face na 1 klik …** ◀
- **Face Editor:** Přidat fotky ▾ · Upravit fotku ▾
- **Hlavní okno:** Automaticky (obrazovka) ⛶
- **Fotka vedle** → 3D Workspace
- **Vrásky / stárnutí**, také jako reliéf (ověřit ve hře) → Sjednotit pleť
- **Kapátko: tón z obrázku …** → Sjednotit pleť
- **Zrcadlit účes** → Knihovna účesů
- **Smazat náhledy** → Výkon a hardware
- **Importovat balík obličejů ze ZIP …**
- **Vložit obrázek ze schránky (Ctrl+V)**
- **Upravit v Blenderu:** Blender se otevře s obličejem a vlasy. Tvarujte a uložte Ctrl+S. Body nepřidávejte ani nemažte.
- **Upravit v Blenderu:** Nepřevzato – obličej zůstává beze změny: Objekt chybí nebo byl přejmenován; Změněny plochy nebo pořadí bodů. Obličej se mezitím změnil. Otevřete ho v Blenderu znovu.
- **+1:** Stejný účes také u
- **Nelze použít jako účes:** Tento filtr v Assets zobrazí tyto obličeje; po kliknutí se ukáže důvod.
- Některé hlavy jsou postavené jinak než ostatní. Pokud vlasová pokožka nesedí, účes se nenabízí; filtr uvádí důvod.
- **Připojit knihovnu účesů:** Soubory zůstávají, kde jsou; nic se nekopíruje.
- **Odstranit čelenku:** Když program vybírá účes sám, zrcadlí ho podle fotky a vynechá čelenku.
- **Jen knír:** Při převzetí vousů lze vzít i jen knír nebo jen vousy na bradě a tvářích (jen u vousů s vlastními 3D díly).
- **Předvolby (součást programu):** Přiložené šablony obsahují jen čísla, ne účes. Chybí-li originál, vybere se nejpodobnější z vašich složek, nebo žádný, pokud se nic nehodí. První hledání může trvat několik minut.
- Části očí v modelu vlasů se při výměně vynechají. Obličeji zůstanou jeho vlastní oči.
- **Před a po vedle sebe:** V knihovně účesů se mezi účesy pohybujete šipkami.
- **Bezeztrátové ukládání:** Při uložení textury se přepočítají jen změněné bloky 4×4; zbytek zůstává beze změny.
- Před uložením textury program zobrazí formát, rozlišení, velikost souboru a podíl změněné plochy.
- V Texturovém studiu ukazují UV linie, kde modely na textuře leží a kolik trojúhelníků je mimo ni.
- Studio vrstev si pamatuje vrstvy pro každý obličej a texturu a příště je znovu zobrazí; facepack zůstává beze změny.
- **Ostré zobrazení:** Platí od příštího spuštění. Při měřítku Windows 125 nebo 150 % je text ostrý; obrázky působí v poměru menší.
- Běží-li více úloh najednou, zápatí zobrazí každou zvlášť; zastavit lze vytváření obličejů.
- **Poté vypnout počítač:** zaškrtávací pole vedle tlačítka pro zastavení. Po vytvoření se počítač po 60 sekundách odpočtu vypne; „Nevypínat“ to zruší. Po zastavení zůstane zapnutý. Po každém spuštění je pole vypnuté.
- Dávkový režim → **Celý tým**
- **Více složek:** Po první složce se „Celý tým“ zeptá, zda přidat další. Při více složkách je složka bez podsložek samostatný tým pojmenovaný podle složky.
- **Více obličejů najednou:** Při vytváření více obličejů vznikají až 4 současně, pokud stačí paměť a procesor. Neplatí pro „nejlepší z 8“, úsporu energie a projekty.
- **Složka klubu:** Obličej s týmem (zadejte ID/název týmu, „Použít“) se vytvoří do `výstup\<název>`, jinak přímo do výstupu. Hotové obličeje se nepřesouvají.
- **Obrázky týmu:** Po „Celý tým“ je ve složce týmu `Screenshots` s obrázkem každého hráče a `squad_overview.png` se všemi (vyžaduje vykreslení výsledku).
- **Výběr účesu:** Chrániče hlavy a čelenky se už nevybírají automaticky; dredy a copánky jen když nic jiného nesedí nebo je má vlastní hlava hráče. V okně účesů si můžeš vybrat kterýkoli.
- **Oči:** Při přizpůsobení fotce zůstávají obě oči stejně daleko od středu, ve stejné výšce i hloubce, aby hráč ve hře nešilhal. Dříve vytvořené obličeje vytvoř znovu.
- **Zpráva o kvalitě:** V části „Export“ zkontroluje „Zpráva o kvalitě“ vybrané (jinak všechny) obličeje: soubory, textury, miniobličeje, rozdíly oproti fotce, týmy a cíl exportu. Mění se jen to, na co kliknete.
- **Co má zůstat ve složce týmu?** Při spuštění „Celý tým“ vybereš, co ve složce zůstane kromě složek hráčů a „Screenshots“. Maže se jen po zcela úspěšném vytvoření.
- „Zpráva o kvalitě“ kontroluje i sítě a oční bulvy, ve 3D označí oči a vlasy a umí oči opravit se zálohou. Před exportem se chyby ukážou znovu.
- Vousy od jiného dárce (ID, prázdné = žádné) („Vybrat vousy podle obrázku“) Knír · Bradka · Plnovous: „Prohledat vše“. „Podle fotky“. Celé vousy / Jen knír / Jen brada a tváře.
- Shoda s fotkou: 0–100 ze 100.
- Automaticky vylepšit (několik min).
- **Přehled kádru:** Kliknutím na obličej otevřete editor. Co potřebuje práci, je první.
- **Hledač mezer:** CSV seznam se jménem nebo ID, týmem a případně hodnocením. Bez ID se jméno hledá v Player.bin. Dvojklik otevře hledání obrázků.
- **Vytvořit balíček:** ZIP obsahuje herní soubory, miniobličeje, náhled, seznam hráčů a návod v němčině a angličtině. Fotky v něm nejsou.
- **Převzít týmy**
- **Další fotky:** Dvě až čtyři fotky zepředu zlepší tvar hlavy. Všechny musí ukazovat stejného hráče.
