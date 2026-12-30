# Rappelz96 FaceandMore CreationTool – Tutorial pentru începători

> Traducere realizată de asistent, nerevizuită de vorbitori nativi. Model: [TUTORIAL_en.md](TUTORIAL_en.md). Versiunea descrisă: **0.69.0 (beta)**.

Programul creează fețe pentru PES 2021 / Football Life (Windows) pornind de la fotografii.

> **Important**: ai nevoie de **propriile foldere cu fețe PES** (fețe și coafuri). Fișierele jocului, `Player.bin` și fotografiile nu sunt incluse. Programul **nu atinge niciodată folderul jocului**: fețele gata le copiezi tu. Fă mai întâi o copie de siguranță.

## 1. Instalare
1. Descarcă pachetul complet pentru Windows din **Releases** pe GitHub și dezarhivează **tot folderul** într-un loc unde ai drept de scriere (nu în «Program Files»).
2. Pornește `Rappelz96-FaceandMoreCreationTool.exe` sau `Start_FaceForge.bat`. Nu trebuie instalat Python.
3. Pentru fiecare beta nouă folosește un **folder nou**.

## 2. Prima pornire
Deschide **Setări**; asistentul te ghidează: foldere de fețe, **folder de ieșire**, `Player.bin` (opțional), pachete de fețe (cu cât mai multe, cu atât sugestii mai bune), performanță (CPU/GPU), limbă și temă (inclusiv **Cyber Blue**). **Pagina de start** arată ultimele fețe și proiecte, ultimele exporturi și o diagnoză.

## 3. Crearea unei fețe dintr-o fotografie
1. Pagina **Fotografii**: trage fotografiile în listă.
2. Introdu **ID-ul jucătorului** (numele folderului) și numele.
3. Fotografie bună: din față, lumină uniformă, față mare, gura închisă. Ajută și fotografiile de profil.
4. **Linii de ghidaj** peste fotografie: oval, linia ochilor, axa mediană, treimi; se afișează înclinarea.
5. Pornește **Creează** sau **Creează tot**; se văd progresul și timpul rămas. După prima față terminată, timpul rămas devine mai precis; programul reține durata pe față.
6. La final, lista de **avertismente** (gură deschisă, coafură nesigură …) arată ce nu se potrivește încă cu fotografia.
Fețele se află în folderul de ieșire (un folder pe ID). **Citește folderul de ieșire …** le readuce în listă.

## 4. Retușare (editor)
Clic dreapta pe o față → retușare. Cursoare pentru **culoare** și **formă**; **înainte/după**; valorile sunt **întotdeauna absolute față de original** (nimic nu se adună; totul la zero = original). **Profiluri** reutilizabile; **Aplică profilul la selecție …** (clic dreapta, mai multe fețe) cu progres, raport și **Anulează**. Pensulă de retuș, corectare automată a petelor, uniformizarea tonului pielii. După schimbări de formă verifică **ochii**.

## 5. Fereastra 3D
Butonul stâng: rotire; drept: mutare; rotița: zoom. Vederi (față/stânga/dreapta/sus) sus în dreapta, bară de instrumente jos. Caseta de comparare arată starea salvată. Părți separate (scalp, păr, barbă). **Ajustează părul / barba**: mici corecții limitate (±5 mm, 95–105 %, ±5°). Pensulă de sculptare: **Salvează o copie**; originalul nu este suprascris.

## 6. Ochii
**Înălțime (X)**: pozitiv = **sus**; **adâncime (Y)**: pozitiv = **înapoi** – *confirmat în joc*. **Distanță (Z)**: invers pentru fiecare ochi – *dedus din imagini*. Un pas de 0,005 se vede deja bine; leagă, oglindește, medie, anulează/refă (Ctrl+Z / Ctrl+Y), diagnoză și o fereastră **Vedere 3D** cu cinci vederi. Înainte de salvare se face o copie a fișierului `face.fpk`.

## 7. Studio de texturi
Lista texturilor, bandă de miniaturi, canalele RGBA/RGB/R/G/B/A brute (fără interpretare), cursor înainte/după, **export PNG** și **import PNG într-o copie** (doar aceeași dimensiune; originalul rămâne neatins). *Confirmat în joc: o textură importată apare.* Rescrierea adaugă un ușor zgomot de compresie.

## 8. Studio miniface
Miniface este imaginea mică a jucătorului (formație, fișa jucătorului). Alege o fotografie, reglează zoomul și deplasarea și salvează `player_<ID>.dds` (256×256, DXT5); cel vechi devine `.backup`. *Formatul, calea și transparența sunt confirmate în joc.* Într-un mod: `common\render\symbol\player\<ID>.dds`.

## 9. Resurse, proiecte, echipe
**Resurse**: răsfoiește fețe și coafuri (căutare, categorii, filtru de culoare, favorite). **Proiecte**: salvare cu versiuni, arhive. **Atribuie echipă …**: ID-ul și numele le scrii tu; la export poate rezulta un folder pe echipă.

## 10. Export
Folder sau ZIP, cu un aranjament (A–D). Înainte de fiecare export, **verificarea** caută fețe deteriorate, texturi lipsă, ID-uri duplicate sau nevalide și ținte existente: **erorile** opresc, **avertismentele** întreabă; ținta înlocuită rămâne ca folder `.backup`. Apoi **tu** copiezi folderul în modul jocului, de ex. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, și redeschizi ecranul jucătorului.

## 11. Actualizări
**Setări → Actualizări**: căutare, instalare de pe web sau din ZIP; copie de siguranță înainte de instalare, restaurare posibilă. Aceasta este o beta: salvează separat fețele importante.

## 12. Dacă ceva nu merge
Față ≠ fotografie: citește avertismentele, o fotografie mai bună, corectează în editor. Pete: corectare automată/pensulă. Coafură: altă alegere în Resurse. Ochi: pași mici + vedere 3D. Export oprit: rezolvă lista de verificare. În joc nu se schimbă nimic: folderul de mod corect? ID corect? Redeschide ecranul jucătorului.

## 13. Ce este verificat în joc (0.69.0, o față)
**Confirmat**: axele ochilor X și Y, importul texturilor, fișierul miniface. **Testat, neverificat în joc**: restul. **Încă nu**: oglindirea părului.

## 14. Noutăți în versiunea 0.68

- **Schimbarea părului:** Mută părul (și, dacă vrei, barba) unui alt chip pe chipul tău. Culoarea părului se poate alege, și liber cu selectorul de culoare. „Înainte / după” comută vizualizarea, iar setările bune le salvezi ca presetare. Cu „Ia barba donatorului” oprit, nu rămâne nici barbă completă.
- **Uniformizează pielea:** În spațiul de lucru 3D, butonul „Uniformizează pielea …” uniformizează tonul, luciul și culoarea de pe sprâncene și pleoape, arată o previzualizare pe capul 3D și scrie rezultatul într-o copie.
- **Ajustare automată păr / barbă:** Butonul „Ajustează automat (1 clic)” setează cursoarele în locul tău. Anulare cu Ctrl+Z.
- **Vizualizare de comparare:** Fotografia și chipul pot fi suprapuse sau puse alături. Arată și, ca înainte / după, ce a schimbat o modificare la chip.
- **Piele din fotografii:** Luciul și tonurile portocalii de pe sprâncene și pleoape sunt atenuate la creare, iar culoarea este potrivită cu restul pielii.
- **Starea verificării:** Confirmat în joc: luciul și culoarea pielii pe sprâncene și pleoape, schimbarea părului cu și fără barbă completă. Doar testat, nevăzut în joc: Uniformizează pielea, ajustarea automată, vizualizarea de comparare, presetările schimbării părului.

## 15. Noutăți în versiunea 0.69

- **Potrivire în vizualizarea de comparație:** o valoare arată cât de bine se potrivește capul cu fotografia; separat structura osoasă (pomeți, frunte, bărbie, rădăcina nasului), treimile feței și simetria.
- **Căutarea unui cap mai potrivit:** întâi cel mai apropiat ton al pielii, apoi forma. „Folosește ca cap de bază” îl setează ca bază pentru fețe noi.
- **Fotografie în față:** mustața și barbișonul sunt recunoscute, pielea primește pori fini, sprâncenele palide devin mai puternice. Culoarea bărbii din fotografie se aplică doar donatorilor cu textură proprie de barbă.
- **Starea verificării:** văzut în joc: căutarea unui cap cu ton de piele potrivit. Doar testat: pori, sprâncene, culoarea bărbii, puncte noi de măsurare.

## 16. Noutăți în versiunea 0.69.1

- **Vedere 3D mai clară:** când nu mai rotești, imaginea este redesenată în fundal în două etape, mai mare. În Setări → Performanță alege „Vizualizare 3D”: Rapid, Echilibrat sau Calitate maximă.
- **Placă video:** cu pachetul `moderngl` placa video ajută la desenarea imaginii 3D; altfel se folosește automat procesorul. Modul „CPU” sau „Economisire energie” oprește placa video.
- **Previzualizare coafuri:** în fereastra 3D „Schimbă părul” alege o categorie (Scurt, Mediu, Lung, Volum mare, Coadă/coc, Ras, Fără păr, Barbă), vezi previzualizările și pune o coafură pe fața ta. „Adaugă dosar cu coafuri …” umple categoriile.
- **Progres și OK:** cât timp se încarcă previzualizările și se calculează o coafură, o bară în fereastră și în bara de stare a paginii 3D arată progresul. „OK” scrie coafura aleasă într-o copie și închide fereastra; originalul rămâne neschimbat.
- **Echipă în editorul de fețe:** în cardul „Bază” scrie ID-ul și numele echipei și apasă „Preia” – se aplică fețelor marcate. În „Caută jucător” echipa este lângă ID; dublu clic pe coloana „Echipă” deschide „Atribuie echipă”.
- **Comenzi și ajutor în fereastra 3D:** butonul „Ajutor și comenzi” este mereu vizibil. Scrie de ex. „piele mai caldă”, „urechi mai mari”, „gură mai lată”, „ochi mai aproape”, „potrivește pielea” sau „schimbă părul”. „Potrivire automată” funcționează cu un clic, și fără selecție.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Potrivește tonul pielii cu fotografia** / **Atenuează sprâncenele** (activate implicit): după creare tonul pielii este măsurat după fotografie și ajustat, iar sprâncenele prea închise sunt atenuate.
- **Netezește pielea** / **Atenuează cearcănele** (dezactivate implicit): pentru fotografii contrastante; netezește petele pielii și cearcănele închise.
- **Barbă, păr, lumină:** fața primește barba completă a donatorului doar dacă fotografia arată una; mustața și bărbuța vin din fotografie. Părul lung și deschis nu mai este închis la culoare. Uniformizarea pielii păstrează lumina și umbrele din fotografie.
- **Alege cea mai bună din 8 coafuri (durează mai mult):** Cu coafura automată unealta creează 8 variante (aproximativ 4 minute pe față) și o păstrează pe cea mai bună.
- **Compară variantele** – în editorul de față: arată toate variantele cu ce diferă de fotografie. „Folosește-o” creează din nou fața cu acea coafură.

## 18. Noutăți în versiunea 0.71

- Automat: șuvițele pictate pe fruntea capului de bază sunt eliminate. Blondul deschis este măsurat din partea deschisă a părului.
- **Verifică calitatea** (Face Editor): arată dacă fișierele sunt complete, ce diferă de fotografie și ce puteți face. Nu confirmă aspectul în joc.
- Fereastra variantelor arată mai întâi fotografia dvs. pentru comparație.

## 19. Noutăți în versiunea 0.72

- Alegerea coafurii: donatorii cu codițe sau șuvițe atârnate sunt excluși când fotografia dvs. nu are.

## 20. Noutăți în versiunea 0.73

- Cu o placă grafică vizualizarea 3D este mult mai rapidă și rămâne clară la rotire. Fără ea funcționează ca înainte.

## 21. Noutăți în versiunea 0.74

- După o actualizare, o fereastră arată noutățile (în engleză); se redeschide din ajutor (F1). Acolo un buton copiază datele sistemului pentru raportarea erorilor.

## 22. Noutăți în versiunea 0.75

- Pe pagina „Export” doar butonul „Instalează în joc” mai instalează în joc: păstrează ce înlocuiește, poate anula și propune adăugarea liniei lipsă în sider.ini.
- Butoanele duble au dispărut: folosiți bara laterală, antetul și F1.
- Actualizările se caută cel mult o dată la 12 ore; o versiune nouă apare ca buton în dreapta jos.
- În ferestrele joase aranjarea este mai strânsă, ca să derulați mai puțin.

## 23. Noutăți în versiunea 0.76

- Fereastra pachetelor de fețe afișează imediat lista salvată și caută modificările mult mai repede. „Caută pachete noi acum” verifică din nou la cerere.

## 24. Noutăți în versiunea 0.77

- Setările au acum un „Profil de performanță”. Alegerea automată urmează calculatorul tău; dacă schimbi singur vizualizarea 3D sau memoria cache, valorile tale rămân. Fețele create sunt aceleași cu orice profil.

## 25. Noutăți în versiunea 0.78

- Pe ecrane mici sau mărite, ferestrele și uneltele 3D încap acum: butoanele trec pe al doilea rând, iar coloanele înalte se pot derula.

## 26. Noutăți în versiunea 0.79

- După o acțiune, bara de stare arată dacă s-a încheiat sau a eșuat, cu procent acolo unde se numără. Instalarea în joc are o bară de progres.

## 27. Noutăți în versiunea 0.80

- Dialogurile și ferestrele de instrumente se deschid unde le-ați lăsat; cele redimensionabile își păstrează și mărimea.

## 28. Noutăți în versiunea 0.81

- „Face dintr-un clic” (pagina de start și bara de fotografii): alegeți fotografii și primiți fețele gata. În joc nu se instalează nimic.
- Fotografiile prea întunecate sau cu tentă caldă și umbrele puternice pe o parte a feței sunt compensate înainte de citirea culorilor; fișierul foto rămâne neschimbat.

## 29. Noutăți în versiunea 0.82

- Spațiul 3D are fila „Hair Studio”: alegeți o coafură din biblioteca de fețe, reglați culoarea, poziția și mărimea, salvați ca șablon și scrieți cu „Scrie într-o copie”. Fără placă grafică, capul se rotește acum mult mai fluid.

## 30. Noutăți în versiunea 0.83

- Cu opțiunea FLAME, un zâmbet sau o gură deschisă din fotografie este eliminată parțial din forma capului.

## 31. Noutăți în versiunea 0.84

- Jucătorii sunt recunoscuți mai bine după numele fișierului. Coloana de stare arată rezultatele nesigure sau ambigue; dublu clic pentru a alege jucătorul, iar programul reține. Cu „Coafura proprie din facepack” se folosește coafura feței acelui jucător, dacă este utilizabilă. Poate fi mai veche decât fotografia ta.

## 32. Noutăți în versiunea 0.85

- Mod în lot: subdosarele sunt echipe. O previzualizare arată ce se creează; poți seta echipe, exclude fotografii și alege jucători. Fețele ajung în ieșire/echipă/ID; cele existente sunt omise. 3D: fila „Cameră” are glisoare și lista tastelor.
- În fila „Cameră”: rotește liber lumina (previzualizare material), arată fotografia în colț sau suprapune-o semitransparent peste cap în vederea „Față”.

## 33. Noutăți în versiunea 0.86

- Previzualizarea lotului arată verificarea fiecărei fotografii, iar după lot apare un raport (salvat și ca fișier text). În fila „Cameră” poți alege o fotografie laterală pentru o vedere laterală și o alinia cu patru glisoare.

## 34. Noutăți în versiunea 0.87

- Dosare de ligă: ligă/echipă/fotografie. În previzualizare poți schimba o fotografie, iar din raport poți recrea cele eșuate. În 3D „Înainte | După” arată ambele stări, iar fotografia laterală se trage cu mouse-ul.

## 35. Noutăți în versiunea 0.87.1

- Motivele verificării fotografiei apar în limba ta. Lista de lumini arată „Lumină proprie”, imaginea aleasă cu „Altă fotografie” este reținută la față, iar lista tastelor deosebește rotirea de înclinare.

## 36. Noutăți în versiunea 0.88

- **Temă:** Grafit (întunecat premium).
- **3D Workspace:** Vedere mare (F), Pe față (G).
- **Unelte foto:** Oglindește, Îndreaptă, Decupează (trageți un cadru), Luminozitate, Contrast, Claritate; Corectează ochii și gura. Se salvează o copie; originalul rămâne neschimbat.
- **Pauză:** În pauză. „Continuă” construiește fața următoare.
- **Verifică minifaces:** Fără miniface; Aceeași imagine la mai mulți jucători.
- **Compară fețele:** Selectați între două și patru fețe.
- **Resurse:** Clic dreapta: favorit. Trageți o miniatură pe previzualizare sau pe „Face Editor” pentru a o folosi.

## 37. Noutăți în versiunea 0.89

- **Hair Studio:** Categorii noi de coafuri: Crew Cut, French Crop, Textured Crop, Cărare pe mijloc, Cărare într-o parte, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Creț, Ondulat.
- Atribuire: dă clic pe o coafură și alege la „Categorie proprie”. Categoriile noi sunt goale până le atribui; una per coafură. Sunt valabile și în browserul de resurse și la schimbarea părului.
- Scurt, mediu și lung se stabilesc acum după lungimea părului; barba nu contează. Recitește o dată biblioteca în browserul de resurse.
- „Foarte scurtă” găsește din nou coafuri, și la construirea din fotografii.
- **Bibliotecă de coafuri:** Categorii în stânga, coafuri pe un cap neutru, vedere din față sau din spate, trei mărimi. Un clic arată coafura pe fața ta; se scrie abia într-o copie.
- Schimbarea părului: unele capete cu păr lung nu mai rămân cu o pată pe ceafă după o tunsoare scurtă.
- Multe coafuri sunt acum presortate după stil (sugestie apreciată din imagini). Alegerea ta are mereu prioritate.
- Categoriile goale nu mai sunt afișate.
- Verificarea pachetelor în fundal nu mai sare la pagina 1 când nu s-a schimbat nimic.
- Citirea bibliotecii se vede acum și în partea de jos a ferestrei principale.
- Într-o categorie de stil, un „?” sub imagine arată că stilul este doar o sugestie.
- Editor de păr în Hair Studio: filtrează coafurile existente după lungime, textură, volum, cărare și laterale.

## 38. Noutăți în versiunea 0.90

- **⚡ Face dintr-un clic …** ◀
- **Face Editor:** Adaugă fotografii ▾ · Editează fotografia ▾
- **Fereastra principală:** Automat (ecran) ⛶
- **Fotografie alături** → 3D Workspace
- **Riduri / vârstă**, și ca relief (verificați în joc) → Uniformizează pielea
- **Pipetă: ton din imagine …** → Uniformizează pielea
- **Oglindește coafura** → Bibliotecă de coafuri
- **Șterge previzualizările** → Performanță și hardware
- **Importă pachet de fețe din ZIP …**
- **Lipește imaginea din clipboard (Ctrl+V)**
- **Editează în Blender:** Blender se deschide cu fața și părul. Modelați și salvați cu Ctrl+S. Nu adăugați și nu ștergeți puncte.
- **Editează în Blender:** Nepreluat – fața rămâne neschimbată: Lipsește un obiect sau a fost redenumit; S-au schimbat fețele sau ordinea punctelor. Fața s-a modificat între timp. Deschideți-o din nou în Blender.
- **+1:** Aceeași coafură și la
- **Nu poate fi folosit ca tunsoare:** Acest filtru din Assets arată aceste fețe; faceți clic pe una pentru a vedea motivul.
- Unele capete sunt construite diferit de celelalte. Dacă scalpul nu se potrivește, coafura nu este oferită; filtrul arată motivul.
- **Leagă o bibliotecă de coafuri:** Fișierele rămân unde sunt; nu se copiază nimic.
- **Elimină banderola:** Când programul alege singur coafura, o oglindește după fotografie și omite banderola.
- **Doar mustața:** La preluarea bărbii puteți lua și doar mustața sau doar barba de pe bărbie și obraji (doar la bărbi cu piese 3D proprii).
- **Presetări (inclus):** Șabloanele incluse conțin doar numere, nicio coafură. Dacă lipsește originalul, se alege cea mai asemănătoare din dosarele dumneavoastră sau niciuna, dacă nimic nu se potrivește. Prima căutare poate dura câteva minute.
- Părțile ochilor din modelul de păr sunt omise la schimb. Fața își păstrează propriii ochi.
- **Înainte și după, alăturat:** În biblioteca de coafuri, tastele săgeți parcurg coafurile.
- **Salvare fără pierderi:** la salvarea unei texturi se recalculează doar blocurile 4×4 modificate; restul rămâne neschimbat.
- Înainte de salvarea unei texturi, programul arată formatul, rezoluția, dimensiunea fișierului și ponderea suprafeței modificate.
- În Studioul de texturi, liniile UV arată unde se află modelele pe textură și câte triunghiuri sunt în afara ei.
- Studioul de straturi reține straturile pentru fiecare față și textură și le arată din nou data viitoare; facepack-ul rămâne neschimbat.
- **Afișare clară:** Se aplică de la următoarea pornire. La scalarea Windows de 125 sau 150 % textul devine clar; imaginile par proporțional mai mici.
- Când rulează mai multe sarcini deodată, subsolul le arată pe fiecare; crearea fețelor poate fi oprită.
- **Oprește PC-ul la final:** căsuță lângă butonul de oprire. După creare, PC-ul se închide după o numărătoare de 60 de secunde; „Nu opri” anulează. După oprirea lucrării rămâne pornit. Căsuța este debifată la fiecare pornire.
- Mod lot → **Toată echipa**
- **Mai multe dosare:** După primul dosar, „Toată echipa” întreabă dacă mai adăugați unul. Cu mai multe dosare, un dosar fără subdosare este o echipă separată, cu numele dosarului.
- **Mai multe fețe deodată:** La construirea mai multor fețe se fac până la 4 simultan, dacă memoria și procesorul permit. Nu cu „cea mai bună din 8”, economisire de energie sau în proiecte.
- **Dosarul clubului:** O față cu echipă (introduceți ID/nume echipă, „Folosește”) este construită în `ieșire\<nume>`, altfel direct în ieșire. Cele deja construite nu sunt mutate.
- **Imaginile echipei:** După „Toată echipa”, dosarul echipei conține `Screenshots` cu o imagine pentru fiecare jucător și `squad_overview.png` cu toți (necesită randarea rezultatului).
- **Alegerea coafurii:** Protecțiile de cap și bentițele nu mai sunt alese automat; dreadlockurile și codițele doar când nimic altceva nu se potrivește sau capul propriu al jucătorului le are. În fereastra de coafuri poți alege oricare.
- **Ochi:** La potrivirea cu fotografia, ambii ochi rămân la aceeași distanță de mijloc, la aceeași înălțime și adâncime, ca jucătorul să nu pară sașiu în joc. Refaceți fețele create anterior.
- **Raport de calitate:** La „Export”, „Raport de calitate” verifică fețele selectate (altfel toate): fișiere, texturi, minifețe, diferențe față de fotografie, echipe și destinația exportului. Se schimbă doar ce apăsați.
- **Ce trebuie să rămână în dosarul echipei?** La pornirea „Echipă întreagă” alegeți ce rămâne în dosar pe lângă dosarele jucătorilor și „Screenshots”. Se șterge doar după o construire complet reușită.
- „Raport de calitate” verifică și plasele și ochii, încercuiește ochii și părul în 3D și corectează ochii cu copie. Înainte de export erorile apar din nou.
- Barbă de la alt donator (ID, gol = niciuna) („Alege barba după imagine“) Mustață · Cioc · Barbă plină: „Caută în tot“. „Potrivit cu fotografia“. Toată barba / Doar mustața / Doar bărbia și obrajii.
- Potrivire cu fotografia: 0–100 din 100.
- Îmbunătățire automată (câteva min).
- **Privire asupra lotului:** Clic pe o față pentru a deschide editorul. Întâi cele care necesită lucru.
- **Căutare lipsuri:** Listă CSV cu nume sau ID, echipă și, opțional, evaluare. Fără ID, numele este căutat în Player.bin. Dublu clic deschide căutarea de imagini.
- **Creează pachet de fețe:** ZIP-ul conține fișierele jocului, minifețe, o imagine, lista jucătorilor și instrucțiuni în germană și engleză. Fără fotografii.
- **Preia echipele**
- **Mai multe fotografii:** Două până la patru fotografii din față îmbunătățesc forma capului. Toate trebuie să arate același jucător.
