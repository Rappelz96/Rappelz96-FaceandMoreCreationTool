# Entwicklungsbericht v0.69.2 → v0.70 (Phase A–C, noch kein Code für 0.70)

Stand: Release v0.69.2 plus eine ungepushte Änderung (Mundbreite bei lachenden Fotos, `faceforge/reshape.py`).
Statuslabels: IMPLEMENTED / TESTED / PLANNED / BLOCKED / IN-GAME NOT VERIFIED.

## 1. Architekturübersicht (gemessen)
- Python 3 / Tkinter, Windows. `FaceForge.pyw` (3661 Zeilen, Hauptfenster) + `faceforge/` (99 Module, ca. 20 200 Zeilen) + `pesfmt/` (10 Module, ca. 1 560 Zeilen: FPK, FMDL, FTEX, Face-Ordner) + `tools/` (CLI, u. a. `photo2face.py`, Update-Installer) + `tests/` (56 Dateien, 308 Tests, alle OK).
- Schichten: `pesfmt` (Formate) → `head`/`raster`/`gpu_raster`/`model_viewer` (Darstellung) → `workspace` (3D-Editor) → Fenster (`*_ui.py`). Foto-Pipeline: `landmarks`, `reshape`, `phototex`, `skintone`, `hairmatch`, `hair`.
- Gemeinsame Datenbasis heute: Face-Ordner im Dateisystem, `cache/asset-library/index.json`, `cache/hair_index.json`, Projekte (`projects.py`, Snapshots).

## 2. Funktionsübersicht gegen die 1.0-Module
| Modul | Bestand | Stand |
|---|---|---|
| Face Creator | Foto→Face (`photo2face`), 3D-Editor mit Sculpt, Eye-Editor, Befehle/Ein-Klick | IMPLEMENTED, TESTED, teils IN-GAME VERIFIED (1 Face) |
| UV & Texture Studio | `texture_studio` (Kanäle, PNG-Export/Import in Kopie), `texture_layers` (Ebenen: Position, Skalierung, Drehung, Deckkraft, Multiplizieren, Spiegeln, JSON, Raster/Einrasten) | IMPLEMENTED, TESTED; Ebenen IN-GAME VERIFIED (sichtbar) |
| Hair & Beard Composer | `hair_parts`, `hair_transform`, `hair_swap(_ui)` mit Kategorien/Bibliothek (1126 Frisuren), Farben, Vorlagen | IMPLEMENTED, TESTED, 1 Face im Spiel |
| Player Composer | `players`, Teams, Team-Felder | teilweise |
| Database & Miniface Studio | `asset_catalog`, `miniface_studio`, `miniface_batch`, `projects` | IMPLEMENTED, TESTED |
| AI Creation Studio | Landmarken (MediaPipe), FLAME-Prior, Fotoanalyse | IMPLEMENTED; Ergebnisse sind prüfbar |
| Game Integration Center | `game_center` (Journal, Rückgängig), `export_check`, `delivery` | IMPLEMENTED, IN-GAME VERIFIED für Installation + Rückgängig |

Wichtig: Das Ebenen-System, das 0.70 fordert, **existiert bereits** (Phase 14). Es wird ausgebaut, nicht neu geschrieben.

## 3. Technischer Zustand
- Tests 308/308 OK (70 s). Kompatibilitätsprüfung älterer Tags und Update-Kette laufen vor jedem Release.
- Eingefrorene Dateien: `commands.py` (v0.50.0-Blob), `touch_panel.py` (v0.51.0-Blob), wegen älterer Updater.
- Technische Schulden: `FaceForge.pyw` sehr groß (3661 Zeilen); `workspace.py` 1010 Zeilen; Übersetzungen (25 Sprachen) nicht muttersprachlich geprüft; CPU-Reste im Rendering (Haar-Blending, Beleuchtung).

## 4. GPU-Implementierung
`gpu_raster.py` (moderngl/OpenGL): Rasterisierung, Interpolation, Texturabfrage; Thread-lokaler Kontext, stiller CPU-Fallback, abschaltbar (`FACEFORGE_GPU=0`, Performance-Modus). Gemessen auf RTX 4070 Laptop: 1024 px 1,86 → 0,8 s, 1600 px 4,2 → 1,84 s; Bild identisch zur CPU (mittlere Differenz 0,005). Lücke: kein automatischer CPU/GPU-Paritätstest für Texturschichten; Ebenen-Compositing läuft komplett auf der CPU (NumPy).

## 5. 3D-Vorschau
Gestufte Neuberechnung (Profile fast/balanced/best), Lidlinien-basierte Augen, Overlays, Hilfe-Knopf. Ebenen-Studio zeigt aber nur die 2D-Textur, **nicht** den 3D-Kopf live (Lücke für 0.70.3).

## 6. Texturverarbeitung
`ftex.Ftex.to_bytes_with` schreibt Format, Mips und Chunking der Originaltextur und prüft die Größe (Fehler bei Abweichung). Ebenen verändern nur RGB, der Alphakanal bleibt (Bedeutung je Textur verschieden, nicht erfunden). Lücken: keine echte UV-Insel-Karte des Meshes (nur Texturraster), kein Undo/Redo im Ebenen-Studio, keine Gruppen/Masken, Mipmaps werden beim Schreiben komplett neu berechnet.

## 7. Exportpipeline
`export_check` (nichts wird geschrieben), `delivery.target_path`, Game Center mit Journal; Import schreibt nur in eine Kopie, Originale bleiben unberührt. Keine Änderung nötig; 0.70 nutzt sie unverändert.

## 8. Abgleich mit 1.0
Vorhanden: alle 7 Bereiche in Teilen. Größter Abstand: gemeinsame Datenbasis (Module sprechen über Ordner/JSON, nicht über ein gemeinsames Modell), Player Composer (Körper/Accessoires nicht geprüft → BLOCKED bis Datenstrukturen belegt), Spielverifikation (fast alles aus 0.69.x ist IN-GAME NOT VERIFIED).

## 9. Wichtigste Risiken
1. Neue Textur-Features ohne Spieltest (Ebenenlage exakt wie Vorschau ist nicht bestätigt).
2. Änderungen an Dateien, die ältere Updater kennen, brechen das Update (Kompat-Check fängt es ab).
3. GPU/CPU-Abweichungen bei neuen Shadern.
4. Foto→Face ist durch den Spenderkopf begrenzt (Mund, Kinn-/Stirnhöhe).
5. Grosse Bibliotheken: Hintergrundladen vorhanden, aber nicht für alle Fenster.

## 10. Vorschlag Version 0.70 (nur Plan, wartet auf Freigabe)
| # | Paket | Module | Aufwand | Abhängigkeit | Risiko | Test |
|---|---|---|---|---|---|---|
| 70.1 | Undo/Redo + Ebenen nach oben/unten im Ebenen-Studio | `texture_layers(_ui)` | klein | – | gering | Unit-Tests, Historientiefe |
| 70.2 | UV-Karte: Mesh-UV-Dreiecke (aus FMDL) über der Textur, Bereiche hervorheben, Auflösung/Format anzeigen | neu `uv_map.py`, `texture_layers_ui` | mittel | FMDL-UVs lesen (vorhanden in `head`) | mittel (Mehrfach-UV-Sets) | echte Faces, Vergleich Ebene↔Kopf |
| 70.3 | 3D-Live-Vorschau der Ebenen (`texture_overrides` in `Scene` existiert) | `workspace`, `model_viewer`, `texture_layers` | mittel | 70.1 | mittel | GPU/CPU-Vergleich, Zeitmessung |
| 70.4 | Ebenen-Compositing optional per GPU (CPU-Fallback, Paritätstest) | `gpu_raster` | mittel | 70.3 | mittel | Bildvergleich Toleranz ≤ 2 |
| 70.5 | Exportvalidierung für Ebenen (Auflösung, Format, Alpha, Backup) | `export_check`, `texture_studio` | klein | – | gering | Unit + echte Faces |
| 70.6 | Spieltest: Ebene im Spiel, Lage gegen Vorschau | Nutzer | – | 70.1–70.5 | – | nur mit Nutzerwort „einspielen“ |

Tutorial und Tour werden mit jedem Paket erweitert (27 Sprachen).

## Nebenergebnis dieses Gesprächs: Mundbreite bei lachenden Fotos (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
`reshape.py`: Bei Lach-Mimik wird die Mundbreite des Fotos um die Lach-Verbreiterung (22 %) zurückgerechnet und (max. ±15 % gegenüber dem Spender) übernommen. Messung an 6 Fotos: Männel-Foto Mund 21,5 → 13,4 %, Mittel 4,97 → 4,40 %; die 5 übrigen Fotos (kein Lachen) unverändert. Test-Suite 308 OK. Rest-Abweichung des Mundes bleibt durch Spenderkopf begrenzt.
