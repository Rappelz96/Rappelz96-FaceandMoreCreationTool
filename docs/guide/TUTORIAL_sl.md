# Rappelz96 FaceandMore CreationTool – Navodila za začetnike

> Prevod je naredil asistent, izvorni govorci ga niso preverili. Predloga: [TUTORIAL_en.md](TUTORIAL_en.md). Opisana različica: **0.69.0 (beta)**.

Program iz fotografij ustvarja obraze za PES 2021 / Football Life (Windows).

> **Pomembno**: potrebujete **lastne mape z obrazi PES** (obrazi in pričeske). Datotek igre, `Player.bin` in fotografij ni v paketu. Program **se mape igre nikoli ne dotakne**: dokončane obraze kopirate sami. Najprej naredite varnostno kopijo.

## 1. Namestitev
1. Prenesite celoten paket za Windows v razdelku **Releases** na GitHubu in razpakirajte **celotno mapo** na mesto, kamor smete pisati (ne v «Program Files»).
2. Zaženite `Rappelz96-FaceandMoreCreationTool.exe` ali `Start_FaceForge.bat`. Pythona ni treba nameščati.
3. Za vsako novo beto uporabite **novo mapo**.

## 2. Prvi zagon
Odprite **Nastavitve**; čarovnik vodi korak za korakom: mape z obrazi, **izhodna mapa**, `Player.bin` (neobvezno), paketi obrazov (več ko jih je, boljši so predlogi), zmogljivost (CPU/GPU), jezik in tema (tudi **Cyber Blue**). **Začetna stran** prikazuje zadnje obraze in projekte, zadnje izvoze in diagnostiko.

## 3. Izdelava obraza iz fotografije
1. Stran **Fotografije**: povlecite fotografije na seznam.
2. Vnesite **ID igralca** (ime mape) in ime.
3. Dobra fotografija: naravnost spredaj, enakomerna svetloba, velik obraz, zaprta usta. Pomagajo tudi profilne fotografije.
4. **Pomožne črte** čez fotografijo: oval, črta oči, srednja os, tretjine; prikazan je nagib.
5. Zaženite **Ustvari** ali **Ustvari vse**; vidna sta napredek in preostali čas. Po prvem končanem obrazu je preostali čas natančnejši; program si zapomni čas na obraz.
6. Na koncu seznam **opozoril** (odprta usta, negotova pričeska …) pokaže, kaj se še ne ujema s fotografijo.
Obrazi so v izhodni mapi (ena mapa na ID). **Preberi izhodno mapo …** jih vrne na seznam.

## 4. Naknadna obdelava (urejevalnik)
Desni klik na obrazu → naknadna obdelava. Drsniki za **barvo** in **obliko**; **prej/potem**; vrednosti so **vedno absolutne glede na original** (nič se ne seštevа; vse na nič = original). Ponovno uporabni **profili**; **Uporabi profil za izbrano …** (desni klik, več obrazov) z napredkom, poročilom in **Razveljavi**. Čopič za retuširanje, samodejni popravek madežev, izenačitev tona kože. Po spremembi oblike preverite **oči**.

## 5. 3D okno
Leva tipka: vrtenje; desna: premik; kolešček: povečava. Pogledi (spredaj/levo/desno/zgoraj) zgoraj desno, orodna vrstica spodaj. Polje primerjave kaže shranjeno stanje. Deli posebej (lasišče, lasje, brada). **Prilagodi lase / brado**: majhni, omejeni popravki (±5 mm, 95–105 %, ±5°). Kiparski čopič: **Shrani kopijo**; originala ne prepiše.

## 6. Oči
**Višina (X)**: pozitivno = **navzgor**; **globina (Y)**: pozitivno = **nazaj** – *potrjeno v igri*. **Razmik (Z)**: nasprotno za vsako oko – *sklepano iz slik*. Korak 0,005 je že dobro viden; poveži, zrcali, povprečje, razveljavi/uveljavi (Ctrl+Z / Ctrl+Y), diagnostika in okno **3D pogled** s petimi pogledi. Pred shranjevanjem se naredi varnostna kopija `face.fpk`.

## 7. Studio tekstur
Seznam tekstur, trak sličic, kanali RGBA/RGB/R/G/B/A surovo (brez razlage), drsnik prej/potem, **izvoz PNG** in **uvoz PNG v kopijo** (samo enaka velikost; original ostane nedotaknjen). *Potrjeno v igri: uvožena tekstura se pojavi.* Ponovno pisanje doda rahel šum stiskanja.

## 8. Studio minifaceov
Miniface je majhna slika igralca (postava, kartica igralca). Izberite fotografijo, nastavite povečavo in zamik ter shranite `player_<ID>.dds` (256×256, DXT5); stara datoteka postane `.backup`. *Format, pot in prosojnost potrjeni v igri.* V modu: `common\render\symbol\player\<ID>.dds`.

## 9. Viri, projekti, ekipe
**Viri**: brskanje po obrazih in pričeskah (iskanje, kategorije, barvni filter, priljubljeni). **Projekti**: shranjevanje z različicami, arhivi. **Dodeli ekipo …**: ID in ime vpišete sami; pri izvozu lahko nastane mapa na ekipo.

## 10. Izvoz
Mapa ali ZIP, z razporeditvijo (A–D). Pred vsakim izvozom **preverjanje** išče poškodovane obraze, manjkajoče teksture, podvojene ali neveljavne ID-je in obstoječe cilje: **napake** ustavijo, **opozorila** vprašajo; zamenjani cilj ostane kot mapa `.backup`. Nato **vi** mapo kopirate v mod igre, npr. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, in znova odprete zaslon igralca.

## 11. Posodobitve
**Nastavitve → Posodobitve**: iskanje, namestitev s spleta ali iz ZIP-a; varnostna kopija pred namestitvijo, možna obnovitev. To je beta: pomembne obraze shranite posebej.

## 12. Ko kaj ne deluje
Obraz ≠ fotografija: preberite opozorila, boljša fotografija, popravek v urejevalniku. Madeži: samodejni popravek/čopič. Pričeska: druga izbira v Virih. Oči: majhni koraki + 3D pogled. Izvoz ustavljen: rešite seznam preverjanja. V igri se nič ne spremeni: prava mapa moda? pravi ID? Znova odprite zaslon igralca.

## 13. Kaj je preverjeno v igri (0.69.0, en obraz)
**Potrjeno**: osi oči X in Y, uvoz tekstur, datoteka miniface. **Preizkušeno, v igri nepreverjeno**: ostalo. **Še ne**: zrcaljenje las.

## 14. Novosti v različici 0.68

- **Menjava las:** Prenese lase (in po želji brado) drugega obraza na tvoj obraz. Barvo las lahko izbereš, tudi prosto z izbirnikom barv. „Prej / potem“ preklaplja pogled, dobre nastavitve pa shraniš kot prednastavitev. Ko je „Vzemi donorjevo brado“ izklopljeno, ne ostane niti polna brada.
- **Uskladi kožo:** V 3D delovnem prostoru je gumb „Uskladi kožo …“. Izravna ton, sijaj in barvo na obrveh in vekah, pokaže predogled na 3D glavi in zapiše rezultat v kopijo.
- **Samodejno prilagajanje las / brade:** Gumb „Prilagodi samodejno (1 klik)“ namesto tebe nastavi drsnike. Razveljavi s Ctrl+Z.
- **Pogled primerjave:** Fotografijo in obraz lahko položiš enega čez drugega ali drugega ob drugem. Kot „prej / potem“ pokaže tudi, kaj je sprememba naredila obrazu.
- **Koža iz fotografij:** Sijaj in oranžni toni na obrveh in vekah se ob izdelavi omilijo, barva pa se uskladi s preostalo kožo.
- **Stanje preverjanja:** V igri potrjeno: sijaj in barva kože na obrveh in vekah, menjava las s polno brado in brez nje. Samo preizkušeno, v igri nevideno: Uskladi kožo, samodejno prilagajanje, pogled primerjave, prednastavitve menjave las.

## 15. Novo v različici 0.69

- **Ujemanje v primerjalnem pogledu:** ena vrednost kaže, kako dobro glava ustreza fotografiji; ločeno kostna struktura (ličnice, čelo, brada, nosni hrbet), tretjine obraza in simetrija.
- **Iskanje bolj ustrezne glave:** najprej najbližji ton kože, nato oblika. „Uporabi kot osnovno glavo“ jo nastavi kot osnovo za nove obraze.
- **Fotografija v obraz:** prepoznajo se brki in kozja bradica, koža dobi drobne pore, bledi obrvi postanejo močnejši. Barva brade s fotografije velja le za donorje z lastno teksturo brade.
- **Stanje preverjanja:** v igri videno: iskanje glave z ustreznim tonom kože. Samo testirano: pore, obrvi, barva brade, nove merilne točke.

## 16. Novosti v različici 0.69.1

- **Ostrejši 3D pogled:** ko nehaš vrteti, se slika v ozadju v dveh korakih znova nariše večja. V Nastavitve → Zmogljivost izberi „3D pogled“: Hitro, Uravnoteženo ali Najvišja kakovost.
- **Grafična kartica:** s paketom `moderngl` grafična kartica pomaga risati 3D sliko; sicer samodejno dela procesor. Način „CPU“ ali „Varčevanje z energijo“ izklopi grafično kartico.
- **Predogled pričesk:** v 3D oknu „Zamenjaj lase“ izberi kategorijo (Kratki, Srednji, Dolgi, Velik volumen, Čop/figa, Na kratko, Brez las, Brada), poglej predoglede in daj pričesko na obraz. „Dodaj mapo s pričeskami …“ napolni kategorije.
- **Napredek in OK:** med nalaganjem predogledov in izračunom pričeske vrstica v oknu in v vrstici stanja 3D strani kaže napredek. „OK“ zapiše izbrano pričesko v kopijo in zapre okno; izvirnik ostane nespremenjen.
- **Ekipa v urejevalniku obrazov:** v kartici „Osnova“ vpiši ID in ime ekipe ter klikni „Prevzemi“ – velja za označene obraze. V „Poišči igralca“ je ekipa ob ID-ju igralca; dvoklik na stolpec „Ekipa“ odpre „Dodeli ekipo“.
- **Ukazi in pomoč v 3D oknu:** gumb „Pomoč in ukazi“ je vedno viden. Vpiši npr. „toplejša koža“, „večja ušesa“, „širša usta“, „oči bližje“, „uskladi kožo“ ali „zamenjaj lase“. „Samodejno prilagodi“ deluje z enim klikom, tudi brez izbire.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Prilagodi odtenek kože fotografiji** / **Ublaži obrvi** (privzeto vklopljeno): po izdelavi se ton kože izmeri po fotografiji in prilagodi, pretemne obrvi se omilijo.
- **Zgladi kožo** / **Ublaži kolobarje okoli oči** (privzeto izklopljeno): za kontrastne fotografije; zgladi lise na koži in temne kolobarje.
- **Brada, lasje, svetloba:** obraz dobi polno brado darovalca pričeske le, če jo kaže sama fotografija; brki in bradica pridejo s fotografije. Dolgih svetlih las ne temni več. Izenačevanje kože ohrani svetlobo in sence s fotografije.
- **Izberi najboljšo od 8 pričesk (traja dlje):** Pri samodejni pričeski orodje izdela 8 različic (približno 4 minute na obraz) in obdrži najboljšo.
- **Primerjaj različice** – v urejevalniku obraza: prikaže vse različice z opombami, kaj odstopa od fotografije. »Uporabi to« znova izdela obraz s to pričesko.

## 18. Novo v različici 0.71

- Samodejno: prameni, naslikani na čelu osnovne glave, se odstranijo. Svetlo blond se meri na svetlem delu las.
- **Preveri kakovost** (Face Editor): pokaže, ali so datoteke popolne, kaj odstopa od fotografije in kaj lahko storite. Videza v igri ne potrjuje.
- Okno različic najprej prikaže vašo fotografijo za primerjavo.

## 19. Novo v različici 0.72

- Izbira pričeske: darovalci z visečimi kitkami ali prameni se izločijo, kadar jih na vaši fotografiji ni.

## 20. Novo v različici 0.73

- Z grafično kartico je 3D-pogled veliko hitrejši in med vrtenjem ostane oster. Brez nje deluje kot prej.

## 21. Novo v različici 0.74

- Po posodobitvi okno prikaže novosti (v angleščini); znova ga odprete v pomoči (F1). Tam gumb kopira podatke o sistemu za poročila o napakah.

## 22. Novo v različici 0.75

- Na strani „Izvoz“ v igro zdaj namesti samo gumb „Namesti v igro“: shrani zamenjane datoteke, omogoča razveljavitev in ponudi dodajanje manjkajoče vrstice v sider.ini.
- Podvojeni gumbi so odstranjeni: uporabite stransko vrstico, glavo in F1.
- Posodobitve se iščejo največ vsakih 12 ur; nova različica se pokaže kot gumb spodaj desno.
- V nizkih oknih je postavitev gostejša, da je manj drsenja.

## 23. Novo v različici 0.76

- Okno s paketi obrazov takoj prikaže shranjeni seznam in veliko hitreje išče spremembe. „Poišči nove pakete zdaj“ na zahtevo preveri znova.

## 24. Novo v različici 0.77

- V nastavitvah je zdaj „Profil zmogljivosti“. Samodejna izbira sledi vašemu računalniku; če sami spremenite 3D-pogled ali predpomnilnik, vaše vrednosti ostanejo. Izdelani obrazi so pri vseh profilih enaki.

## 25. Novo v različici 0.78

- Na majhnih ali povečanih zaslonih se okna in orodja 3D zdaj prilegajo: gumbi se premaknejo v drugo vrstico, visoke stolpce pa je mogoče drseti.

## 26. Novo v različici 0.79

- Po dejanju vrstica stanja pokaže, ali je uspelo ali ne, in odstotek, kjer je kaj šteti. Namestitev v igro ima vrstico napredka.

## 27. Novo v različici 0.80

- Pogovorna okna in okna orodij se odprejo tam, kjer ste jih pustili; tista s spremenljivo velikostjo ohranijo tudi velikost.

## 28. Novosti v različici 0.81

- »Face z 1 klikom« (začetna stran in vrstica s fotografijami): izberite fotografije in prejmite končane obraze. V igro se nič ne namesti.
- Pretemne ali toplo obarvane fotografije in ostre sence na eni strani obraza se pred branjem barv izravnajo; datoteka fotografije ostane nespremenjena.

## 29. Novosti v različici 0.82

- 3D delovni prostor ima zavihek »Hair Studio«: izberite pričesko iz knjižnice obrazov, nastavite barvo, lego in velikost, shranite kot predlogo in zapišite z »Zapiši v kopijo«. Brez grafične kartice se glava zdaj vrti veliko bolj gladko.

## 30. Novosti v različici 0.83

- Z možnostjo FLAME se nasmeh ali odprta usta na fotografiji delno odstranijo iz oblike glave.

## 31. Novosti v različici 0.84

- Igralci se po imenu datoteke prepoznajo bolje. Stolpec stanja pokaže negotove in dvoumne zadetke; z dvoklikom izberete igralca in program si to zapomni. Z možnostjo „Lastna pričeska iz facepacka“ se uporabi pričeska z obraza tega igralca, če je uporabna. Lahko je starejša od vaše fotografije.

## 32. Novosti v različici 0.85

- Paketni način: podmape so ekipe. Predogled pokaže, kaj bo izdelano; nastavite lahko ekipe, izločite fotografije in izberete igralce. Obrazi gredo v izhod/ekipa/ID; obstoječi se preskočijo. 3D: zavihek „Kamera“ ima drsnike in seznam tipk.
- Na zavihku „Kamera“: prosto obračajte svetlobo (predogled materiala), prikažite fotografijo v kotu ali jo v pogledu „Spredaj“ polprosojno položite čez glavo.

## 33. Novosti v različici 0.86

- Predogled paketa pokaže preverjanje vsake fotografije, po paketu pa sledi poročilo (shrani se tudi kot besedilna datoteka). Na zavihku „Kamera“ lahko za stranski pogled izberete stransko fotografijo in jo poravnate s štirimi drsniki.

## 34. Novosti v različici 0.87

- Mape lig: liga/ekipa/fotografija. V predogledu lahko zamenjate fotografijo, iz poročila pa znova izdelate neuspešne. V 3D „Prej | Potem“ pokaže obe stanji, stransko fotografijo pa vlečete z miško.

## 35. Novosti v različici 0.87.1

- Razlogi preverjanja fotografije se prikažejo v vašem jeziku. Seznam luči pokaže „Lastna svetloba“, slika, izbrana z „Druga fotografija“, se zapomni pri obrazu, seznam tipk pa loči vrtenje in nagib.

## 36. Novosti v različici 0.88

- **Tema:** Grafit (premium temna).
- **3D Workspace:** Velik pogled (F), Na obraz (G).
- **Orodja za fotografijo:** Zrcali, Poravnaj, Obreži (povlecite okvir), Svetlost, Kontrast, Ostrina; Popravi oči in usta. Shrani se kopija; izvirnik ostane nespremenjen.
- **Premor:** Zaustavljeno. »Nadaljuj« zgradi naslednji obraz.
- **Preveri minifaces:** Brez minifacea; Ista slika pri več igralcih.
- **Primerjaj obraze:** Izberite dva do štiri obraze.
- **Viri:** Desni klik: priljubljeno. Za uporabo povlecite ploščico na predogled ali na »Face Editor«.

## 37. Novosti v različici 0.89

- **Hair Studio:** Nove kategorije pričesk: Crew Cut, French Crop, Textured Crop, Preča na sredini, Stranska preča, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kodrasti, Valoviti.
- Dodelitev: klikni pričesko in izberi pod »Lastna kategorija«. Nove kategorije so prazne, dokler jih ne dodeliš; ena na pričesko. Veljajo tudi v brskalniku sredstev in pri menjavi las.
- Kratki, srednje dolgi in dolgi se zdaj določajo po dolžini las; brada ne šteje. V brskalniku sredstev knjižnico enkrat znova preberi.
- »Zelo kratka« spet najde pričeske, tudi pri gradnji iz fotografij.
- **Knjižnica pričesk:** Kategorije levo, pričeske na nevtralni glavi, pogled od spredaj ali od zadaj, tri velikosti. En klik pokaže pričesko na tvojem obrazu; zapiše se šele v kopijo.
- Menjava las: na nekaterih glavah z dolgimi lasmi po kratki pričeski na tilniku ne ostane več zaplata.
- Številne pričeske so zdaj vnaprej razvrščene po slogu (predlog po slikah). Vaša izbira ima vedno prednost.
- Praznih kategorij ni več na seznamu.
- Preverjanje paketov v ozadju se ne vrača več na 1. stran, če se ni nič spremenilo.
- Branje knjižnice je zdaj vidno tudi na dnu glavnega okna.
- Vprašaj pod sliko v kategoriji sloga pomeni, da je slog le predlog.
- Urejevalnik las v Hair Studiu: filtrira obstoječe pričeske po dolžini, teksturi, volumnu, preči in straneh.

## 38. Novosti v različici 0.90

- **⚡ Face z 1 klikom …** ◀
- **Face Editor:** Dodaj fotografije ▾ · Uredi fotografijo ▾
- **Glavno okno:** Samodejno (zaslon) ⛶
- **Fotografija ob strani** → 3D Workspace
- **Gube / staranje**, tudi kot relief (preveriti v igri) → Uskladi kožo
- **Kapalka: ton kože s slike …** → Uskladi kožo
- **Zrcali pričesko** → Knjižnica pričesk
- **Izbriši predoglede** → Zmogljivost in strojna oprema
- **Uvozi paket obrazov iz ZIP …**
- **Prilepi sliko iz odložišča (Ctrl+V)**
- **Uredi v Blenderju:** Blender se odpre z obrazom in lasmi. Oblikujte in shranite s Ctrl+S. Točk ne dodajajte in ne brišite.
- **Uredi v Blenderju:** Ni prevzeto – obraz ostane enak: Predmet manjka ali je preimenovan; Spremenjene so ploskve ali vrstni red točk. Obraz se je medtem spremenil. Znova ga odprite v Blenderju.
- **+1:** Enaka pričeska tudi pri
- **Ni uporabno kot pričeska:** Ta filter v Assets prikaže te obraze; kliknite enega za prikaz razloga.
- Nekatere glave so zgrajene drugače kot druge. Če se lasišče ne ujema, pričeska ni na voljo; filter navede razlog.
- **Poveži knjižnico pričesk:** Datoteke ostanejo, kjer so; nič se ne kopira.
- **Odstrani trak za lase:** Ko program sam izbere pričesko, jo prezrcali glede na fotografijo in izpusti trak za lase.
- **Samo brki:** Pri prevzemu brade lahko vzamete tudi samo brke ali samo brado na bradi in licih (le pri bradah z lastnimi 3D deli).
- **Predloge (priložena):** Priložene predloge vsebujejo samo številke, ne pričeske. Če izvirnika ni, se izbere najbolj podobna iz vaših map ali nobena, če nič ne ustreza. Prvo iskanje lahko traja nekaj minut.
- Deli oči v modelu las se pri zamenjavi izpustijo. Obraz obdrži svoje oči.
- **Prej in potem drug ob drugem:** V knjižnici pričesk se s puščicami pomikate med pričeskami.
- **Shranjevanje brez izgub:** pri shranjevanju teksture se znova izračunajo le spremenjeni bloki 4×4; drugo ostane nespremenjeno.
- Pred shranjevanjem teksture program prikaže format, ločljivost, velikost datoteke in delež spremenjene površine.
- V studiu za teksture UV črte pokažejo, kje modeli ležijo na teksturi in koliko trikotnikov je zunaj nje.
- Studio za plasti si zapomni plasti za vsak obraz in teksturo ter jih naslednjič znova pokaže; facepack ostane nespremenjen.
- **Oster prikaz:** Velja od naslednjega zagona. Pri povečavi Windows 125 ali 150 % je besedilo ostro; slike se zdijo sorazmerno manjše.
- Ko teče več nalog hkrati, noga prikaže vsako posebej; izdelavo obrazov je mogoče ustaviti.
- **Nato ugasni računalnik:** potrditveno polje ob gumbu za ustavitev. Po izdelavi se računalnik ugasne po 60-sekundnem odštevanju; »Ne ugasni« prekliče. Po ustavitvi ostane prižgan. Ob vsakem zagonu je polje prazno.
- Paketni način → **Celotna ekipa**
- **Več map:** Po prvi mapi »Celotna ekipa« vpraša, ali naj doda še eno. Pri več mapah je mapa brez podmap samostojna ekipa z imenom mape.
- **Več obrazov hkrati:** Pri izdelavi več obrazov nastajajo do 4 hkrati, če zadoščata pomnilnik in procesor. Ne pri »najboljši od 8«, varčevanju z energijo ali v projektih.
- **Mapa kluba:** Obraz z ekipo (vnesite ID/ime ekipe, »Uporabi«) se izdela v `izhod\<ime>`, sicer neposredno v izhod. Že izdelani se ne premaknejo.
- **Slike ekipe:** Po »Celotna ekipa« je v mapi ekipe `Screenshots` s sliko vsakega igralca in `squad_overview.png` z vsemi (potreben je izris rezultata).
- **Izbira pričeske:** Ščitniki za glavo in trakovi se ne izbirajo več samodejno; dredi in kitke le, če nič drugega ne ustreza ali jih ima igralčeva lastna glava. V oknu pričesk lahko izbereš katero koli.
- **Oči:** Pri prilagajanju fotografiji ostaneta očesi enako oddaljeni od sredine, na isti višini in globini, da igralec v igri ne škili. Prej narejene obraze naredi znova.
- **Poročilo o kakovosti:** Na strani »Izvoz« »Poročilo o kakovosti« preveri izbrane (sicer vse) obraze: datoteke, teksture, miniobraze, odstopanja od fotografije, ekipe in cilj izvoza. Spremeni se le, kar kliknete.
- **Kaj naj ostane v mapi ekipe?** Ob zagonu »Cela ekipa« izberete, kaj ostane v mapi poleg map igralcev in »Screenshots«. Briše se le po povsem uspešni izdelavi.
- »Poročilo o kakovosti« preveri tudi mreže in oči, v 3D obkroži oči in lase ter popravi oči s kopijo. Pred izvozom se napake znova pokažejo.
- Brada drugega darovalca (ID, prazno = brez) („Izberi brado po sliki“) Brki · Kozja bradica · Polna brada: „Preišči vse“. „Glede na fotografijo“. Cela brada / Samo brki / Samo brada in lica.
- Ujemanje s fotografijo: 0–100 od 100.
- Samodejno izboljšaj (nekaj min).
- **Pregled moštva:** Klik na obraz odpre urejevalnik. Najprej tisti, ki potrebujejo popravek.
- **Iskalnik vrzeli:** Seznam CSV z imenom ali ID-jem, ekipo in po želji oceno. Brez ID-ja se ime išče v Player.bin. Dvoklik odpre iskanje slik.
- **Ustvari paket obrazov:** ZIP vsebuje datoteke igre, miniobraze, sliko, seznam igralcev ter navodila v nemščini in angleščini. Fotografij ni.
- **Prevzemi ekipe**
- **Več fotografij:** Dve do štiri fotografije od spredaj izboljšajo obliko glave. Vse morajo prikazovati istega igralca.
