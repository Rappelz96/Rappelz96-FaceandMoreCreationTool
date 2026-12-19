# FaceForge 0.47 – Face-Projekte

## Ein Projekt beginnen und fortsetzen

1. Für ein bestehendes Face in **Fotos** dessen Zeile markieren. Für ein leeres Projekt die Zeile abwählen.
2. Unter **Projekte → Neu** Name, Beschreibung, Spieler, optionale Spieler-ID und Kategorie eintragen. Im ausgewählten Ablageordner entsteht ein Projektordner mit eigener ID.
3. Bei einem leeren Projekt das Frontfoto über **Fotos hinzufügen** wählen. Seitenfotos lassen sich über die bestehende Fotoliste zuordnen. Bauen, Nachbearbeiten und der native PES-Export verwenden weiterhin die vertrauten Bedienelemente.
4. Zum Fortsetzen das Projekt in der Liste auswählen und öffnen. FaceForge übernimmt die Projektzeile in **Fotos**. Über die Nachbearbeitung ist auch der gespeicherte Entwurf mit Farb- und Formwerten, Retusche, Zoom, Bildposition und Undo/Redo wieder verfügbar.

Die Projektsuche durchsucht Namen, Spieler und Kategorie. **Zuletzt bearbeitet** und **Neueste** sortieren die Liste. **Favoriten**, **Aktiv** und **Abgeschlossen** filtern nach den Projektdaten. **Aktionen → Projektdaten** ändert diese Angaben. **Löschen** verschiebt einen bestätigten Eintrag in **.trash** im Ablageordner. Der Projektordner kann weiterhin aus diesem Ordner zurückverschoben werden.

## Autosave, Versionen und Sicherungen

- Bei Änderungen zeigt der Projekt-Tab einen ausstehenden Speicherstand. FaceForge prüft standardmäßig alle 30 Sekunden, ob sich Dateien oder Parameter geändert haben. Das Intervall lässt sich unter **Autosave-Einstellungen** ändern. Unveränderte Stände erzeugen weder ein neues Manifest noch neue Dateikopien.
- Nach dem Start öffnet FaceForge das zuletzt verwendete Projekt mit dem letzten vollständig gespeicherten Stand. Beim normalen Schließen speichert FaceForge das offene Projekt. Änderungen seit dem letzten erfolgreichen Autosave können bei einem abrupten Abbruch fehlen.
- Der **Versionsverlauf** enthält benannte Stände und automatische Versionen. Bei weiteren Änderungen entsteht nach frühestens zehn Minuten eine weitere automatische Version. **Vergleichen** zeigt geänderte Dateien, Zustandsfelder und Reglerwerte.
- Vor Neubau, angewendeter Retusche, Projektmetadatenänderung, Fotoersatz, Migration und Wiederherstellung wird der vorhandene gespeicherte Stand gesichert. Manuelle Sicherungen stehen in der Versionsansicht bereit.
- Die Aufbewahrungsdauer für Sicherungen beträgt standardmäßig 30 Tage. Bei einem Speichervorgang mit Änderungen werden ältere Sicherungseinträge ausgeräumt. Von benannten Versionen, der aktuellen Fassung oder verbleibenden Sicherungen referenzierte Dateien bleiben verfügbar.
- Interne Sicherungen liegen im Projektordner und teilen sich geprüfte Datenblöcke. Für eine Kopie auf einem anderen Datenträger wird ein **.ffproject**-Archiv exportiert.

## Austausch und Integritätsprüfung

Ein **.ffproject**-Archiv umfasst aktuelles Manifest, Versionen, Sicherungen und referenzierte Dateien. Frontfoto, Seitenfotos, FPK, FTEX, Vorschauen, Minifaces sowie verfügbare verwendete Basis- und Haar-Donors werden mitgeführt. Die Angaben zum Bart sind Teil der Build-Parameter. Beim Öffnen werden die kopierten Fotos und Donors wieder mit den bestehenden FaceForge-Funktionen verknüpft. Die Anwendung und ihre installierten Laufzeit- und ML-Modelle müssen auf dem Zielrechner vorhanden sein.

Ein Import erhält eine neue Projekt-ID. FaceForge prüft die Archivpfade, die unterstützte Formatversion und die Prüfsummen, bevor das Projekt veröffentlicht wird. Fehlende, nicht mitgelieferte Donors können insbesondere einen erneuten Build einschränken. Der vorhandene Face-Stand bleibt bei einer solchen Warnung grundsätzlich verfügbar.

- **OK** zeigt eine vollständige Projektstruktur mit passenden Prüfsummen.
- **WARNING** zeigt eingeschränkt verfügbare Abhängigkeiten oder fehlende Ausgangsmodelle für die Formbearbeitung.
- **ERROR** zeigt ungültige Metadaten, fehlende Pflichtdateien, unlesbare Fotos oder beschädigte Dateiinhalte.

**Reparieren** übernimmt eine Datei aus dem Arbeitsordner nur dann, wenn ihr SHA-256-Wert exakt dem gespeicherten Wert entspricht. Wenn keine passende Datei vorhanden ist, lässt sich eine geprüfte ältere Version oder ein extern gesichertes Archiv verwenden.

## Aufbau und Kompatibilität

| Datei | Aufgabe |
| --- | --- |
| FaceForge.pyw | Projekt-Tab, bestehende Fotoliste und Build-Aufträge, Wiederaufnahme des Editorentwurfs und Exportereignisse |
| faceforge/projects.py | Versioniertes Manifest, Pfadvalidierung, Prozesssperre, Dateispeicher, Historie, Migration und Archive |
| faceforge/project_faces.py | Übernahme, Pfadzuordnung und Vorschau von Fotos, Face-Ordnern und Donors |
| faceforge/project_ui.py | Tk-Ansicht, Hintergrundoperationen, Suche, Filter und Autosave |
| faceforge/editor_preview.py und tools/touchup.py | Speichern der Vorschauposition und Ergebnisvorschau auch bei fehlendem ursprünglichen Donor |
| lang/*.json | Beschriftungen und Meldungen des Projektmanagers |
| tests/test_projects.py | Projektformat, Wiederherstellung, Archivsicherheit, Fehlerfälle und Kompatibilität |

**project.json** enthält die Formatversion **1**, Projekt-ID, Metadaten, Bearbeitungsentwurf und eine Zuordnung relativer Dateipfade zu SHA-256-Prüfsummen. **objects/** enthält die geprüften Dateiinhalte. **work/** ist der Arbeitsordner für die vorhandenen Editor- und Exportfunktionen. **version/** und **backup/** speichern die zugehörigen Manifeste. Dateiinhalte werden im Projekt pro SHA-256-Wert nur einmal abgelegt, unabhängig davon, wie viele Versionsstände sie referenzieren. Metadaten werden als vollständige JSON-Datei atomar ersetzt.

Vorhandene FaceForge-Ergebnisse werden aus der Fotoliste kopiert. Das bisherige Original und der alte Ausgabeordner bleiben erhalten. Das Format unterstützt außerdem einen optionalen Vorläufer mit **format 0** und denselben Kernfeldern ohne Statuskennzeichen. Bei der Migration wird sein Ausgangsmanifest gesichert und anschließend Format 1 geschrieben. Neuere unbekannte Formate werden abgewiesen.

## Tests

```powershell
.\runtime\python.exe -m unittest discover -s tests -v
```
