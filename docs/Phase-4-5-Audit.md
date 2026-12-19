# Bestandsaufnahme und Umsetzungsplan / Repository audit

Basis: v0.49.2 (ce97957), 140 versionierte Dateien; 46 bestehende Tests erfolgreich. Das Repository enthält keine Spiel-Faces oder Modelle (nur Platzhalter). Persönliche Bibliotheken sind unabhängig von der Quellverwaltung und werden nur lesend geprüft. Die Desktop-Bibliothek enthält unter anderem PechoPatch und smokepatch.

| Bereich | Bestand und Befund |
|---|---|
| Architektur, GUI | FaceForge.pyw orchestriert Tkinter, Worker-Prozesse und drei Themes. 27 Sprachdateien, getrennte Fachmodule. |
| Face Import/Export | setupcheck, project_faces, delivery, exports, blender_export und pesfmt lesen bzw. schreiben native Strukturen; bestehende Tests decken Projekt- und Teamarchive ab. |
| Haar/Bart/Glatze | hair, hairmatch, scalp und hair_gallery implementieren Spendersuche, Haarfarben, UV-Kompatibilität, Bartanteil, Bartentfernung und Glatze. asset_catalog bietet Filter und Favoriten, aber keine eigenständige Bartfarbe oder Pack-Auswahl. |
| Texturen/Minifaces | pesfmt liest FPK/FMDL/FTEX; setupcheck validiert lokale referenzierte FTEX. Es fehlt ein kombinierter Bericht für DDS, Miniface und Proportionen. |
| Foto/FLAME | photocheck, landmarks, flame_prior, phototex und reshape prüfen Fotos und passen Geometrie an. Modelle werden separat bereitgestellt. |
| Blender/Spiel | Native Exportpfade und Workspace vorhanden; historisch geprüfter Blender-Roundtrip laut Übergabe. Sichtbarer Spieltest in dieser Sitzung ausstehend. |
| Profile/Projekte | editor, projects, project_ui, teams und project_faces verwalten Regler, Profile, Autosave, Backups und portable Archive. |
| Updates | Manifest v1 mit SHA-256, Pfadvalidierung, Transaktionsjournal, Rollback und kleinen Sicherungen. prepare prüft das Paket, zeigt aber keinen Dateivergleich; apply ersetzt auch unveränderte Dateien. |
| Pack-Bestand | Asset-Scan prüft direkte Kindordner konfigurierter Roots; Cache nach Metadaten, ID-Dubletten. Keine persistente Benutzerauswahl, verschachtelte Pack-Erkennung oder Inhaltsdubletten. |

## Umsetzung

1. Bestehende Asset- und Haarfunktionen erweitern, ohne Originaldaten zu bearbeiten.
2. Qualitätsbericht aus PES-Dateiprüfung, Haarmerkmalen und optionaler Bildanalyse erstellen.
3. Pack-Erkennung und ausgewählten Import über den Asset-Cache integrieren; Einstellungen dauerhaft speichern.
4. SHA-256-Dateivergleich, Dry-Run und selektive Sicherung/Installation in den vorhandenen Installer aufnehmen.
5. GUI über vorhandene Tabs, Einstellungen und Übersetzungsschlüssel integrieren; automatisierte Regressionstests ausführen.

Die Bestandsaufnahme belegt Quellstruktur und Testabdeckung. Einzelne persönliche Dateien, sämtliche Varianten aller Spiel-Packs und In-Game-Darstellung bedürfen gesonderter praktischer Prüfung.

## UI- und Performance-Fortsetzung

Vor dem Redesign: Tkinter/ttk mit `clam`-Stilen in `App.style`, globale Designfarben, Dialoge als Toplevel, vorhandene synchronisierte Canvas-Vorschau. CPU-Rasterizer, NumPy/Pillow, OpenCV, MediaPipe und ONNX-Runtime. Die RTX 4070 Laptop GPU wird von OpenCV-OpenCL erkannt; die installierte ONNX-Runtime bietet CPU und Azure. Keine zusätzliche GPU-Bibliothek nötig. GitHub-Releases werden mit separatem Windows-, Source- und Update-ZIP sowie Starter gebaut. Umsetzung: gemeinsame UI-Stile, vorhandene Dialoge modernisieren, bestehende Preview-Komposition erhalten, OpenCL nur bei geeignetem Bildfilter und CPU-Fallback, vereinte Leistungseinstellungen, selektive Datei-Updates, isolierte Tests und anschließende Build-/Release-Prüfung. Das zusätzliche Ressourcen-Diagramm wird nur bei aktivem Monitor gezeichnet, RAM-Limit auf 16 GB erhöht.
