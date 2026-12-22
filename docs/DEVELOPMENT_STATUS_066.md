# FaceForge 0.66 – Entwicklungsstatus (Phase 1: Bestandsaufnahme)

Basis: Quellstand v0.65.1b6 (HEAD fe6dc40, main). Python 3.12, Tkinter, numpy, Pillow, opencv, mediapipe, onnxruntime. ~19.700 Zeilen, 66 Module in `faceforge/`, 8 in `pesfmt/`, 27 Testdateien.

## Architektur (Ist)
| Bereich | Module |
| --- | --- |
| UI-Einstieg | FaceForge.pyw (3.439 Z.), pages.py, ui_style.py, workspace.py, project_ui.py, pack_ui.py, asset_browser.py |
| Face-Erzeugung | tools/photo2face.py, landmarks.py, flame_prior.py, reshape.py, sliders.py, phototex.py, sidephoto.py, depth.py, skintone.py, skinlight.py |
| Haar/Bart | hair.py, hairmatch.py, hair_parts.py, hair_transform.py, scalp.py |
| 3D | model_viewer.py, head.py, raster.py (CPU-Rasterizer, kein GPU), sculpt.py (Sculptor mit Undo/Redo, save_copy) |
| Augen | eye_editor.py (eigenes Tk-Fenster, schreibt nur face_diff.bin), pesfmt/face_diff.py, eyeshade.py (Textur) |
| PES-Formate | pesfmt: fpk, fmdl, ftex, face_diff, vertex, obj |
| Projekte/Spieler/Teams | projects.py, project_faces.py, players.py, teams.py, team_folders.py, exports.py, delivery.py, blender_export.py |
| Betrieb | update_installer.py (KNOWN_PROGRAM/required), updates.py, performance.py, eta.py, language.py, texts.py + lang/*.json (27 Sprachen) |
| Undo | editor.py `History` (max. 64), Sculptor-eigene Historie – zwei getrennte Systeme |

## Augen (Ist) – Kernbefund
- Native PES-Parameter in `face_diff.bin`: Augen-Skalierung X/Y/Z (0x08), Rotation rechts/links (0x14/0x20), Position rechts/links (0x150/0x160). Bereiche im Editor: Skala 0,5–1,5, Rotation ±15°, Position ±0,05.
- `EyeEditor` ist ein modales Formularfenster ohne 3D-Ansicht, ohne Symmetrie, ohne Diagnose. Backup und Save existieren.
- Hinweis: Das sind Bone-/Parameterwerte des Spiels, keine Mesh-Vertices des Augapfels. Landmark-basierte Aussagen über Augapfelpositionen sind nur Schätzungen.

## Transformationslogik (Ist)
- Keine zentrale Koordinaten-/Transformationsschicht. Getrennt vorhanden: `hair_transform` (Adjust, Pivot, Hautabstand), `sculpt` (Kamera/Projektion/Pick), `model_viewer.Camera`, `reshape`/`sliders` (Landmark-Verformung), `face_diff` (Eulerwerte roh).
- Spiegelachse, Einheiten und Rotationskonvention sind nirgends zentral dokumentiert. **Noch nicht verifiziert** – erfordert Messung an echten Faces.

## Risiken
1. Ingame-Wirkung von Augenparametern unbestätigt (Haar-Anpassung ebenfalls nur an 1 Face).
2. FaceForge.pyw ist monolithisch (3,4k Z.); UI-Umbau ohne Regressionen nur schrittweise.
3. Kein GPU-Backend; CPU-Raster ist Grundlage aller Ansichten.
4. Zwei Undo-Systeme; 5 Pack-Faces mit Lesefehler (177862, 1684, 46536, 51527, 919) ungeklärt.
5. Update-Pfad: jede neue Datei in KNOWN_PROGRAM/required; touch_panel.py bleibt byteidentisch zu v0.51.0.

## Funktionsstatus 0.66 (alle neu: PLANNED, nichts IN-GAME VERIFIED)
| Feature | Status |
| --- | --- |
| Zentrales Transformationsmodul (`geometry.py`) | PLANNED |
| Eye Calibration in 3D-Viewport (Symmetrie, Diagnose, Vorher/Nachher) | PLANNED |
| Cyber-Blue-Theme + Dashboard | PLANNED |
| Hair/Beard Studio, Texture Studio, Player-/Miniface Studio | PLANNED |
| AI Studio, Export Studio, Blender-Ausbau, GPU | PLANNED / BLOCKED (GPU unbewertet) |

## Plan / zuerst zu bearbeitende Dateien
1. `faceforge/geometry.py` (neu): Achsen/Einheiten/Spiegelachse aus echten Faces messen, Transformationen; Tests `tests/test_geometry.py`.
2. `pesfmt/face_diff.py`, `faceforge/eye_editor.py`: Eye-Modell (Symmetrie, Diagnose, Undo) auf geometry aufsetzen.
3. `faceforge/model_viewer.py`, `workspace.py`: Augenansichten Front/Seite/Perspektive, Vorher/Nachher.
4. `faceforge/ui_style.py`: Cyber-Blue-Palette; danach Dashboard in `pages.py`.
5. Danach Phasen 7–10 je als eigenes Zwischenrelease (0.66.0b1…).

## Phase 3 – Messung und geometry.py (erledigt)
Gemessen an 30 nativen Faces (fa1, nur lesend): Einheit Meter; Y oben; X lateral, Spiegelebene x=0 (|x0| ≤ 0,002 bei 30/30); +Z Gesichtsvorderseite.
Augenparameter (bone-lokal) im Sample: Position (x,y,z)↔(x,y,−z), Rotation (rx,ry,rz)↔(rx,−ry,rz). Offen: rz war überall 0 (unverifiziert); rx gleichbleibend passt nicht zur einfachen Spiegelregel der Achsen – Konvention ungeklärt. Welche Weltachse die Bone-Z entspricht, ist NICHT gemessen (braucht Bone-Daten aus fmdl).
Neu: `faceforge/geometry.py` (estimate_mirror_x, mirror_points, mirror_eye_*, eye_asymmetry, rotation_matrix, transform_about), `tests/test_geometry.py` (6 Tests grün). Status: TESTED (intern), IN-GAME NOT VERIFIED.
Nächste Schritte: geometry.py in update_installer KNOWN_PROGRAM eintragen; Augen-Bone-Weltposition aus fmdl lesen; Eye-Modell mit Symmetrie/Diagnose/Undo.

## Phase 5 – Eye-Modell (Teil 1, erledigt)
Bone-Daten gelesen: Die Weltpositionen der Augen-Bones im fmdl sind bei allen Faces gleich (links x=+0,028, rechts x=−0,028, y≈1,697, z≈0,138). Die Offsets in face_diff.bin sind damit reine Spieloffsets. Welche Weltrichtung ein positives X/Y/Z dieser Offsets hat, lässt sich statisch NICHT bestimmen (BLOCKED, braucht Spieltest mit Einzelachsen-Testfaces).
Neu: `faceforge/eye_model.py` (EyeState unveränderlich: mirror_from, average, shift_both, spread, rotate_both, out_of_range, diagnose; schreibt nur die unterstützten Felder, Spin-Wert und alle anderen Bytes bleiben), nutzt `editor.History` für Undo/Redo. `tests/test_eye_model.py` (6 Tests). Status: TESTED (intern), UI-Anbindung PLANNED, IN-GAME NOT VERIFIED.

## Phase 5 – Eye-Editor umgestellt (Teil 2, erledigt)
`faceforge/eye_editor.py` nutzt jetzt `EyeState`/`History`: Kopplung „linkes Auge folgt rechtem“, Spiegeln R→L / L→R, Angleichen, Undo/Redo (Strg+Z/Y), Live-Diagnose mit Hinweis „im Spiel nicht bestätigt“. Speichern/Backup unverändert. 12 neue Texte in allen 27 Sprachen.
Getestet: Gesamtsuite 177 Tests grün; Editor-Fenster mit Kopie eines echten face.fpk (Kopplung, Undo/Redo, Speichern, Backup, Reset). Status: TESTED (intern), IN-GAME NOT VERIFIED. Offen: 3D-Ansichten, Einzelachsen-Testfaces.

## Spieltest Augenachsen (Face 125831, Screenshots Spielerinfo, +0,01 je Achse)
- Test-X (beide +0,01): Augäpfel sichtbar nach hinten in den Kopf eingesunken (Pupillen verdeckt) → +X ≈ rückwärts/Tiefe. INGAME beobachtet, 1 Face.
- Test-Z (rechts +0,01 / links −0,01), Screenshot ohne Beschriftung, Zuordnung aus Bildinhalt: Weiß der Augäpfel an den äußeren Winkeln, Pupillen zur Nase hin → +Z (rechtes Auge) = zur Nase, −Z (linkes) = zur Nase; „spread(+)“ rückt die Augen zusammen. Mittlere Sicherheit.
- Test-Y: kein Foto, offen.
- Folge: 0,01 ist bereits deutlich sichtbar; die Reglergrenze ±0,05 ist weit; kleine Schritte (≤0,005) vorsehen.

### Korrektur nach Test-Y (Nutzer bestätigt: Augen sitzen weiter hinten)
- +Y (beide Augen) = nach HINTEN (vom Nutzer bestätigt, 1 Face, INGAME beobachtet).
- Damit ist die frühere Deutung „+X = rückwärts“ überholt. Test-X zeigte verdeckte Pupillen unter den Oberlidern → wahrscheinlicher: +X = nach OBEN (abgeleitet aus Bild, vom Nutzer nicht bestätigt).
- +Z: rechtes Auge +, linkes − → Augen rücken zur Nase (Bildauswertung, mittlere Sicherheit).
- Arbeitsmodell der Bone-Achsen: X = hoch/runter (gleichsinnig), Y = vor/zurück (gleichsinnig), Z = seitlich (gespiegelt). Das passt zur gemessenen Spiegelregel (nur Z kippt). Vorzeichen von X noch offen.

## Phase 5 – 3D-Augenansichten (erledigt, Stand intern)
`faceforge/eye_views.py` (Front, Seite, Schräg, rechtes/linkes Auge einzeln; Marker grau = Original, blau = aktuell; nutzt Scene.render, kein zweites Rendering), `faceforge/eye_views_ui.py` (Fenster, Rendering im Worker-Thread, nur neuester Stand wird gerendert), Button „3D-Ansicht …“ im Eye-Editor, aktualisiert live bei jeder Änderung/Undo. `geometry.eye_offset_to_world` hält die beobachtete Achsenzuordnung an einer Stelle. 7 neue Texte × 27 Sprachen.
Einschränkungen: Ansichten orthografisch (keine echte Perspektive); Marker = Bone-Position + Offset, liegt bei 125831 nicht auf der sichtbaren Augenöffnung des Meshes; Vorzeichen von X unbestätigt. Status: TESTED (intern, 5 Ansichten rendern, Live-Update, Schließen), IN-GAME NOT VERIFIED.

## Phase 4 – Cyber-Blue-Theme (Teil 1)
Das vorhandene Theme „cyber“ (Standard) wurde in `faceforge/ui_style.py` auf die Cyber-Blue-Palette umgestellt (kein zweites Theme): Hintergrund #101A2B, Panel #1B2B42, Felder #253650, Primärblau #2388F5, Highlight #55AAFF, Text #EDF4FF, Zweittext #9DB4D4, Erfolg #32C995, Warnung #F5A623, Fehler #EF5265; Navigation #17243A. Kontrast berechnet: Text/Hintergrund 15,8:1, Zweittext/Panel 6,7:1, dunkle Schrift auf Primärblau 5,1:1 (weiße Schrift hätte nur 3,6:1, daher beibehalten). Andere Themes unverändert.
Status: Palette TESTED (Suite grün, Kontrastwerte), visuelle Abnahme in der echten App steht aus; Dashboard, flexible Fensteraufteilung, Icons: PLANNED.

## Phase 4 – Overlays (3D-Vorschau und Foto)
- `faceforge/viewport_overlay.py`: schwebende Ansichts-Chips (Vorne/Links/Rechts/Oben) oben rechts und Icon-Leiste unten (Reset, Zoom ±, Drahtgitter, PNG) über dem 3D-Canvas des Workspace (place(), übersteht canvas.delete). Aktiver Chip wird hervorgehoben und beim freien Drehen gelöscht. Nur bestehende Texte. Layout-Idee von einem Fremdtool, keine Namen/Grafiken übernommen.
- `faceforge/photo_overlay.py` + Schalter „Hilfslinien“ in der Foto-Vorschau (FaceForge.pyw, show_preview/with_guides): Gesichtsoval, Augenkonturen, Augenlinie, Mittellinie, Proportionslinien aus MediaPipe-Landmarks; Erkennung einmal pro Bild im Thread, nur Zeichnen, keine Dateiänderung.
Getestet: Workspace-Smoketest (Chips, Zoom, Wireframe, Reset, Drag), Overlay an gerendertem Face (echte Landmarks, 0,6° Neigung), 4 Unit-Tests. NICHT getestet: Schalter „Hilfslinien“ in der laufenden Hauptoberfläche mit echtem Fotolauf (nur Logik, Landmarks-Modell fehlt im Quellordner models/ und liegt im älteren FaceForge-Ordner).

## Phase 4 – Dashboard (Start-Seite erweitert, kein zweites Dashboard)
Die vorhandene `HomePage` (pages.py) wurde erweitert: Karten „Zuletzt bearbeitete Faces“ (Doppelklick öffnet das Face im 3D-Bereich), „Zuletzt geänderte Projekte“ (Doppelklick markiert es in der Projektliste darunter), „Letzte Exporte“ (aus der vorhandenen Export-Historie), „Systemdiagnose“ (Version, Python, Landmark-Modell vorhanden, freier Platz im Ausgabeordner), Schnellzugriff-Leiste zu 3D, Assets, Export. Bestehende Schnellaktionen, Statuszahlen und Projektverwaltung bleiben unverändert. 7 neue Texte × 27 Sprachen.
Status: Face-/Projekt-/Export-/Diagnosedaten TESTED (3 Unit-Tests, App-Start mit Navigation durch alle Bereiche, Karten gefüllt/Platzhalter). OFFEN: „Recent Assets“, „Player Overview“ (PLANNED), Doppelklick-Pfade nicht mit echten Daten durchgeklickt.

## Phase 7 – Hair/Beard Studio: Inventur gegen die Vorgabe (keine Doppelimplementierung)
Bereits vorhanden (v0.65.1b6): Kopfhaut/Haar/Bart als getrennte Gruppen (hair_parts, Teile-Ansicht); Verschieben ±5 mm, Skalieren 95–105 %, Drehen ±5° mit Hautabstands-Schutz und Undo/Redo (workspace.build_adjust, hair_transform); Vorher/Nachher (3d_compare); Haar-/Bartfarbe über Helligkeit/Wärme/Sättigung (editor.py, touch panel); Asset Browser mit Suche, Kategorien, Farbfilter, Favoriten, Sortierung, Duplikat-/Problemerkennung und Donor-Vorschau; Donor-Kombinationen werden vor dem Bau geprüft.
Lücken: Spiegeln (Mirror), Unterkategorien Fade/Undercut/Buzz Cut/Koteletten (Klassifikation wäre erfunden, solange keine Messregel existiert), Reglergrenzen >5 % (erst nach bestätigtem Spieltest).
Spiegeln: Haar hängt an einem Knochen (Kopf) – geometrisch machbar (x an Spiegelebene, Dreiecksreihenfolge und Normalen drehen), Bart an bis zu 21 Knochen mit links/rechts-Gewichten – Spiegeln würde Gewichte falsch zuordnen. Status: PLANNED (nur Haar), Bart BLOCKED bis Bone-Zuordnung geprüft; beides IN-GAME NOT VERIFIED.

### Spiegeln: Machbarkeit an Face 125831 gemessen → NICHT gebaut (BLOCKED)
Haar (Mesh 1): 2.939 Vertices, 1 dominanter Knochen (100 %), teilt 13 Vertices mit dem Bart. Bart (Mesh 1 + 2): 19 bzw. 2 dominante Knochen (stärkster nur 33 %). Kopfhaut (Mesh 0): 3 dominante Knochen. Haar und Bart liegen im selben Mesh.
Ein Spiegeln nur der Haar-Gruppe würde an den 13 Verbindungs-Vertices (Schläfen/Koteletten) die Bart-Dreiecke quer über das Gesicht ziehen; Mitspiegeln von Bart und Kopfhaut ordnet links/rechts-Knochengewichte falsch zu und lässt die Kopfhaut-UVs nicht mehr zur Haut passen. Ohne Spieltest und ohne bekannte Bone-Zuordnung wäre das ein Raten. Entscheidung: nicht bauen, bis die Bone-Zuordnung (links/rechts) aus der Skelettdefinition belegt ist.

## Phase 10 – Exportvalidierung (erledigt, intern)
`faceforge/export_check.py` prüft vor jedem Ordner-/ZIP-Export, ohne etwas zu schreiben: Face-Inhalt über die vorhandene `setupcheck.inspect_face_folder` (Archiv, Modelle, referenzierte Texturen; keine zweite Implementierung), Zielpfad über das neue `delivery.target_path` (aus `export_player` herausgelöst, Verhalten unverändert), ID gültig, doppelt gewählt, Ziel existiert (Fehler, mit „ersetzen“ nur Hinweis), Ziel im Quellordner, Ziel beschreibbar. Fehler stoppen den Export, Hinweise fragen nach. Eingebunden in `export_selected` (`confirm_export`). 11 neue Texte × 27 Sprachen; technische Detailtexte aus der Face-Prüfung bleiben englisch.
Getestet: 8 Unit-Tests, End-to-End in der echten App mit einem echten Face (sauber → frei; Ziel vorhanden; ersetzen; doppelt; kaputte face.fpk). Nicht abgedeckt: Team-Validierung, Player-ID-Bereich (kein belegter Bereich bekannt), Rollback (PLANNED), Blender-Export ohne Prüfung.

## Phase 8 – Texture Studio (intern, IN-GAME NOT VERIFIED)
`texture_studio.py` (Logik) + `texture_studio_ui.py` (Fenster, Knopf im 3D-Arbeitsbereich): Texturliste, Thumbnail-Leiste, Kanalansicht RGBA/RGB/R/G/B/A (roh, ohne Deutung von srm/trm), Vorher/Nachher-Schieber (wenn `_original` vorhanden), PNG-Export, PNG-Import nur in eine Kopie und nur bei gleicher Größe. Neu-Kodierung der Blockkompression: Einzelpixel bis ~50, Mittel ~0,3 (Codec-Rauschen). 5 Tests, 11 Texte × 27 Sprachen. Nicht gebaut: Layer, Masken, Pinsel-Neubau (Retusche existiert in touchup), Kanaldeutung.

## Phase 9 – Miniface Studio (intern, IN-GAME NOT VERIFIED)
`miniface_studio.py` + `miniface_studio_ui.py` (Knopf „Miniface …“ im 3D-Arbeitsbereich). `exports.miniface` um `alpha/zoom/dx/dy` erweitert (Standardwerte = bisheriges Verhalten), `exports.cutout` und `exports.dds_bytes` herausgelöst. Fenster: aktuelles Miniface auf Schachbrett, neues aus Foto (Landmarks + Freisteller im Thread), Zoom 0,7–1,6 und Verschiebung ±0,3, Speichern als 256×256 DXT5 mit `.backup-<Zeit>` des vorhandenen Minifaces (atomar über .tmp). 3 Tests, 15 Texte × 27 Sprachen; 201 Tests grün. Nicht gebaut: Miniface aus dem 3D-Kopf (Ausschnitt/Hintergrund nicht belegt), andere Größen/Formate. Test mit gerendertem Kopf statt echtem Foto (Freisteller dort ungenau).

## Plan – Presets auf mehrere Faces anwenden (Inventur, noch kein Code)
Vorhanden: Vorher/Nachher für ein Face (3D-Arbeitsbereich „Vergleich“ = gespeicherter Stand statt Arbeitsstand; Editor-Vorschau Seite/Split gegen `_original`). Benannte Profile im Editor (`editor.ProfileStore`, `Data/editor-profiles.json`, 29 Regler Farbe+Form, portabel, Undo-Verlauf `editor.History`), aber nur auf das gerade geöffnete Face anwendbar.
Lücke: Profil auf eine Auswahl von Faces anwenden (Fortschritt, Abbruch, Bericht je Face, danach Export-Prüfung) und Vorher/Nachher-Galerie mehrerer Faces.
Offen vor dem Bauen: wie der Editor die 29 Werte heute auf ein Face schreibt (Farbe über `tools/touchup`, Form über `reshape`?) – wiederverwenden, nicht neu schreiben; Ergebnis immer in `_original`-basierter, absoluter Form (kein Aufsummieren).

## Phase 11 – Profil auf mehrere Faces (intern, IN-GAME NOT VERIFIED)
`batch_preset.py` + `batch_preset_ui.py`, Eintrag „Profil auf Auswahl anwenden …“ im Kontextmenü der Fotoliste. Nutzt `editor.ProfileStore` und `tools.touchup.touch_up` (dieselbe Funktion wie der Editor). Pro Face ok/übersprungen/Fehler, Fehler stoppen die übrigen nicht, Abbrechen, Fortschritt, Bericht, Face-Prüfung nach dem Schreiben, „Rückgängig“ (vorherige `adjust`-Werte). Real getestet an Face 125831: absolut (zweiter Lauf bytegleich), `_original` unverändert, Rückgängig bytegleich zum Original. 3 Tests, 14 Texte × 27 Sprachen; 204 Tests grün. Nicht gebaut: Vorher/Nachher-Galerie mehrerer Faces.

## Spieltest 0.66 – Ergebnisse (laufend)
- **1 Augen X −0,01 (Face 125831): IN-GAME VERIFIED** (Nutzer, 22.12.2026): Augen wandern nach unten. Zusammen mit Test-X (+0,01, Pupillen unter den Oberlidern) ist **+X = oben** bestätigt; Y +0,01 = nach hinten (bestätigt), Z gespiegelt (Bildableitung).
- **2 Textur neu kodiert (unverändert):** Face lädt, Haut unauffällig (Screenshot Nutzer); ob die neue Datei oder ein Cache gezeigt wurde, ist erst mit Variante 3 belegbar → vorläufig TESTED, IN-GAME NOT VERIFIED.
- **3 Textur blau getönt (Textur-Studio-Import): IN-GAME VERIFIED** (Nutzer, 22.12.2026): Haut im Spiel blau, Face nach Neuladen aktualisiert. Damit ist auch **2 (neu kodiert, unverändert) IN-GAME VERIFIED** (Face lädt, Haut normal; Neuladen belegt).
- **4 Miniface (aus gerendertem Kopf): Format/Pfad/Transparenz IN-GAME VERIFIED** (Nutzer-Screenshot 22.12.2026: erscheint in der Aufstellung und auf der Spielerkarte, Hintergrund durchsichtig). Mod-Pfad ist `livecpk\<Mod>\common\render\symbol\player\<ID>.dds` (ohne `Minifaces\`-Präfix; dieses Präfix nutzt nur das Export-Layout von `delivery.export_player` – im Spiel-Mod prüfen!). Fund: grauer Streifen neben dem Kopf = Freisteller hielt Teile des Render-Hintergrunds → `exports.keep_person` behält nur die Fläche am Nasenpunkt (Test, Vorschau ohne Streifen); korrigierte Datei zur erneuten Sichtprüfung eingespielt.

## Phase 12 – Tutorial, geführter Weg, Sprachprüfung (IMPLEMENTED, getestet; im Spiel nicht relevant)
- `faceforge/tutorial.py`, `tutorial_ui.py`: Tutorial-Button in der Seitenleiste, öffnet `docs/tutorial/TUTORIAL_<sprache>.md` (Ersatz: Englisch). 27 Dateien; 25 Übersetzungen von mir, **nicht muttersprachlich geprüft** (Hinweis steht in jeder Datei).
- `faceforge/next_step.py` + Karte „Dein Weg“ auf der Startseite (`pages.HomePage.build_path/refresh_path`): Schritte Pfade → Fotos → Erstellen → 3D prüfen → Export, nächster Schritt mit Knopf, Exportmöglichkeiten als Zeile. 15 Texte `nx_*` × 27 Sprachen. Im echten Programm geprüft (Karte und Tutorial-Fenster öffnen).
- Sprachprüfung: `tests/test_language_audit.py` prüft in allen 25 Sprachdateien fehlende Schlüssel, Platzhalter und unübersetzte Texte. Gefunden und behoben: `missing_ids` (alter Text ohne `{n}`) und sechs `hint_*` Texte in allen 25 Sprachen.
- Update-Kompatibilität: Update-ZIP lokal gegen alle 29 vorhandenen Tags (v0.44-beta … v0.65.1b6) installiert, jeweils rc=0 (Stand vor Phase 12; wird vor dem Hochladen erneut geprüft).

## Phase 13 – Game Integration Center (IMPLEMENTED, TESTED, IN-GAME VERIFIED für Installation + Rückgängig)
- `faceforge/game_center.py`, `game_center_ui.py`; Knopf „Ins Spiel installieren …“ auf der Export-Seite.
- Suche nach `SiderAddons\livecpk\<Mod>` (Laufwerke C–H, Steam, Tiefe ≤3) oder Ordner per Hand; gemerkt in den Einstellungen (`game_mod`).
- Installation transaktional: beschädigte Gesichter (setupcheck) stoppen alles; vorhandene Gesichter/Miniface werden in `<Mod>\faceforge-installs\<Zeit>\` gesichert, jeder Schritt im Journal; bei Fehler automatisches Zurücksetzen; „Letzte Installation rückgängig“ stellt den Zustand vorher wieder her (zweimal ausführbar).
- Pfade: Gesicht `<Mod>\Asset\model\character\face\real\<ID>`, Miniface `<Mod>\common\render\symbol\player\<ID>.dds` (beides am echten Spiel bestätigt). Das Programm schreibt nur nach ausdrücklicher Bestätigung in den gewählten Mod-Ordner.
- Spieltest 2026-12-22: Suche fand den echten Mod-Ordner (Tiefe 3→4 korrigiert), Installation byte-identisch, Rückgängig stellte den Zustand exakt wieder her; im Spiel war das Gesicht blau und das Miniface sichtbar (Nutzerbestätigung). Danach rückgängig gemacht, Mod wie vorher. Der Test lief über den Code (`game_center.install/undo`), nicht über die Oberfläche.
- Offen: Eintrag in `sider.ini` (besteht weiter über „Sider installieren“), Test am echten Spiel (installieren → Spiel starten → rückgängig).

## Phase 14 – Ebenen-Studio für Texturen (IMPLEMENTED, TESTED, IN-GAME VERIFIED: Ebenen sichtbar)
- `faceforge/texture_layers.py` (Logik: Layer, render, save/load JSON, apply_to_copy über `texture_studio.import_png`), `texture_layers_ui.py` (Fenster, Maus-Verschieben, Live-Vorschau), Knopf `lay_btn` auf der 3D-Seite. 19 Texte `lay_*` × 27 Sprachen, 5 Tests (inkl. echte Textur von Face 125831 in eine Kopie).
- Nur RGB wird überblendet; der Alphakanal der Textur bleibt unverändert, weil seine Bedeutung je Textur verschieden ist (nichts erfunden). Mischmodi: Normal, Multiplizieren.
- Grenzen: Platzierung nur in Texturkoordinaten (kein direktes Malen auf dem 3D-Kopf), keine Gruppen/Masken. Spieltest mit sichtbarem Tattoo steht aus.
- Spieltest 2026-12-22 (Face 125831 über Game Center installiert, danach rückgängig, Mod wie vorher): Ring+Kreuz auf der Stirn und Naht auf der Wange sind im Spiel sichtbar (Nutzerbestätigung). Ob die Lage exakt der Textur-Vorschau entspricht, wurde nicht ausdrücklich bestätigt.

### UV-Hilfslinien im Ebenen-Studio (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Nur Vorschau, nie Teil des angewendeten Ergebnisses: Raster (4/8/16) mit roter Mittellinie, gelber Umriss der gewählten Ebene (Skalierung und Drehung), Einrasten auf Rasterlinien, „Spiegelkopie“ (x → 1−x, Drehung umgekehrt, Bild gespiegelt). Neues Layer-Feld `flip`; alte Ebenen-JSONs laden weiter.
- 4 Texte `lay_*` × 27 Sprachen (25 maschinell übersetzt, nicht muttersprachlich geprüft), 6 Tests (`tests/test_uv_guides.py`). Nicht gebaut: echte UV-Karte des Meshes; die Linien sind ein Texturraster, keine Kopf-UV-Inseln. Fenster nicht mit echter Textur von Hand durchgeklickt.

## Phase 15 – Miniface-Stapel (IMPLEMENTED, TESTED)
- `faceforge/miniface_batch.py`, `miniface_batch_ui.py`; Knopf `mb_btn` auf der Export-Seite. CSV `id;foto;zoom;dx;dy` (Trennzeichen ; oder ,, Kopfzeile optional, Zoom/Versatz geklammert), Vorlage, Überspringen/Ersetzen (Sicherung durch `miniface_studio.save`), Bericht je Zeile, Abbrechen. 18 Texte `mb_*` × 27 Sprachen, 4 Tests (mit simulierter Gesichtserkennung). Das erzeugte Format ist das im Spiel bestätigte Miniface-Format. Echter Lauf mit mehreren Fotos steht aus.

### Miniface: Randreinigung (IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Beispiel)
- `exports.clean_edges`: Maske um 1 px einziehen, Randstreifen (4 px) aus den Innenpixeln neu einfärben; entfernt den hellen Hintergrundsaum. Gilt für alle Minifaces (Studio, Stapel, Export). 2 Tests.
- Echter Stapellauf mit 3 Fotos (400 px, 300 px, 1200x628 Breitformat): alle erkannt. Spiel 2026-12-22: Foto 2 als Miniface 203302 (Spielerinfo) ohne sichtbaren Saum, Nutzerscreenshot. Bekannt: einzelne Fremdpixel im Foto bleiben möglich; Qualität an weiteren Fotos nicht geprüft.

## Phase 16 – Hautton und Übergang (IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Face)
- `faceforge/skin_color.py` (Logik) + `skin_color_ui.py` (Fenster, Knopf `sc_btn` im 3D-Arbeitsbereich). Ideen aus Vergleichswerkzeugen (Zielton, Kantenweichheit, Helligkeit, Wärme), eigene Umsetzung.
- Ablauf: typischer Hautton wird als Lab-Median an Stirn, Wangen, Nase, Kinn, Ohren gemessen. Die Hautmaske ist ein Farbtor um diesen Ton (ganze Haut inkl. Hals und Ohren; dunkles Haar und Bartstoppeln, Lippen und Augen bleiben außen). Verschoben wird die Farbe als ein glatter Lab-Versatz, Poren und Bart bleiben. Regler: Angleichung an den Zielton in %, Kantenweichheit, Helligkeit, Wärme. Zielton per Farbwahl oder aus einem anderen Face (gleiche Textur, mit der eigenen Messung). „Original zeigen“, Zurücksetzen.
- Der Alphakanal der Textur bleibt unverändert. Ergebnis nur in eine Kopie (`texture_studio.import_png`), das Original wird nie verändert.
- 16 Texte `sc_*` × 27 Sprachen (25 maschinell übersetzt, nicht muttersprachlich geprüft), 8 Tests. Mit dem echten Face 125831 (Referenzpunkte, echte Textur, Dialog öffnen, in Kopie anwenden, Original unverändert) geprüft.
- Spieltest 2026-12-22 (Face 125831, drei Varianten nacheinander im Mod-Ordner, danach entfernt): Helligkeit +8, dunkler/wärmer, Zielton mittelbraun sind im Spiel sichtbar (Nutzerscreenshots, Spielerinfo); Hals und Ohren gehen ohne Kante mit, Bart/Lippen/Augen stimmig. Nur ein Face getestet.
- Nicht verifiziert: Nahaufnahme und Spielszene; Zielton aus anderem Face bei abweichender Textur-Belegung; stark gebräunte oder sehr helle Haut (Farbtor-Breite 16–28 Lab-Einheiten ist geschätzt); Bart bleibt bewusst unverändert, daher kann bei starker Verschiebung ein Unterschied zur Gesichtshaut sichtbar werden.

## Phase 17 – Haare wechseln / Haarstil-Bibliothek (IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Face)
- Die Bibliothek mit Suche, Typ- und Farbfilter und Vorschau gab es schon (Tab Assets, `asset_browser.py`, `asset_catalog.py`); sie speist aber nur die Foto-Erstellung. Neu ist „Haare wechseln …“ auf einem **fertigen** Face: `faceforge/hair_swap.py` (Logik) + `hair_swap_ui.py` (Fenster, Knopf `hs_btn` im 3D-Arbeitsbereich).
- Logik nutzt nur Vorhandenes: `hair.transplant_hair` (Spenderhaar auf den eigenen Kopf), `hair.donor_skin_texture` (Kopfhaut/Haaransatz des Spenders in die eigene Haut), `hairmatch.recoloured_hair_textures` (optionale Haarfarbe). Neu: `match_scalp_tone` gleicht die übernommene Kopfhaut an den eigenen Hautton an (Hautton-Baustein `skin_color`), sonst bleibt ein blasser Fleck; schlägt das fehl, bleibt die Textur unverändert. Das Ergebnis wird in einen `.partial`-Ordner geschrieben, muss zurücklesbar sein und wird erst dann umbenannt. Original und Spender bleiben unverändert.
- Fenster: Spenderliste aus dem Index des Assets-Tabs (`cache/asset-library/index.json`; ohne Index Hinweis, den Tab einmal zu öffnen), Suche, Typ-/Farbfilter, Seiten, Vorschau **mit dem eigenen Gesicht**, Haarfarbe (Spender behalten oder Farbname), Bart des Spenders optional.
- 14 Texte `hs_*` × 27 Sprachen (25 maschinell übersetzt, nicht muttersprachlich geprüft), 4 Tests (Zielordner, fehlende Ordner, Farbe, echter Lauf mit Face 125831 und Hansa-Spender). Von Hand: Face 125831 mit 6 Hansa-Spendern, Haarfarbe schwarz/rot/grau, Dialog mit 28 Spendern (Vorschau, Suche, Schreiben in Kopie).
- Spieltest 2026-12-22 (Face 125831, drei Frisuren nacheinander im Mod-Ordner, danach entfernt; Nutzerscreenshots Spielerinfo): Haare sitzen fest auf dem Kopf, Haaransatz sauber, kein Fleck auf der Kopfhaut (Hautton-Abgleich wirkt), Gesicht unverändert. Spender 203193 (sehr kurzer Schnitt, rotbraun) wirkt wie eine Mütze, das liegt am Spender; Spender 142107 auf „dunkelbraun“ und 203191 auf „schwarz“ wirken natürlich, die Umfärbung bleibt aber heller als der Zielton (nur teilweise erreicht).
- Haarfarbe verbessert (nach dem Spieltest, IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Face): `hair_swap.recolour_exact` misst die typische Farbe (Median über die deckenden Pixel) in der Haartextur selbst und verschiebt auch die Farbtöne ganz zum Ziel (vorher: Schätzung aus dem Render, nur halbe Farbverschiebung → „schwarz“ blieb braun, „dunkelbraun“ 12–25 Stufen zu hell). Median trifft jetzt alle 9 Farben bei 4 Spendern auf ≤ 1,1 von 255. Auch das Spenderhaar in der Kopfhaut-Haut (Stoppeln am Haaransatz) wird mit umgefärbt (`recolour_scalp_hair`), sonst bleibt ein kupferfarbener Fleck. Spieltest 2026-12-22 (Face 125831, Nutzerscreenshots): schwarz (Spender 203191) tiefschwarz, dunkelbraun (142107) dunkelbraun, blond (203191) natürliches Blond; kein Fleck an Schläfen/Haaransatz, kein rötlicher Rand, Gesicht unverändert; Mod-Ordner danach zurückgesetzt. Die alte `hairmatch.recolour` bleibt unverändert, weil die im Spiel geprüfte Foto-Erstellung sie nutzt. 3 Tests.
- Nicht verifiziert: Nahaufnahme und Spielszene; Spender mit anderer UV-Belegung (werden mit Hinweis abgelehnt); „schwarz“ wird dunkelbraun (die Umfärbung erreicht nicht reines Schwarz); Haar-Spiegelung bleibt BLOCKED.

## Phase 18 – Vergleichsansicht Foto gegen 3D-Kopf (IMPLEMENTED, TESTED, IN-GAME nicht relevant)
- Knopf „Foto vergleichen …“ im 3D-Arbeitsbereich (`cmp_btn`) öffnet `faceforge/photo_compare_ui.py`; Logik in `faceforge/photo_compare.py`. Nur eine Ansicht: es wird keine Datei verändert.
- Ablauf: Foto laden (EXIF-Drehung, höchstens 1024 px), Gesicht mit MediaPipe suchen (`landmarks.detect_any`), Frontansicht des 3D-Kopfs mit Haaren rendern und dort ebenfalls Landmarks suchen, den Kopf per Ähnlichkeitstransformation (Verschiebung, Drehung, Maßstab; keine Verzerrung) über Augen-, Nasen-, Mund- und Kinnpunkte auf das Foto legen. Anzeige „Überblenden“ (Regler Foto ↔ 3D) oder „Nebeneinander“.
- Zahlen: Gesichts-, Augenabstand-, Nasen-, Mund- und Kieferbreite des 3D-Kopfs gegenüber dem Foto in Prozent, bezogen auf die Höhe Brauenmitte–Kinn (ab etwa 3 % „breiter“/„schmaler“). Warnung, wenn das Foto mehr als 12° gedreht ist. Das ersetzt keinen Blick auf das Bild: Haare, Bart und Brille beeinflussen die Landmarks.
- Von Hand geprüft mit Face 125831 und zwei Testfotos (Überlagerung sitzt auf Augen, Nase, Mund, Kinn; Kopf und Foto sind verschiedene Personen, die Unterschiede sind also gewollt groß). 21 Texte `cmp_*` × 27 Sprachen (25 maschinell, nicht muttersprachlich geprüft), 6 Tests für Mathematik und Überblendung. Berechnung läuft in einem Thread, Ergebnis über eine Warteschlange in den Tk-Hauptthread.
- Grenzen: nur Frontansicht des 3D-Kopfs, Fotos mit großer Kopfdrehung vergleichen schlecht, ein Foto, in dem MediaPipe kein Gesicht findet, wird mit Hinweis abgelehnt.

## Phase 19 – Foto-Erstellung mit genauer Haarumfärbung (IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Face; Haarfarb-Schätzung aus dem Foto BEKANNT UNGENAU)
- `recolour_exact` ist nach `hairmatch.py` gezogen (`hair_swap` nutzt dieselbe Funktion). `hairmatch.recoloured_hair_textures(..., exact=True)` verwendet sie jetzt standardmäßig, damit auch die Erstellung aus dem Foto (`tools/photo2face.py`, Haar-Spender, Haarfarbe aus dem Foto oder gewählt) die Zielfarbe in der Haartextur trifft. `exact=False` ist die alte schätzungsbasierte Umfärbung. Der Bart-Spender (`recoloured_beard_textures`) und `asset_catalog.colour_comparison` bleiben bei der alten Umfärbung, weil dafür kein Spieltest vorliegt. Die Kopfhaut-Farbe (`paint_scalp`) ist unverändert.
- Von Hand: Foto 2 (schwarzes kurzes Haar) mit Basis 125831 und Spender 203191: alt dunkelbraun, neu schwarz wie im Foto. Foto 3: neue Umfärbung, die Foto-Schätzung der Haarfarbe (RGB 86, 72, 74) ist heller als das echte Haar, das Haar wirkt grau; das ist die Schätzung `texture_target`, nicht die Umfärbung. 1 Test (neu trifft die Zielfarbe, alt verfehlt sie). Spieltest 2026-12-22 (Face 125831 als Slot, Nutzerscreenshots, danach Mod-Ordner zurückgesetzt): Foto 2 alt = dunkelbraunes Haar, neu = tiefschwarz wie im Foto, Haaransatz ohne Fleck. Foto 3 neu = Haar im Spiel grau statt schwarz: die Umfärbung trifft ihr Ziel, aber die Zielfarbe aus `hairmatch.texture_target` (RGB 86, 72, 74) ist zu hell; offen: Haarfarb-Schätzung aus dem Foto verbessern. Orangefarbene Glanzflecken in der Haut aus dem Foto (Stirn, Wangen) sind unabhängig von der Haarfarbe (offen).

## Phase 20 – Haarfarbe aus dem Foto bei kurzem Haar auf dunkler Haut (IMPLEMENTED, TESTED, IN-GAME VERIFIED an 1 Face)
- Ursache des grauen Haars bei Foto 3: Das Haar ist kurz, die Kopfhaut scheint durch, die Foto-Messung (Mittel der Haarpixel) liegt bei RGB 82, 68, 66 und damit fast auf Hautheligkeit. Im Spiel wird die Textur etwa in ihrer Farbe gezeigt (gemessen an den Spielscreenshots: Haar im Spiel ≈ 80, 71, 72 bei Zielfarbe 86, 72, 74), die Umfärbung war also korrekt, das Ziel zu hell. Auch die dunkelsten 15 % der Haarpixel liegen dort bei 57, 46, 43: es liegt am Foto, nicht an der Segmentierung (geprüft mit Überlagerung).
- Neu: `hairmatch.hair_below_skin` (in `texture_target`): ist das Haar dunkler als die Haut, aber nicht deutlich (über 40 % der Hautheligkeit, `HAIR_SKIN_RATIO`), wird es auf 40 % gedrückt. (Erst 55 %: im Spiel noch zu grau, Haar auf dem Screenshot ≈ 58, 52, 52 statt vorher 80, 71, 72, deshalb 40 %.) Haar heller als die Haut (grau, blond) und deutlich dunkles Haar bleiben unverändert. Foto 1, Foto 2, Marek, Martin: Ziel unverändert. Foto 3: dunkelbraun bis schwarz in der Vorschau. 2 Tests.
- Grenze: Grau gefärbtes dunkles Haar auf noch dunklerer Haut wird nicht gekappt (Haar heller als Haut), sehr helles Haar auf heller Haut ebenfalls nicht. Spieltest 2026-12-22 (Foto 3, Face 125831 als Slot, Haar im Spiel auf den Nutzerscreenshots gemessen, Mittelwert RGB): ohne Regel 80, 71, 72 (grau), 55 % 58, 52, 52 (mittelgrau), 40 % 46, 43, 42 (dunkles Anthrazit, Haaransatz sauber); Mod-Ordner danach zurückgesetzt. Nicht ganz schwarz, weil das Foto selbst nur etwa 57, 46, 43 in den dunkelsten Haarpixeln hat. Gegenproben Foto 1 und Martin nicht im Spiel geprüft (Ziel rechnerisch unverändert).

## Phase 21 – Spendenhinweis beim Start (IMPLEMENTED, TESTED, IN-GAME nicht relevant)
- Neben dem Spendenknopf oben rechts (unverändert, PayPal-Link `DONATE_URL`) gibt es einen dezenten Hinweis beim Start: kleines Fenster „Gefällt dir das Tool?“ mit „♥ Unterstützen (PayPal)“, „Später“ und dem Haken „Diesen Hinweis nicht mehr anzeigen“. Logik in `faceforge/donate_prompt.py`, Fenster in `faceforge/donate_prompt_ui.py`, Einbindung `start_donate_prompt` in `FaceForge.pyw`.
- Regeln: erst ab dem 5. Start (so kennt man das Tool schon), 6 Sekunden nach dem Start, nicht beim ersten Einrichtungsassistenten; „Später“ fragt nach 10 weiteren Starts wieder, „Unterstützen“ (öffnet den Link erst auf Klick) nach 40, der Haken schaltet den Hinweis ab (`donate_prompt: false` in `settings.json`, dort auch wieder einschaltbar). Zähler `donate_launches`, `donate_next`. Ein Fehler im Hinweis verhindert nie den Programmstart. Keine Funktion hängt an einer Spende.
- 5 Texte `dp_*` × 27 Sprachen (25 maschinell, nicht muttersprachlich geprüft), 4 Tests für die Zählregeln; Fenster per Skript geprüft (408 × 184 px, Antwort „Später“ speichert und schließt). Der Start der ganzen Anwendung mit dem Hinweis wurde nicht von Hand durchgespielt (würde den Startzähler in den echten Einstellungen verändern). Neu ab Version 0.66.0b9 für den Update-Installer.

## Phase 22 – Glanzflecken an Brauen und Lidern der Foto-Haut (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Ursache der orangefarbenen Flecken auf den Foto-Faces (Foto 2 und 3): helle, warme Stellen des Fotos (Blitz, Glanz auf dunkler Haut) an Brauenbogen und Oberlidern; Beispiel Foto 2: RGB 200, 147, 128 gegen 93–129 in der übrigen Haut (Lab-Helligkeit 63 gegen 29–38), die Farbe selbst nur wenig kräftiger. Die Hautton-Glättung (`even_skin_tone`) lässt den Augenbereich bewusst aus (Augen behalten ihre Farbe) und hätte die Stellen außerdem als „sehr rot“ ausgelassen. Nicht die Ursache: Augenhöhlen-Aufhellung (`eyeshade`), Blutton (`skinlight.blood`), Haarfarbe.
- Neu: `skintone.calm_eye_surround` (aufgerufen in `tools/photo2face.py` nach der Hautton-Glättung): im Ring um Brauen und Lid (Radius 0,085 Texturbreiten) wird Helligkeit über „typische Haut + 3 Lab-Stufen“ auf ein Zehntel gedrückt, und wo das geschah geht die Farbe zu 70 % zur Hautfarbe zurück (erste Fassung: +5, ein Fünftel, halb: im Spiel nur schwach, hellste 10 % der Brauen/Lider von RGB 163, 113, 103 auf 135, 94, 87, ein oranger Schimmer blieb). Alpha, dunkle Wimpern/Brauen und der Rest der Haut bleiben. Foto 2: bis 30 Stufen gedämpft, Foto 3: bis 9.
- Von Hand: Foto 2 ohne orangefarbenen Glanz über den Augen, Foto 3 schwächer sichtbar (Vorschau). 2 Tests. Testpaket `Spieltest-HautGlanz` liegt bereit, Spieltest steht aus. Offen: Glanz auf Stirn und Wangen anderer Fotos wird nicht behandelt (nur der Augenring).

## Phase 23 – Bartfarbe mit der genauen Umfärbung (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- `hairmatch.recoloured_beard_textures(donor_dir, features, target, exact=True)` nutzt wie das Haar `recolour_exact` (Median der Textur selbst, Farbton voll auf das Ziel, Alpha bleibt); `exact=False` bleibt die alte Schätzung. Wirkt in `tools/photo2face.py` (Bartfarbe) und in der Farbvorschau (`asset_catalog.colour_comparison`, nur Bart).
- Test mit künstlicher Textur: Median trifft das Ziel (Abweichung < 3), die alte Schätzung verfehlt es. Ein Bart-Spender mit eigenen, einzeln umfärbbaren Bart-Texturen (`beard_only_textures`) wurde unter den 35 vorhandenen Faces (Mod-Ordner, Spieltest-Ordner) nicht gefunden: weder an einem echten Bart gerendert noch im Spiel geprüft. Die Vollbärte der Test-Faces 133363, 153024 und 125831 teilen ihre Textur mit dem Haar und werden nicht angefasst. Ohne passenden Spender wird nichts umgefärbt (bestehende Fehlermeldung).

## Phase 24 – Vergleichsansicht: Vorher/Nachher einer Änderung (IMPLEMENTED, TESTED, IN-GAME n/a)
- Im Fenster „Foto und 3D-Kopf vergleichen“ neuer Knopf „Vorher-Face wählen …“: der Ordner eines Faces vor der Änderung wird mit dem geöffneten Face verglichen. Beide Köpfe werden aus derselben Frontansicht gerendert, ohne Einpassung (Formänderungen bleiben sichtbar). Ansichten „Überblenden“ (Regler Vorher ← → Nachher) und „Nebeneinander“; Anzeige: Anteil der Kopffläche, der sich sichtbar verändert hat (ein Farbkanal > 12 Stufen). `photo_compare.compare_change`.
- Von Hand im echten Fenster geprüft (Foto-2-Face gegen Foto-3-Face als „Vorher“/„Nachher“, 59 % verändert, 1,3 s) mit den echten deutschen Texten; Bildschirmfotos beider Ansichten durchgesehen, Layout ohne Abschneiden. 3 neue Tests (gleiches Face, halbe Fläche heller, 5 neue Texte in allen 25 Fremdsprachen). Texte in 25 Sprachen von mir, nicht muttersprachlich geprüft. Der Weg über den Knopf im Arbeitsbereich der ganzen Anwendung und die Ordnerauswahl wurden nicht von Hand geklickt. Alle Tests: 269.

## Phase 25 – Rest-Schimmer über den Augen: Farbton statt Helligkeit (IMPLEMENTED, TESTED, IN-GAME VERIFIED auf 1 Face)
- Befund (vergrößerte Spiel-Bildschirmfotos, Foto 2): Nach der Helligkeits-Dämpfung (Phase 22) bleibt ein scharf begrenztes oranges Band über den Augen, gelber/roter als die graulich-violette Haut ringsum – ein Farbton-, kein Helligkeitsproblem. Ohne Wirkung im Spiel (gemessen): Glanzkarte `face_srm` matter (hellste 10 % 128, 87, 81 statt 128, 90, 84), Durchscheinen-Karte `face_trm` schwächer (127, 89, 83). Alpha-Kanal der Haut leer, Normalkarte am Brauenbogen glatt, keine eigenen Brauen-Meshes.
- Neu: `skintone.match_eye_hue` als letzter Hautschritt in `tools/photo2face.py` (nach Seitenfotos und Kopfhaut): im Ring um Brauen und Lider wird die Farbigkeit (Lab a/b) zu 90 % zur typischen Hautfarbe des Gesichts gezogen (30 % der örtlichen Abweichung bleiben), Helligkeit und Alpha bleiben. Im Spiel geprüft an Foto 2 (Variante „stark“ 90 %, vorher „halb“ 50 % schon deutlich besser): das orange Band ist weg, Lider und Brauen wirken natürlich, nicht grau oder fleckig.
- Die Pipeline-Textur weicht von der im Spiel gesehenen Testvariante nur um DXT-Kodierungsrauschen ab (max. 26 Stufen an Kanten, 4873 Pixel > 6 Stufen von 1 Mio.; die Testvariante wurde zweimal kodiert). 1 neuer Test (orange Band gleicher Helligkeit wird zur Hautfarbe gezogen, Rest und Alpha unberührt). Foto 3 und weitere Fotos mit der Pipeline im Spiel nicht geprüft.

## Phase 26 – Hair/Beard Studio, Stufe 1: eigene Farbe, Vorher/Nachher, Vorlagen (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
Das Fenster „Haare wechseln“ (`hair_swap_ui.py`) wird zum Hair/Beard Studio ausgebaut; die vorhandene Technik (Spenderwechsel, genaue Umfärbung, Bartwahl, Schreiben in eine Kopie) bleibt unverändert.
- **Eigene Farbe:** letzter Eintrag der Haarfarbliste öffnet den Farbwähler; `swap_hair` nahm schon (r, g, b), die Oberfläche bot es nur nicht an.
- **Vorher/Nachher:** nach „Vorschau mit meinem Gesicht“ schaltet ein Knopf zwischen dem Original-Kopf und dem Ergebnis um.
- **Vorlagen:** Spender-ID, Haarfarbe (Name oder eigene Farbe) und Bartwahl lassen sich unter einem Namen speichern, laden und löschen. Neues Modul `faceforge/hair_presets.py`, Datei `presets/hair_studio.json` (der Ordner `presets` bleibt beim Update erhalten; atomares Schreiben, beschädigte Datei = leer, ungültige Einträge werden übersprungen). Fehlt der Spender einer Vorlage in der Bibliothek, kommt ein Hinweis. 5 Tests.
- 9 neue Texte × 27 Sprachen (25 maschinell, nicht muttersprachlich geprüft). Neu ab Version 0.66.0b12 im Update-Installer (`hair_presets.py` in `KNOWN_PROGRAM` und im Pflichtsatz).
- Von Hand im echten Fenster geprüft (Spender 153024, eigene Farbe Blau, Vorschau, Vorher/Nachher, Vorlage speichern, laden, löschen; die Frisuren-Kacheln waren in der Prüfung leer, weil keine Bibliothek mit Vorschaubildern vorlag). Nicht geprüft: der Weg über den Knopf im Arbeitsbereich mit der echten Asset-Bibliothek, das Schreiben einer Kopie, das Ergebnis im Spiel.
- Auffälligkeit untersucht und behoben (siehe unten): Der „Stoppel“ war nicht die Haut, sondern der Vollbart des Spenders.
- Offen für weitere Stufen: getrennte Bartfarbe unabhängig vom Haar (nur für Bärte mit eigener Textur machbar), Position/Größe im selben Fenster, Spiegeln (BLOCKED).

### Behoben: Vollbart des Spenders blieb trotz „Bart des Spenders mitnehmen“ aus (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Ursache: Die Haut war nicht beteiligt (im Kinnbereich 0 von 31.621 Pixeln verändert, Alpha 0). Die Dreiecke des Spender-Bartes lagen im Haar-Mesh und hingen über die Koteletten mit dem Haar zusammen; `hair.trim_beard` versteckt nur nicht verbundene Bartkarten und ließ bei Spender 153024 937 Dreiecke unter Mundhöhe, bei 133363 796 stehen. Sie trugen die Haarfarbe mit, daher das Blau am Kinn; auch ohne Farbwahl stand der Bart des Spenders.
- Neu: `trim_beard(..., connected=True)` / `transplant_hair(..., connected_beard=True)` nutzt die vorhandene Erkennung für verbundene Bärte (`beard_triangles(refine=True)`, bisher nur in der Teile-Ansicht), von `hair_swap.swap_hair` verwendet. Gemessen an 32 Spender-Faces (Mod-Ordner nur lesend, Spieltest-Ordner): bei den 30 ohne solchen Bart ändert sich nichts (gleiche Zahl sichtbarer Haar-Dreiecke), bei 153024 und 133363 sind 0 Dreiecke unter Mundhöhe übrig und das Haupthaar (1.908 Dreiecke über y 1,70) bleibt. Mit „Bart des Spenders mitnehmen“ an kommt der Bart weiter mit (in der Haarfarbe). 1 neuer Test.
- Die Foto-Erstellung (`tools/photo2face.py`) nutzt weiter die bisherige Erkennung; ihre automatische Spenderwahl lässt Spender mit Bart ohnehin aus. Bei einem von Hand gewählten Spender mit Vollbart gilt dort noch die alte Einschränkung. Im Spiel nicht geprüft.

## Phase 27 – Befehl „Haut angleichen“ im 3D-Editor (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Neuer Knopf „Haut angleichen …“ im 3D-Editor (rechte Spalte unter „Haartausch“). Er wendet die Hautschritte der Foto-Pipeline auf ein bestehendes Face an: Hautton ausgleichen (`skintone.even_skin_tone`, greift bei gleichmäßiger Haut von selbst nicht ein), Glanz an Brauen und Lidern dämpfen (`calm_eye_surround`) und Farbton an Brauen und Lidern angleichen (`match_eye_hue`). Jeder Schritt lässt sich abwählen.
- Neu: `faceforge/skin_match.py` (`match_skin`, `write_copy`; ändert nur `face_bsm_alp`, Alpha bleibt, Ergebnis in eine Kopie über `texture_studio.import_png`, Original unberührt, Fehler wenn nichts zu ändern ist), `faceforge/skin_match_ui.py` (Fenster mit Vorschau am 3D-Kopf, Vorher/Nachher-Umschalter, „In Kopie schreiben“), 12 Texte `sm_*` in 27 Sprachen (25 von mir übersetzt, nicht von Muttersprachlern geprüft), Einträge in `update_installer.py` (Pflichtdateien ab 0.66.0b12), `tests/test_skin_match.py` (4 Tests). Gesamt: 280 Tests OK.
- Geprüft an einem Foto-3-Face ohne Farbton-Regel (Spieltest-HautGlanz): jeder Lauf unter 1 s; die Vorschau im echten Fenster zeigt „Fleckigkeit 2,85 → 2,64“ und „Glanz bis zu 5 Helligkeitsstufen gedämpft“, der orange Lidton ist in der Vorschau weg. Im Spiel nicht geprüft.

## Phase 28 – Ein-Klick-Automatik für die Regler im 3D-Editor (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Im Regler-Kasten „Haar/Bart anpassen“ steht oben der Knopf „Automatisch anpassen (1 Klick)“ (aktiv, wenn eine Haar- oder Bartgruppe gewählt ist). Er sucht die Einstellung innerhalb der bestehenden Grenzen (±5 mm, 95–105 %, ±5°), bei der die freien Teile der Gruppe im Mittel am nächsten an der Haut liegen, trägt sie auf die Regler ein und legt sie als einen Undo-Schritt ab. Die Grenzen und das Abstandsbudget (2 mm) gelten weiter.
- Neu: `hair_transform.auto_adjust` / `fit_cost` (Koordinatensuche ohne Zufall, höchstens 1.500 Punkte je Gruppe, Abstand über 10 mm zählt als 10 mm, Punkte auf der Haut bleiben außen vor; nie schlechter als neutral), `Workspace.auto_fit`, 4 Texte `hair_auto_*` in 27 Sprachen (25 von mir übersetzt, nicht von Muttersprachlern geprüft), `tests/test_hair_fit.py` (3 Tests).
- Gemessen an drei echten Faces: etwa 2 s je Gruppe; mittlerer Abstand zur Haut Haar 6,7 → 5,9 mm, Bart 4,2 → 3,6 mm, Haar des Foto-3-Faces 8,1 → 7,2 mm. Wo keine Haut zum Messen vorhanden ist (z. B. kein Bart), meldet der Knopf das, statt zu raten. Im Spiel nicht geprüft; die Wirkung ist klein, weil die Grenzen klein sind.
- Offen: Prüfung der Vergleichsansicht, ob das Foto richtig über dem Spender liegt, und automatische Suche eines passenderen Spenders (BLOCKED bis zur Planung).

## Phase 29 – Passung Foto/Kopf prüfen und passenderen Kopf suchen (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Die Vergleichsansicht „Foto und 3D-Kopf vergleichen“ nennt jetzt einen **Passungswert** (Prozent der Gesichtshöhe, kleiner ist besser): Wurzel aus dem Mittel der Proportionsunterschiede (Breite, Augen, Nase, Mund, Kiefer) und der Restabstände der acht Ankerpunkte nach der Ähnlichkeits-Anpassung. Bewertung: bis 4 gut, bis 7 mittel, darüber schwach (anfangs 5/9, nach der Messung unten verschärft) (`photo_compare.measure`, `verdict`, `GOOD`, `WEAK`).
- Neuer Knopf **„Passenderen Kopf suchen …“** (nach einem Foto-Vergleich aktiv): `candidate_heads` nimmt die Basis-Köpfe nach Hautton aus dem Haar-Index (ohne Index die Faces im Nachbarordner), `rank_heads` rendert jeden Kopf von vorn, misst die Passung auf dem Foto und sortiert (Wert = Passung + 0,25 × Hautton-Abstand). Eine Auswahlliste zeigt die Köpfe; Auswahl legt das Foto über diesen Kopf. Es wird nichts geschrieben oder verändert; die Wahl des Basis-Kopfes für die Erstellung bleibt Handarbeit (Ordner-ID steht in der Liste).
- 11 neue Texte `cmp_*` in 27 Sprachen (25 von mir übersetzt, nicht von Muttersprachlern geprüft), `tests/test_photo_fit.py` (5 Tests).
- Gemessen: eigenes Face mit seinem Foto 1,7 (gut); zwölf andere Köpfe auf demselben Foto 4,3 bis 8,6, sechs Sekunden für zwölf Köpfe. Im echten Fenster mit Foto 2 geprüft (Passung, Suche über 24 Köpfe, Auswahl, Überlagerung). Der Haar-Index des Quellordners ist leer, der Weg über den Index ist nur mit künstlichem Index getestet. Ob ein „guter“ Kopf im Spiel auch besser aussieht, ist nicht geprüft.
- **Schwellen nachgeprüft (28 echte Paare):** Foto und fertiges Face aus dem Hansa-Rostock-Satz (Mod-Ordner nur lesend, Fotos aus den `_info.json`), alle 28 × 28 Kombinationen gemessen. Eigenes Face: Median 2,1, 90 % ≤ 3,5, Maximum 7,6; fremde Köpfe: Median 4,9, 10 % ≤ 2,6, Maximum 12,9. Der eigene Kopf ist in 18 von 28 Fällen der beste, in 23 unter den besten drei (Rang 1–3). Mit 5/9 hätten 52 % der fremden Köpfe „gut“ bekommen, mit 4/7 nur 34 % bei 89 % „gut“ für die eigenen (4 % schwach: ein Ausreißer, 245439 mit 7,6 bei frontalem Foto, und 205776 mit 6,8 liegt knapp darunter). Deshalb jetzt 4/7; 3/6 hätte 7 % der eigenen Köpfe als schwach eingestuft. Der Passungswert zeigt Proportionen und Ankerpunkte, aber nicht Haarform oder Hautton; er ersetzt die Suche nach Hautton nicht, sondern ergänzt sie.
- **Basis-Kopf übernehmen:** Unter der Kopfliste gibt es den Knopf „Als Basis-Kopf übernehmen“ (aktiv, wenn ein anderer Kopf als das geöffnete Face gezeigt wird). Er setzt das Feld „Basis-Kopf (ID)“ auf der Fotos-Seite auf die Ordner-ID des Kopfes (liegt der Ordner nicht in den aktiven Gesichter-Ordnern, auf den vollen Pfad) und speichert die Einstellungen sofort (`FaceForge.use_base_head`, über den Haken `photo_compare_ui.use_head`). Die Wahl gilt für alle neuen Faces; „Automatisch“ im Feld stellt die Hautton-Suche wieder ein. 2 neue Texte in 27 Sprachen, 3 neue Tests (`UseHeadTests`). Im echten Fenster geprüft (Wahl, Knopf, Rückmeldung); der Schreibweg in die Einstellungsdatei der ganzen Anwendung und eine Erstellung mit dem gewählten Kopf wurden nicht durchgeklickt.
