# Rappelz96 FaceandMore CreationTool – Vodič za početnike

> Prijevod je napravio asistent, izvorni govornici ga nisu provjerili. Predložak: [TUTORIAL_en.md](TUTORIAL_en.md). Opisana verzija: **0.69.0 (beta)**.

Program iz fotografija izrađuje lica za PES 2021 / Football Life (Windows).

> **Važno**: trebaju vam **vlastite mape s licima PES** (lica i frizure). Datoteke igre, `Player.bin` i fotografije nisu priloženi. Program **nikada ne dira mapu igre**: gotova lica kopirate sami. Prvo napravite sigurnosnu kopiju.

## 1. Instalacija
1. Preuzmite cijeli paket za Windows u odjeljku **Releases** na GitHubu i raspakirajte **cijelu mapu** na mjesto na koje smijete pisati (ne u «Program Files»).
2. Pokrenite `Rappelz96-FaceandMoreCreationTool.exe` ili `Start_FaceForge.bat`. Python nije potrebno instalirati.
3. Za svaku novu betu koristite **novu mapu**.

## 2. Prvo pokretanje
Otvorite **Postavke**; čarobnjak vodi korak po korak: mape s licima, **izlazna mapa**, `Player.bin` (neobavezno), paketi lica (što ih je više, to su prijedlozi bolji), performanse (CPU/GPU), jezik i tema (i **Cyber Blue**). **Početna stranica** prikazuje posljednja lica i projekte, posljednje izvoze i dijagnostiku.

## 3. Izrada lica iz fotografije
1. Stranica **Fotografije**: povucite fotografije na popis.
2. Unesite **ID igrača** (naziv mape) i ime.
3. Dobra fotografija: ravno sprijeda, ravnomjerno svjetlo, veliko lice, zatvorena usta. Profilne fotografije pomažu.
4. **Pomoćne linije** preko fotografije: oval, linija očiju, središnja os, trećine; prikazuje se nagib.
5. Pokrenite **Izradi** ili **Izradi sve**; vidljivi su napredak i preostalo vrijeme. Nakon prvog gotovog lica preostalo vrijeme postaje točnije; program pamti trajanje po licu.
6. Na kraju popis **napomena** (otvorena usta, nesigurna frizura …) pokazuje što se još ne podudara s fotografijom.
Lica su u izlaznoj mapi (jedna mapa po ID-u). **Učitaj izlaznu mapu …** vraća ih na popis.

## 4. Doradba (uređivač)
Desni klik na lice → doradba. Klizači za **boju** i **oblik**; **prije/poslije**; vrijednosti su **uvijek apsolutne u odnosu na original** (ništa se ne zbraja; sve na nuli = original). **Profili** za višekratnu uporabu; **Primijeni profil na odabrano …** (desni klik, više lica) s napretkom, izvješćem i **Poništi**. Kist za retuširanje, automatski popravak mrlja, izjednačavanje tona kože. Nakon promjene oblika provjerite **oči**.

## 5. 3D prozor
Lijeva tipka: okretanje; desna: pomicanje; kotačić: zumiranje. Prikazi (sprijeda/lijevo/desno/odozgo) gore desno, alatna traka dolje. Okvir usporedbe prikazuje spremljeno stanje. Dijelovi zasebno (tjeme, kosa, brada). **Prilagodi kosu / bradu**: male, ograničene ispravke (±5 mm, 95–105 %, ±5°). Kist za kiparenje: **Spremi kopiju**; original se ne prepisuje.

## 6. Oči
**Visina (X)**: pozitivno = **gore**; **dubina (Y)**: pozitivno = **unatrag** – *potvrđeno u igri*. **Razmak (Z)**: suprotno za svako oko – *zaključeno iz slika*. Korak od 0,005 već je dobro vidljiv; poveži, zrcali, prosjek, poništi/ponovi (Ctrl+Z / Ctrl+Y), dijagnostika i prozor **3D prikaz** s pet prikaza. Prije spremanja radi se sigurnosna kopija datoteke `face.fpk`.

## 7. Studio tekstura
Popis tekstura, traka minijatura, kanali RGBA/RGB/R/G/B/A sirovo (bez tumačenja), klizač prije/poslije, **izvoz PNG** i **uvoz PNG u kopiju** (samo ista veličina; original ostaje netaknut). *Potvrđeno u igri: uvezena tekstura se pojavljuje.* Ponovno pisanje dodaje blagi šum kompresije.

## 8. Studio minifacea
Miniface je mala slika igrača (postava, kartica igrača). Odaberite fotografiju, namjestite zum i pomak te spremite `player_<ID>.dds` (256×256, DXT5); stara datoteka postaje `.backup`. *Format, putanja i prozirnost potvrđeni u igri.* U modu: `common\render\symbol\player\<ID>.dds`.

## 9. Resursi, projekti, momčadi
**Resursi**: pregled lica i frizura (pretraga, kategorije, filtar boje, favoriti). **Projekti**: spremanje s verzijama, arhive. **Dodijeli momčad …**: ID i naziv upisujete sami; pri izvozu može nastati mapa po momčadi.

## 10. Izvoz
Mapa ili ZIP, s rasporedom (A–D). Prije svakog izvoza **provjera** traži oštećena lica, nedostajuće teksture, udvostručene ili nevaljane ID-ove i postojeća odredišta: **pogreške** zaustavljaju, **napomene** pitaju; zamijenjeno odredište ostaje kao mapa `.backup`. Zatim **vi** kopirate mapu u mod igre, npr. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, i ponovno otvorite zaslon igrača.

## 11. Ažuriranja
**Postavke → Ažuriranja**: traženje, instalacija s weba ili iz ZIP-a; sigurnosna kopija prije instalacije, moguće vraćanje. Ovo je beta: važna lica spremite zasebno.

## 12. Kad nešto ne radi
Lice ≠ fotografija: pročitajte napomene, bolja fotografija, ispravak u uređivaču. Mrlje: automatski popravak/kist. Frizura: drugi izbor u Resursima. Oči: mali koraci + 3D prikaz. Izvoz zaustavljen: riješite popis provjere. U igri se ništa ne mijenja: prava mapa moda? pravi ID? Ponovno otvorite zaslon igrača.

## 13. Što je provjereno u igri (0.69.0, jedno lice)
**Potvrđeno**: osi očiju X i Y, uvoz tekstura, datoteka miniface. **Testirano, u igri nije provjereno**: ostalo. **Još ne**: zrcaljenje kose.

## 14. Novo u verziji 0.68

- **Zamjena kose:** Prenosi kosu (i po želji bradu) drugog lica na tvoje lice. Boja kose se može birati, i slobodno alatom za odabir boje. „Prije / poslije“ prebacuje prikaz, a dobre postavke spremaš kao predložak. Kad je „Preuzmi bradu donora“ isključeno, ne ostaje ni puna brada.
- **Uskladi kožu:** U 3D radnom prostoru je gumb „Uskladi kožu …“. Izravnava ton, sjaj i boju na obrvama i kapcima, prikazuje pregled na 3D glavi i zapisuje rezultat u kopiju.
- **Automatsko prilagođavanje kose / brade:** Gumb „Prilagodi automatski (1 klik)“ umjesto tebe postavlja klizače. Poništi s Ctrl+Z.
- **Prikaz usporedbe:** Fotografija i lice mogu se postaviti jedno preko drugog ili jedno uz drugo. Pokazuje i kao prije / poslije što je promjena učinila na licu.
- **Koža iz fotografija:** Sjaj i narančasti tonovi na obrvama i kapcima ublažuju se pri izradi, a boja se usklađuje s ostatkom kože.
- **Stanje provjere:** Potvrđeno u igri: sjaj i boja kože na obrvama i kapcima, zamjena kose sa i bez pune brade. Samo testirano, nije viđeno u igri: Uskladi kožu, automatsko prilagođavanje, prikaz usporedbe, predlošci zamjene kose.

## 15. Novo u verziji 0.69

- **Podudarnost u prikazu usporedbe:** jedna vrijednost pokazuje koliko glava odgovara fotografiji; zasebno koštana struktura (jagodice, čelo, brada, korijen nosa), trećine lica i simetrija.
- **Traženje bolje glave:** prvo najbliži ton kože, zatim oblik. „Koristi kao osnovnu glavu“ postavlja je kao osnovu za nova lica.
- **Fotografija u lice:** prepoznaju se brkovi i čuperak brade, koža dobiva fine pore, blijede obrve postaju jače. Boja brade s fotografije vrijedi samo za donore s vlastitom teksturom brade.
- **Stanje provjere:** viđeno u igri: traženje glave s odgovarajućim tonom kože. Samo testirano: pore, obrve, boja brade, nove mjerne točke.

## 16. Novo u verziji 0.69.1

- **Oštriji 3D prikaz:** kad prestaneš okretati, slika se u pozadini u dva koraka ponovno iscrta veća. U Postavke → Performanse odaberi „3D prikaz“: Brzo, Uravnoteženo ili Najviša kvaliteta.
- **Grafička kartica:** s paketom `moderngl` grafička kartica pomaže crtati 3D sliku; inače se automatski koristi procesor. Način „CPU“ ili „Štednja energije“ isključuje grafičku karticu.
- **Pregled frizura:** u 3D prozoru „Zamijeni kosu“ odaberi kategoriju (Kratko, Srednje, Dugo, Puno volumena, Rep/punđa, Ošišano, Bez kose, Brada), pogledaj preglede i stavi frizuru na lice. „Dodaj mapu s frizurama …“ popunjava kategorije.
- **Napredak i OK:** dok se pregledi učitavaju i frizura računa, traka u prozoru i u statusnoj traci 3D stranice prikazuje napredak. „OK“ zapisuje odabranu frizuru u kopiju i zatvara prozor; original ostaje nepromijenjen.
- **Momčad u uređivaču lica:** u kartici „Osnova“ upiši ID i naziv momčadi i klikni „Preuzmi“ – vrijedi za označena lica. U „Traži igrača“ momčad je pored ID-a igrača; dvoklik na stupac „Momčad“ otvara „Dodijeli momčad“.
- **Naredbe i pomoć u 3D prozoru:** gumb „Pomoć i naredbe“ uvijek je vidljiv. Upiši npr. „toplija koža“, „veće uši“, „šira usta“, „oči bliže“, „uskladi kožu“ ili „zamijeni kosu“. „Prilagodi automatski“ radi jednim klikom, i bez odabira.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Prilagodi ton kože fotografiji** / **Ublaži obrve** (uključeno prema zadanom): nakon izrade ton kože mjeri se prema fotografiji i prilagođava, a pretamne obrve se ublažavaju.
- **Zagladi kožu** / **Ublaži kolutove oko očiju** (isključeno prema zadanom): za kontrastne fotografije; zaglađuje mrlje na koži i tamne podočnjake.
- **Brada, kosa, svjetlo:** lice dobiva punu bradu donora frizure samo ako je pokazuje sama fotografija; brkovi i bradica dolaze s fotografije. Duga svijetla kosa više se ne zatamnjuje. Ujednačavanje kože zadržava svjetlo i sjene s fotografije.
- **Odaberi najbolju od 8 frizura (traje dulje):** Uz automatsku frizuru alat izrađuje 8 varijanti (oko 4 minute po licu) i zadržava najbolju.
- **Usporedi varijante** – u uređivaču lica: prikazuje sve varijante s napomenama što odstupa od fotografije. „Uzmi ovu“ ponovno izrađuje lice s tom frizurom.

## 18. Novo u verziji 0.71

- Automatski: pramenovi naslikani na čelu osnovne glave uklanjaju se. Svijetloplava boja mjeri se na svijetlom dijelu kose.
- **Provjeri kvalitetu** (Face Editor): pokazuje jesu li datoteke potpune, što odstupa od fotografije i što možete učiniti. Ne potvrđuje izgled u igri.
- Prozor varijanti najprije prikazuje vašu fotografiju za usporedbu.

## 19. Novo u verziji 0.72

- Odabir frizure: donori s visećim pletenicama ili pramenovima izostavljaju se kada ih na vašoj fotografiji nema.

## 20. Novo u verziji 0.73

- S grafičkom karticom 3D prikaz je mnogo brži i ostaje oštar pri okretanju. Bez nje radi kao i prije.

## 21. Novo u verziji 0.74

- Nakon ažuriranja prozor prikazuje novosti (na engleskom); ponovno ga otvorite iz pomoći (F1). Ondje gumb kopira podatke o sustavu za prijavu pogrešaka.

## 22. Novo u verziji 0.75

- Na stranici „Izvoz“ u igru sada instalira samo gumb „Instaliraj u igru“: čuva zamijenjene datoteke, može poništiti i nudi dodavanje retka koji nedostaje u sider.ini.
- Dvostruki gumbi su uklonjeni: koristite bočnu traku, zaglavlje i F1.
- Ažuriranja se traže najviše svakih 12 sati; nova verzija prikazuje se kao gumb dolje desno.
- U niskim prozorima raspored je zbijeniji kako bi se manje pomicalo.

## 23. Novo u verziji 0.76

- Prozor s paketima lica odmah prikazuje spremljeni popis i mnogo brže traži promjene. „Potraži nove pakete” ponovno provjerava na zahtjev.

## 24. Novo u verziji 0.77

- U postavkama je sada „Profil performansi”. Automatski odabir prati vaše računalo; ako sami promijenite 3D prikaz ili predmemoriju, vaše vrijednosti ostaju. Gotova lica jednaka su u svakom profilu.

## 25. Novo u verziji 0.78

- Na malim ili uvećanim zaslonima prozori i 3D alati sada stanu: gumbi prelaze u drugi redak, a visoki stupci mogu se pomicati.

## 26. Novo u verziji 0.79

- Nakon radnje statusna traka pokazuje je li dovršena ili nije uspjela, uz postotak gdje se broji. Instalacija u igru ima traku napretka.

## 27. Novo u verziji 0.80

- Dijalozi i prozori alata otvaraju se tamo gdje ste ih ostavili; oni promjenjive veličine pamte i veličinu.

## 28. Novo u verziji 0.81

- „Face jednim klikom“ (početna stranica i traka s fotografijama): odaberite fotografije i dobijte gotova lica. U igru se ništa ne instalira.
- Pretamne ili toplo obojene fotografije i jake sjene na jednoj strani lica izravnavaju se prije očitavanja boja; datoteka fotografije ostaje nepromijenjena.

## 29. Novo u verziji 0.82

- 3D radni prostor ima karticu „Hair Studio”: odaberite frizuru iz knjižnice lica, podesite boju, položaj i veličinu, spremite kao predložak i zapišite s „Zapiši u kopiju”. Bez grafičke kartice glava se sada okreće mnogo glađe.

## 30. Novo u verziji 0.83

- Uz opciju FLAME osmijeh ili otvorena usta na fotografiji djelomično se uklanjaju iz oblika glave.

## 31. Novo u verziji 0.84

- Igrači se bolje prepoznaju iz naziva datoteke. Stupac statusa pokazuje nesigurne i dvosmislene pogotke; dvoklikom odaberite igrača i program to pamti. Uz „Vlastita frizura iz facepacka“ koristi se frizura s lica tog igrača ako je upotrebljiva. Može biti starija od vaše fotografije.

## 32. Novo u verziji 0.85

- Skupni način: podmape su momčadi. Pregled pokazuje što će se izraditi; možete postaviti momčadi, izuzeti fotografije i odabrati igrače. Lica idu u izlaz/momčad/ID; postojeća se preskaču. 3D: kartica „Kamera“ ima klizače i popis tipki.
- Na kartici „Kamera“: slobodno okrećite svjetlo (pregled materijala), prikažite fotografiju u kutu ili je u pogledu „Sprijeda“ poluprozirno preklopite preko glave.

## 33. Novo u verziji 0.86

- Pregled skupa pokazuje provjeru svake fotografije, a nakon skupa slijedi izvješće (sprema se i kao tekstualna datoteka). Na kartici „Kamera“ možete za bočni pogled odabrati bočnu fotografiju i poravnati je s četiri klizača.

## 34. Novo u verziji 0.87

- Mape liga: liga/momčad/fotografija. U pregledu možete zamijeniti fotografiju, a iz izvješća ponovno izraditi neuspjele. U 3D „Prije | Poslije“ prikazuje oba stanja, a bočna fotografija povlači se mišem.

## 35. Novo u verziji 0.87.1

- Razlozi provjere fotografije prikazuju se na vašem jeziku. Popis svjetla pokazuje „Vlastito svjetlo“, slika odabrana s „Druga fotografija“ pamti se uz lice, a popis tipki razlikuje okretanje i nagib.

## 36. Novo u verziji 0.88

- **Tema:** Grafit (premium tamna).
- **3D Workspace:** Veliki prikaz (F), Na lice (G).
- **Alati za fotografiju:** Zrcali, Izravnaj, Obreži (povucite okvir), Svjetlina, Kontrast, Oštrina; Ispravi oči i usta. Sprema se kopija; original ostaje nepromijenjen.
- **Pauza:** Zaustavljeno. „Nastavi“ gradi sljedeće lice.
- **Provjeri minifaces:** Bez minifacea; Ista slika kod više igrača.
- **Usporedi lica:** Odaberite dva do četiri lica.
- **Resursi:** Desni klik: favorit. Povucite pločicu na pregled ili na „Face Editor“ za upotrebu.

## 37. Novo u verziji 0.89

- **Hair Studio:** Nove kategorije frizura: Crew Cut, French Crop, Textured Crop, Razdjeljak po sredini, Razdjeljak sa strane, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kovrčava, Valovita.
- Dodjela: klikni frizuru i odaberi pod „Vlastita kategorija“. Nove kategorije su prazne dok ih ne dodijeliš; jedna po frizuri. Vrijede i u pregledniku resursa i pri zamjeni kose.
- Kratka, srednje duga i duga sada se određuju prema duljini kose; brada se ne broji. Jednom ponovno učitaj biblioteku u pregledniku resursa.
- „Vrlo kratka“ ponovno pronalazi frizure, i pri izradi iz fotografija.
- **Biblioteka frizura:** Kategorije lijevo, frizure na neutralnoj glavi, pogled sprijeda ili straga, tri veličine. Jedan klik pokazuje frizuru na tvom licu; zapisuje se tek u kopiju.
- Zamjena kose: na nekim glavama s dugom kosom nakon kratke frizure više ne ostaje krpa na zatiljku.
- Mnoge su frizure sada unaprijed razvrstane po stilu (prijedlog prema slikama). Vaš izbor uvijek ima prednost.
- Prazne se kategorije više ne prikazuju.
- Pozadinska provjera paketa više ne vraća popis na 1. stranicu ako se ništa nije promijenilo.
- Učitavanje knjižnice sada se vidi i u donjem retku glavnog prozora.
- Upitnik ispod slike u kategoriji stila znači da je stil samo prijedlog.
- Uređivač kose u Hair Studiju: filtrira postojeće frizure po duljini, teksturi, volumenu, razdjeljku i stranama.

## 38. Novo u verziji 0.90

- **⚡ Face jednim klikom …** ◀
- **Face Editor:** Dodaj fotografije ▾ · Uredi fotografiju ▾
- **Glavni prozor:** Automatski (zaslon) ⛶
- **Fotografija pored** → 3D Workspace
- **Bore / starenje**, i kao reljef (provjeriti u igri) → Uskladi kožu
- **Kapaljka: ton kože sa slike …** → Uskladi kožu
- **Zrcali frizuru** → Biblioteka frizura
- **Izbriši preglede** → Performanse i hardver
- **Uvezi paket lica iz ZIP-a …**
- **Zalijepi sliku iz međuspremnika (Ctrl+V)**
- **Uredi u Blenderu:** Blender se otvara s licem i kosom. Oblikujte i spremite s Ctrl+S. Ne dodajte i ne brišite točke.
- **Uredi u Blenderu:** Nije preuzeto – lice ostaje isto: Objekt nedostaje ili je preimenovan; Promijenjene su plohe ili redoslijed točaka. Lice se u međuvremenu promijenilo. Otvorite ga ponovno u Blenderu.
- **+1:** Ista frizura i kod
- **Ne može se koristiti kao frizura:** Ovaj filtar u Assets prikazuje ta lica; kliknite jedno da vidite razlog.
- Neke su glave građene drukčije od ostalih. Ako vlasište ne odgovara, frizura se ne nudi; filtar navodi razlog.
- **Poveži biblioteku frizura:** Datoteke ostaju gdje jesu; ništa se ne kopira.
- **Ukloni traku za kosu:** Kada program sam bira frizuru, zrcali je prema fotografiji i izostavlja traku za kosu.
- **Samo brkovi:** Pri preuzimanju brade možete uzeti i samo brkove ili samo bradu na podbratku i obrazima (samo kod brada s vlastitim 3D dijelovima).
- **Predlošci (uključen):** Uključeni predlošci sadrže samo brojeve, ne i frizuru. Ako original nedostaje, bira se najsličnija iz vaših mapa ili nijedna ako ništa ne odgovara. Prvo pretraživanje može potrajati nekoliko minuta.
- Dijelovi očiju u modelu kose izostavljaju se pri zamjeni. Lice zadržava vlastite oči.
- **Prije i poslije usporedno:** U biblioteci frizura strelicama se prelazi kroz frizure.
- **Spremanje bez gubitaka:** Pri spremanju teksture ponovno se izračunavaju samo promijenjeni blokovi 4×4; ostalo ostaje nepromijenjeno.
- Prije spremanja teksture program prikazuje format, razlučivost, veličinu datoteke i udio promijenjene površine.
- U studiju za teksture UV linije pokazuju gdje modeli leže na teksturi i koliko je trokuta izvan nje.
- Studio za slojeve pamti slojeve po licu i teksturi i sljedeći ih put ponovno prikazuje; facepack ostaje nepromijenjen.
- **Oštar prikaz:** Vrijedi od sljedećeg pokretanja. Uz Windows skaliranje od 125 ili 150 % tekst je oštar; slike se čine razmjerno manjima.
- Kad više zadataka radi istodobno, podnožje prikazuje svaki zasebno; zaustaviti se može izrada lica.
- **Zatim ugasi računalo:** kvačica pored gumba za zaustavljanje. Nakon izrade računalo se gasi poslije odbrojavanja od 60 sekundi; „Nemoj ugasiti“ to otkazuje. Nakon zaustavljanja ostaje upaljeno. Pri svakom pokretanju kvačica je isključena.
- Skupni način → **Cijela momčad**
- **Više mapa:** Nakon prve mape „Cijela momčad” pita treba li dodati još jednu. Kod više mapa, mapa bez podmapa zasebna je momčad s imenom mape.
- **Više lica odjednom:** Pri izradi više lica do 4 nastaju istodobno ako memorija i procesor to dopuštaju. Ne uz „najbolja od 8”, štednju energije ni u projektima.
- **Mapa kluba:** Lice s momčadi (unesite ID/naziv momčadi, „Koristi”) izrađuje se u `izlaz\<naziv>`, inače izravno u izlaz. Već izrađena lica ne premještaju se.
- **Slike momčadi:** Nakon „Cijela momčad” mapa momčadi sadrži `Screenshots` s po jednom slikom po igraču i `squad_overview.png` sa svima (potreban je prikaz rezultata).
- **Izbor frizure:** Štitnici za glavu i trake više se ne biraju automatski; dredi i pletenice samo ako ništa drugo ne odgovara ili ih ima vlastita glava igrača. U prozoru frizura možeš odabrati bilo koju.
- **Oči:** Pri prilagodbi fotografiji oba oka ostaju jednako udaljena od sredine, na istoj visini i dubini, da igrač u igri ne škilji. Ranije izrađena lica izradi ponovno.
- **Izvještaj o kvaliteti:** Na „Izvozu” „Izvještaj o kvaliteti” provjerava odabrana (inače sva) lica: datoteke, teksture, minilica, odstupanja od fotografije, momčadi i cilj izvoza. Mijenja se samo ono što kliknete.
- **Što treba ostati u mapi momčadi?** Pri pokretanju „Cijela momčad” birate što ostaje u mapi osim mapa igrača i „Screenshots”. Briše se samo nakon potpuno uspješne izrade.
- „Izvještaj o kvaliteti” provjerava i mreže i oči, zaokružuje oči i kosu u 3D te ispravlja oči s kopijom. Prije izvoza pogreške se ponovno prikazuju.
- Brada od drugog donora (ID, prazno = nema) („Odaberi bradu po slici“) Brkovi · Bradica · Puna brada: „Pretraži sve“. „Prema fotografiji“. Cijela brada / Samo brkovi / Samo brada i obrazi.
- Podudaranje s fotografijom: 0–100 od 100.
- Automatski poboljšaj (nekoliko min).
- **Pregled momčadi:** Klik na lice otvara uređivač. Najprije ono što treba popraviti.
- **Tražilica praznina:** CSV popis s imenom ili ID-om, momčadi i po želji ocjenom. Bez ID-a ime se traži u Player.bin. Dvoklik otvara pretragu slika.
- **Izradi paket lica:** ZIP sadrži datoteke igre, minilica, sliku, popis igrača i upute na njemačkom i engleskom. Fotografije nisu uključene.
- **Preuzmi momčadi**
- **Još fotografija:** Dvije do četiri fotografije sprijeda poboljšavaju oblik glave. Sve moraju prikazivati istog igrača.
