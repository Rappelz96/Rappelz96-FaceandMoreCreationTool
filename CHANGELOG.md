# v0.50.0b1 – Hair, Quality, Packs & Performance

## Deutsch

- Erweiterte Haar- und Bartansicht mit Farbvergleich, Farbpresets, separater Bartfarbe für geeignete Texturen und Qualitätsbericht.
- Selektives Einlesen von Packs und einzelnen Faces, automatische Erkennung, Inhaltsdubletten und dauerhaft gespeicherte Auswahl.
- Sichere Ergänzung fehlender FTEX aus einem eindeutig passenden Original-FPK nach Bestätigung.
- Datei-Dry-Run, SHA-256-Abgleich, selektive Sicherung und Installation; optionale Manifest-Downloads.
- Modernisierte Tk-Oberfläche, drei Themes, größere Editor-Vorschau, 27 Sprachressourcen.
- CPU/GPU/Automatik, vorhandenes OpenCL, CPU-Fallback, CPU-Parallelität, Cache-Limit, RAM-Arbeitsbudget bis 16 GB und optionales CPU/GPU/RAM-Verlaufsdiagramm.

## English

- Advanced hair and beard browsing, colour comparison and presets, independently referenced beard textures, quality reports and safe missing-texture repair.
- Selective face-pack indexing, content duplicate checks, automatic recognition and persistent preferences.
- File dry-run, SHA-256 comparison, selective backup and installation with optional manifest downloads.
- Refreshed Tk design, all three themes, larger editor preview and 27 language resources.
- Automatic/CPU/GPU processing, OpenCL and CPU fallback, CPU parallelism, preview cache budget, 16 GB RAM option and optional CPU/GPU/RAM chart.

# v0.49.2

- Update backups now cover only replaced program files and the settings file needed for rollback. Personal libraries, projects, models and output folders remain in place.
- Update-Sicherungen enthalten nur ersetzte Programmdateien und die Einstellungsdatei für die Rücknahme.

# v0.49.1

## Deutsch

- Radierer und Tupfer im Face-Editor funktionieren wieder. Der separat gestartete Vorschauprozess lädt das Retuschemodul auch im isolierten Python-Modus.

## English

- Restored the Eraser and Dab tools in the Face Editor. The separate preview process now loads the retouch module in isolated Python mode.

# v0.49

- Import and export multiple FaceForge projects as a named team archive, keeping their assets and saved project history.

- New Face & Hair Asset Browser for configured native PES libraries, with search, filters, previews, validation, favourites, categories and recently used assets.
- Apply an exact asset folder as base face or a compatible hair donor through the existing build controls.

- Complete portable Windows and source archives, separate in-place update and SHA-256 checksums.
- German and English translation resources included alongside the other 25 languages.

# v0.48

- ZIP-Updates direkt aus den Einstellungen installieren. Die Windows-Dateiauswahl öffnet den konfigurierten Windows-Download-Ordner.
- Stabile GitHub-Releases können passende Update-ZIPs herunterladen und durch dieselbe Prüfung und Installation führen.
- Versioniertes Updateformat mit SHA-256, strikter Dateiliste und direkten Versionssprüngen ab 0.44 beta.
- Verifiziertes Backup für Programmdateien und Benutzerdaten, Fortschrittsanzeige, Update-Verlauf, Wiederherstellung und Neustart.
- Die Windows-Startdatei kann nach einem unterbrochenen Dateiaustausch die vorherige Installation wiederherstellen.
- Neue Update-Oberfläche in 27 Sprachen und den drei vorhandenen Themes.

# v0.47

- Neuer Projekt-Tab mit Vorschau, Suche, Sortierung, Filtern und Projektmetadaten.
- Face-Projekte übernehmen Fotos, FPK- und FTEX-Dateien, verwendete Donors, Regler, Retusche, Zoom, Bildposition und Editorhistorie.
- Einstellbares Autosave ohne erneute Schreibvorgänge für unveränderte Stände und Wiederaufnahme des zuletzt geöffneten Projekts.
- Benannte Versionen, automatische Versionsstände, Backups, Vergleich und Wiederherstellung mit Sicherung des aktuellen Stands.
- Portables Projektarchiv (.ffproject), formatgeprüfter Import mit eigener ID sowie Integritätsprüfung und Reparatur anhand verifizierbarer Arbeitsdateien.
- Projektverwaltung in allen 27 Sprachen und den vorhandenen drei Themes. Tests für Projektformat, Autosave, Dateizugriffe, Versionen und Editor-Regressionen.

# v0.46

- Vorher/Nachher nebeneinander oder mit beweglicher Trennlinie. Die Ansichten teilen Zoom, Position und Renderausschnitt.
- Einpassen, 100 % sowie Zoom per Mausrad oder Schaltfläche. Die Vorschau verwendet für Ansichtsänderungen vorhandene Renderbilder.
- Undo/Redo mit Strg+Z und Strg+Y für Farb- und Formregler und für Retusche. Reglerbewegungen per Maus zählen jeweils als eine Änderung.
- Hautkontrast, Sättigung, Farbton und Schärfe ergänzen die vorhandene Helligkeit und Farbtemperatur. Farbwerte und Originalzustand sind separat rücksetzbar.
- Bearbeitungsprofile für Farb- und Formwerte mit versionierter JSON-Datei, Namensverwaltung und Validierung.
- Farb-, Form- und Retuschewerte werden beim Anwenden auf Basis der gesicherten Originaldateien verarbeitet. Unveränderte FTEX- und FPK-Dateien werden bytegenau übernommen.
- Nachbearbeitung in allen 27 Sprachen und den drei vorhandenen Themes. Automatisierte Tests für Vorschau, Dateispeicherung, Profile, Eingabeprüfung und bestehende Retusche.

# v0.45.1

- Die automatische Frisurensuche berücksichtigt nur Spender aus den aktuell eingestellten Face-Ordnern. Alte Cache-Pfade blockieren den Build nicht mehr.

# v0.45

- Vorschau für Form- und Farbregler in der Nachbearbeitung, mit kurzer Verzögerung während des Ziehens.
- Anwenden speichert Form und Farbwerte. Frisurwechsel und Glatze bauen das Gesicht mit der gewählten Einstellung neu und übernehmen die Reglerwerte.
- Vorhandene Ergebnisbilder und Frisurenkacheln bleiben sichtbar. Fehlende Frisurenkacheln können in der Nachbearbeitung erzeugt werden.
- Kleine Bilder und DDS-Minifaces werden beim Import verbessert. Der Team-Import wartet auf die Aufbereitung.
- Neue Installationen verwenden Data, Faces und Output. Downloads nimmt das Update-Archiv auf.
- Update-ZIP zum Überkopieren. update.bat sichert ersetzte Dateien und entfernt das installierte Archiv aus Downloads.
- Verbesserter Textkontrast im hellen Design.
