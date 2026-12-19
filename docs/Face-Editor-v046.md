# FaceForge 0.46 – Nachbearbeitung

Öffne über die bestehende Spielerliste ein gebautes Face in der Nachbearbeitung.

## Ansicht und Änderungen

- **Vorschau**, **Nebeneinander** und **Trennlinie** wechseln die Darstellung. Links liegt der Ausgangsstand des gebauten Faces, rechts der bearbeitete Stand. Ziehe in der Trennansicht den Griff, um beide Fassungen an derselben Stelle zu vergleichen.
- **−**, **+** und das Mausrad verändern den Zoom. **Einpassen** richtet sich nach dem verfügbaren Platz. **100 %** zeigt einen Pixel des 512 × 512 Pixel großen Front-Renderings pro Canvas-Pixel. Ziehe das Bild zum Verschieben. Mit Fokus auf der Vorschau gehen auch die Pfeiltasten.
- Farb- und Formwerte erscheinen nach einer kurzen Verzögerung in der Vorschau. **Anwenden** aktualisiert die erzeugten Dateien und die Ergebnisvorschau. Der vorhandene Exportablauf greift danach auf die erzeugten Dateien zu.
- **Strg+Z** und **Strg+Y** greifen im jeweiligen Bearbeitungsfenster. Eine Mausbewegung am Regler und ein zusammenhängender Pinselzug sind jeweils ein Schritt. Die Historie gilt für das geöffnete Fenster. Ein Neubau hat einen eigenen Ausgangsstand.
- **Zurücksetzen** setzt die Farbwerte auf null. **Original wiederherstellen** setzt auch die Formwerte zurück und entfernt Haut- und Haarretusche. Übernimm den gewählten Zustand mit **Anwenden**. Änderungen der Bauoptionen wie Frisur und Donor laufen weiterhin über den vorhandenen Neubau.
- Die Retusche zeigt beim Malen eine unmittelbare Annäherung. Das Anwenden berechnet die Pinselzüge in den UV-Koordinaten der Texturen. Das Ergebnis ist anschließend in der Hauptvorschau sichtbar.

## Profile

**Speichern** legt die aktuellen Farb- und Formwerte unter einem neuen Namen ab. Über das Auswahlfeld stehen auf anderen Faces dieselben Profile zum Laden bereit. Geladene Werte werden in den aktuellen Entwurf übernommen. Profile lassen sich umbenennen und nach Bestätigung löschen.

Die Installationsdatei **Data/editor-profiles.json** enthält ein Objekt mit **version** (aktuell **1**) und **profiles**. Jeder Profilname verweist auf ein Objekt mit Reglerwerten. Fehlende Parameter erhalten null. Farb- und Formwerte sind auf ihre Reglerbereiche begrenzt. Die Datei enthält keine Fotos, Texturen, Pinselzüge, Donor-Pfade oder Spieler-IDs und kann als Ganzes zwischen Installationen übertragen werden.

## Module und Datenfluss

| Komponente | Zuständigkeit |
| --- | --- |
| FaceForge.pyw | Einstieg über die Spielerliste, bestehende Bau- und Frisurenoptionen, Regler, Dialoge, Theme-Farben, Sprachwahl und Hintergrundaufträge |
| faceforge/editor.py | Reglerbereiche, begrenzte Historie und versionierte Profilverwaltung |
| faceforge/editor_preview.py | Canvas, Bildvergleich, Ansichtsberechnung und synchroner Zoom und Bildausschnitt |
| tools/touchup.py | Absolute Farbwerte, Vorschau, Texturaufbereitung, gestuftes Anwenden und Rücknahme bei Dateisystemfehlern |
| faceforge/sliders.py und faceforge/phototex.py | Vorhandene Formverformung anhand von 3D-Landmarks |
| tools/retouch.py | UV-Zuordnung für Haut- und Haarpinsel, Retusche beim Anwenden |
| tools/photo2face.py | Bau, Ausgangsdateien und bestehendes Ergebnisblatt |
| faceforge/head.py und pesfmt | Texturierter Head-Render, native FPK- und FTEX-Dateien |

Der Vergleich verwendet die unretuschierten FPK- und FTEX-Ausgangsdaten des aktuellen Builds in **Output/_original/&lt;ID&gt;**. Bei älteren Faces ohne FPK-Sicherung dient der vorhandene Kopf als Ausgangspunkt für die erste Formbearbeitung. Das importierte Foto bleibt erhalten. Bildkorrekturen werden bei jedem Anwenden neu aus dem gesicherten Texturstand berechnet. FPK und FTEX werden in ihren bestehenden Formaten gespeichert. Für neutrale Einstellungen werden die Originaldateien kopiert. Die Anpassungen liegen weiterhin in **&lt;ID&gt;_info.json**.

Die Vorschau speichert das Vorher-Bild, das zuletzt passende Nachher-Bild und die zuletzt verwendete Geometrie im Arbeitsspeicher. Farbänderungen verwenden dieselbe Geometrie erneut. Anzeigeänderungen greifen auf die vorhandenen Bilder zu. Die Reglerhistorie speichert höchstens 64 Schritte. Der separate Pinsel verwendet bis zu 32 Schritte mit Pinselparametern.

## Tests

Im Projektordner mit der mitgelieferten Runtime oder der Projekt-venv ausführen.

```powershell
.\runtime\python.exe -m unittest discover -s tests -v
```

Die Tests prüfen Vergleich, Zoom, Verschiebung, Undo/Redo, alle sechs Hautkorrekturen, Legacy-Haarretusche, Profilverwaltung, Validierung, Rücknahme fehlerhafter Dateivorgänge, Wiederherstellung und Übersetzungsschlüssel. Für einen Ende-zu-Ende-Durchlauf wird ein bereits gebautes Face mit FPK, FTEX und den entsprechenden **_original**-Dateien benötigt.
