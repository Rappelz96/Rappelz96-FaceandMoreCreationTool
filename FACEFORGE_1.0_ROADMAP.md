# FaceForge 1.0 – Roadmap und Audit

Produktname unverändert: **Rappelz96 FaceandMoreCreationTool**. Basis: v0.52.0 (main, Commit 7ddee15) plus ungetestete lokale Ergänzung `ui_help_new` (Hilfetext, 27 Sprachen, 105 Tests grün, nicht committet).
Dies ist das **eine zentrale Planungsdokument**. Ältere Pläne in `docs/` (Player-Creation-Studio, Beta3-Entwicklungsplan, Phase-4-5-Audit, V050-Audit) bleiben als Historie bestehen und werden hier nur referenziert, nicht kopiert.

**Methode und Grenzen des Audits:** statische Durchsicht von Dateistruktur, Modul-Docstrings, Zeilenzahlen, Tests und vorhandenen Dokumenten sowie gezielte Suchen im Code. Funktionen wurden in diesem Audit **nicht neu ausgeführt**; „IMPLEMENTED“ stützt sich auf vorhandenen Code, Tests (105 grün) und die Übergabe (Nutzertest im Spiel: vieles funktioniert). In-Game-Verhalten ist nur dort belegt, wo es die Übergabe nennt.

## 1. Architekturüberblick

| Schicht | Module | Umfang |
|---|---|---|
| Hauptprogramm | `FaceForge.pyw` (4.391 Zeilen; Klassen `LanguagePicker`, `App` mit ~114 Methoden, `SetupWizard`; Text-Dict `T` für DE/EN) | Monolith: UI-Aufbau, Worker-Steuerung, Einstellungen (`settings.json`, `DEFAULTS`) |
| UI-Gerüst | `shell.py`, `pages.py`, `ui_style.py` (Themes Cyber, Studio hell/dunkel u. a.), `pack_ui.py`, `project_ui.py`, `update_ui.py`, `performance_ui.py`, `photo_enhance_ui.py`, `dropfiles.py` | Tkinter/ttk |
| 3D | `head.py`, `raster.py` (NumPy-CPU-Rasterizer), `model_viewer.py`, `workspace.py`, `sculpt.py`, `commands.py`, `touch_panel.py` | nur CPU |
| Formate | `pesfmt/` (fpk, fmdl, ftex, vertex, face, face_diff, obj, preview) | PES 2021; unbekannte FMDL-Felder bleiben erhalten |
| Foto → Face | `tools/photo2face.py`, `imageprep.py`, `photocheck.py`, `landmarks.py` (MediaPipe), `depth.py` (Depth Anything V2 Small), `flame_prior.py` (FLAME 2023 Open), `reshape.py`, `phototex.py`, `sidephoto.py`, `skinlight.py`, `skinstage.py`, `scalp.py`, `eyeshade.py` | |
| Editor | `tools/touchup.py`, `tools/retouch.py`, `sliders.py`, `editor.py`, `editor_preview.py`, `eye_editor.py` | |
| Haar/Bart | `hair.py`, `hairmatch.py`, `tools/hair_gallery.py` | Spender-Transplantation |
| Bibliotheken | `asset_catalog.py`, `asset_browser.py`, `face_packs.py`, `players.py`, `teams.py` | |
| Projekte | `projects.py` (versioniert, content-addressed), `project_faces.py`, `project_ui.py` | |
| Export/Validierung | `exports.py` (Miniface), `delivery.py`, `blender_export.py`, `quality.py`, `repair.py`, `setupcheck.py`, `job_errors.py` | |
| Updates | `updates.py`, `update_installer.py` (Manifest, SHA-256, Rollback), `tools/install_update.py`, `.github/compat.ps1`, Publish-Workflow | |
| Sprachen | 27 Sprachen: DE/EN in `T`, übrige 25 in `lang/*.json` | |

Abhängigkeiten (`requirements.txt`): mediapipe 1.4.0, numpy 2.3.5, Pillow 12.3.0, opencv-contrib 5.1.0.95, onnxruntime 1.32.0, packaging. Laufzeit: Python 3.12 (portabel). Keine neue Abhängigkeit nötig für 0.60.

## 2. Funktionsinventar (Status)

IMPLEMENTED = funktionsfähig; PARTIAL = unvollständig; IMPROVE = funktioniert, braucht Ausbau; MISSING; DEPRECATED.

### A Core Face Creation
| Funktion | Status | Belege / Lücke |
|---|---|---|
| Foto → Face, FLAME-Prior | IMPLEMENTED | `photo2face`, `flame_prior`; Nutzertest im Spiel |
| Proportionen/Formregler | IMPLEMENTED | `sliders`, `reshape`, `touchup` |
| Profile, Verlauf, Undo/Redo, Vorher/Nachher | IMPLEMENTED (verteilt) | `editor.py`, siehe Duplikat D1 |
| Foto-Verbesserung | IMPLEMENTED | `imageprep`, `photo_enhance_ui`, Tests |
| Augen | IMPROVE | `eye_editor`, `eyeshade`; Nutzer: besser geworden, weiter beobachten |
| Türkise Hautpixel | IMPROVE | neu gebaute Faces automatisch repariert; alte Faces nur manuell |
| Rote Flecken Wange (Face 129084) | OPEN | nicht untersucht |

### B Advanced 3D Studio
| Funktion | Status | Belege / Lücke |
|---|---|---|
| 3D-Viewport (CPU), Kamera, 4 Modi, Mesh-Isolation, UV0-Overlay, PNG | IMPLEMENTED | `workspace`, `model_viewer` |
| 3D im Hauptfenster | PARTIAL | nur kurz gesehen |
| Sculpting MOVE/SMOOTH/INFLATE/FLATTEN, Symmetrie (x=0), Undo | IMPLEMENTED | `sculpt.py`, `test_sculpt` |
| GPU-Rendering | MISSING | `performance.py` nutzt GPU nur für ONNX/OpenCV |
| Hair/Beard-Mesh-Manipulation | MISSING | nur Spenderwechsel |
| Kamera-/Viewport-Presets | IMPLEMENTED | `VIEWS`/`view()`/Reset in `workspace.py` (im 0.60-Audit bestätigt); Original-Vergleich (A/B) gebaut; am echten Face im Tk-Fenster per Skript geprüft (Original = Ausgangsbild, gesculptet ≠ Original, Pinsel im Vergleich gesperrt, Face-Dateien unverändert); Bedienung per Maus nicht geprüft |
| Skelett/Weights anzeigen | MISSING | |

### C Hair & Beard Composer
| Spenderwechsel, Filter, Farbe, Bartentfernung, Glatze | IMPLEMENTED | `hair`, `hairmatch`, `scalp` |
|---|---|---|
| Unabhängige Haar-/Bart-Komponenten, Position/Rotation/Skalierung | MISSING | braucht Material-/Bone-Validierung |
| Hairline-Übergang, Komponenten-Presets, Kompatibilitätsprüfung | PARTIAL | UV-Kompatibilität in `hairmatch`; Presets fehlen |

### D Appearance & Texture Studio
| FTEX/DDS lesen/schreiben, Hautfarbe, Retusche, Foto-Texturprojektion | IMPLEMENTED | `pesfmt/ftex`, `phototex`, `retouch` |
|---|---|---|
| UV-Ansicht (nur Anzeige) | PARTIAL | `model_viewer` |
| Layer-Editor, PNG-Overlays, Tattoos, Narben, Alpha/Material-UI | MISSING | keine Tattoo-Implementierung (nur Treffer in `hairmatch`/`photo2face` bei Suche, kein Feature) |

### E Full Player Composer
| Projekte/Versionen/Teams | IMPLEMENTED | `projects`, `teams` |
|---|---|---|
| Body, Accessoires, Komponentenbibliotheken, zentrale Vorschau | MISSING | reale Body-/Accessory-Dateien noch nicht untersucht |

### F AI Creation Studio
| Foto-Prüfung, Landmarks, Tiefe, Haar-Vorschläge | IMPLEMENTED | `photocheck`, `landmarks`, `depth`, `hairmatch` |
|---|---|---|
| Mehrfoto (Seitenfotos) | PARTIAL | `sidephoto`; Qualität nicht gemessen |
| KI optional/abschaltbar | IMPROVE | prüfen, ob Modelle nur bei Bedarf geladen werden (`depth._cache`, `lru_cache` in flame_prior) |

### G Player Database & Miniface
| Player.bin lesen (312-Byte-Datensätze, PES 2021), ID-Zuordnung | IMPLEMENTED | `players.py` |
|---|---|---|
| Miniface aus Foto | IMPLEMENTED | `exports.py` |
| Miniface-Editor, Stapel, Vorlagen, CSV, Konfliktanalyse | MISSING/PARTIAL | |

### H Game Integration Center
| Native Face-Ordner/ZIP-Export, Blender-Arbeitskopie | IMPLEMENTED | `delivery`, `blender_export` |
|---|---|---|
| Updater mit Backup/Rollback (für das Programm selbst) | IMPLEMENTED | `update_installer`, compat.ps1 |
| Spielprofile PES 2021 / Football Life getrennt | MISSING | Football Life nur in Dokumenten; kein Parser, keine Formatdaten, **nichts erfinden** |
| Spielinstallationserkennung, transaktionaler Spiel-Export, Rollback für Spieldateien | MISSING/PARTIAL | `setupcheck` findet Face-Ordner |
| Validierung vor Installation | PARTIAL | `quality`, `repair`, `setupcheck` |

### Querschnitt
| Modernes UI (6 Bereiche, 3+ Designs, Hilfe F1, Tastenkürzel, Galerie, Drag-and-drop) | IMPLEMENTED | Export-Seite und Dialoge in Studio-Designs nicht gesichtet |
|---|---|---|
| 27 Sprachen | IMPLEMENTED | nicht muttersprachlich geprüft |
| Performance-Einstellungen/Monitor | IMPLEMENTED | `performance*` |
| Tests | IMPROVE | 105 Tests, 15 Dateien; UI-, Worker- und Export-Pfade kaum automatisiert |
| DEPRECATED-Kandidaten | zu prüfen | `Start_FaceForge.bat` vs. `Rappelz96 FaceandMoreCreationTool starten.bat`; Release-Notes-b6..b9 (nur Historie) |

## 3. Lückenanalyse (Priorität)
1. Hair/Beard-Komponenten und Texture-Layer sind die größten fehlenden Kernfunktionen, brauchen aber geprüfte Material-/Bone-/Slot-Kenntnis.
2. GPU-Viewport fehlt; CPU-Raster ist für Sculpting-Qualität der Engpass.
3. Football-Life-Unterstützung ist nur Absicht, keine Basis (Formate unbekannt).
4. Test- und Verifikationslücke: Nutzerdaten, reale Spielinstallationen und Export-Roundtrips sind nicht automatisiert prüfbar im Repo (keine Spieldateien enthalten).

## 4. Duplikate und Überlappungen
| Nr. | Befund | Empfehlung |
|---|---|---|
| D1 | **Geklärt (0.60-Prüfung): kein Handlungsbedarf.** Parameter-Undo/Redo nutzt bereits eine Klasse (`editor.History`) in `FaceForge.pyw` (2×) und `touch_panel.py`. `sculpt.py` hat einen eigenen Mesh-Diff-Stapel (anderer Datentyp, kein Parameterzustand), `workspace.undo()` ist nur ein Weiterleiter. Zusammenlegen würde Risiko ohne Nutzen bringen. | belassen; Audit-Annahme „vier Implementierungen“ war zu grob |
| D2 | **Geklärt: bereits eine Quelle.** Regler, Bereiche und Grenzen stehen nur in `editor.CONTROLS` (`COLOUR_CONTROLS`/`SHAPE_CONTROLS`); Dialog, `touch_panel.py` und `tools/touchup.py` importieren sie. Nur die UI-Aufbauten sind getrennt (bewusst: Dialog vs. 3D-Tab). | belassen |
| D3 | `FaceForge.pyw` (4.391 Zeilen) bündelt UI und Ablauf; `pages.py`/`shell.py` zeigen die Richtung | schrittweise Auslagerung bei jedem Meilenstein, kein Big-Bang |
| D4 | DE/EN im Dict `T`, übrige Sprachen in JSON (zwei Quellen) | bewusst festgelegt (Festlegung); nicht ändern, aber Konsistenztest für fehlende Schlüssel in allen 27 Sprachen ergänzen |
| D5 | Mehrere ältere Pläne in `docs/` | durch dieses Dokument ersetzt als Planungsquelle; Querverweise statt Kopien |
| D6 | 53 `except Exception` | stichprobenartig auf verschluckte Fehler prüfen, kein pauschales Umschreiben |

Nichts davon wird ohne Abhängigkeitsprüfung entfernt oder zusammengelegt.

## 5. Ressourcenoptimierung (Befunde, noch nicht gemessen)
- 3D vollständig auf CPU (NumPy); große Meshes → Rasterzeit; vorhandene gekoppelte Renders (`workspace`: coalesced) beibehalten.
- Modelle (MediaPipe, Depth, FLAME) laden nach Bedarf (`lru_cache`, `_cache`); zu prüfen: Freigabe nach Gebrauch.
- Asset-Scan nutzt Cache nach Metadaten (`asset_catalog`); Packs inkrementell halten.
- Windows-Paket ~282 MB, Update-Paket ~149 Dateien: Updater lädt nur Geänderte (Manifest).
- Vor jeder Optimierung zuerst messen (Zeit/RAM je Funktion), Qualität nie opfern.

## 6. Technische Voraussetzungen und Risiken
- **Updater-Falle:** neue Dateien in `KNOWN_PROGRAM` (und ggf. `manifest_data`); `touch_panel.py` byte-identisch zu v0.51.0; vor Release `.github/compat.ps1`.
- Kein System-Python/gh; Laufzeit des portablen Pakets (nur lesend, `-B`).
- GPU-Viewport: neue Abhängigkeit nur mit nachgewiesenem Nutzen (z. B. Vergleich gegen `raster.py`); Tkinter-Einbettung ist die Hürde.
- Hair/Texture/Body: reale Beispieldateien und In-Game-Tests des Nutzers nötig; keine erfundenen Formatdaten.

## 7. Empfohlene Reihenfolge
Die Roadmap-Meilensteine des Master-Prompts bleiben die Richtung, mit Anpassungen aus dem Audit:

| Version | Inhalt | Anmerkung |
|---|---|---|
| 0.52.1 (optional) | Hilfetexte Galerie/3D/Drag-and-drop, Fixes aus offenen Punkten (Wangenflecken, Studio-Design-Sichtung) | Zustimmung nötig |
| 0.60 (in Arbeit) | Architektur-Aufräumen (D1/D2 geprüft: schon zentral; offen D3, D4), 3D-Workspace + Sculpting-Verbesserungen, Messbasis für Performance, A/B-Vergleich. **Erledigt:** Messbasis `tools/benchmark.py` (Ladezeit, Renderzeit je Modus/Größe, Speicher; nur lesend; Referenz Face 17645: 4.105 Vertices, 6.182 Dreiecke, textured 144 ms @256 / 529 ms @512, solid 36 / 126 ms, Spitzenspeicher ~84 MB; Messung auf Nutzer-PC, nur eine Probe), Original-Vergleich im 3D-Fenster (Checkbox, `workspace.py`, Test), Sprachschlüssel-Test `tests/test_languages.py` (25 Sprachen, Schlüssel + Platzhalter). **Befund:** `missing_ids` ist in allen 25 Sprachen ohne `{n}` (Textabweichung zu DE/EN, bekannte Ausnahme im Test, später übersetzen) | baut auf `workspace`, `sculpt`, `commands` |
| 0.65 | Hair & Beard Composer | erst Material-/Bone-Untersuchung an realen Faces |
| 0.70 | UV/Texture Studio (Ebenen, PNG-Overlay) | Basis `ftex`, `phototex`, `retouch` |
| 0.75 | Player Composer | Body/Accessoires nur nach Formatprüfung |
| 0.80 | Datenbank & Miniface-Studio | `players`, `exports` erweitern |
| 0.85 | AI Creation Studio (optional, abschaltbar) | Mehrfoto-Messung |
| 0.90 | Game Integration Center | PES 2021 zuerst; Football Life nur nach Formatprüfung |
| 0.95 | Integration, Optimierung, Kompatibilitätstests | |
| 1.0 | Stabil | Abnahmekriterien Abschnitt 9 |

## 8. Prozess je Aufgabe
Relevanten Code lesen → Abhängigkeiten → kleinste kohärente Änderung → Tests → Regression (`compat.ps1`) → Messung → Doku und diesen Status aktualisieren. Commit/Push/Veröffentlichung nur mit Zustimmung; Releases als Stable; Originale nie überschreiben; abwärtskompatibel ab 0.44.

## 9. Abnahmekriterien 1.0
Module arbeiten zusammen; bestehende Funktionen intakt; Kernabläufe getestet; Spielexporte validiert (reale Installationen); Nutzerdaten erhalten; keine kritischen Duplikate; Ressourcenverbrauch angemessen; Doku = Realität; keine kritischen Fehler.

## 10. Offene Punkte (Stand 20.12.2026)
- Hilfetext `ui_help_new` lokal fertig, nicht committet.
- Veröffentlichtes Windows-Paket nicht heruntergeladen/gestartet; Drag-and-drop nur simuliert; Export-Seite, Hilfe-Dialog und Dialoge in Studio-Designs nicht gesichtet; Studio-hell nur in 5 Sprachen auf Textabschnitt geprüft.
- Wangenflecken Face 129084 offen.
- Übersetzungen nicht muttersprachlich geprüft.
- Nicht gebaut: Studio-Layout nach Entwurf A, echte Rundungen (Tkinter-Grenze).
- Kein automatisches 0.53/0.60 ohne Nutzerwunsch.

## 11. Testanforderungen
Bestehend: 105 Tests (`python -B -m unittest discover -s tests`), CI, `compat.ps1`. Neu: Sprachschlüssel-Konsistenz (27 Sprachen), Roundtrip-Tests Export, Verlaufs-/Undo-Modell, Messtests für Rasterzeit.

## 12. Plan D3: `FaceForge.pyw` aufteilen (0.60, noch nicht umgesetzt)

**Ist-Zustand (gemessen, 4.391 Zeilen):** `T` 672 Zeilen (69–740), Sprach-Helfer und `LanguagePicker` (751–854), `load_settings`/`DEFAULTS` (35–67, 857–898), `App` 3.067 Zeilen (929–3995), `W` 74 Zeilen, Auswahl-Helfer (4075–4120), `SetupWizard` 214 Zeilen, `main`. Größte Methode: `App.touch_up` mit 779 Zeilen und 47 verschachtelten Funktionen (Closures über lokale Variablen), danach `_retouch_window` (199), `build_photos` (179), `build_settings` (161).

**Grundsatz:** reine Daten und in sich geschlossene Klassen zuerst auslagern, Closure-lastigen UI-Code zuletzt oder gar nicht. `FaceForge.pyw` importiert die ausgelagerten Namen unter denselben Namen zurück (`T`, `W`, `LANGS`, `App` …), damit `runpy`-Tests und bestehender Code weiter funktionieren.

| Schritt | Auslagerung | Neue Datei | Zeilen | Risiko |
|---|---|---|---|---|
| 1 | `T`, `W`, `LANGS`, `LANG_DE` (reine Daten) | `faceforge/texts.py` | ~760 | niedrig — **erledigt (0.60)**, Texte per Schnappschuss byte-gleich |
| 2 | `lang_text`, `lang_label`, `_LANG_CACHE`, `LanguagePicker` (Pfad der `lang/`-Dateien aus dem Paket statt `HERE`) | `faceforge/language.py` | ~110 | niedrig–mittel — **erledigt (0.60)**; Picker-Farbe über `language.background` |
| 3 | `DEFAULTS`, `load_settings`, Pfadkonstanten | `faceforge/settings.py` | ~90 | mittel — **erledigt (0.60)**; `APP_NAME` jetzt hier, `App` schreibt `settings.json` weiter selbst |
| 4 | Auswahl-Helfer (`BEARDS`, `COLOURS`, `*_key`, `*_label`) | `faceforge/options.py` | ~54 | niedrig — **erledigt (0.60)** |
| 5 | `SetupWizard` | `faceforge/setup_wizard.py` | ~237 | mittel — **erledigt (0.60)**; Theme-Farben über `setup_wizard.set_colours()` (wird in `App.style` aufgerufen) |
| 6 | `touch_up`, `_retouch_window` | später (0.65, beim Hair-Composer) | ~980 | hoch (Closures, kaum Tests) |

Nach Schritt 1–5: `FaceForge.pyw` 3.173 Zeilen (−28 %, gemessen); alles Verbleibende ist `App`.

**Abhängigkeiten, die mitgezogen werden müssen**
- Tests, die `FaceForge.pyw` als Text/AST lesen: `test_languages` (liest `T`), `test_photo_enhancement` (zählt `photo_enhance_*`-Schlüssel per Regex), `test_hairless`, `test_projects` (AST), `test_face_diff`; `runpy`-Tests: `test_editor` (`app.LANGS`), `test_model_viewer`, `test_performance`. Jeder Schritt passt nur den Lesepfad an (Quelle = `faceforge/texts.py`), nicht die Prüfinhalte.
- Updater: jede neue Datei in `KNOWN_PROGRAM` (`faceforge/update_installer.py`), vor Release `.github/compat.ps1` lokal. `touch_panel.py` bleibt unberührt.
- Sprachdateien und `ui_style.fit_texts` bleiben unverändert.

**Verifikation je Schritt (Pflicht, sonst kein Weitermachen)**
1. Vorher-Schnappschuss: `T` und `W` als JSON speichern; nachher auf Gleichheit prüfen (kein Text darf sich ändern).
2. Alle Tests (aktuell 112) grün.
3. App-Start per `runpy` und Fenster-Aufbau in mindestens einer Sprache; Setup-Assistent öffnen (ab Schritt 5).
4. `.github/compat.ps1`: Update von allen älteren Versionen weiter möglich.
5. Je Schritt ein eigener, überprüfbarer Commit; keine Funktionsänderung im selben Commit.

**Nicht Teil von D3:** Umschreiben von `App` in Teilklassen, Änderung der Texte, Änderung der Sprach-Quellen (DE/EN in `T`, 25 Sprachen in `lang/*.json` bleibt festgelegt).

## 13. Untersuchung für 0.65 (Hair & Beard Composer) – Befunde

**Methode und Grenzen:** nur lesend, an 3 echten Faces aus `FaceForge-Ausgabe` (17645, 55909, 91048) plus Code (`hair.py`, `hairmatch.py`, `pesfmt/fmdl.py`). Drei Stichproben sind kein Beleg für alle Faces; In-Game-Verhalten wurde nicht geprüft.

**Aufbau von `hair_high.fmdl`** (alle 3 Faces, 33 Bones):
| Mesh | Material | Rolle (Befund) |
|---|---|---|
| 0 | `fox_skin_mat` (341 V, 572 Dreiecke) | Kopfhaut/Scalp, trägt die Haut-Textur `face_bsm_alp`; immer identisch aufgebaut |
| 1 | `fox_hair_mat` / `fox_hair_transfer_mat` (1.640–3.236 V, 76–165 Haarkarten) | Haupthaar, Textursatz `hair_parts_*` des Spenders |
| 2…3 (nicht immer) | `fox_hair_mat` mit Kiefer-/Wangen-Bones, oder `fox_head_shell_mat` | Bart bzw. Haaransatz-Schale (`head_shell`, Textur `face_*`); 55909 hat zusätzlich einen zweiten Textursatz `2hair_parts_*` |

**Was das für den Composer bedeutet**
1. **Haar und Bart sind keine getrennten Meshes, sondern Karten (zusammenhängende Dreiecksgruppen) innerhalb der Haar-Meshes.** Bereits vorhanden: `hair._beard_cards`/`trim_beard` erkennen Bartkarten geometrisch (unterhalb der Ohren, nahe Unterkiefer-Haut). Das ist die Grundlage zum Trennen – keine neue Erkennung nötig, aber nur für „Bart weg“ erprobt, nicht für „Bart verschieben/tauschen“.
2. **Alle Skin-/Scalp-Meshes teilen das UV-Layout** (`transplant_hair` setzt 90 % Treffer voraus). Das trägt das heutige Übertragen eines Spender-Haars auf einen anderen Kopf (RBF-Verschiebung, Bones nach Namen aus dem Face-Modell). Ein unabhängiges Verschieben/Drehen/Skalieren von Karten ist rechnerisch einfach (Positionen, Normalen, Tangenten); Gewichte sind 4×uint8 (Summe 255), Haar hängt überwiegend an `sk_head`.
3. **Bone-Reihenfolge ist je Modell verschieden** (gleiche Bone-*Menge*, andere Reihenfolge; Gewichte verweisen über eine Bone-Gruppe je Mesh, max. 32 Einträge). Beim Mischen zweier Spender muss über **Bone-Namen** neu zugeordnet werden.
4. **Texturen sind das eigentliche Hindernis beim Kombinieren (Haar von A, Bart von B):** Jeder Spender bringt einen eigenen Atlas (`hair_parts_bsm_alp`, `_nrm`, `_srm`, `_trm`). Zwei Wege: (a) zweites Mesh mit eigenem Material-Satz – Präzedenz im Spiel-Face 55909 (`2hair_parts_*`) –, oder (b) Karten in einen gemeinsamen Atlas umbacken (UV-Neuberechnung, Qualitätsverlust möglich). Weg (a) braucht in `pesfmt/fmdl.py` das Anlegen/Duplizieren von Mesh-, Material-Instanz-, Textur- und Parameter-Records. Der Schreiber leitet die Anzahlen aus den Record-Listen ab (plausibel machbar), **das Hinzufügen von Records ist aber nicht implementiert und nicht getestet**.
5. **Weitere Fallstricke:** LOD-Bereiche je Mesh (`first_lod_range`), Alpha-/Schatten-Flags je Mesh (`alpha=160`, `shadow`), Vertex-Layouts unterscheiden sich je Mesh (z. B. fehlendes `color`).

**Machbarkeit (Einschätzung, nicht erprobt):**
| Funktion | Einschätzung |
|---|---|
| Haar-/Bart-/Schale-Teile im 3D-Fenster auflisten und einzeln ausblenden | leicht (Meshes und Karten sind lesbar; Mesh-Isolation existiert) |
| Haar bzw. Bart als Ganzes verschieben/drehen/skalieren, Rückgängig, Speichern als Kopie | mittel (nur Vertexdaten, keine neuen Records; Sculpt-Stapel als Vorbild) |
| Bart eines anderen Spenders zum Haar kombinieren | schwer (Weg (a) erfordert Record-Erweiterung in `pesfmt` + Bone-Remap + Textur-Satz; In-Game-Test nötig) |
| Hairline-/Übergangsregler | mittel; Hautmaske liegt im Alpha von `face_bsm_alp` (siehe `scalp.py`) |
| Kompatibilitätsprüfung | leicht–mittel (Bone-Namen, UV-Layout 90 %, Material-Whitelist `hair_part_material`) |

**Empfohlene Reihenfolge für 0.65**
1. *Teile-Ansicht* (lesend): Hair-Modell in Haupthaar / Bart / Schale / Haut gliedern und im 3D-Fenster getrennt anzeigen (nutzt `_beard_cards`). Test an den drei Faces.
2. *Transform einer Teilgruppe* (Position/Rotation/Skalierung) auf einer Arbeitskopie, mit Verlauf und „Original“-Vergleich; Export nur als Kopie.
3. *Prototyp Record-Erweiterung* in `pesfmt` (Mesh + Material duplizieren) mit Roundtrip-Test; erst bei Erfolg *Haar/Bart aus zwei Spendern*.
4. Alles Weitere (Presets, Hairline-Regler) danach.
Vor Schritt 3 ist ein In-Game-Test des Nutzers an einem handgebauten Face nötig, weil Engine-Grenzen (Meshanzahl, Alpha-Sortierung) nicht aus den Dateien ableitbar sind.

### 13.1 Stand 0.65, Schritt 1 (Teile-Ansicht) – umgesetzt, nicht veröffentlicht
- `faceforge/hair_parts.py`: gliedert das Hair-Modell lesend in Kopfhaut / Haar / Bart; im 3D-Fenster erscheinen drei Einträge „• Kopfhaut“, „• Haar“, „• Bart“ unter den Meshes (Isolation zeigt sie einzeln; Sculpt/Retusche gesperrt, nur Ansicht). Texte in 27 Sprachen (`3d_group_*`).
- Die Bart-Erkennung ist `hair.beard_triangles`/`ear_points`; `trim_beard` nutzt sie jetzt auch (vorher Duplikat-Code). Gleichheit geprüft: Zahl versteckter Dreiecke und Hashes aller Indexpuffer an 3 Faces identisch zu vorher.
- Ohrpositionen kommen aus MediaPipe-Landmarks des Faces selbst (~1 s, gecacht); kann ein Kopf nicht gemessen werden (Face 55909: beschädigte Mip-Ebene), werden bis zu 3 Nachbar-Face-Ordner probiert (alle PES-Köpfe teilen das UV-Layout). Ohne Messung bleibt das Haar ungeteilt.
- Befund an 3 Faces: 17645 und 91048 haben keinen Bart (0 Dreiecke), 55909 hat 746 Bart-Dreiecke (eigenes Mesh) – deckt sich mit der Mesh-Analyse. Mehr Faces, vor allem mit Bart im Haupt-Mesh, sind nicht geprüft.
- `texts.py`-Schlüssel und `hair_parts.py` sind in `KNOWN_PROGRAM`; beim nächsten Release `update_installer.required` für die dann gültige Version um `faceforge/hair_parts.py` erweitern.

### 13.2 Bart-Erkennung an 2.346 Pack-Faces (smokepatch/01_smkdb_fa4, nur lesend)
- **Alle 2.346 Faces lassen sich lesen (0 Fehler), Scan 77 s.** Aufbau wie bei den 3 Stichproben: Haar-Modell mit `fox_skin_mat` (Kopfhaut), `fox_hair_mat`/`fox_hair_transfer_mat` (+ Varianten `.001/.002`, `fox_hair_decal_mat`) und `fox_head_shell_mat`. Haar-Meshes je Face: 0 → 97, 1 → 1.439, 2 → 717, 3 → 83, 4+ → 10.
- **Bart erkannt bei 661 Faces (28 %)**: 389 als eigenes Mesh, 258 innerhalb eines Haar-Meshes (gemischt), 14 beides. Bart und Haar sind also oft *nicht* durch Meshes getrennt – die Karten-Erkennung ist nötig.
- **Sichtprüfung (6 gemischte Faces):** korrekt bei 122106, 122183, 122231 (Vollbart/Kinnbart sauber als eigene Gruppe); bei 121954 (44 Dreiecke) und 121972 (26) sind es winzige Reste (Stoppeln liegen vermutlich in der Textur, nicht in der Geometrie); **Fehler bei 125831:** der große Kinnbart bleibt in der Gruppe „Haar“, nur 76 Dreiecke werden als Bart erkannt – der Bart hängt mit Koteletten zusammen und die Erkennung arbeitet pro zusammenhängender Karte.
- **Schätzung der Fehlerquote:** bei 34 von 2.346 Faces (1,4 %) bleiben ≥150 Haardreiecke im Unterkieferbereich nahe der Haut außerhalb der Bartgruppe (4 davon ganz ohne Bart-Treffer: 125869, 126937, 131289, 132974; 30 mit Teil-Treffer, z. B. 123753, 124201, 125827, 125831). Das ist ein Hinweis, kein Beleg: ohne Referenzzuordnung durch den Nutzer ist die Trefferquote nicht messbar.
- **Folgerung:** Für „Bart verschieben/tauschen“ (0.65, Schritt 2) reicht die Erkennung bei der Mehrheit; bei verbundenem Bart+Kotelette wäre eine Verfeinerung nötig (Trennung innerhalb einer Karte nach Lage/Dreieck statt nach Komponente) oder eine manuelle Korrektur durch den Nutzer in der Oberfläche.


### 13.3 Zweiter Pack (smokepatch/01_smkdb_fa6, 2.311 Faces, nur lesend)
- 2.310 lesbar, 1 Fehler (177862: `need at least one array to concatenate`, vermutlich kein Skin-Mesh im Face – nicht untersucht; die Teile-Ansicht fängt Fehler pro Face ab und zeigt dann nichts).
- Bart erkannt bei 549 Faces (24 %): 325 eigenes Mesh, 215 gemischt, 9 beides. Verdacht auf Fehlzuordnung (≥150 Haardreiecke am Kiefer außerhalb der Bartgruppe): 28 Faces (1,2 %), 10 davon ganz ohne Treffer.
- Sichtprüfung: Dreadlocks-/Afro-Frisuren mit mehreren 20.000-Dreiecke-Meshes (z. B. 152863, 155662) – Kinnbart wird nicht erkannt (152863) bzw. nur 24 Dreiecke (155662); bei 153024 bleibt der Vollbart in der Gruppe „Haar“ (nur 88 Dreiecke als Bart). 152925 (Kinnbart) wird als kleines Stück erkannt. Gleiche Schwäche wie 125831: zusammenhängende Bart-/Haar-Karten.

### 13.4 Dritter Pack (smokepatch/01_smkdb_fa1, 2.295 Faces, nur lesend)
- 2.291 lesbar; 4 Fehler (1684, 46536, 51527, 919) mit demselben `need at least one array to concatenate` wie 177862 in fa6 – gemeinsame Ursache (vermutlich Haar-Modell ohne Skin-Mesh), nicht untersucht.
- Bart erkannt bei 607 Faces (26 %): 302 eigenes Mesh, 289 gemischt, 16 beides. Verdacht auf Fehlzuordnung (≥150 Dreiecke): 32 Faces (1,4 %), 6 ohne jeden Treffer (31378, 33079, 4614, 46984, 58509, 60903).
- Über alle drei Packs (6.952 Faces): Bart erkannt bei ~26 %, Verdachtsquote 1,2–1,4 % – stabil.

### 13.5 Verfeinerung der Bart-Erkennung (Teile-Ansicht, `beard_triangles(..., refine=True)`)
- Zusätzlich zur Karten-Erkennung werden Dreiecke im Unterkiefer-Bereich (unter den Ohren, vor ihnen) übernommen, wenn sie *innerhalb dieses Bereichs* mit mindestens 8 hautnahen Seed-Dreiecken zusammenhängen. So wird ein Bart gefunden, der mit Koteletten/Haar eine Karte bildet. `trim_beard` (Haar-Transplantation) bleibt bewusst unverändert (Hash-Vergleich an 3 Faces identisch).
- Messung über 3 Packs: Faces mit erkanntem Bart 661→712 (fa4), 549→634 (fa6), 607→653 (fa1); die Verdachtsfälle (≥150 Dreiecke außerhalb der Gruppe) sinken auf 0–2 je Pack. Achtung: diese Kennzahl ist jetzt zum Teil kreisförmig (gleiche Region), deshalb zusätzlich Sichtprüfung.
- Sichtprüfung (11 Faces): 125831, 133363, 128427, 153024, 162718 – kompletter Kinn-/Vollbart jetzt sauber als „Bart“, Haar ohne Bartreste. Grenzfälle: 122143, 122320, 150867 (10–59 Dreiecke, vermutlich Stoppeln bzw. Strähnen am Kinn); Dreadlocks (155662, 169748): Bart-Anteile in mehreren Meshes, optisch nicht eindeutig. Kein In-Game-Test.


## 14. Plan 0.65 Schritt 2 – Haar-/Bartgruppe verschieben, skalieren, drehen (Plan, noch nichts gebaut)

**Ziel:** Im 3D-Fenster eine Gruppe aus der Teile-Ansicht (Haar oder Bart) auf einer Arbeitskopie transformieren, mit Rückgängig/Wiederholen, Original-Vergleich und Speichern als *neue* Kopie. Keine neuen Formate, keine Mesh-Strukturänderung (Vertex-/Dreieckszahl bleibt).

**Bestehendes, das wiederverwendet wird (keine Duplikate):**
- `sculpt.Sculptor`: Undo/Redo-Stapel aus Einträgen `[(mesh, vorher, nachher)]` für Vertex-Spalten, `_publish()` (neue Arrays für den Renderer), `_grow_bounds()`, `save_copy()` (schreibt nur neue Kopie, `FileExistsError` statt Überschreiben). Ein Transformations-Eintrag hat dieselbe Form wie ein Pinselstrich → gleicher Stapel, gleiches Speichern, gleicher Original-Vergleich, gleiche „ungespeichert“-Abfrage (`sculpt_modified`, `may_discard`).
- `hair_parts.split` liefert je Gruppe Part + Dreiecksmaske; `Part.pos/nrm` werden durch `_publish` ersetzt.

**Entwurf**
1. `faceforge/hair_transform.py` (neu, rein rechnerisch, testbar ohne UI): `group_vertices(mesh, mask)` → Vertexindizes der Gruppendreiecke; `transform(positions, normals, tangents, idx, matrix, pivot)` für Verschieben/Skalieren/Drehen um einen Pivot (Standard: Schwerpunkt; Rotation/Skalierung wirken auf Position, Normale/Tangente nur durch den Rotationsteil, bei Skalierung renormalisiert).
2. **Geteilte Vertices an der Grenze Haar/Bart:** die verfeinerte Erkennung schneidet Karten nach Dreiecksverbindung; Vertices auf der Grenze gehören zu beiden Gruppen. Entscheidung: Randvertices bewegen sich *nicht* voll mit, sondern mit Gewicht 0,5 → keine Löcher, leichte Dehnung am Rand (analog Pinsel-Falloff). Alternative (später prüfen): Gruppe an der Grenze duplizieren – ändert aber die Vertexzahl und ist nicht Teil dieses Schritts.
3. **Sicherheitsprüfung:** wie im Pinsel: Grenzen (`_grow_bounds`) nach Transformation anpassen; Eingabewerte begrenzen (Verschiebung ±5 cm, Skalierung 0,5–1,5, Drehung ±30°) damit nichts unbrauchbar im Spiel landet; keine Zahl der Vertices/Dreiecke ändern (Test).
4. **Bedienung (Workspace):** Gruppe in der Meshliste wählen → neuer Bereich „Haar/Bart anpassen“ mit Schiebereglern X/Y/Z, Skalierung, Drehung um Y und X, Knöpfe Zurücksetzen/Rückgängig. Reglerbewegung zeigt Vorschau ohne Stapeleintrag (wie ein laufender Strich), Loslassen legt *einen* Eintrag an. Speichern ruft das vorhandene `save_sculpt`; Hinweis „als neue Kopie“ bleibt. Sculpt-Pinsel bleibt für Gruppen gesperrt (eigene Bedienung statt Pinsel).
5. **Original-Vergleich:** vorhandenes „Original“-Häkchen funktioniert unverändert (rendert die gespeicherte Datei mit gleicher Kamera); zu prüfen, dass `Workspace.render` die Gruppen der Arbeitskopie nach dem Transformieren neu berechnet.
6. **Texte:** ca. 10 neue Schlüssel in 27 Sprachen (`hair_adjust_*`), Test auf Schlüssel/Platzhalter existiert (`tests/test_languages.py`).
7. **Updater:** neue Datei in `KNOWN_PROGRAM`, `required` bei Release.

**Tests (vor Veröffentlichung):** (a) synthetisch: Transformation ändert nur Gruppen-Vertices, Identität = byteidentisch, Gegenmatrix stellt wieder her, Dreiecks-/Vertexzahl gleich; (b) Undo/Redo-Reihenfolge mit Pinselstrichen gemischt; (c) echte Faces 55909 (Bart eigenes Mesh), 125831/153024 (Bart verbunden) lesend: Transformation, `save_copy` in Temp-Ordner, erneut lesen, Original unverändert (Hash); (d) Oberflächen-Check in 27 Sprachen × 3 Themes wie beim Vergleich.

**Nicht Teil dieses Schritts / Risiken**
- **In-Game-Test nur durch den Nutzer möglich:** ob Bones/Skinning-Gewichte nach Verschiebung im Spiel plausibel aussehen (Haar ist geskinnt; reine Vertexverschiebung ohne Gewichtsänderung kann bei Animation leicht abweichen) – unbewiesen, deshalb als Experiment kennzeichnen.
- Haar/Bart von *anderem* Face übernehmen (Donor) und neue Mesh-/Material-Records bleiben spätere Schritte (13: Prototyp in `pesfmt/fmdl.py` mit Roundtrip-Test).
- Falsch erkannte Bartgruppen (≈1 %, siehe 13.2–13.5) lassen sich hier nicht korrigieren; manuelle Zuordnung wäre ein eigener späterer Schritt.

**Reihenfolge der Umsetzung:** 1 (Rechenkern + Tests) → 2/3 (Randgewichtung, Grenzen) → Speichern/Undo-Integration → 4 (UI + Texte) → 5/Tests an echten Faces → Roadmap/Changelog. Jeder Teil einzeln getestet, Commit erst nach deiner Freigabe.

### 14.1 Stand: Baustein 1 (Rechenkern) gebaut, nicht in die Oberfläche eingebunden
- `faceforge/hair_transform.py`: `Adjust` (Verschiebung, Skalierung, Drehung X/Y, begrenzt), `group_vertices` (Gruppen-Vertices, Randgewicht 0,5), `pivot_of`, `apply`/`entry` (Undo-Eintrag `[(mesh, vorher, nachher)]` wie beim Pinsel). Nur Position/Normale/Tangente ändern sich; Vertex-/Dreieckszahl bleibt. 7 Tests in `tests/test_hair_transform.py`.
- Lesende Prüfung an 3 echten Faces (55909, 125831, 153024) mit dem echten `Sculptor`: Bartgruppe transformiert, Anzahl Vertices/Dreiecke unverändert, `save_copy` in Temp-Ordner schreibt die Änderung, Rückgängig stellt alles wieder her, Originalordner per Hash unverändert.
- Offen: Pivot-Wahl in der UI, Oberfläche (Baustein 4), Texte, Gruppe→Mesh-Zuordnung ohne Dreiecksvergleich (Part-Gruppen sollten Mesh-Index und Dreiecksmaske mitführen).

### 14.2 Stand: Oberfläche gebaut (nicht veröffentlicht)
- Im Tab „Details“ des 3D-Fensters: Block „Haar / Bart anpassen“ mit Reglern Verschieben X/Y/Z (±5 mm), Größe (95–105 %), Neigen/Drehen (±5°). Aktiv, wenn „• Haar“ oder „• Bart“ in der Meshliste gewählt ist (nicht bei „Original“-Vergleich). Die Regler wirken immer auf *alle* Gruppen dieser Art (z. B. beide Bart-Meshes zusammen, gemeinsamer Pivot = Mitte der Gruppenbox) und sind relativ zum aktuellen Stand.
- Vorschau sofort; nach 0,6 s Ruhe bzw. beim Loslassen entsteht *ein* Eintrag im Rückgängig-Stapel des `Sculptor`, die Regler springen auf neutral. Rückgängig/Wiederholen/„Kopie speichern“ und die „Ungespeichert“-Abfrage sind die vorhandenen (gemeinsam mit dem Pinsel); gespeichert wird nur als neue Kopie.
- `hair_parts`-Gruppen tragen jetzt `.source` (Mesh-Index) und `.mask` (Dreiecke); `Scene.refresh_groups()` zieht sie nach jeder Änderung nach (`Sculptor._publish`).
- Geprüft (lesend): Faces 55909 (Bart eigenes Mesh) und 125831 (zwei Bart-Meshes): Vorschau, Commit, Undo/Redo, Original-Vergleich (Regler gesperrt), Speichern als Kopie, alles zurücknehmen stellt exakt her; Originalordner per Hash unverändert. Layout in allen 27 Sprachen ohne Überlauf. 125 Tests grün (neu: Gruppen-Verknüpfung).
- Noch nicht geprüft: Wirkung im Spiel (Skinning), Bedienung mit echter Maus durch den Nutzer, Scalp (bewusst nicht anpassbar).

### 14.3 In-Game-Test (Face 125831 Güven Yalçın, Kasımpaşa SK, über Sider `livecpk\FaceForge`) – Ergebnis
- Bart +15 % / 5 mm tiefer (max. 14,6 mm Verschiebung): im Menü unauffällig, im Replay steht der Bart sichtbar ab (Kante unter dem Kinn, Strähnenbüschel).
- Bart +5 % (max. 4,5 mm): Kinn unverändert gut; der **Schnurrbart-Ausläufer hängt am Mundwinkel als dünne Strähne vom Gesicht weg**, im Original liegt er an (Vergleich Original/Test, nicht identische Frames). Der helle Rand unter dem Kinn kommt vom Original.
- Ursache (Annahme): Haar/Bart sind geskinnt; reine Vertexverschiebung ohne Gewichtsänderung; Skalierung um die Gruppenmitte schiebt die weit entfernten Schnurrbartkarten am stärksten.
- Folgerung/Änderung: Grenzen gesenkt auf Größe 95–105 %, Verschieben ±5 mm, Neigen/Drehen ±5° (`hair_transform.LIMITS`, Regler, Test); Warntext `hair_adjust_warn` in 27 Sprachen im Regler-Block. Offene Idee: Skalierung nach Abstand zu den Knochen/Kiefer gewichten oder Schnurrbart ausnehmen; Skinning-Gewichte mitführen (eigener Schritt, braucht weitere In-Game-Tests).
- Nutzerdaten: Test-Faces liegen in `Desktop\mein face tool\Bart-Test`; im Spiel ist wieder das Original (Prüfsumme gleich) eingespielt.


## 15. Plan 0.65 Schritt 3 – Anpassung an die Haut binden (Abstandsgewichtung) (Plan, noch nichts gebaut)

**Problem (14.3):** Bei +5 % hängt der Schnurrbart-Ausläufer am Mundwinkel vom Gesicht weg; bei +15 % steht der Bart ab. Ursache laut Messung unten: die Transformation wirkt auf alle Vertices gleich stark (nur der Rand Haar/Bart halb), die Wurzeln der Bartkarten verlieren dadurch den Kontakt zur Haut.

**Messung an Face 125831 (nur lesend, Skinning-Daten aus `hair_high.fmdl`):**
- **Haar** (Mesh 1): alle 2.939 Vertices sind zu 100 % an *einen* Knochen (Kopf, Index 1) gebunden → starr, folgt dem Kopf wie die Haut; reine Verschiebung ist hier unkritisch.
- **Bart** (Mesh 1, 671 Vertices): im Mittel 3,6 Knochen je Vertex (bis 21 verschiedene Kiefer-/Wangenknochen), Hauptknochen im Mittel nur 61 %; (Mesh 2, 119 Vertices): 2,7 Knochen, 74 %. Der Bart verformt sich also mit Kiefer und Mund. Die Knochenindizes sind slot-lokal (`bone_groups[...].used()`); für diese Messung nur gezählt.
- Konsequenz: Abstand Bartvertex ↔ Haut ist die Größe, die zählt – bleibt die Wurzel an der Haut, folgt der Bart den gleichen Knochen wie die Haut.

**Entwurf (kleine Schritte, je einzeln getestet):**
1. **Hautabstand je Vertex** (`hair_transform.skin_gap(positions, skin_points)`): kürzester Abstand zu den Hautvertices von Face- und Hair-Modell (dieselben Punkte wie bei der Bart-Erkennung, `hair.ear_points`/`_nearest`). Rein rechnerisch, mit Test.
2. **Gewicht nach Abstand:** `w_i = border_weight_i * smoothstep(gap_i / g0)` mit g0 ≈ 3 mm: Wurzeln (Abstand ≈ 0) bleiben stehen, Spitzen folgen der Transformation voll. Wirkt wie „Haarwuchs“ statt „Platte verschieben“. Haar bleibt davon unberührt (starr, wie die Haut), nur Bart bekommt das Gewicht.
3. **Messbare Grenze statt fester Prozentwerte:** nach der Berechnung den größten *Zuwachs des Hautabstands* (Nachher − Vorher) bestimmen und die Transformation so weit zurücknehmen, dass er ≤ 2 mm bleibt (konfigurierbarer Wert), Anzeige im Regler-Block „max. Abstand zur Haut: x mm“. Damit können die Regler wieder etwas weiter laufen (Ziel: Größe ±10 %), der Schnurrbart-Fall wird abgefangen.
4. **Prüfung ohne Spiel:** Test an den echten Faces 125831/153024/55909: Abstandsverteilung vorher/nachher, kein Vertex mit Zuwachs > Grenze, Wurzel-Vertices (Abstand < 0,5 mm) bleiben innerhalb 0,1 mm. Danach neuer In-Game-Test mit Güven Yalçın (Replay-Szene mit Schnurrbart am Mundwinkel, Original-Vergleich vorhanden).
5. **Nicht in diesem Schritt:** Skinning-Gewichte ändern, neue Knochenzuordnung, Haar anderer Spender – nur wenn Schritt 1–4 im Spiel nicht reichen.

**Risiken:** Hautabstand misst nur gegen die Haut des Faces, nicht gegen Zähne/Lippen in der Animation; dünne Karten, deren Wurzel bewusst im Gesicht liegt (negativer Abstand), brauchen eine Untergrenze (Abstand ≥ 0 behandeln). Skalierung ändert Form der Spitzen, nicht die Dichte – sehr große Werte bleiben ungeeignet.

**Reihenfolge:** 1 → 2 → 3 → Tests an echten Faces → In-Game-Test durch den Nutzer → danach erst Release-Vorbereitung 0.65.0. Commit nur nach deiner Freigabe.

### 15.1 Stand: Schritte 1–3 gebaut (nicht im Spiel bestätigt)
- `hair_transform`: `skin_gap`, `reach_weights` (Gewicht 0 an der Haut, 1 ab 3 mm), `apply_limited` (nimmt die Anpassung so weit zurück, dass der Hautabstand an keinem Vertex um mehr als 2 mm wächst), `Adjust.scaled`. `hair_parts` hängt den Gruppen die Hautpunkte an (`group.skin`). Regler-Block zeigt „Abstand zur Haut: höchstens +x mm (Grenze 2 mm)“, bzw. einen Hinweis, wenn kein Hautabstand messbar ist (27 Sprachen).
- Reglergrenzen bleiben vorerst bei 95–105 % / ±5 mm / ±5° (erst nach bestätigtem In-Game-Test erweitern).
- Messung an 125831, 153024, 55909 (lesend): größter Hautabstands-Zuwachs ≈ 1,95 mm (Grenze 2 mm); Wurzel-Vertices (< 0,5 mm Abstand) bewegen sich ≤ 0,1 mm. Bei +5 % Größe bleiben etwa 46–62 % der Wirkung (Bart) bzw. 34–37 % (Haar) – das Haar wird stark gebremst, weil es mit 2 mm gleich streng behandelt wird; Haar ist laut Messung starr (ein Knochen), ein eigener, größerer Wert wäre möglich, aber ohne weitere Faces unbelegt.
- Testpaket für den Spieltest: `Bart-Test\Test-abstand\125831` (Bart +5 % über den neuen Weg: max. 3,1 mm Verschiebung statt 4,5 mm, Wurzeln unverändert). 129 Tests grün.
