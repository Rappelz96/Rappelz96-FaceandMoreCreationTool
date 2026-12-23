# Next-Generation-Plan (Stand 0.87.1, 2026-12-23)

Grundlage: Modulliste und Modulbeschreibungen (ca. 25.500 Zeilen in faceforge/, 4.050 in FaceForge.pyw),
Startseite im echten Fenster, Designcode. Nicht jede Datei wurde Zeile für Zeile gelesen; vor jeder Phase wird
der betroffene Teil geprüft. Python/Tkinter, JSON-Dateien, keine Datenbank, offline.

## 1. Vorhanden

| Wunsch | Stand |
|---|---|
| Dark Theme | 6 Designs; neu: „Graphit“ |
| Dashboard | Schnellzugriff, Status, Weg-Anzeige, letzte Faces/Projekte/Exporte, Diagnose |
| 3D-Workspace | Orbit, Pan, Zoom, 8 Ansichten, Tasten, Regler, Lichtrichtung, Material, Drahtgitter, Screenshot (PNG) |
| Face Preview | Foto in Ecke/darüber mit Transparenz, Seitenfoto, Vorher \| Nachher, Foto-Vergleich mit Überblendregler |
| Face Editing | Gesichtserkennung, Fotoaufbereitung (Licht, Farbe), Editor-Profile und Sammelanwendung |
| Haare/Bart | Hair Studio, Frisurenbibliothek, Favoriten, Farbe, Skalieren/Drehen, Bart vom Spender |
| Tattoo & Skin | Layer Studio: PNG-Ebenen, Transparenz, Drehen, Skalieren, Rückgängig; Hautton und Hautglättung |
| Miniface | Studio (Zoom/Verschieben, Backup), Sammel-Erstellung per CSV |
| Batch | Team/Liga, Vorschau, Foto-Check, Bericht, Fehlgeschlagene neu bauen, Überspringen |
| Assets | Asset-Browser für Gesichterordner, Face-Packs, Frisuren |
| Qualität | Foto-Check (Größe, Drehung, Neigung, Ausdruck, Schärfe, Licht), Face-Prüfung (Dateien, Texturen) |
| Spiel | Mod-Ordner finden, Installation mit Protokoll und Rückgängig, Export-Prüfung |

## 2. Verbesserungswürdig
- Oberfläche: viele gleichgewichtige Knöpfe; 3D-Workspace mit Seitenleisten und drei Werkzeugzeilen.
- Foto-Werkzeuge (Drehen, Spiegeln, Zuschneiden, Helligkeit/Kontrast/Schärfe von Hand) liegen nicht an einer Stelle.
- Batch: Abbrechen gibt es, Pause/Fortsetzen nicht.
- Asset-Browser ohne Favoriten für alle Arten und ohne Drag-and-drop in Werkzeuge.

## 3. Fehlt
- Große 3D-Ansicht (Seitenleisten ausblenden), sanfte Kamerafahrten, „Zoom aufs Gesicht“.
- Manuelles Setzen von Augen- und Mundpunkten.
- Vergleich mehrerer Gesichter nebeneinander.
- Minifaces: fehlende und doppelte finden.
- Batch-Pause.

## 4. Grenzen und Risiken
- **Updater:** Eine frisch geladene 0.87.0 lehnt Änderungen an diesen Dateien ab: batch_report, blender_launch,
  camera_panel, commands_more, eyeballs, gpu_raster, gpu_view, hair_embed, hair_studio(_ui), head_match, likeness,
  local_cache, measures, photo_light, player_match, scan_*, shape_model, skin_fit, skin_from_photo(_ui),
  team_batch(_ui), uv_map, view_schedule, viewport_photo, whats_new, window_memory. Erweiterungen daran kommen in
  neue Dateien (wie view_polish.py). Außerdem eingefroren: commands.py, touch_panel.py.
- **Tkinter** kann keine echten Schatten, keine frei gerundeten Panels und keine flüssigen UI-Animationen.
  Ein Blender-ähnliches Aussehen dieser Art bräuchte ein neues UI-Framework, also einen Neubau (nicht geplant).
- **Mehrere Lichtquellen:** der Renderer kennt eine Richtung plus Umgebungslicht; mehr hieße gpu_view/head ändern.
- **Haaransatz, Haarteile frei formen:** hängt an Mesh und UV der Spielmodelle; erst an Testkopien messen.
- Nichts davon ist im Spiel geprüft, solange es nicht ausdrücklich dort steht.
- Performance: keine Änderung ohne Messung.

## 5. Phasen (jede endet lauffähig, mit Tests, Update-Test und eigener Version)
| Phase | Inhalt | Meine Arbeitszeit grob |
|---|---|---|
| A | Design „Graphit“ (fertig), Startseite aufräumen, Symbole und Abstände vereinheitlichen | 30 min |
| B | 3D-Workspace: große Ansicht (Taste F), Zoom aufs Gesicht, sanfte Kamerafahrt, Werkzeugzeilen ordnen | 30–45 min |
| C | Foto-Werkzeuge an einer Stelle: Drehen, Spiegeln, Zuschneiden, Regler, Augen/Mund korrigieren | 45–60 min |
| D | Batch-Pause, Minifaces fehlend/doppelt, Gesichter vergleichen | 45 min |
| E | Asset-Browser: Favoriten, Drag-and-drop | 30 min |
| F | Messen und Optimieren, vollständige Prüfung | 30 min |

Regeln: nichts Vorhandenes entfernen oder doppelt bauen; keine neuen Abhängigkeiten; Tutorial (27 Sprachen) und
Changelog je Version; Veröffentlichung nur nach Freigabe.
