# Rappelz96 FaceandMore CreationTool – Tutorial für Einsteiger

**Rappelz96 FaceandMore CreationTool** erstellt aus Fotos Gesichter für PES 2021 / Football Life (Windows). Dieses Tutorial führt dich von der Installation bis zum fertigen Face im Spiel. Es beschreibt den Stand **0.69.0**.
Englisch: [TUTORIAL_en.md](TUTORIAL_en.md)

> **Wichtig vorab**
> - Das Programm braucht **deine eigenen PES-Face-Ordner** (Gesichter und Frisuren). Spieldateien, `Player.bin` und Spielerfotos gehören nicht zum Paket.
> - Rappelz96 FaceandMore CreationTool **fasst deinen Spielordner nicht an**. Du kopierst fertige Faces selbst hinein. Mach vorher eine Sicherung.
> - Die Menünamen können in deiner Sprache oder Version leicht abweichen. Es gibt 27 Sprachen (Einstellungen → Allgemein).

---

## 1. Installation

1. Lade das komplette Windows-Paket unter **Releases** auf GitHub herunter und entpacke den **ganzen Ordner** an einen Ort, in den du schreiben darfst (nicht in „Programme“).
2. Starte `Rappelz96-FaceandMoreCreationTool.exe` oder `Start_FaceForge.bat`. Python musst du nicht installieren.
3. Für eine neue Beta nimmst du einen **neuen Ordner**, damit deine alte Version bleibt.

## 2. Erster Start: Einstellungen

Öffne **Einstellungen**. Der Assistent richtet alles Schritt für Schritt ein. Wichtig sind:

- **Pfade:** Face-Ordner (die PES-Gesichter, aus denen Rappelz96 FaceandMore CreationTool Köpfe und Frisuren nimmt), der **Ausgabeordner** für fertige Faces und optional `Player.bin`. „Prüfen“ findet unvollständige Face-Ordner.
- **Face-Packs:** Je mehr Gesichter eingelesen sind, desto besser die Vorschläge für Kopf und Frisur.
- **Leistung:** CPU oder GPU, Speicher- und Cache-Grenzen.
- **Allgemein:** Sprache und Design (u. a. **Cyber Blue**).

Auf der **Startseite (Dashboard)** siehst du danach zuletzt bearbeitete Faces und Projekte, letzte Exporte und eine Systemdiagnose. Rote Haken dort zeigen fehlende Teile, zum Beispiel ein Modell.

## 3. Ein Face aus einem Foto erstellen

1. Öffne die **Fotos-Seite** und ziehe Fotos in die Liste (Drag-and-drop) oder füge sie hinzu.
2. Trage je Foto die **Spieler-ID** und den Namen ein. Die ID bestimmt den Ordnernamen des Faces.
3. Wähle ein **gutes Foto**: frontal, gleichmäßig beleuchtet, Gesicht groß im Bild, Mund geschlossen. Seitenfotos helfen zusätzlich.
4. Mit **„Hilfslinien“** über dem Foto siehst du, ob das Gesicht gerade sitzt (Oval, Augenlinie, Mittellinie, Drittel-Linien). Neigt sich das Foto, sagt dir das die angezeigte Neigung.
5. Starte **Erstellen** für die markierten Faces oder **Alle erstellen**. Fortschritt und geschätzte Restzeit stehen unten. Nach dem ersten fertigen Face wird die Restzeit genauer; die Dauer pro Face merkt sich das Programm.
6. Am Ende zeigt ein Fenster **Hinweise**: zum Beispiel „Mund im Foto offen“ oder „Frisur unsicher“. Nimm sie ernst. Sie sagen, wo das Face noch nicht zum Foto passt.

Fertige Faces liegen im **Ausgabeordner**, je ein Ordner pro ID. Mit **„Output-Ordner einlesen …“** holst du sie später wieder in die Liste.

## 4. Nachbearbeiten (Editor)

Rechtsklick auf ein Face → **Nachbearbeiten**.

- Regler für **Farbe** (Helligkeit, Kontrast, Wärme, Sättigung, Farbton, Schärfe, Haar) und **Form** (Kopfrundung, Kinn, Nase, Augenabstand …).
- **Vorher/Nachher** zeigt Seite an Seite oder geteilt, was du geändert hast.
- Alle Werte gelten **immer absolut vom Originalstand** aus. Nichts addiert sich auf, und alles auf Null bringt das Face zurück.
- **Profile:** Gute Einstellungen speicherst du als Profil und lädst sie bei anderen Faces.
- **Profil auf mehrere Faces:** Markiere in der Fotoliste mehrere Faces → Rechtsklick → **„Profil auf Auswahl anwenden …“** → Profil wählen. Du siehst Fortschritt und einen Bericht, und **Rückgängig** stellt die alten Werte wieder her.
- **Retusche-Pinsel**, **Hautflecken automatisch beheben** und **Hautton angleichen** gibt es für die Haut.
- Nach Formänderungen die **Augen** prüfen (siehe 6).

## 5. Das 3D-Fenster

Öffne ein Face im **3D-Arbeitsbereich**.

- **Bedienung:** linke Maustaste dreht, rechte verschiebt, Mausrad zoomt. Oben rechts stehen Ansichts-Chips (Vorn/Links/Rechts/Oben), unten eine kleine Leiste mit Zurücksetzen, Zoom, Drahtgitter und PNG-Bild.
- **Original** (Haken „Vergleich“) zeigt den gespeicherten Stand.
- **Teile:** Kopfhaut, Haar und Bart sind getrennt sichtbar.
- **Haar / Bart anpassen:** kleine Verschiebungen, Skalierung und Drehung mit Schutz vor Lücken zur Haut. Das ist bewusst begrenzt (±5 mm, 95–105 %, ±5°).
- **Sculpting-Pinsel:** Haken setzen, Pinsel wählen, mit links ziehen, mit **„Kopie speichern“** sichern. Dein Original wird nicht überschrieben.

## 6. Die Augen

Im 3D-Arbeitsbereich öffnest du den **Augen-Editor**. Die Werte sind **Spiel-Offsets** der Augenknochen.

- **Höhe (X):** positiv = **nach oben**, negativ = nach unten. *Im Spiel bestätigt.*
- **Tiefe (Y):** positiv = **nach hinten**. *Im Spiel bestätigt.*
- **Abstand (Z):** gegenläufig für rechtes und linkes Auge. *Aus Bildern abgeleitet, nicht im Spiel gemessen.*
- Schritt 0,005 ist schon deutlich sichtbar. **Verknüpfen** lässt das linke Auge das rechte gespiegelt nachvollziehen. Außerdem gibt es Spiegeln, Mitteln, Rückgängig/Wiederholen (Strg+Z / Strg+Y) und eine Diagnose.
- **„3D-Ansicht …“** zeigt fünf Ansichten (vorn, Seite, schräg, rechtes, linkes Auge). Graue Punkte sind der Ausgangsstand, blaue der aktuelle. Die Punkte markieren die Augenknochen, nicht die sichtbare Lidöffnung. Beide können etwa einen Zentimeter auseinanderliegen.
- Vor dem Speichern wird eine **Sicherung** der `face.fpk` angelegt (Ordner `FaceForge-backups`).

## 7. Textur-Studio

Im 3D-Arbeitsbereich: **„Textur-Studio …“**.

- Links die Liste aller Texturen des Faces, unten eine Leiste mit kleinen Vorschaubildern (Klick wählt aus).
- **Kanal** RGBA / RGB / R / G / B / A zeigt die Rohdaten. Was die Kanäle der Normal-, Spiegel- und Rauheits-Texturen bedeuten, deutet das Programm nicht.
- **Vorher/Nachher-Schieber** (wenn eine Originaltextur vorhanden ist).
- **Als PNG exportieren** und **PNG in Kopie importieren**: Du bearbeitest das PNG in einem Bildprogramm. Der Import erzeugt eine **Kopie des Faces** und tauscht dort die Textur aus, nur bei **gleicher Größe**. Das Original bleibt unberührt.
- *Im Spiel bestätigt:* Eine importierte Textur (blau getönte Haut) erscheint im Spiel. Das erneute Schreiben verändert Pixel nur minimal (Kompressionsrauschen).

## 8. Miniface-Studio

Das Miniface ist das kleine Spielerbild in Aufstellung und Spielerkarte. Im 3D-Arbeitsbereich: **„Miniface …“**.

1. Links siehst du das aktuelle Miniface, rechts das neue.
2. **Foto wählen …** Das Programm erkennt das Gesicht und schneidet die Person frei.
3. Mit **Zoom** und **Verschieben** stellst du den Ausschnitt ein.
4. **Speichern** schreibt `player_<ID>.dds` (256×256, DXT5). Ein vorhandenes Miniface wird vorher als `.backup-<Zeit>` gesichert.
- *Im Spiel bestätigt:* Format, Pfad und Transparenz funktionieren. Im Mod liegt die Datei unter `common\render\symbol\player\<ID>.dds`.

## 9. Assets, Projekte, Teams

- **Assets:** Durchsuche vorhandene Gesichter und Frisuren mit Vorschau, Suche, Kategorien, Farbfilter und Favoriten. Ein Klick übernimmt eine Frisur.
- **Projekte:** Hier speicherst du Faces samt Quellen und Editorzustand, mit automatischem Speichern und Versionen. Projekte lassen sich als Archiv weitergeben.
- **Team zuweisen …** (Rechtsklick): Team-ID und Teamname trägst du selbst ein, Rappelz96 FaceandMore CreationTool liest Teams nicht aus dem Spiel. Beim Export kann daraus **ein Ordner pro Team** werden.

## 10. Export

Öffne die **Export-Seite**, markiere die Faces und wähle:

- **In einen Ordner** oder als **ZIP**. Das **Layout** bestimmt die Ordnerstruktur (A bis D, zum Beispiel nach ID). Ist ein Miniface dabei, wird es mitkopiert.
- Vor jedem Export läuft die **Export-Prüfung**: kaputte oder unvollständige Faces, fehlende Texturen, doppelte oder ungültige IDs und bestehende Ziele. **Fehler** stoppen den Export, **Hinweise** fragen nach. Ein bestehendes Ziel wird nur nach Bestätigung ersetzt, die alte Fassung bleibt als `.backup`-Ordner daneben.
- Danach kopierst **du** den Face-Ordner in den Mod-Ordner deines Spiels, zum Beispiel `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`. Spiel neu laden, im Zweifel den Spielerbildschirm verlassen und wieder öffnen.

## 11. Updates und Sicherungen

- **Einstellungen → Rappelz96 FaceandMore CreationTool-Updates:** Updates suchen, aus dem Netz oder aus einer ZIP installieren. Vor der Installation wird gesichert, und eine Sicherung lässt sich wiederherstellen.
- **Dies ist eine Beta.** Sichere wichtige Faces vorher selbst.

## 12. Wenn etwas nicht klappt

| Problem | Das hilft |
|---|---|
| Face wirkt nicht wie das Foto | Hinweisliste lesen, besseres Foto (frontal, gleichmäßiges Licht), im Editor korrigieren. |
| Haut hat Flecken oder türkise Stellen | „Fehler automatisch beheben“, Hautton angleichen, Retusche-Pinsel. |
| Frisur passt nicht | Im Assets-Browser eine andere Frisur wählen, oder „Haar / Bart anpassen“ (kleine Korrekturen). |
| Augen wirken falsch | Augen-Editor, kleine Schritte, mit der 3D-Ansicht prüfen. |
| Export bricht ab | Die Liste der Prüfung abarbeiten (fehlende Textur, doppelte ID, Ziel schon vorhanden). |
| Im Spiel ändert sich nichts | Datei im richtigen Mod-Ordner? Richtige ID? Spielerbildschirm verlassen und neu öffnen. |
| Modelle fehlen (Dashboard zeigt ✗) | Im Paket unter `models` die Modelldateien ergänzen, beschrieben in der Hilfe. |

## 13. Was im Spiel geprüft ist

Stand 0.69.0, geprüft an einem Face:

- **Bestätigt:** Augenachse X (oben) und Y (nach hinten), Textur-Import des Textur-Studios, Miniface-Datei.
- **Getestet, aber nicht im Spiel geprüft:** alle weiteren Funktionen, darunter Haar / Bart anpassen, Profile für mehrere Faces, Export-Prüfung.
- **Noch nicht enthalten:** Haar spiegeln (Haar und Bart teilen Vertices und Knochen, die Zuordnung ist nicht belegt).

Rückmeldungen und Fehler bitte als Issue auf GitHub melden.

## 14. Neu in Version 0.68

- **Haartausch:** Überträgt das Haar (auf Wunsch auch den Bart) eines anderen Faces auf dein Face. Die Haarfarbe ist wählbar, auch frei über den Farbwähler. „Vorher / Nachher“ schaltet um, gute Einstellungen speicherst du als Vorlage. Ist „Bart des Spenders mitnehmen“ aus, bleibt auch ein Vollbart weg.
- **Haut angleichen:** Im 3D-Arbeitsbereich der Knopf „Haut angleichen …“. Er gleicht Hautton, Glanz und Farbton an Brauen und Lidern an, zeigt die Vorschau am 3D-Kopf und schreibt das Ergebnis in eine Kopie.
- **Haar / Bart anpassen automatisch:** Der Knopf „Automatisch anpassen (1 Klick)“ stellt die Regler selbst ein. Mit Strg+Z nimmst du es zurück.
- **Vergleichsansicht:** Foto und Face lassen sich übereinander oder nebeneinander legen. Außerdem zeigt sie als Vorher / Nachher, was eine Änderung am Face bewirkt hat.
- **Haut aus Fotos:** Glanzflecken und orange Töne an Brauen und Lidern werden beim Erstellen gedämpft, der Farbton wird an die übrige Haut angeglichen.
- **Stand der Prüfung:** Im Spiel bestätigt: Hautglanz und Farbton an Brauen und Lidern, Haartausch mit und ohne Vollbart. Nur getestet, nicht im Spiel gesehen: Haut angleichen, automatische Reglerfunktion, Vergleichsansicht, Vorlagen des Haartauschs.

## 15. Neu in Version 0.69

- **Passung in der Vergleichsansicht:** Ein Wert zeigt, wie gut der Kopf zum Foto passt, dazu getrennt die Knochenstruktur (Wangenknochen, Stirn, Kinn, Nasenrücken), die Gesichtsdrittel und die Symmetrie.
- **Besser passenden Kopf suchen:** Die Suche nimmt zuerst den ähnlichsten Hautton, dann die Form. „Als Basis-Kopf übernehmen“ setzt den gefundenen Kopf als Basis für neue Faces.
- **Foto zu Face:** Oberlippen- und Kinnbart werden erkannt, die Haut bekommt feine Poren, blasse Brauen werden kräftiger. Die Bartfarbe aus dem Foto gilt nur bei Spendern mit eigener Bart-Textur.
- **Stand der Prüfung:** Im Spiel gesehen: Kopfsuche mit passendem Hautton. Nur getestet: Poren, Brauen, Bartfarbe, neue Messpunkte.

## 16. Neu in Version 0.69.1

- **Schärfere 3D-Ansicht:** Wenn du aufhörst zu drehen, wird das Bild im Hintergrund in zwei Stufen größer nachgerendert. Unter Einstellungen → Leistung wählst du „3D-Darstellung“: Schnell, Ausgewogen oder Höchste Qualität.
- **Grafikkarte:** Ist das Paket `moderngl` vorhanden, rechnet die Grafikkarte das 3D-Bild mit; sonst läuft automatisch die CPU. Der Modus „CPU“ oder „Energiesparen“ schaltet die Grafikkarte ab.
- **Frisuren-Vorschau:** Im 3D-Fenster „Haar tauschen“ wählst du eine Kategorie (Kurz, Mittellang, Lang, Viel Volumen, Zopf/Dutt, Buzz Cut, ohne Haare, Bart), siehst Vorschaubilder und setzt eine Frisur auf dein Gesicht. Mit „Frisuren-Ordner hinzufügen …“ füllst du die Kategorien mit weiteren Ordnern.
- **Ladefortschritt und OK:** Beim Laden der Vorschauen und beim Berechnen zeigen ein Balken im Fenster und in der Statusleiste der 3D-Seite den Fortschritt. „OK“ schreibt die gewählte Frisur in eine Kopie und schließt das Fenster; das Original bleibt unverändert.
- **Team im Face-Editor:** In der Karte „Grundlage“ tippst du Team-ID und Team-Name und klickst „Übernehmen“ – das gilt für die markierten Faces. Im Fenster „Spieler suchen“ steht das Team neben der Spieler-ID; Doppelklick auf die Spalte „Team“ öffnet „Team zuweisen“.
- **Befehle und Hilfe im 3D-Fenster:** Der Knopf „Hilfe und Befehle“ ist immer sichtbar. Du kannst z. B. „Haut wärmer“, „Ohren größer“, „Mund breiter“, „Augen näher“, „Haut angleichen“ oder „Haar tauschen“ eintippen. „Automatisch anpassen“ funktioniert mit einem Klick, auch ohne Auswahl.

## 17. Neu in Version 0.70

- **Ebenen-Studio:** Mit den Knöpfen ↶ und ↷ (oder Strg+Z / Strg+Y) machst du Änderungen rückgängig und stellst sie wieder her; ▲ und ▼ ändern die Reihenfolge der Ebenen.
- **UV-Ansicht:** Das Häkchen „UV“ legt die Dreiecke des Kopfmodells über die Textur, so siehst du, wo ein Tattoo oder eine Narbe auf dem Kopf landet. Unter der Liste stehen Größe, Format und Mip-Stufen der Textur.
- **3D live:** Mit „3D live“ siehst du die Ebenen sofort im 3D-Kopf. Beim Schließen des Fensters oder Abhaken springt die Vorschau zurück auf das gespeicherte Gesicht.
- **Prüfung vor dem Schreiben:** „Anwenden“ meldet unsichtbare, komplett transparente oder außerhalb der Textur liegende Ebenen und schreibt nur in eine Kopie; das Original bleibt unverändert.
- **Sperrmaske im Sculpting (❄):** Mit ❄ schützt ein Klick einen Bereich, Umschalt+Klick gibt ihn frei, ❄✕ löscht alle Sperren. Gesperrte Bereiche (blau gestrichelt) bewegt kein Pinsel; die X-Symmetrie spiegelt die Sperre mit.
- **Blender starten (Blender ▶):** Neben dem Blender-Export startet der Knopf Blender. Er nimmt den gespeicherten Pfad oder eine Standard-Installation, sonst wählst du einmal die blender.exe. Es wird nur das Programm gestartet; dein Face wird dabei nicht verändert.
- **Schrift-Ebene (Aa):** Im Ebenen-Studio erzeugt der Knopf „Aa“ aus einem Text (Name, Spruch) eine Tattoo-Ebene. Position, Größe, Drehung und Deckkraft stellst du wie bei jeder PNG-Ebene ein.
- **Haut aus Foto (Face-Editor):** Der Knopf „Haut aus Foto …“ baut die Haut des geöffneten Faces aus einem Foto neu und schreibt sie in eine Kopie (neuer oder leerer Ordner). Kopfform, Frisur und Augen bleiben, das Original wird nicht verändert. Danach siehst du den Hautabstand zum Foto vorher und nachher.
- **Hautton ans Foto anpassen** / **Brauen abschwächen** (Standard an): Der Hautton wird nach dem Bau am Foto gemessen und angepasst, zu dunkle Brauen werden abgeschwächt.
- **Haut glätten** / **Augenringe ausgleichen** (Standard aus): für kontrastreiche Fotos; glättet Hautflecken und gleicht dunkle Augenringe aus.
- **Bart, Haar, Licht:** Den Vollbart des Frisurenspenders bekommt dein Face nur, wenn das Foto selbst einen zeigt; Oberlippen- und Kinnbart kommen aus dem Foto. Langes helles Haar wird nicht mehr dunkel gefärbt. Licht und Schatten des Fotos bleiben beim Hautausgleich erhalten.
- **Beste aus 8 Frisuren wählen (dauert länger):** Bei automatischer Frisur baut das Tool 8 Varianten (etwa 4 Minuten je Face) und behält die passendste.
- **Varianten vergleichen** – im Face-Editor: zeigt alle Varianten mit Hinweisen, was vom Foto abweicht. „Diese nehmen“ baut das Face mit dieser Frisur neu.

## 18. Neu in Version 0.71

- Automatisch: Haarsträhnen, die auf der Stirn des Basiskopfes gemalt sind, werden entfernt. Helles Blond wird aus dem hellen Haarteil gemessen.
- **Qualität prüfen** (Face Editor): zeigt, ob die Dateien vollständig sind, was vom Foto abweicht und was du tun kannst. Es bestätigt nicht das Aussehen im Spiel.
- Das Varianten-Fenster zeigt zuerst dein Foto zum Vergleich.

## 19. Neu in Version 0.72

- Frisurwahl: Spender mit herabhängenden Zöpfen oder Strähnen werden aussortiert, wenn dein Foto keine zeigt.

## 20. Neu in Version 0.73

- Die 3D-Ansicht ist mit Grafikkarte viel schneller und bleibt beim Drehen scharf. Ohne Grafikkarte arbeitet sie wie bisher.

## 21. Neu in Version 0.74

- Nach einem Update zeigt ein Fenster die Neuerungen (auf Englisch); erneut zu öffnen über die Hilfe (F1). Dort kopiert ein Knopf die Systeminfo für Fehlerberichte.

## 22. Neu in Version 0.75

- Auf der Seite „Export“ installiert nur noch der Knopf „Ins Spiel installieren“ ins Spiel: Er sichert Ersetztes, kann rückgängig machen und bietet an, die fehlende Zeile in die sider.ini einzutragen.
- Doppelte Knöpfe sind entfallen: Nutze die Seitenleiste, die Kopfzeile und F1.
- Nach Updates wird höchstens alle 12 Stunden gesucht; eine neue Version erscheint als Knopf unten rechts.
- In niedrigen Fenstern ist die Oberfläche dichter, damit weniger gescrollt werden muss.

## 23. Neu in Version 0.76

- Die Face-Pack-Verwaltung zeigt sofort den gespeicherten Stand und sucht viel schneller nach Änderungen. „Jetzt nach neuen Packs suchen“ prüft auf Wunsch neu.

## 24. Neu in Version 0.77

- Unter Einstellungen gibt es ein „Leistungsprofil“. „Automatisch“ richtet sich nach deinem PC; änderst du 3D-Darstellung oder Cache selbst, bleiben deine Werte. Fertige Faces sind in jedem Profil gleich.

## 25. Neu in Version 0.78

- Auf kleinen oder vergrößerten Bildschirmen passen Fenster und 3D-Werkzeuge jetzt auf den Bildschirm: Knöpfe rutschen in eine zweite Zeile, hohe Spalten lassen sich scrollen.

## 26. Neu in Version 0.79

- Die Statuszeile zeigt nach einer Aktion, ob sie fertig oder fehlgeschlagen ist, und wo gezählt wird auch Prozent. Beim Installieren ins Spiel gibt es einen Balken.

## 27. Neu in Version 0.80

- Dialoge und Werkzeugfenster öffnen sich dort, wo du sie zuletzt hattest; frei skalierbare behalten auch ihre Größe.

## 28. Neu in Version 0.81

- „1-Klick-Face“ (Startseite und Foto-Leiste): Fotos wählen und fertige Faces erhalten. Ins Spiel wird nichts installiert.
- Zu dunkle oder warmstichige Fotos und harte Schatten auf einer Gesichtshälfte werden vor der Farberkennung ausgeglichen; deine Fotodatei bleibt unverändert.

## 29. Neu in Version 0.82

- Im 3D Workspace gibt es den Reiter „Hair Studio“: Frisur aus deiner Face-Bibliothek wählen, Farbe, Lage und Größe einstellen, als Vorlage speichern und mit „In Kopie schreiben“ sichern. Ohne Grafikkarte dreht sich der Kopf jetzt deutlich flüssiger.

## 30. Neu in Version 0.83

- Mit dem FLAME-Haken wird ein Lächeln oder offener Mund im Foto teilweise aus der Kopfform herausgerechnet.

## 31. Neu in Version 0.84

- Spieler werden aus dem Dateinamen besser erkannt (Schreibweisen, Reihenfolge, Abkürzungen). Die Statusspalte zeigt unsichere oder mehrdeutige Treffer; per Doppelklick wählst du den Spieler, und Rappelz96 FaceandMore CreationTool merkt sich das. Mit „Eigene Frisur aus dem Facepack“ (Haare „automatisch“) wird die Frisur aus dem Gesicht dieses Spielers genommen, wenn sie nutzbar ist. Sie kann älter sein als dein Foto.

## 32. Neu in Version 0.85

- Gesamtes Team: Unterordner sind Teams. Eine Vorschau zeigt, was gebaut wird; du kannst Teams setzen, Fotos ausschließen und Spieler wählen. Die Gesichter landen in Ausgabe/Team/ID; vorhandene werden übersprungen. 3D Workspace: der Reiter „Kamera“ hat Regler und zeigt alle Tasten.
- **Mehrere Ordner:** Nach dem ersten Ordner fragt „Gesamtes Team“, ob noch einer dazukommen soll. Bei mehreren Ordnern ist ein Ordner ohne Unterordner selbst ein Team mit seinem Ordnernamen.
- **Mehrere Faces gleichzeitig:** Beim Bauen mehrerer Faces entstehen bis zu 4 gleichzeitig, wenn Arbeitsspeicher und Prozessor reichen. Nicht bei „Beste aus 8“, beim Energiesparen und in Projekten.
- Im Reiter „Kamera“: Licht frei drehen (Materialvorschau), das Foto in der Ecke zeigen oder in der Ansicht „Vorne“ halbtransparent über den Kopf legen.

## 33. Neu in Version 0.86

- Die Vorschau für das gesamte Team zeigt den Foto-Check jedes Fotos, und nach dem Bau erscheint ein Bericht (auch als Textdatei). Im Reiter „Kamera“ kannst du für eine Seitenansicht ein Seitenfoto wählen und mit vier Reglern ausrichten.

## 34. Neu in Version 0.87

- Liga-Ordner: Liga/Team/Foto. In der Vorschau kannst du ein Foto tauschen, im Bericht Fehlgeschlagene neu bauen. Im 3D Workspace zeigt „Vorher | Nachher“ beide Stände nebeneinander, und das Seitenfoto lässt sich mit der Maus ziehen.

## 35. Neu in Version 0.87.1

- Die Gründe des Foto-Checks erscheinen in deiner Sprache. Die Lichtliste zeigt „Eigenes Licht“, ein über „Anderes Foto“ gewähltes Bild wird beim Gesicht gemerkt, und die Tastenliste unterscheidet Drehung und Neigung.

## 36. Neu in Version 0.88

- **Design:** Graphit (Premium Dunkel).
- **3D Workspace:** Große Ansicht (F), Aufs Gesicht (G).
- **Foto-Werkzeuge:** Spiegeln, Gerade drehen, Zuschneiden (Rahmen ziehen), Helligkeit, Kontrast, Schärfe; Augen und Mund korrigieren. Gespeichert wird eine Kopie; das Original bleibt unverändert.
- **Pause:** Angehalten. „Fortsetzen“ baut das nächste Gesicht.
- **Minifaces prüfen:** Ohne Miniface; Gleiches Bild bei mehreren Spielern.
- **Gesichter vergleichen:** Wähle zwei bis vier Gesichter aus.
- **Assets:** Rechtsklick: Favorit. Kachel auf die Vorschau oder auf „Face Editor“ ziehen: verwenden.

## 37. Neu in Version 0.89

- **Hair Studio:** Neue Frisurenkategorien: Crew Cut, French Crop, Textured Crop, Mittelscheitel, Seitenscheitel, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Locken, Wellen.
- Zuordnen: Frisur anklicken und unter „Eigene Kategorie“ wählen. Die neuen Kategorien sind leer, bis du zuordnest; je Frisur eine. Sie wirken auch im Asset-Browser und bei „Haare tauschen“.
- Kurz, Mittellang und Lang werden neu nach der Haarlänge bestimmt, der Bart zählt nicht mit. Im Asset-Browser die Bibliothek einmal neu einlesen.
- „Buzz Cut“ findet wieder Frisuren, auch beim Bauen aus Fotos.
- **Haarstil-Bibliothek:** Kategorien links, Frisuren auf neutralem Kopf, Ansicht von vorn oder hinten, drei Größen. Ein Klick zeigt die Frisur an deinem Gesicht; geschrieben wird erst in eine Kopie.
- **Haare tauschen:** Bei manchen Köpfen mit langen Haaren bleibt nach einer Kurzhaarfrisur kein Lappen mehr im Nacken stehen.
- Viele Frisuren sind jetzt schon nach Stil vorsortiert (**Vorschlag**, nach Bildern geschätzt). Deine eigene Zuordnung hat immer Vorrang, auch „keine“.
- Kategorien ohne eine einzige Frisur werden nicht mehr angezeigt.
- Die Facepack-Prüfung im Hintergrund baut die Asset-Liste nur noch neu auf, wenn sich etwas geändert hat. Sie springt nicht mehr auf Seite 1.
- Das Einlesen der Bibliothek siehst du jetzt auch unten in der Fortschrittszeile des Hauptfensters, egal in welchem Bereich du bist.
- In einer Stil-Kategorie zeigt ein **?** unter dem Bild, dass die Zuordnung nur ein Vorschlag ist.
- **Haar-Editor** im Haar-Studio: Länge, Textur, Volumen, Vorne, Scheitel, Seiten/Nacken und Zusammengebunden wählen. Nur Kombinationen mit mindestens einer Frisur sind wählbar. Dazu „Zufallsfrisur“ und „Zurücksetzen“. Er wählt vorhandene Frisuren aus, er formt keine neuen.

## 38. Neu in Version 0.90

- **⚡ 1-Klick-Face** sitzt jetzt ganz oben in der linken Leiste, von jeder Seite erreichbar.
- **Face Editor:** Die Knopfleiste ist in „Fotos hinzufügen“ und „Foto bearbeiten“ zusammengefasst; die Seite passt wieder ins Fenster.
- Mit der Fenstergröße **Automatisch** startet das Programm maximiert.
- **Foto daneben** (3D Workspace): zeigt das Foto groß neben dem 3D-Kopf, zum Vergleichen beim Bearbeiten.
- **Falten / Alterung** (Hautton angleichen): Regler von 0 bis 100, das Ergebnis kommt in eine Kopie. „Auch als Relief“ ändert zusätzlich die Relief-Textur; bitte im Spiel prüfen.
- **Pipette** (Hautton angleichen): in ein Bild klicken und diese Hautfarbe als Vorbild nehmen.
- **Frisur spiegeln** (Haare tauschen): Scheitel und rasierte Seite wechseln die Seite.
- **Speicherverwaltung** (Einstellungen → Leistung): Platzverbrauch ansehen und Vorschaubilder löschen.
- **Face-Pack aus ZIP importieren …**
- **Bild aus der Zwischenablage einfügen (Strg+V)**
- **In Blender bearbeiten:** Blender öffnet sich mit Gesicht und Haar. Forme, was du willst, und speichere mit Strg+S. Dann bietet Rappelz96 FaceandMore CreationTool an, die Änderung zu übernehmen. Punkte nicht hinzufügen oder löschen.
- **In Blender bearbeiten:** Nicht übernommen – das Gesicht bleibt unverändert: Ein Objekt fehlt oder wurde umbenannt; Flächen oder Reihenfolge der Punkte wurden verändert. Das Face wurde inzwischen geändert. Bitte erneut in Blender öffnen.
- **+1:** Gleiche Frisur auch bei
- **Nicht als Frisur nutzbar:** Dieser Filter unter Assets zeigt diese Faces; beim Anklicken steht der Grund dabei.
- Manche Köpfe sind anders aufgebaut als die übrigen. Passt die Kopfhaut nicht, wird die Frisur nicht angeboten; der Filter nennt den Grund.
- **Frisurenbibliothek einbinden:** Die Dateien bleiben, wo sie sind; es wird nichts kopiert.
- **Stirnband entfernen:** Wählt das Programm die Frisur selbst, wird sie passend zum Foto gespiegelt und ohne Stirnband eingesetzt.
- **Nur Schnurrbart:** Beim Übernehmen des Bartes lassen sich Schnurrbart oder Kinn- und Wangenbart auch einzeln wählen (nur bei Bärten mit eigenen 3D-Teilen).
- **Vorlagen (mitgeliefert):** Mitgelieferte Vorlagen enthalten nur Zahlen, keine Frisur. Fehlt die Originalfrisur, wird die ähnlichste aus deinen Ordnern gewählt, oder keine, wenn nichts passt. Die erste Suche kann bei vielen Frisuren einige Minuten dauern.
- Augenteile, die im Haarmodell stecken, werden beim Tausch weggelassen. Die eigenen Augen des Faces bleiben dabei erhalten.
- **Vorher und Nachher nebeneinander:** In der Frisurenbibliothek blättern die Pfeiltasten durch die Frisuren.
- **Verlustfreies Speichern:** Beim Speichern einer Textur werden nur die geänderten 4×4-Blöcke neu berechnet; der Rest bleibt unverändert.
- Vor dem Speichern einer Textur zeigt das Programm Format, Auflösung, Dateigröße und den Anteil der geänderten Fläche.
- Im Textur-Studio zeigen die UV-Linien, wo die Modelle auf der Textur liegen, und wie viele Dreiecke außerhalb liegen.
- Das Ebenen-Studio merkt sich die Ebenen je Face und Textur und zeigt sie beim nächsten Öffnen wieder; das Facepack bleibt unverändert.
- **Scharfe Darstellung:** Gilt ab dem nächsten Start. Bei 125 oder 150 % Windows-Skalierung wird der Text scharf; Bilder wirken im Verhältnis kleiner.
- Laufen mehrere Aufgaben gleichzeitig, zeigt die Fußzeile jede einzeln; Anhalten gibt es beim Bauen der Gesichter.
- **Danach herunterfahren:** Häkchen neben „Anhalten“. Nach dem Bauen fährt der PC nach 60 Sekunden Bedenkzeit herunter; „Nicht herunterfahren“ bricht ab. Nach „Anhalten“ bleibt der PC an. Das Häkchen ist bei jedem Programmstart aus.
- **Vereinsordner:** Hat ein Face ein Team (Team-ID/Teamname eintragen, „Übernehmen“), wird es in `Ausgabe\<Teamname>` gebaut, sonst direkt in die Ausgabe. Bereits gebaute Faces werden nicht verschoben.
- **Bilder zum Team:** Nach „Gesamtes Team“ liegt im Ordner des Teams `Screenshots` mit einem Bild je Spieler und `squad_overview.png` mit allen Spielern (braucht „Ergebnis rendern“).
- **Frisurenwahl:** Kopfschutz und Haarbänder werden nicht mehr automatisch gewählt; Dreadlocks, Twists und Zöpfe nur, wenn nichts anderes passt oder der eigene Kopf des Spielers sie hat. Im Frisuren-Fenster kannst du jede Frisur selbst wählen.
- **Augen:** Beim Anpassen an das Foto bleiben beide Augen gleich weit von der Mitte, gleich hoch und gleich tief, damit die Figur im Spiel nicht schielt. Bereits gebaute Faces dafür neu erstellen.
- **Qualitätsbericht:** Unter „Export“ prüft „Qualitätsbericht“ die ausgewählten (sonst alle) Faces: Dateien, Texturen, Minifaces, Abweichungen vom Foto, Teams und Export-Ziel. Geändert wird nur, was du selbst anklickst.
- **Was soll im Teamordner bleiben?** Beim Start von „Ganzes Team“ wählst du, was außer den Spieler-Ordnern und „Screenshots“ im Teamordner bleibt. Gelöscht wird nur nach vollständig erfolgreichem Bau.
- Der „Qualitätsbericht“ prüft auch Meshes und Augäpfel, markiert Augen und Haare in 3D und kann die Augen mit Sicherung korrigieren. Vor dem Export werden Fehler erneut gezeigt.
- **Bart von zweitem Spender:** Im Fenster zum Neubauen trägst du bei „Bart von anderem Spender“ eine ID ein. Die Frisur bleibt, nur der Bart kommt von diesem Spender. („Bart per Bild wählen“) Schnurrbart · Kinnbart · Vollbart: „Ganzen Bestand durchsuchen“. „Passend zum Foto“ erkennt die Bartart auf dem Spielerfoto und zeigt passende Bärte zuerst. Darunter wählst du, ob der ganze Bart, nur der Schnurrbart oder nur Kinn und Wangen übernommen werden.
- **Bewertung:** Der „Qualitätsbericht“ zeigt für jedes Face mit Vergleichswerten, wie gut es zum Foto passt (0 bis 100, das schlechteste zuerst), und meldet fehlende oder überzählige Bärte. Für den Bart muss das Face mit „Ergebnis rendern“ neu gebaut sein. Die Zahl sagt nichts über das Aussehen im Spiel.
- **Automatisch verbessern:** Im Fenster zum Neubauen probiert das Tool andere Einstellungen für Bart, Haarfarbe und Licht aus und zeigt nur, was näher am Foto liegt. Dein Face ändert sich erst, wenn du „Diese nehmen“ anklickst. Für Bärte muss der Bestand einmal durchsucht sein („Bart per Bild wählen“).
- **Kader-Übersicht:** Unter „Export“ zeigt sie alle fertigen Faces eines Teams als Bilder mit Bewertung und Ampel, die schwächsten zuerst. Ein Klick öffnet den Editor. Grau heißt: Es gibt keine Vergleichswerte, das Face mit „Ergebnis rendern“ neu bauen.
- **Lücken-Finder:** CSV-Liste mit Name oder ID, dazu Team und auf Wunsch Stärke. Ohne ID sucht das Programm über den Namen in der Player.bin. Doppelklick öffnet die Bildersuche. Unter „Export“ siehst du je Team, wer noch kein Face hat, die Stärksten zuerst. Ein kopiertes Bild fügst du mit Strg+V direkt als Foto des markierten Spielers ein.
- **Facepack erstellen:** Die ZIP enthält die Spieldateien, Minifaces, ein Vorschaubild, die Spielerliste und eine Anleitung auf Deutsch und Englisch. Fotos sind nicht dabei.
- **Teams übernehmen:** Im „Lücken-Finder“ trägst du die Teams deiner Spielerliste im Programm ein. Neue Faces landen dann im richtigen Teamordner, vorher wird gefragt.
- **Mehrere Fotos, ein Face:** Über „Weitere Fotos …“ gibst du einem Spieler weitere Bilder. Bilder von vorn verbessern gemeinsam die Kopfform, gedrehte ergänzen Wange und Kiefer. Zwei bis vier Fotos von vorn mit ruhigem Gesicht genügen. Dateien wie „Max Müller 2.jpg“ werden automatisch zugeordnet. Achte selbst darauf, dass alle Bilder denselben Spieler zeigen: Das Programm erkennt das nicht sicher.
