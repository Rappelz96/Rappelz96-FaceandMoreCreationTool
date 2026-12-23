# Technischer Bericht zu 0.84.0 (Stand 2026-12-23)

Gezielt gelesen: 3D Workspace, Batch, Team-Ordner, Export, Spielererkennung, Bildprüfung (Überblick).
Nicht Zeile für Zeile geprüft: übrige Module. Die Bewertung dort stützt sich auf Aufbau und vorhandene Tests (424 OK).

## 1./2. Zustand und vorhandene Funktionen
Python/Tkinter, Windows, keine Datenbank (JSON-Dateien), eigener CPU-Rasterizer plus optionale GPU-Ansicht.

| Bereich aus dem Auftrag | Stand in 0.84.0 |
|---|---|
| Namen, IDs, Aliasse, gemerkte Korrekturen | vollständig (0.84.0); Vereine/Nationalteams fließen nicht ein |
| Visuelle Personen-Erkennung | fehlt; Ähnlichkeit gibt es nur für Spenderkopf und Frisur |
| Frisuren | teilweise: Farbe, Länge, Höhe, Breite, Bart, Buzz, Zopf, Undercut |
| Facepacks | vorhanden: Erkennung, Suche, Duplikate, Vollständigkeitsprüfung, Auswahl |
| Bildqualität (grün/gelb/rot) | vorhanden (photocheck.py) |
| Team je Gesicht, Team-Export, Exportprüfung | vorhanden |
| Team-Batch | teilweise (ein Verein für den ganzen Ordner) |
| 3D-Ansicht | Maus, Ansichtsknöpfe, Strg+Z/Y, Esc; keine Kameratasten, keine Kamerawerte |
| Backups, Undo, Updates | vorhanden |

## 3. Fehler und Schwachstellen
1. Der beim Batch eingegebene Verein wird nicht als Team gespeichert; "ein Ordner je Team" beim Export kennt ihn nicht.
2. Der Batch fragt fest auf Englisch und nur nach einem Verein für alle Fotos.
3. Neue eigene IDs (900000+) prüfen Team-Unterordner der Ausgabe nicht: zwei Läufe können dieselbe ID vergeben.
4. 0.84.0: Nach "Sitzung wiederherstellen" oder Ziehen von Dateien bleiben die Suchtabellen (ca. 60 MB) im Speicher;
   die Korrektur-Datei wird je Foto neu gelesen.
5. Ein Batch baut vorhandene Gesichter erneut und überschreibt die Ausgabe ohne Vorschau.

## 4. Performance
Spielersuche 2 ms je Foto (0.84.0 gemessen). Die Bauzeit (ca. 40 s je Gesicht) liegt in Kopfform und Rendern;
dafür wird nichts geändert. Gewinn ist beim Batch durch Überspringen vorhandener Gesichter möglich.

## 5. Team-Batch (Vorschlag)
Unterordner = Verein. Vorschau mit Team, Zustand (bereit / ungeklärt / doppelt / schon vorhanden), Team ändern,
Ausschließen, Start. Gebaut wird nach `Ausgabe/<Team>/<ID>`; das Team wird gespeichert, damit der Export es kennt.
Vereine kommen aus Ordnernamen oder Eingabe: Player.bin enthält keine Vereine.

## 6./7. 3D Workspace, Tasten und Regler
Ein Reiter "Kamera" im vorhandenen Bereich rechts (kein zusätzlicher Platz): Regler mit Zahlenfeld für Drehung,
Neigung, Zoom, Verschiebung; darunter die Liste aller Tasten und Mausaktionen. Liste und Tastenbelegung stammen
aus derselben Tabelle. Tasten wirken nur, wenn die 3D-Ansicht angeklickt ist (kein Konflikt mit Eingabefeldern).

## 8./9. Maßnahmen und Aufwand (Claude, grob)
| Prio | Maßnahme | Aufwand |
|---|---|---|
| 1 | Fehler 3 und 4 beheben | 5 min |
| 2 | Team-Batch mit Vorschau (Fehler 1, 2, 5) | 15 min |
| 3 | Kamera-Reiter mit Tasten | 10 min |
| - | Texte in 27 Sprachen, Tutorial, Tests | 15 min |

## Nicht umgesetzt, mit Grund
- Gesichtserkennung zur Identifizierung: braucht ein großes Zusatzmodell (RAM, Lizenz, biometrische Daten);
  die Zuordnung über Namen plus Nachfrage deckt den Zweck ab.
- Vereine/Nationalteams aus Spieldateien: Format nicht untersucht; keine Formate erfinden.
- Fade, Locken, Scheitel, Alter der Frisur: aus den Daten nicht verlässlich erkennbar.
- Schatten-/Materialregler: der Renderer hat diese Größen nicht. Nachtrag: die Lichtrichtung ist frei setzbar und wurde in 0.85.0 eingebaut.
- Eigene Tastenbelegung und Kamera-Presets: wenige Tasten, acht feste Ansichten reichen; später möglich.
- Oberfläche neu gestalten, Plugins, Fehlerberichte per Netz: kein nachgewiesener Bedarf.
