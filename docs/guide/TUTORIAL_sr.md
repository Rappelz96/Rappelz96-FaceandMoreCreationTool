# Rappelz96 FaceandMore CreationTool – Vodič za početnike

> Prevod je napravio asistent, izvorni govornici ga nisu proverili. Predložak: [TUTORIAL_en.md](TUTORIAL_en.md). Opisana verzija: **0.69.0 (beta)**.

Program od fotografija pravi lica za PES 2021 / Football Life (Windows).

> **Važno**: potrebne su vam **sopstvene fascikle sa licima PES** (lica i frizure). Datoteke igre, `Player.bin` i fotografije nisu priloženi. Program **nikada ne dira fasciklu igre**: gotova lica kopirate sami. Prvo napravite rezervnu kopiju.

## 1. Instalacija
1. Preuzmite kompletan paket za Windows u odeljku **Releases** na GitHub-u i raspakujte **celu fasciklu** na mesto na koje smete da pišete (ne u «Program Files»).
2. Pokrenite `Rappelz96-FaceandMoreCreationTool.exe` ili `Start_FaceForge.bat`. Python nije potrebno instalirati.
3. Za svaku novu betu koristite **novu fasciklu**.

## 2. Prvo pokretanje
Otvorite **Podešavanja**; čarobnjak vodi korak po korak: fascikle sa licima, **izlazna fascikla**, `Player.bin` (opciono), paketi lica (što ih je više, predlozi su bolji), performanse (CPU/GPU), jezik i tema (i **Cyber Blue**). **Početna stranica** prikazuje poslednja lica i projekte, poslednje izvoze i dijagnostiku.

## 3. Pravljenje lica od fotografije
1. Stranica **Fotografije**: prevucite fotografije na spisak.
2. Unesite **ID igrača** (naziv fascikle) i ime.
3. Dobra fotografija: pravo spreda, ravnomerno svetlo, veliko lice, zatvorena usta. Profilne fotografije pomažu.
4. **Pomoćne linije** preko fotografije: oval, linija očiju, središnja osa, trećine; prikazuje se nagib.
5. Pokrenite **Napravi** ili **Napravi sve**; vide se napredak i preostalo vreme. Posle prvog gotovog lica preostalo vreme postaje tačnije; program pamti trajanje po licu.
6. Na kraju spisak **napomena** (otvorena usta, nesigurna frizura …) pokazuje šta se još ne poklapa sa fotografijom.
Lica su u izlaznoj fascikli (jedna fascikla po ID-u). **Učitaj izlaznu fasciklu …** ih vraća na spisak.

## 4. Doterivanje (uređivač)
Desni klik na lice → doterivanje. Klizači za **boju** i **oblik**; **pre/posle**; vrednosti su **uvek apsolutne u odnosu na original** (ništa se ne sabira; sve na nuli = original). **Profili** za višekratnu upotrebu; **Primeni profil na izabrano …** (desni klik, više lica) sa napretkom, izveštajem i **Poništi**. Četkica za retuš, automatska popravka mrlja, ujednačavanje tona kože. Posle promene oblika proverite **oči**.

## 5. 3D prozor
Leva dugmad: okretanje; desna: pomeranje; točkić: zumiranje. Prikazi (spreda/levo/desno/odozgo) gore desno, traka sa alatkama dole. Polje poređenja prikazuje sačuvano stanje. Delovi posebno (poglavina, kosa, brada). **Prilagodi kosu / bradu**: male, ograničene korekcije (±5 mm, 95–105 %, ±5°). Četkica za vajanje: **Sačuvaj kopiju**; original se ne prepisuje.

## 6. Oči
**Visina (X)**: pozitivno = **gore**; **dubina (Y)**: pozitivno = **unazad** – *potvrđeno u igri*. **Razmak (Z)**: suprotno za svako oko – *zaključeno iz slika*. Korak od 0,005 već je dobro vidljiv; poveži, odrazi, prosek, poništi/ponovi (Ctrl+Z / Ctrl+Y), dijagnostika i prozor **3D prikaz** sa pet prikaza. Pre čuvanja pravi se rezervna kopija datoteke `face.fpk`.

## 7. Studio tekstura
Spisak tekstura, traka sličica, kanali RGBA/RGB/R/G/B/A sirovo (bez tumačenja), klizač pre/posle, **izvoz PNG** i **uvoz PNG u kopiju** (samo ista veličina; original ostaje netaknut). *Potvrđeno u igri: uvezena tekstura se pojavljuje.* Ponovno pisanje dodaje blagi šum kompresije.

## 8. Studio minifejsa
Miniface je mala slika igrača (postava, kartica igrača). Izaberite fotografiju, podesite zum i pomeraj i sačuvajte `player_<ID>.dds` (256×256, DXT5); stara datoteka postaje `.backup`. *Format, putanja i providnost potvrđeni u igri.* U modu: `common\render\symbol\player\<ID>.dds`.

## 9. Resursi, projekti, timovi
**Resursi**: pregled lica i frizura (pretraga, kategorije, filter boje, omiljeno). **Projekti**: čuvanje sa verzijama, arhive. **Dodeli tim …**: ID i naziv upisujete sami; pri izvozu može nastati fascikla po timu.

## 10. Izvoz
Fascikla ili ZIP, sa rasporedom (A–D). Pre svakog izvoza **provera** traži oštećena lica, nedostajuće teksture, udvojene ili nevažeće ID-ove i postojeća odredišta: **greške** zaustavljaju, **napomene** pitaju; zamenjeno odredište ostaje kao fascikla `.backup`. Zatim **vi** kopirate fasciklu u mod igre, npr. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, i ponovo otvorite ekran igrača.

## 11. Ažuriranja
**Podešavanja → Ažuriranja**: traženje, instalacija sa veba ili iz ZIP-a; rezervna kopija pre instalacije, moguće vraćanje. Ovo je beta: važna lica sačuvajte posebno.

## 12. Kada nešto ne radi
Lice ≠ fotografija: pročitajte napomene, bolja fotografija, ispravka u uređivaču. Mrlje: automatska popravka/četkica. Frizura: drugi izbor u Resursima. Oči: mali koraci + 3D prikaz. Izvoz zaustavljen: rešite spisak provere. U igri se ništa ne menja: prava fascikla moda? pravi ID? Ponovo otvorite ekran igrača.

## 13. Šta je provereno u igri (0.69.0, jedno lice)
**Potvrđeno**: ose očiju X i Y, uvoz tekstura, datoteka miniface. **Testirano, u igri nije provereno**: ostalo. **Još ne**: odraz kose.

## 14. Novo u verziji 0.68

- **Zamena kose:** Prenosi kosu (a po želji i bradu) drugog lica na tvoje lice. Boja kose se može birati, i slobodno alatkom za izbor boje. „Pre / posle“ prebacuje prikaz, a dobra podešavanja čuvaš kao šablon. Kada je „Preuzmi bradu donora“ isključeno, ne ostaje ni puna brada.
- **Uskladi kožu:** U 3D radnom prostoru je dugme „Uskladi kožu …“. Izravnava ton, sjaj i boju na obrvama i kapcima, prikazuje pregled na 3D glavi i upisuje rezultat u kopiju.
- **Automatsko prilagođavanje kose / brade:** Dugme „Prilagodi automatski (1 klik)“ umesto tebe postavlja klizače. Poništi sa Ctrl+Z.
- **Prikaz poređenja:** Fotografija i lice mogu se postaviti jedno preko drugog ili jedno pored drugog. Pokazuje i kao pre / posle šta je promena učinila licu.
- **Koža iz fotografija:** Sjaj i narandžasti tonovi na obrvama i kapcima ublažavaju se pri izradi, a boja se usklađuje sa ostatkom kože.
- **Stanje provere:** Potvrđeno u igri: sjaj i boja kože na obrvama i kapcima, zamena kose sa punom bradom i bez nje. Samo testirano, nije viđeno u igri: Uskladi kožu, automatsko prilagođavanje, prikaz poređenja, šabloni zamene kose.

## 15. Novo u verziji 0.69

- **Podudarnost u prikazu poređenja:** jedna vrednost pokazuje koliko glava odgovara fotografiji; posebno koštana struktura (jagodice, čelo, brada, koren nosa), trećine lica i simetrija.
- **Traženje bolje glave:** prvo najbliži ton kože, zatim oblik. „Koristi kao osnovnu glavu“ postavlja je kao osnovu za nova lica.
- **Fotografija u lice:** prepoznaju se brkovi i čuperak brade, koža dobija fine pore, blede obrve postaju jače. Boja brade sa fotografije važi samo za donore sa sopstvenom teksturom brade.
- **Stanje provere:** viđeno u igri: traženje glave sa odgovarajućim tonom kože. Samo testirano: pore, obrve, boja brade, nove merne tačke.

## 16. Novo u verziji 0.69.1

- **Oštriji 3D prikaz:** kad prestaneš da okrećeš, slika se u pozadini u dva koraka ponovo iscrta veća. U Podešavanja → Performanse izaberi „3D prikaz“: Brzo, Uravnoteženo ili Najviši kvalitet.
- **Grafička kartica:** sa paketom `moderngl` grafička kartica pomaže da se nacrta 3D slika; inače se automatski koristi procesor. Režim „CPU“ ili „Štednja energije“ isključuje grafičku karticu.
- **Pregled frizura:** u 3D prozoru „Zameni kosu“ izaberi kategoriju (Kratko, Srednje, Dugo, Mnogo volumena, Rep/punđa, Ošišano, Bez kose, Brada), pogledaj preglede i stavi frizuru na lice. „Dodaj fasciklu sa frizurama …“ popunjava kategorije.
- **Napredak i OK:** dok se pregledi učitavaju i frizura računa, traka u prozoru i u statusnoj liniji 3D strane prikazuje napredak. „OK“ upisuje izabranu frizuru u kopiju i zatvara prozor; original ostaje nepromenjen.
- **Tim u uređivaču lica:** u kartici „Osnova“ upiši ID i naziv tima i klikni „Preuzmi“ – važi za označena lica. U „Traži igrača“ tim je pored ID-a igrača; dvoklik na kolonu „Tim“ otvara „Dodeli tim“.
- **Komande i pomoć u 3D prozoru:** dugme „Pomoć i komande“ je uvek vidljivo. Upiši npr. „toplija koža“, „veće uši“, „šira usta“, „oči bliže“, „uskladi kožu“ ili „zameni kosu“. „Prilagodi automatski“ radi jednim klikom, i bez izbora.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Prilagodi ton kože fotografiji** / **Ublaži obrve** (подразумевано укључено): после израде тон коже се мери према фотографији и прилагођава, а претамне обрве се ублажавају.
- **Zagladi kožu** / **Ublaži kolutove oko očiju** (подразумевано искључено): за контрастне фотографије; заглађује мрље на кожи и тамне подочњаке.
- **Брада, коса, светло:** лице добија пуну браду донора фризуре само ако је показује сама фотографија; бркови и брадица долазе са фотографије. Дуга светла коса се више не затамњује. Уједначавање коже задржава светло и сенке са фотографије.
- **Изабери најбољу од 8 фризура (траје дуже):** Уз аутоматску фризуру алат прави 8 варијанти (око 4 минута по лицу) и задржава најбољу.
- **Упореди варијанте** – у уређивачу лица: приказује све варијанте са напоменама шта одступа од фотографије. „Узми ову“ поново прави лице са том фризуром.

## 18. Ново у верзији 0.71

- Аутоматски: праменови насликани на челу основне главе се уклањају. Светлоплава боја мери се на светлом делу косе.
- **Провери квалитет** (Face Editor): показује да ли су датотеке потпуне, шта одступа од фотографије и шта можете да урадите. Не потврђује изглед у игри.
- Прозор варијанти прво приказује вашу фотографију за поређење.

## 19. Ново у верзији 0.72

- Избор фризуре: донори са висећим плетеницама или праменовима се изостављају када их на вашој фотографији нема.

## 20. Ново у верзији 0.73

- Са графичком картицом 3D приказ је много бржи и остаје оштар при окретању. Без ње ради као и раније.

## 21. Ново у верзији 0.74

- После ажурирања прозор приказује новости (на енглеском); поново се отвара из помоћи (F1). Тамо дугме копира податке о систему за пријаву грешака.

## 22. Ново у верзији 0.75

- На страници „Izvoz“ у игру сада инсталира само дугме „Instaliraj u igru“: чува замењене датотеке, може да опозове и нуди да дода ред који недостаје у sider.ini.
- Дупла дугмад су уклоњена: користите бочну траку, заглавље и F1.
- Ажурирања се траже највише на сваких 12 сати; нова верзија се приказује као дугме доле десно.
- У ниским прозорима распоред је збијенији да би се мање померало.

## 23. Ново у верзији 0.76

- Prozor sa paketima lica odmah prikazuje sačuvani spisak i mnogo brže traži izmene. „Potraži nove pakete” ponovo proverava na zahtev.

## 24. Ново у верзији 0.77

- U podešavanjima sada postoji „Profil performansi”. Automatski izbor prati vaš računar; ako sami promenite 3D prikaz ili keš, vaše vrednosti ostaju. Gotova lica su ista u svakom profilu.

## 25. Ново у верзији 0.78

- Na malim ili uvećanim ekranima prozori i 3D alati sada staju: dugmad prelaze u drugi red, a visoke kolone mogu da se pomeraju.

## 26. Ново у верзији 0.79

- Posle radnje statusna traka pokazuje da li je završena ili nije uspela, uz procenat tamo gde se broji. Instalacija u igru ima traku napretka.

## 27. Ново у верзији 0.80

- Дијалози и прозори алата отварају се тамо где сте их оставили; они променљиве величине памте и величину.

## 28. Ново у верзији 0.81

- „Face једним кликом“ (почетна страница и трака са фотографијама): изаберите фотографије и добијте готова лица. У игру се ништа не инсталира.
- Превише тамне или топло обојене фотографије и оштре сенке на једној страни лица уједначавају се пре очитавања боја; датотека фотографије остаје непромењена.

## 29. Ново у верзији 0.82

- 3D радни простор има картицу „Hair Studio“: изаберите фризуру из библиотеке лица, подесите боју, положај и величину, сачувајте као шаблон и упишите помоћу „Упиши у копију“. Без графичке картице глава се сада окреће много глаткије.

## 30. Ново у верзији 0.83

- Уз опцију FLAME осмех или отворена уста на фотографији делимично се уклањају из облика главе.

## 31. Ново у верзији 0.84

- Играчи се боље препознају из назива датотеке. Колона статуса приказује несигурне и двосмислене поготке; двокликом изаберите играча и програм то памти. Уз „Сопствена фризура из фејспака“ користи се фризура са лица тог играча ако је употребљива. Може бити старија од ваше фотографије.

## 32. Ново у верзији 0.85

- Групни режим: потфасцикле су тимови. Преглед показује шта ће бити направљено; можете поставити тимове, изузети фотографије и изабрати играче. Лица иду у излаз/тим/ID; постојећа се прескачу. 3D: картица „Камера“ има клизаче и списак тастера.
- На картици „Камера“: слободно окрећите светло (преглед материјала), прикажите фотографију у углу или је у погледу „Спреда“ полупровидно преклопите преко главе.

## 33. Ново у верзији 0.86

- Преглед групе показује проверу сваке фотографије, а после групе следи извештај (чува се и као текстуална датотека). На картици „Камера“ можете за бочни поглед изабрати бочну фотографију и поравнати је са четири клизача.

## 34. Ново у верзији 0.87

- Фасцикле лига: лига/тим/фотографија. У прегледу можете заменити фотографију, а из извештаја поново направити неуспеле. У 3D „Пре | После“ приказује оба стања, а бочна фотографија се превлачи мишем.

## 35. Ново у верзији 0.87.1

- Разлози провере фотографије приказују се на вашем језику. Списак светла показује „Сопствено светло“, слика изабрана преко „Друга фотографија“ памти се уз лице, а списак тастера разликује окретање и нагиб.

## 36. Ново у верзији 0.88

- **Tema:** Графит (премијум тамна).
- **3D Workspace:** Велики приказ (F), На лице (G).
- **Алати за фотографију:** Огледало, Исправи, Опсеци (превуците оквир), Осветљеност, Контраст, Оштрина; Исправи очи и уста. Чува се копија; оригинал остаје непромењен.
- **Пауза:** Заустављено. „Настави“ гради следеће лице.
- **Провери minifaces:** Без minifacea; Иста слика код више играча.
- **Упореди лица:** Изаберите два до четири лица.
- **Resursi:** Десни клик: омиљено. Превуците плочицу на преглед или на „Face Editor“ за употребу.

## 37. Ново у верзији 0.89

- **Hair Studio:** Нове категорије фризура: Crew Cut, French Crop, Textured Crop, Раздељак по средини, Раздељак са стране, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Коврџава, Таласаста.
- Додела: кликни на фризуру и изабери под „Сопствена категорија“. Нове категорије су празне док их не доделиш; једна по фризури. Важе и у прегледачу ресурса и при замени косе.
- Кратка, средње дуга и дуга сада се одређују по дужини косе; брада се не рачуна. Једном поново учитај библиотеку у прегледачу ресурса.
- „Vrlo kratka“ поново проналази фризуре, и при прављењу из фотографија.
- **Biblioteka frizura:** Категорије лево, фризуре на неутралној глави, поглед спреда или отпозади, три величине. Један клик приказује фризуру на твом лицу; уписује се тек у копију.
- Замена косе: на неким главама са дугом косом после кратке фризуре више не остаје крпа на потиљку.
- Многе фризуре су сада унапред разврстане по стилу (предлог према сликама). Ваш избор увек има предност.
- Празне категорије се више не приказују.
- Позадинска провера пакета више не враћа листу на 1. страну ако се ништа није променило.
- Учитавање библиотеке сада се види и при дну главног прозора.
- Упитник испод слике у категорији стила значи да је стил само предлог.
- Уређивач косе у Hair Studio: филтрира постојеће фризуре по дужини, текстури, волумену, раздељку и странама.

## 38. Ново у верзији 0.90

- **⚡ Face једним кликом …** ◀
- **Face Editor:** Додај фотографије ▾ · Уреди фотографију ▾
- **Glavni prozor:** Automatski (ekran) ⛶
- **Фотографија поред** → 3D Workspace
- **Боре / старење**, и као рељеф (проверити у игри) → Uskladi kožu
- **Пипета: тон коже са слике …** → Uskladi kožu
- **Пресликај фризуру** → Biblioteka frizura
- **Обриши прегледе** → Перформансе и хардвер
- **Увези пакет лица из ZIP …**
- **Налепи слику из оставе (Ctrl+V)**
- **Уреди у Blender-у:** Blender се отвара са лицем и косом. Обликујте и сачувајте са Ctrl+S. Не додајте и не бришите тачке.
- **Уреди у Blender-у:** Није преузето – лице остаје исто: Објекат недостаје или је преименован; Промењене су стране или редослед тачака. Лице се у међувремену променило. Отворите га поново у Blender-у.
- **+1:** Иста фризура и код
- **Не може се користити као фризура:** Овај филтер у Assets приказује та лица; кликните на једно да видите разлог.
- Неке главе су грађене другачије од осталих. Ако скалп не одговара, фризура се не нуди; филтер наводи разлог.
- **Повежи библиотеку фризура:** Датотеке остају где јесу; ништа се не копира.
- **Уклони траку за косу:** Када програм сам бира фризуру, пресликава је према фотографији и изоставља траку за косу.
- **Само бркови:** При преузимању браде можете узети и само бркове или само браду на подбратку и образима (само код брада са сопственим 3D деловима).
- **Šabloni (укључен):** Укључени шаблони садрже само бројеве, не и фризуру. Ако оригинал недостаје, бира се најсличнија из ваших фасцикли или ниједна ако ништа не одговара. Прва претрага може потрајати неколико минута.
- Делови очију у моделу косе изостављају се при замени. Лице задржава своје очи.
- **Пре и после једно поред другог:** У библиотеци фризура стрелицама се прелази кроз фризуре.
- **Чување без губитака:** при чувању текстуре поново се рачунају само измењени блокови 4×4; остало остаје непромењено.
- Пре чувања текстуре програм приказује формат, резолуцију, величину датотеке и удео измењене површине.
- У студију за текстуре UV линије показују где модели леже на текстури и колико троуглова је ван ње.
- Студио за слојеве памти слојеве по лицу и текстури и следећи пут их поново приказује; facepack остаје непромењен.
- **Оштар приказ:** Важи од следећег покретања. Уз Windows скалирање од 125 или 150 % текст је оштар; слике делују сразмерно мање.
- Кад више задатака ради истовремено, подножје приказује сваки посебно; израда лица може да се заустави.
- **Затим угаси рачунар:** поље поред дугмета за заустављање. После израде рачунар се гаси после одбројавања од 60 секунди; „Немој угасити“ то отказује. После заустављања остаје укључен. При сваком покретању поље је искључено.
- Grupni režim → **Цео тим**
- **Више фасцикли:** После прве фасцикле „Цео тим“ пита да ли да дода још једну. Код више фасцикли, фасцикла без потфасцикли је посебан тим са именом фасцикле.
- **Више лица одједном:** При изради више лица до 4 настају истовремено ако меморија и процесор то дозвољавају. Не уз „најбоља од 8“, уштеду енергије ни у пројектима.
- **Фасцикла клуба:** Лице са тимом (унесите ID/назив тима, „Koristi“) прави се у `излаз\<назив>`, иначе директно у излаз. Већ направљена се не премештају.
- **Слике тима:** После „Цео тим“ фасцикла тима садржи `Screenshots` са по једном сликом по играчу и `squad_overview.png` са свима (потребно је приказивање резултата).
- **Izbor frizure:** Štitnici za glavu i trake više se ne biraju automatski; dredovi i pletenice samo ako ništa drugo ne odgovara ili ih ima sopstvena glava igrača. U prozoru frizura možeš da izabereš bilo koju.
- **Oči:** Pri prilagođavanju fotografiji oba oka ostaju jednako udaljena od sredine, na istoj visini i dubini, da igrač u igri ne škilji. Ranije napravljena lica napravi ponovo.
- **Izveštaj o kvalitetu:** Na „Izvozu“ „Izveštaj o kvalitetu“ proverava izabrana (inače sva) lica: datoteke, teksture, mini lica, odstupanja od fotografije, timove i cilj izvoza. Menja se samo ono što kliknete.
- **Šta treba da ostane u fascikli tima?** Pri pokretanju „Ceo tim“ birate šta ostaje u fascikli osim fascikli igrača i „Screenshots“. Briše se samo posle potpuno uspešne izrade.
- „Izveštaj o kvalitetu“ proverava i mreže i oči, zaokružuje oči i kosu u 3D i ispravlja oči sa kopijom. Pre izvoza greške se ponovo prikazuju.
- Брада од другог донора (ID, празно = нема) („Изабери браду по слици“) Бркови · Брадица · Пуна брада: „Претражи све“. „Према фотографији“. Цела брада / Само бркови / Само брада и образи.
- Подударање са фотографијом: 0–100 од 100.
- Аутоматски побољшај (неколико мин).
- **Преглед тима:** Клик на лице отвара уређивач. Прво оно што треба поправити.
- **Тражилац празнина:** CSV списак са именом или ID-ом, тимом и по жељи оценом. Без ID-а име се тражи у Player.bin. Двоклик отвара претрагу слика.
- **Направи пакет лица:** ZIP садржи датотеке игре, минилица, слику, списак играча и упутство на немачком и енглеском. Фотографије нису укључене.
- **Преузми тимове**
- **Još fotografija:** Dve do četiri fotografije spreda poboljšavaju oblik glave. Sve moraju prikazivati istog igrača.
