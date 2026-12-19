# Beta 3 – Architektur und Entwicklungsplan

Ausgang: fd73ef3 / v0.50.0b2. Separater Entwicklungsbranch.

- GUI: FaceForge.pyw (Tkinter), Editor als Toplevel, AssetBrowser als Notebook-Tab, PackDialog als Toplevel. Bestehende Navigation und Theme-Stile nutzen.
- Bibliothek: asset_catalog und face_packs indexieren native Face-Ordner; Metadaten/Cache liegen getrennt von Originalen. Import und Qualitätsprüfung laufen in Hintergrundthreads. Pack-Tabelle benötigt Suche, Sortierung, Statusfilter und zusammengefasste Diagnosen.
- Editor: History, ProfileStore, PreviewRenderer, HairCategoryGallery. Vorhandene Galerie ist paginiert; Suche und Kategorie bestehen. Sortierung und ein unkomplizierter 3D-Einstieg ergänzen.
- 3D: pesfmt liest FPK/FMDL/FTEX, Head liefert Meshes, UVs und Texturen; raster ist CPU-Dreiecks-Rasterizer. OBJ-Export und Positionsimport sind vorhanden. Keine garantierte OpenGL-/CUDA-Runtime; CPU-Viewer mit eigener Kamera und Hintergrundarbeit integrieren. Native Materialien werden für die Vorschau angenähert, Spielshader nicht vollständig emuliert.
- Native Verarbeitung: photo2face, retouch, touchup, hair, hairmatch, phototex, reshape. Diese Schreibpfade bleiben unangetastet. Qualitätsprüfung und Reparatur verwenden quality/repair/setupcheck.
- Blender: blender_export erzeugt native Arbeitskopien für externes PES-Addon. Rückimport muss Format und Ressourcen validieren und getrennte Kopie verwenden; keine Annahme über lokal installiertes Blender.
- Projekte: projects, project_ui, teams und delivery verwalten Arbeitskopien, Versionen und Archive. Update-Installer besitzt Manifest, Schutzregeln und Rollback.
- Laufzeit: portable Python 3.12, NumPy, Pillow, OpenCV, MediaPipe und ONNX Runtime. Keine neue Pflichtabhängigkeit. 27 JSON-Sprachressourcen, drei ttk-Themes.
- Build: bestehendes Windows-ZIP mit portablem Runtime-Bestand, Quell-ZIP und manifestbasiertem Update über update_installer; kanonische Git-Dateien verwenden.

Prioritäten: 1) Regression-Baseline, 2) read-only Renderer/Kamera/Diagnose + UI-Einstiege, 3) Pack-/Galerie-Verbesserungen und Cache-Sicherheit, 4) Kompatibilität, Sprachdateien, Tests, 5) reproduzierbare Release-Pakete. Risiken: große Meshes und langsamer CPU-Rasterizer (begrenzte Vorschauauflösung, einzelne Worker-Aufgabe), beschädigte/fehlende Texturen (lokalisierte Diagnose), UI-Thread-Sicherheit (Queue), geteilte Hair-/Beard-Texturen (keine unabhängige native Kombination erzwingen), bestehende Benutzerdateien (Viewer read-only), Fremdformate und Blender-Addon (klar begrenzte Unterstützung).

## Implementierter Stand (19.12.2026)

- model_viewer.py und workspace.py: native FPK/FMDL-Geometrie, orthografische Kamera, vier Modi, Texturansicht, Mesh-/Datei-/Materialinformationen. Die Oberfläche verwendet eine einzelne Worker-Aufgabe und bündelt zwischenzeitliche Kameraereignisse. Beim Ziehen ist die interne Auflösung auf 256 Pixel begrenzt, im Ruhezustand auf 512. Ausgabe wird an die Arbeitsfläche angepasst. Fehlerhafte Dateien werden als Fehler angezeigt.
- head.py und raster.py: neuer optionaler, vektorisierter CPU-Rasterizer. Bestehende Foto-/Geometriepfade behalten ihren bisherigen Rasterizer. Keine neue Abhängigkeit.
- FaceForge.pyw: Arbeitsfläche aus Editor, aktuellem Spender und Haar-/Bartgalerie erreichbar; temporäre Form-, Farb- und Retuschewerte können gerendert werden. Bestehendes Speichern bleibt der native Editor-Workflow.
- asset_browser.py und asset_catalog.py: 3D-Verknüpfung, synchronisierte Auswahl, einheitliche texturierte Vorschaubilder, atomare PNG-Schreibvorgänge und selektive Indexierung ohne redundantes Verzeichnislisting.
- pack_ui.py und face_packs.py: Pack-Suche, Statusfilter, alphabetische Liste, Zusammenfassung von Pack-Dubletten bei vollständigen Inhaltsdigests, verzögertes Einfügen von Face-Zeilen beim Öffnen, Fehlerkennzeichnung anhand vorhandener Diagnosen.
- blender_export.py: validierte Rückübernahme eines eigenständigen nativen PES-Ordners als getrennte, neue Arbeitskopie. Vorhandene Ziele werden abgewiesen. Export-Workflow bleibt erhalten.
- update_installer.py: neue Programmmodule sind im Manifest registriert. 27 Sprachdateien um 10 übersetzte Kamera-/Moduslabels erweitert.

## Prüfergebnisse

- Beta-2-Baseline: 61/61 Tests.
- Beta-3-Testsuite: 65 Tests, einschließlich Kamera, Sprachbestand, Moduswechsel und sechs pixelidentischer Differentialvergleiche des Rasterizers.
- Native Probe 1410: 9.931 gerenderte Vertices, 13.619 Dreiecke, zwei geladene Basistexuren; Ladezeit 0,091 s. Acht Kameraansichten, vier Modi, FPK und isoliert extrahiertes FMDL praktisch geprüft.
- Tk: Hauptprogramm, Pack-Filter, verzögerte Pack-Zeilen, 3D-Textur-Auswahl, Editor-Entwurf aus isolierter Kopie 104925; 81 Workspace-Kombinationen (27 Sprachen × 3 Themes).
- Blender-Arbeitskopie: nativer ZIP-Export, validierte getrennte Rückkopie, Zurückweisung existierender Ziele und bytegleiche Ursprungsdateien geprüft.
- CPU-Benchmark, Probe 1410, 45°/15°, zwei Alpha-Haarlagen, Median aus drei Durchläufen je Renderer:

| Auflösung | bisher | gebündelt | Ergebnis |
| --- | ---: | ---: | --- |
| 256² | 1,497 s | 0,323 s | pixelidentisch; 4,63× |
| 512² | 1,907 s | 1,000 s | pixelidentisch; 1,91× |

Die Messung betrifft diesen nativen Vorschaurender; die übrigen Programmfunktionen haben keinen belegten allgemeinen Geschwindigkeitsgewinn.

## Grenzen

- Der CPU-Viewer verwendet vereinfachte Beleuchtung und Basistexuren, keine vollständigen Spielshader. Materialvorschau nutzt veränderte Beleuchtung; keine Shaderbearbeitung oder native Materialzuweisung.
- FMDL ohne renderbare UV-/Normal-Geometrie und Fremdformate werden nicht erweitert; OBJ-Export bleibt verfügbar. Für separat extrahierte FMDL müssen passende FTEX im nativen Pfad oder neben der Datei verfügbar sein.
- Kamera und temporäre Vorschau verändern keine Modelldateien. Unabhängige native Haar-/Bart-Meshkombination, beliebige 3D-Positions-/Skalierungsänderungen und direkte Modellbearbeitung bleiben offen.
- Kein Blender-Programm oder PES-Spiel in dieser Prüfung gestartet. Der native Arbeitskopien-Rundlauf ersetzt keinen Blender- oder In-Game-Test.
- Kein vollständiger Leistungs-/Qualitätsscan der persönlichen Gesamtbibliothek. Die 81 GUI-Kombinationen belegen Start und Beschriftung des neuen Workspace; keine komplette sprachliche Prüfung aller älteren Texte.
- GPU-3D-Beschleunigung ist noch offen. Vorhandene OpenCL-/ONNX-Funktionen betreffen andere Arbeitsschritte.
- Installation: Windows-ZIP separat entpacken und Starter ausführen. Update: Beta-3-Update-ZIP im vorhandenen ZIP-Updater wählen (oder separaten aktuellen Starter verwenden). Vor Nutzung eigener Daten empfiehlt sich eine separate Beta-Installation. Beta 3 bleibt ein Entwicklungskandidat, bis die externen Spiel-/Blender-Prüfungen abgeschlossen sind.

### Ergänzende Performance- und Updateprüfung

- 96²-Thumbnail, Face 1410, vier Alpha-Haarlagen, Median aus drei Durchläufen: bisher 1,892 s, gebündelt 0,152 s (12,46×, pixelidentisch). Der neue Rasterizer wird daher auch für Spender-Thumbnails und die 2D-Editorvorschau verwendet.
- Isoliertes Direktupgrade mit dem unveränderten Beta-2-Installer und Rollback erfolgreich. Testdaten in Einstellungen, Faces und Projekten bytegleich. Die drei neuen Programmdateien wurden bei Rollback entfernt.
- Windows-Build enthält die etablierte portable Python-Laufzeit. Quell- und Update-Dateien werden aus kanonischen Git-Blobs erstellt; ZIP-CRC und Manifest-SHA-256 werden geprüft. Separater Starter mit vorhandenem Build-Skript kompiliert.
- Portable Windows-Ausgabe entpackt und Tk-Anwendungsstart mit gebündeltem Python geprüft.
