# Rappelz96 FaceandMore CreationTool – Samouczek dla początkujących

> Tłumaczenie wykonane przez asystenta, niesprawdzone przez native speakerów. Wersja wzorcowa: [TUTORIAL_en.md](TUTORIAL_en.md). Opisany stan: **0.69.0 (beta)**.

Program tworzy twarze do PES 2021 / Football Life (Windows) na podstawie zdjęć.

> **Ważne**: potrzebujesz **własnych folderów z twarzami PES** (twarze i fryzury). Plików gry, `Player.bin` ani zdjęć nie ma w pakiecie. Program **nigdy nie dotyka folderu gry**: gotowe twarze kopiujesz sam. Najpierw zrób kopię zapasową.

## 1. Instalacja
1. Pobierz pełny pakiet dla Windows z zakładki **Releases** na GitHubie i rozpakuj **cały folder** w miejscu z prawem zapisu (nie w „Program Files”).
2. Uruchom `Rappelz96-FaceandMoreCreationTool.exe` lub `Start_FaceForge.bat`. Pythona nie trzeba instalować.
3. Dla nowej bety użyj **nowego folderu**.

## 2. Pierwsze uruchomienie
Otwórz **Ustawienia**; kreator prowadzi krok po kroku: foldery twarzy, **folder wyjściowy**, `Player.bin` (opcjonalnie), paczki twarzy (im więcej, tym lepsze propozycje), wydajność (CPU/GPU), język i motyw (w tym **Cyber Blue**). **Strona główna** pokazuje ostatnie twarze i projekty, ostatnie eksporty i diagnostykę.

## 3. Tworzenie twarzy ze zdjęcia
1. Strona **Zdjęcia**: przeciągnij zdjęcia na listę.
2. Wpisz **ID zawodnika** (nazwa folderu) i nazwisko.
3. Dobre zdjęcie: z przodu, równe światło, duża twarz, zamknięte usta. Zdjęcia z profilu pomagają.
4. **Linie pomocnicze** na zdjęciu: owal, linia oczu, oś środkowa, trzecie części; pokazywane jest przechylenie.
5. Uruchom **Utwórz** lub **Utwórz wszystko**; postęp i szacowany czas widać na dole. Po pierwszej gotowej twarzy pozostały czas jest dokładniejszy; program zapamiętuje czas na jedną twarz.
6. Na końcu lista **uwag** (usta otwarte, fryzura niepewna…) pokazuje, co jeszcze nie pasuje do zdjęcia.
Twarze trafiają do folderu wyjściowego (jeden folder na ID). **Wczytaj folder wyjściowy …** przywraca je na listę.

## 4. Poprawki (edytor)
Prawy przycisk na twarzy → poprawki. Suwaki **koloru** i **kształtu**; **przed/po**; wartości są **zawsze bezwzględne względem oryginału** (nic się nie sumuje; wszystko na zero = oryginał). Wielokrotnie używane **profile**; **Zastosuj profil do zaznaczenia …** (prawy przycisk, kilka twarzy) z postępem, raportem i **Cofnij**. Pędzel retuszu, automatyczne usuwanie plam, wyrównanie odcienia skóry. Po zmianach kształtu sprawdź **oczy**.

## 5. Okno 3D
Lewy przycisk: obrót; prawy: przesuwanie; kółko: zoom. Widoki (przód/lewo/prawo/góra) w prawym górnym rogu, pasek narzędzi na dole. Pole porównania pokazuje zapisany stan. Części osobno (skóra głowy, włosy, broda). **Dopasuj włosy / brodę**: małe, ograniczone korekty (±5 mm, 95–105 %, ±5°). Pędzel rzeźbiarski: **Zapisz kopię**; oryginał nie jest nadpisywany.

## 6. Oczy
**Wysokość (X)**: dodatnia = **w górę**; **głębokość (Y)**: dodatnia = **do tyłu** – *potwierdzone w grze*. **Odstęp (Z)**: przeciwnie dla każdego oka – *wywnioskowane z obrazów*. Krok 0,005 jest już wyraźnie widoczny; połącz, odbij, uśrednij, cofnij/ponów (Ctrl+Z / Ctrl+Y), diagnostyka i okno **widoku 3D** z pięcioma widokami. Przed zapisem powstaje kopia `face.fpk`.

## 7. Studio tekstur
Lista tekstur, pasek miniatur, kanały RGBA/RGB/R/G/B/A surowe (bez interpretacji), suwak przed/po, **eksport PNG** i **import PNG do kopii** (tylko ten sam rozmiar; oryginał pozostaje nietknięty). *Potwierdzone w grze: zaimportowana tekstura się pojawia.* Ponowny zapis dodaje lekki szum kompresji.

## 8. Studio miniface
Miniface to mały obrazek zawodnika (skład, karta). Wybierz zdjęcie, ustaw zoom i przesunięcie, zapisz `player_<ID>.dds` (256×256, DXT5); stary plik zostaje jako `.backup`. *Format, ścieżka i przezroczystość potwierdzone w grze.* W modzie: `common\render\symbol\player\<ID>.dds`.

## 9. Zasoby, projekty, drużyny
**Zasoby**: przeglądanie twarzy i fryzur (wyszukiwanie, kategorie, filtr koloru, ulubione). **Projekty**: zapis z wersjami, archiwa. **Przypisz drużynę …**: ID i nazwę wpisujesz sam; przy eksporcie może powstać jeden folder na drużynę.

## 10. Eksport
Folder lub ZIP, z układem (A do D). Przed każdym eksportem **kontrola** sprawdza uszkodzone twarze, brakujące tekstury, zdublowane lub błędne ID i istniejące cele: **błędy** zatrzymują, **uwagi** pytają; zastąpiony cel zostaje jako folder `.backup`. Potem **ty** kopiujesz folder do moda gry, np. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, i ponownie otwierasz ekran zawodnika.

## 11. Aktualizacje
**Ustawienia → Aktualizacje**: wyszukiwanie, instalacja z sieci lub z ZIP; kopia przed instalacją, możliwe przywrócenie. To beta: ważne twarze zabezpiecz osobno.

## 12. Gdy coś nie działa
Twarz ≠ zdjęcie: przeczytaj uwagi, lepsze zdjęcie, popraw w edytorze. Plamy: korekta automatyczna/pędzel. Fryzura: inny wybór w Zasobach. Oczy: małe kroki + widok 3D. Eksport zatrzymany: przejdź listę kontroli. W grze nic się nie zmienia: dobry folder moda? dobre ID? Otwórz ekran zawodnika ponownie.

## 13. Co jest sprawdzone w grze (0.69.0, jedna twarz)
**Potwierdzone**: osie oczu X i Y, import tekstur, plik miniface. **Przetestowane, niesprawdzone w grze**: reszta. **Jeszcze nie**: odbicie włosów.

## 14. Nowości w wersji 0.68

- **Wymiana włosów:** Przenosi włosy (a na życzenie także brodę) innej twarzy na twoją twarz. Kolor włosów można wybrać, także dowolnie za pomocą próbnika kolorów. „Przed / po” przełącza widok, a dobre ustawienia zapisujesz jako wzorzec. Gdy „Zabierz brodę dawcy” jest wyłączone, nie zostaje nawet pełna broda.
- **Wyrównaj skórę:** W przestrzeni roboczej 3D jest przycisk „Wyrównaj skórę …”. Wyrównuje odcień, połysk i kolor na brwiach i powiekach, pokazuje podgląd na głowie 3D i zapisuje wynik do kopii.
- **Automatyczne dopasowanie włosów / brody:** Przycisk „Dopasuj automatycznie (1 klik)” ustawia suwaki za ciebie. Cofnij: Ctrl+Z.
- **Widok porównania:** Zdjęcie i twarz można nałożyć na siebie albo ustawić obok siebie. Pokazuje też jako przed / po, co zmiana zrobiła z twarzą.
- **Skóra ze zdjęć:** Połysk i pomarańczowe tony na brwiach i powiekach są przy tworzeniu przytłumiane, a kolor dopasowany do reszty skóry.
- **Stan sprawdzenia:** Potwierdzone w grze: połysk i kolor skóry na brwiach i powiekach, wymiana włosów z pełną brodą i bez niej. Tylko przetestowane, niewidziane w grze: Wyrównaj skórę, automatyczne dopasowanie, widok porównania, wzorce wymiany włosów.

## 15. Nowości w wersji 0.69

- **Dopasowanie w widoku porównania:** jedna wartość pokazuje, jak głowa pasuje do zdjęcia; osobno struktura kostna (kości policzkowe, czoło, podbródek, grzbiet nosa), trzy części twarzy i symetria.
- **Szukanie lepiej pasującej głowy:** najpierw najbliższy odcień skóry, potem kształt. „Użyj jako głowy bazowej” ustawia ją jako bazę dla nowych twarzy.
- **Zdjęcie na twarz:** rozpoznawane są wąsy i kozia bródka, skóra dostaje drobne pory, blade brwi stają się mocniejsze. Kolor brody ze zdjęcia dotyczy tylko dawców z własną teksturą brody.
- **Stan sprawdzenia:** widziane w grze: szukanie głowy z pasującym odcieniem skóry. Tylko przetestowane: pory, brwi, kolor brody, nowe punkty pomiarowe.

## 16. Nowości w wersji 0.69.1

- **Ostrzejszy widok 3D:** gdy przestajesz obracać, obraz jest w tle rysowany ponownie w dwóch etapach, w większym rozmiarze. W Ustawienia → Wydajność wybierz „Widok 3D”: Szybki, Wyważony lub Najwyższa jakość.
- **Karta graficzna:** z pakietem `moderngl` karta graficzna pomaga rysować obraz 3D; w przeciwnym razie automatycznie działa procesor. Tryb „CPU” lub „Oszczędzanie energii” wyłącza kartę graficzną.
- **Podgląd fryzur:** w oknie 3D „Zamień włosy” wybierz kategorię (Krótkie, Średnie, Długie, Duża objętość, Kucyk/kok, Na zero, Bez włosów, Broda), obejrzyj podglądy i załóż fryzurę na twarz. „Dodaj folder z fryzurami …” wypełnia kategorie.
- **Postęp i OK:** podczas wczytywania podglądów i obliczania fryzury pasek w oknie i na pasku stanu strony 3D pokazuje postęp. „OK” zapisuje wybraną fryzurę do kopii i zamyka okno; oryginał pozostaje bez zmian.
- **Drużyna w edytorze twarzy:** w karcie „Podstawa” wpisz ID i nazwę drużyny i kliknij „Zastosuj” – dotyczy zaznaczonych twarzy. W „Szukaj gracza” drużyna stoi obok ID gracza; dwukrotne kliknięcie kolumny „Drużyna” otwiera „Przypisz drużynę”.
- **Polecenia i pomoc w oknie 3D:** przycisk „Pomoc i polecenia” jest zawsze widoczny. Wpisz np. „cieplejsza skóra”, „większe uszy”, „szersze usta”, „oczy bliżej”, „dopasuj skórę” lub „zamień włosy”. „Dopasuj automatycznie” działa jednym kliknięciem, także bez zaznaczenia.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Dopasuj odcień skóry do zdjęcia** / **Złagodź brwi** (domyślnie włączone): po zbudowaniu odcień skóry jest mierzony względem zdjęcia i dopasowywany, a zbyt ciemne brwi łagodzone.
- **Wygładź skórę** / **Wyrównaj cienie wokół oczu** (domyślnie wyłączone): dla kontrastowych zdjęć; wygładza plamy na skórze i ciemne cienie pod oczami.
- **Broda, włosy, światło:** twarz dostaje pełną brodę dawcy fryzury tylko wtedy, gdy widać ją na samym zdjęciu; wąsy i bródka pochodzą ze zdjęcia. Długie jasne włosy nie są już przyciemniane. Wyrównywanie skóry zachowuje światło i cienie ze zdjęcia.
- **Wybierz najlepszą z 8 fryzur (trwa dłużej):** Przy automatycznej fryzurze narzędzie buduje 8 wariantów (około 4 minuty na twarz) i zostawia najlepszy.
- **Porównaj warianty** – w edytorze twarzy: pokazuje wszystkie warianty z informacją, co różni się od zdjęcia. „Użyj tej” buduje twarz ponownie z tą fryzurą.

## 18. Nowości w wersji 0.71

- Automatycznie: kosmyki namalowane na czole głowy bazowej są usuwane. Jasny blond jest mierzony na jasnej części włosów.
- **Sprawdź jakość** (Face Editor): pokazuje, czy pliki są kompletne, co różni się od zdjęcia i co można zrobić. Nie potwierdza wyglądu w grze.
- Okno wariantów pokazuje najpierw twoje zdjęcie do porównania.

## 19. Nowości w wersji 0.72

- Wybór fryzury: dawcy ze zwisającymi warkoczykami lub kosmykami są pomijani, gdy na zdjęciu ich nie ma.

## 20. Nowości w wersji 0.73

- Z kartą graficzną widok 3D jest znacznie szybszy i pozostaje ostry podczas obracania. Bez niej działa jak dotąd.

## 21. Nowości w wersji 0.74

- Po aktualizacji okno pokazuje nowości (po angielsku); można je ponownie otworzyć z pomocy (F1). Przycisk tam kopiuje dane o systemie do zgłoszenia błędu.

## 22. Nowości w wersji 0.75

- Na stronie „Eksport” do gry instaluje już tylko przycisk „Zainstaluj w grze”: zachowuje zastępowane pliki, pozwala cofnąć i proponuje dopisanie brakującej linii w sider.ini.
- Zdublowane przyciski usunięto: korzystaj z paska bocznego, nagłówka i F1.
- Aktualizacje są sprawdzane najwyżej co 12 godzin; nowa wersja pojawia się jako przycisk w prawym dolnym rogu.
- W niskich oknach układ jest ciaśniejszy, aby mniej przewijać.

## 23. Nowości w wersji 0.76

- Okno paczek twarzy od razu pokazuje zapisaną listę i znacznie szybciej wyszukuje zmiany. „Szukaj nowych paczek teraz” sprawdza ponownie na żądanie.

## 24. Nowości w wersji 0.77

- W ustawieniach jest teraz „Profil wydajności”. Wybór automatyczny dopasowuje się do komputera; jeśli sam zmienisz widok 3D lub pamięć podręczną, Twoje wartości zostają. Gotowe twarze są takie same w każdym profilu.

## 25. Nowości w wersji 0.78

- Na małych lub powiększonych ekranach okna i narzędzia 3D już się mieszczą: przyciski przechodzą do drugiego wiersza, a wysokie kolumny można przewijać.

## 26. Nowości w wersji 0.79

- Po operacji pasek stanu pokazuje, czy się udała, a tam, gdzie coś jest liczone, także procent. Instalacja do gry ma pasek postępu.

## 27. Nowości w wersji 0.80

- Okna dialogowe i narzędzi otwierają się tam, gdzie je zostawiono; te o zmiennym rozmiarze pamiętają też rozmiar.

## 28. Nowości w wersji 0.81

- „Face jednym kliknięciem” (strona startowa i pasek zdjęć): wybierz zdjęcia i otrzymaj gotowe twarze. Nic nie jest instalowane w grze.
- Zbyt ciemne lub ciepło zabarwione zdjęcia oraz ostre cienie po jednej stronie twarzy są wyrównywane przed odczytem kolorów; plik zdjęcia pozostaje bez zmian.

## 29. Nowości w wersji 0.82

- Obszar 3D ma kartę „Hair Studio”: wybierz fryzurę z biblioteki twarzy, ustaw kolor, położenie i rozmiar, zapisz jako szablon i zapisz przyciskiem „Zapisz do kopii”. Bez karty graficznej głowa obraca się teraz znacznie płynniej.

## 30. Nowości w wersji 0.83

- Z opcją FLAME uśmiech lub otwarte usta na zdjęciu są częściowo usuwane z kształtu głowy.

## 31. Nowości w wersji 0.84

- Zawodnicy są lepiej rozpoznawani po nazwie pliku. Kolumna stanu pokazuje niepewne i niejednoznaczne trafienia; dwukrotnym kliknięciem wybierzesz zawodnika, a program to zapamięta. Z opcją „Własna fryzura z facepacka“ używana jest fryzura z twarzy tego zawodnika, jeśli się nadaje. Może być starsza niż twoje zdjęcie.

## 32. Nowości w wersji 0.85

- Tryb wsadowy: podfoldery to drużyny. Podgląd pokazuje, co powstanie; możesz ustawiać drużyny, wykluczać zdjęcia i wybierać zawodników. Twarze trafiają do wyjście/drużyna/ID; istniejące są pomijane. 3D: karta „Kamera” ma suwaki i listę klawiszy.
- Na karcie „Kamera”: swobodnie obracaj światło (podgląd materiału), pokaż zdjęcie w rogu lub nałóż je półprzezroczyście na głowę w widoku „Przód”.

## 33. Nowości w wersji 0.86

- Podgląd wsadu pokazuje kontrolę każdego zdjęcia, a po wsadzie pojawia się raport (zapisywany też jako plik tekstowy). Na karcie „Kamera” możesz wybrać zdjęcie z boku dla widoku bocznego i dopasować je czterema suwakami.

## 34. Nowości w wersji 0.87

- Foldery lig: liga/drużyna/zdjęcie. W podglądzie można wymienić zdjęcie, a z raportu zbudować ponownie nieudane. W 3D „Przed | Po” pokazuje oba stany, a zdjęcie z boku przeciąga się myszą.

## 35. Nowości w wersji 0.87.1

- Powody kontroli zdjęcia są w twoim języku. Lista świateł pokazuje „Własne światło”, zdjęcie wybrane przez „Inne zdjęcie” jest zapamiętywane przy twarzy, a lista klawiszy rozróżnia obrót i pochylenie.

## 36. Nowości w wersji 0.88

- **Motyw:** Grafit (ciemny premium).
- **3D Workspace:** Duży widok (F), Na twarz (G).
- **Narzędzia zdjęcia:** Odbij, Wyprostuj, Przytnij (przeciągnij ramkę), Jasność, Kontrast, Ostrość; Popraw oczy i usta. Zapisywana jest kopia; oryginał pozostaje bez zmian.
- **Pauza:** Wstrzymano. „Wznów” buduje następną twarz.
- **Sprawdź minifaces:** Bez miniface; Ten sam obraz u kilku graczy.
- **Porównaj twarze:** Wybierz od dwóch do czterech twarzy.
- **Zasoby:** Prawy przycisk: ulubione. Przeciągnij kafelek na podgląd lub „Face Editor”, aby go użyć.

## 37. Nowości w wersji 0.89

- **Hair Studio:** Nowe kategorie fryzur: Crew Cut, French Crop, Textured Crop, Przedziałek na środku, Przedziałek z boku, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Kręcone, Falowane.
- Przypisanie: kliknij fryzurę i wybierz w polu „Własna kategoria”. Nowe kategorie są puste, dopóki ich nie przypiszesz; jedna na fryzurę. Działają też w przeglądarce zasobów i przy zmianie włosów.
- Krótkie, średnie i długie są teraz wyznaczane według długości włosów; broda się nie liczy. Wczytaj raz bibliotekę ponownie w przeglądarce zasobów.
- „Bardzo krótkie” znów znajduje fryzury, także przy budowaniu ze zdjęć.
- **Biblioteka fryzur:** Kategorie po lewej, fryzury na neutralnej głowie, widok z przodu lub z tyłu, trzy rozmiary. Jedno kliknięcie pokazuje fryzurę na twojej twarzy; zapis następuje dopiero do kopii.
- Zamiana włosów: na niektórych głowach z długimi włosami po krótkiej fryzurze nie zostaje już płat na karku.
- Wiele fryzur jest teraz wstępnie posortowanych według stylu (propozycja na podstawie obrazów). Twój wybór ma zawsze pierwszeństwo.
- Puste kategorie nie są już wyświetlane.
- Sprawdzanie paczek w tle nie wraca już na stronę 1, gdy nic się nie zmieniło.
- Wczytywanie biblioteki widać teraz także na dole głównego okna.
- Znak zapytania pod obrazkiem w kategorii stylu oznacza, że to tylko propozycja.
- Edytor włosów w Hair Studio: filtruje istniejące fryzury według długości, faktury, objętości, przedziałka i boków.

## 38. Nowości w wersji 0.90

- **⚡ Face jednym kliknięciem …** ◀
- **Face Editor:** Dodaj zdjęcia ▾ · Edytuj zdjęcie ▾
- **Okno główne:** Automatycznie (ekran) ⛶
- **Zdjęcie obok** → 3D Workspace
- **Zmarszczki / wiek**, także jako relief (sprawdź w grze) → Wyrównaj skórę
- **Pipeta: odcień skóry z obrazu …** → Wyrównaj skórę
- **Odbij fryzurę** → Biblioteka fryzur
- **Usuń podglądy** → Wydajność i sprzęt
- **Importuj paczkę twarzy z ZIP …**
- **Wklej obraz ze schowka (Ctrl+V)**
- **Edytuj w Blenderze:** Blender otworzy się z twarzą i włosami. Kształtuj i zapisz Ctrl+S. Nie dodawaj ani nie usuwaj punktów.
- **Edytuj w Blenderze:** Nie przeniesiono – twarz pozostaje bez zmian: Brakuje obiektu lub zmieniono jego nazwę; Zmieniono ściany lub kolejność punktów. Twarz w międzyczasie się zmieniła. Otwórz ją ponownie w Blenderze.
- **+1:** Ta sama fryzura także u
- **Nie nadaje się jako fryzura:** Ten filtr w Assets pokazuje te twarze; kliknij jedną, aby zobaczyć powód.
- Niektóre głowy są zbudowane inaczej niż pozostałe. Jeśli skóra głowy nie pasuje, fryzura nie jest proponowana; filtr podaje powód.
- **Dołącz bibliotekę fryzur:** Pliki zostają na miejscu; nic nie jest kopiowane.
- **Usuń opaskę:** Gdy program sam wybiera fryzurę, odbija ją lustrzanie zgodnie ze zdjęciem i pomija opaskę.
- **Tylko wąsy:** Przejmując zarost, można wziąć też same wąsy albo samą brodę na podbródku i policzkach (tylko przy zaroście z własnymi elementami 3D).
- **Szablony (w zestawie):** Dołączone szablony zawierają tylko liczby, żadnej fryzury. Gdy brakuje oryginału, wybierana jest najbardziej podobna z twoich folderów albo żadna, jeśli nic nie pasuje. Pierwsze wyszukiwanie może potrwać kilka minut.
- Części oczu w modelu włosów są pomijane przy zamianie. Twarz zachowuje własne oczy.
- **Przed i po obok siebie:** W bibliotece fryzur strzałki przewijają fryzury.
- **Zapis bez strat:** przy zapisywaniu tekstury przeliczane są tylko zmienione bloki 4×4; reszta pozostaje bez zmian.
- Przed zapisaniem tekstury program pokazuje format, rozdzielczość, rozmiar pliku i udział zmienionego obszaru.
- W Studiu tekstur linie UV pokazują, gdzie modele leżą na teksturze i ile trójkątów jest poza nią.
- Studio warstw pamięta warstwy dla każdej twarzy i tekstury i pokazuje je przy następnym otwarciu; facepack pozostaje bez zmian.
- **Ostry obraz:** Działa od następnego uruchomienia. Przy skalowaniu Windows 125 lub 150 % tekst jest ostry; obrazy wydają się proporcjonalnie mniejsze.
- Gdy działa kilka zadań naraz, stopka pokazuje każde osobno; tworzenie twarzy można zatrzymać.
- **Potem wyłącz komputer:** pole wyboru obok przycisku zatrzymania. Po utworzeniu komputer wyłącza się po 60 sekundach odliczania; „Nie wyłączaj” anuluje. Po zatrzymaniu pozostaje włączony. Przy każdym uruchomieniu pole jest odznaczone.
- Tryb wsadowy → **Cała drużyna**
- **Kilka folderów:** Po pierwszym folderze „Cała drużyna” pyta, czy dodać kolejny. Przy kilku folderach folder bez podfolderów jest osobną drużyną o nazwie folderu.
- **Kilka twarzy naraz:** Przy tworzeniu wielu twarzy powstają nawet 4 jednocześnie, jeśli pozwalają na to pamięć i procesor. Nie przy „najlepszej z 8”, oszczędzaniu energii ani w projektach.
- **Folder klubu:** Twarz z drużyną (wpisz ID/nazwę drużyny, „Użyj”) powstaje w `wyjście\<nazwa>`, w przeciwnym razie bezpośrednio w wyjściu. Gotowe twarze nie są przenoszone.
- **Obrazy drużyny:** Po „Cała drużyna” w folderze drużyny jest `Screenshots` z obrazem każdego zawodnika i `squad_overview.png` ze wszystkimi (wymaga renderowania wyniku).
- **Wybór fryzury:** Ochraniacze głowy i opaski nie są już wybierane automatycznie; dredy i warkoczyki tylko wtedy, gdy nic innego nie pasuje albo ma je własna głowa zawodnika. W oknie fryzur możesz wybrać dowolną.
- **Oczy:** Przy dopasowaniu do zdjęcia oba oczy pozostają w tej samej odległości od środka, na tej samej wysokości i głębokości, aby zawodnik w grze nie zezował. Wcześniejsze twarze utwórz ponownie.
- **Raport jakości:** W „Eksporcie” „Raport jakości” sprawdza zaznaczone (inaczej wszystkie) twarze: pliki, tekstury, minitwarze, różnice względem zdjęcia, drużyny i cel eksportu. Zmienia się tylko to, co klikniesz.
- **Co ma zostać w folderze drużyny?** Uruchamiając „Całą drużynę”, wybierasz, co zostaje w folderze oprócz folderów zawodników i „Screenshots”. Usuwanie następuje tylko po w pełni udanym utworzeniu.
- „Raport jakości” sprawdza też siatki i oczy, zaznacza oczy i włosy w 3D oraz poprawia oczy z kopią. Przed eksportem błędy są pokazywane ponownie.
- Broda od innego dawcy (ID, puste = brak) („Wybierz brodę z obrazka“) Wąsy · Bródka · Pełna broda: „Przeszukaj wszystko“. „Według zdjęcia“. Cała broda / Tylko wąsy / Tylko podbródek i policzki.
- Zgodność ze zdjęciem: 0–100 na 100.
- Popraw automatycznie (kilka min).
- **Przegląd kadry:** Kliknij twarz, aby otworzyć edytor. Najpierw te, które wymagają pracy.
- **Wyszukiwarka braków:** Lista CSV z nazwiskiem lub ID, drużyną i opcjonalnie oceną. Bez ID nazwisko jest szukane w Player.bin. Dwuklik otwiera wyszukiwanie obrazów.
- **Utwórz paczkę twarzy:** ZIP zawiera pliki gry, minitwarze, obraz, listę graczy i instrukcję po niemiecku i angielsku. Zdjęć w niej nie ma.
- **Przejmij drużyny**
- **Więcej zdjęć:** Dwa do czterech zdjęć z przodu poprawiają kształt głowy. Wszystkie muszą pokazywać tego samego gracza.
