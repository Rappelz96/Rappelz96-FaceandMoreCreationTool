# FaceForge Player Creation Studio – Bestandsaufnahme und Entwicklungsfahrplan

Ausgangsstand: v0.50.0b3, Commit `1e677d771cd173c7bb15c12785966099a036555a`. Entwicklungszweig: `feature/faceforge-050b4`. Die folgenden Schritte bauen auf dem vorhandenen Python-/Tkinter-Programm auf.

## Architektur und Abhängigkeiten

| Schicht | Vorhandene Implementierung |
| --- | --- |
| Desktop-Oberfläche | `FaceForge.pyw` (Hauptfenster, Editor, Stapelaufträge), `ui_style.py` (Original, Dark, Light), 27 JSON-Sprachdateien unter `lang/` |
| Native Formate | `pesfmt/fpk.py`, `fmdl.py`, `vertex.py`, `ftex.py`, `face.py` und `obj.py` lesen und schreiben native Dateien bzw. OBJ-Positionsdaten. Unbekannte FMDL-Felder werden erhalten. |
| 3D-Vorschau | `head.py` liefert renderbare Meshes, Normale, UV0, Materialien und Basistexturnamen. `raster.py` rastert Dreiecke mit Tiefentest und Baryzentrik. `model_viewer.py` und `workspace.py` stellen die interaktive Kamera und Diagnose bereit. |
| Face-Erstellung | `tools/photo2face.py`, `imageprep.py`, `landmarks.py`, `phototex.py`, `reshape.py`, `sidephoto.py` und `depth.py` decken Fotoaufbereitung, Landmarks, proportionale Geometrie, Seitenansichten und Texturprojektion ab. |
| Editor | `tools/touchup.py`, `tools/retouch.py`, `sliders.py`, `editor.py`, `editor_preview.py` liefern Formregler, Farbkorrektur, Retusche, Verlauf, Profile und Spendergalerie. |
| Bibliotheken | `asset_catalog.py`, `asset_browser.py`, `hair.py`, `hairmatch.py`, `face_packs.py`, `pack_ui.py` verwalten native Faces, Spender, Vorschauen, Pack-Index und aktive Quellen. |
| Persistenz | `projects.py`, `project_faces.py`, `project_ui.py`, `teams.py` verwalten Projekte, Arbeitskopien, Versionen, Archive und Projektteams. |
| Identität und Export | `players.py` liest Namen und IDs eines PES-2021-Player.bin mit 312-Byte-Datensätzen. `exports.py` erstellt Minifaces. `delivery.py` exportiert native Faces oder ZIP-Pakete. `blender_export.py` erzeugt externe native Arbeitskopien. |
| Validierung | `quality.py`, `repair.py`, `setupcheck.py`, `job_errors.py` analysieren Faces, Texturen, Abhängigkeiten und Fehler; ausgewählte Reparaturen werden protokolliert. |
| Laufzeit und Updates | `performance.py`, `performance_ui.py`, `updates.py`, `update_installer.py`, `update_ui.py`, `tools/UpdateBootstrap.cs` verwalten CPU-/GPU-Auswahl, Ressourcen und selektive Updates mit Rollback. |

Die portable Windows-Laufzeit verwendet Python 3.12 (Tkinter/ttk und Standardbibliothek). `requirements.txt` spezifiziert MediaPipe 1.4.0, NumPy 2.3.5, Pillow 12.3.0, OpenCV-contrib 5.1.0.95, ONNX Runtime 1.32.0 und packaging ≥24.0,<27. Der native 3D-Pfad nutzt NumPy und Pillow. OpenCV-OpenCL und ONNX-Provider sind optionale Beschleunigungspfade für andere Prozesse. Der erste Entwicklungsschritt benötigt keine zusätzliche Bibliothek.

## Funktionsinventar und technische Machbarkeit

| Bereich | Bereits verfügbar | Weiterer Bedarf und Voraussetzungen |
| --- | --- | --- |
| A Face Creator | Lokale Formregler, Vorschau, Retusche, Undo/Redo, Profile | Direkte 3D-Interaktion benötigt sichtbare Oberflächenpunkte, Abbildung in Modellkoordinaten, sichere Deformationsfelder und Weitergabe in den bestehenden Verlauf. FMDL-Bone-/Normalsynchronisierung und Grenzwerte testen. |
| B Photo-to-Face | Landmarks, Fotoausrichtung, Projektion, Geometrie, Seitenfotokorrektur und manuelle Formkorrektur | Mehransichtenqualität messen, Referenz-UI verbessern, Quick-/Pro-Modi als nachvollziehbare Prozessvorgaben. Einzelbildtiefe bleibt Schätzung. |
| C Hair & Beard | Galerien, Spenderwechsel, Filter, Farbkorrekturen, Bartentfernung und Haartransplantation | Unabhängige native Mesh-Kombination braucht Material-/Texturauflösung, Bone-/Gruppenzuordnung und Prüfung der exportierten FMDL. Live-Transformationen zuerst auf isolierten Arbeitskopien. |
| D Skin & Texture | FTEX/DDS, Farbkorrektur, PNG-/Fotoimport und Retusche | UV-Editor, Texturebenen, Overlay-Positionierung, Auflösungs- und Alpha-Prüfung. Native Texturzuweisung erst nach Prüfung der Material-Slots. |
| E Body | FMDL-Parser als Basis | Reale Körpermodelle und Spielparameter identifizieren. Experimentelle Geometriebearbeitung ist möglich, Körper-/Kaderdatenfelder und Kompatibilität sind ungeprüft. |
| F Tattoos & Accessories | Texturprojektion und Retusche als Grundlage | Ebenenbasierte PNG-Overlays auf geprüften UV-Koordinaten; arm-/halsbezogene Texturen sowie Accessoire-Meshes benötigen reale Format- und Materialbeispiele. |
| G Player Appearance | Face-Editor-Profile und Projektzustand | Zentrale versionierte FaceForge-Appearance-Profile. Native Erscheinungsdatensätze erst nach Verifizierung einzelner Felder je Spiel. |
| H Miniface | Generierung aus Foto, DDS-Ausgabe, ID-Zuordnung | Eigenständige Editoroberfläche, transparente Render-Porträts, konfigurierbare Bildgrößen und Stapelprozess. Spielmaße anhand realer Dateien prüfen. |
| I Database & IDs | Player.bin-Namen/IDs, Spieler-ID-Zuordnung und Projektteams | Konfliktanalyse, CSV-Import/Export, Datenbank-Arbeitskopie, getrennte Spielschema-Adapter. Der 312-Byte-Parser ist kein universeller Football-Life-2027-Parser. |
| J Export Center | Native Face-Ordner, Layouts, ZIP-Export, Miniface, Blender-Arbeitskopie | Je Spiel validierte Pfad-/Sider-Profile, transaktionaler vollständiger Export, Konfliktprüfung, separates Installationsziel und Bericht. Reale Installationen als Prüfgrundlage. |
| 3D Workspace | Native CPU-Geometrie, Kamera, vier Modi, Texturen, Statistiken | Mesh-Auswahl/Isolation, UV0, Licht und PNG als erster Schritt. Danach A/B, Overlay, Skelett/Weights, GPU-Backend mit CPU-Fallback und gemessener Vergleichsqualität. Spielshader und Schatten erfordern weitere Materialdaten. |
| Asset Library | Faces, Hair, Beards, Favoriten, Suche und Vorschauen | Typisierte zusätzliche Asset-Kategorien, gemeinsame Metadaten, Tags, Abhängigkeiten und sichere Herkunftsverweise. Originale indexieren. |
| Face Packs | Import, Aktivierung, Duplikate, Fehlerstatus und Suche | ID-Konflikte, Pack-Differenzen, Merge-Vorbereitung und expliziter transaktionaler Merge in ein neues Ziel. |
| Validation Center | Face-/Fotoanalyse, FPK/FMDL-/FTEX-Diagnose, bestätigte Reparatur | Gemeinsames Berichtsschema für Mesh, Material, IDs, Pack, Export und Spielprofil; gezielte Tests mit beschädigten Dateien. |
| Player Composer | Projekte, Profile und Face-/Hair-Spender | Komponentenreferenzen und Projektmigration, gemeinsame Vorschau, sichere Exportvalidierung. Body, Tattoo, Accessoire und unabhängige Haar-/Bart-Geometrie benötigen ihre jeweiligen geprüften Module. |

## Reihenfolge und Plan nach Dateien

1. **Native Face- und Hair-Bearbeitung.** `model_viewer.py`, `workspace.py`, `head.py`, `raster.py`: Mesh-Hierarchie, UV0, Licht, PNG, A/B und Overlay. Danach Skelett-/Weight-Lesen in `pesfmt/fmdl.py` und GPU-Prototyp mit Vergleich gegen `raster.py`. `sliders.py`, `reshape.py`, `tools/touchup.py`, `FaceForge.pyw`, `editor.py`: direkte geometrische Bearbeitung an bestehende Vorschau, Verlauf und Speicherlogik koppeln. `hair.py`, `hairmatch.py`, `editor_preview.py`: unabhängige Spendertransformation erst nach Material- und Bone-Validierung; sichere Arbeitskopie und Rückgängig-Funktion. `projects.py`: versionierte Appearance-Profile und migrationsfähige Persistenz.
2. **Photo & Texture.** `landmarks.py`, `sidephoto.py`, `reshape.py`, `phototex.py`, `tools/photo2face.py`: sichtbare Referenzansichten, gemessene Multi-View-Korrektur, Quick-/Pro-Vorgaben und bestehende manuelle Nachbearbeitung. `pesfmt/ftex.py`, `head.py`, `tools/touchup.py`, `faceforge/exports.py`: Texturebenen, UV-basierte Vorschau, Formate und Miniface-Editor. UI in vorhandene Tk-Navigation integrieren. Transparenz und DDS-Prüfung durch Roundtrips absichern.
3. **Vollständige Spielerkomposition.** Reale Body-/Tattoo-/Accessory-Dateien anhand `pesfmt/fmdl.py`, `pesfmt/ftex.py`, `quality.py` untersuchen. Für bestätigte Formate Komponentenmodelle und UV-Overlays ergänzen. `projects.py`, `project_faces.py`, `model_viewer.py` um versionierte Komponentenreferenzen und gemeinsame Vorschau erweitern. Änderungen der Geometrie und Materialzuordnung ausschließlich auf Arbeitskopien anwenden.
4. **Datenbank und Bibliotheken.** `players.py`: separaten PES-2021-Adapter aus bestehendem Parser ableiten; CSV-Workflow, eindeutige IDs, Konflikte und Export auf Arbeitskopien. Football-Life-2027-Adapter nach Formatprüfung. `asset_catalog.py`, `asset_browser.py`, `face_packs.py`, `pack_ui.py`: zusätzliche Typen, Tagging, Packvergleich, ID-Konfliktanalyse und trockene Merge-Vorschau. `quality.py`, `repair.py`: Validierungsberichte und bestätigte Reparaturen ausbauen. Große Scans inkrementell ausführen.
5. **Spielintegration.** `delivery.py`, `exports.py`, `setupcheck.py`, `quality.py`, `FaceForge.pyw`: zwei getrennte Spielprofile, mit nachgewiesenen Pfaden, Datenbankgrößen, exportierten FTEX/FPK/FMDL, Sider-LiveCPK und getrennten Installationszielen. Installation und Wiederherstellung transaktional testen. Praktische Tests in beiden Spielen und Blender. `update_installer.py` bei neuen Programmmodulen registrieren. Die bestehenden 27 Sprachdateien, drei Themes, Manifest- und Upgrade-Regressionstests in jedem Entwicklungsabschnitt pflegen.

## Erster implementierter Entwicklungsschritt

`model_viewer.py`: isoliert ein einzelnes renderbares Mesh bei unveränderter Szenenkamera und unveränderten Modelldaten. UV0-Dreieckskanten werden innerhalb des Basistexturbilds dargestellt. UV0 bleibt auch ohne Textur sichtbar. Für Material Preview stehen vier Lichtpositionen zur Verfügung. Die Isolation einzelner Alpha-Haarteile verwendet vorhandenen Alpha-Test; vollständige Spielshader und exakte Alpha-Sortierung einzelner Haarflächen sind weiter offen.

`workspace.py`: separate scrollbare Mesh- und Texturlisten, Auswahl mit Material- und Vertex-/Dreieckszahl, Isolation, UV0-Overlay, automatische Kamera-Drehung und PNG-Ausgabe mit 1024 × 1024 Pixeln. Der PNG-Export wird im vorhandenen Worker ausgeführt und verweigert bereits existierende Ausgabedateien. Die Drehung arbeitet bildweise und pausiert bei manueller Maussteuerung. Die tatsächliche Bildfrequenz ist von Modell und CPU abhängig. 27 Sprachdateien wurden um die neuen Beschriftungen ergänzt.

Prüfungen: 66 automatisierte Tests bestanden. Reale Probe 1410 mit sieben renderbaren Meshes in allen vier Darstellungsmodi, UV0 und 1024-Pixel-PNG praktisch geprüft. Vier Lichtpositionen erzeugten vier unterschiedliche Renderbilder. Die automatische Drehung wurde im Tk-Fenster gestartet und per Mausinteraktion gestoppt. 81 Fensterkonfigurationen (27 Sprachen × 3 Themes) konstruiert; Deutsch mit aktiver Tk-Mesh-Auswahl und Isolation geprüft. SHA-256 sämtlicher Dateien dieses realen Probe-Face vor und nach der Prüfung identisch.

Der Entwicklungsschritt ist ein Teil von Meilenstein 1. GPU-3D, direkte Sculpting-Werkzeuge, unabhängige native Haar-/Bart-Kombination, A/B-Overlay sowie die folgenden Meilensteine stehen aus. Die bisherige PES-2021-Verarbeitung wird weiterverwendet. Eine Football-Life-2027-Kompatibilitätsaussage setzt reale Format- und In-Game-Prüfungen voraus. Diese wurden hier noch nicht durchgeführt.


## Beta 6 development – settings, image enhancement and Face Pack Manager

The current development branch contains three source-level changes:

- Settings persistence no longer calls `apply_window_size()` for windows that are already open. The selected main-window and editor dimensions remain preferences for subsequent window creation, avoiding a geometry reset during Save.
- `faceforge/imageprep.py` initializes alpha state before deciding whether the image needs upscaling. This covers RGB input (no alpha) as well as RGBA, LA and palette images with transparency.
- `PackDialog` presents an OK button adjacent to Cancel. Existing operations persist their inventory, imports or active-pack selection when they finish; OK is therefore a close/acknowledge action only. It is unavailable while an operation is running and does not trigger a new scan or write.

Regression coverage was added for RGB upscaling, RGBA alpha resizing, RGBA without resizing, LA and palette transparency, settings-save window geometry, Pack Manager's busy/idle OK action, and the OK translation in all 27 language files.

### Native eye and eyeball work – data-backed first implementation

The supplied real-face library contains 111 native `face.fpk` packages and their matching FTEX files. Every package contains a 960-byte `face_diff.bin` with the `FACE` signature and version 5. Inspection of the actual files confirms the known eye fields: three scale values at `0x08`, right/left rotation values at `0x14` and `0x20`, and right/left eye-bone positions at `0x150` and `0x160`. The current editor exposes scale X/Y/Z, vertical/horizontal rotation and native XYZ position for each eye.

The 3D Workspace's **Eyes / eyeballs** action edits only those supported fields. Unused rotation components and every other byte in `face_diff.bin` are preserved. The application rebuilds the FPK, validates the result and creates a timestamped backup of the original `face.fpk` before replacing it. The unit tests cover FACE signature/version validation, unknown-byte preservation, and FPK round-tripping.

The face packages also include eye-occlusion textures; a separate `eye_sclera_bsm.ftex` occurs in 15 of the 111 supplied faces. The shared eyeball geometry itself is not a mesh in these `face.fpk` models: the game provides it externally and positions it from the eye data. The present 3D preview therefore does not display the game's eyeball mesh. Final size, fit, shading and appearance still require in-game verification; this implementation does not claim a new eyeball mesh or a replacement eye shader.
