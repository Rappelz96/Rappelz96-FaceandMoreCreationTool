# Entwicklungsstand 0.69 (Fortsetzung von DEVELOPMENT_STATUS_066.md)


## Phase 29 – Passung Foto/Kopf prüfen und passenderen Kopf suchen (IMPLEMENTED, TESTED, IN-GAME NOT VERIFIED)
- Die Vergleichsansicht „Foto und 3D-Kopf vergleichen“ nennt jetzt einen **Passungswert** (Prozent der Gesichtshöhe, kleiner ist besser): Wurzel aus dem Mittel der Proportionsunterschiede (Breite, Augen, Nase, Mund, Kiefer) und der Restabstände der acht Ankerpunkte nach der Ähnlichkeits-Anpassung. Bewertung: bis 4 gut, bis 7 mittel, darüber schwach (anfangs 5/9, nach der Messung unten verschärft) (`photo_compare.measure`, `verdict`, `GOOD`, `WEAK`).
- Neuer Knopf **„Passenderen Kopf suchen …“** (nach einem Foto-Vergleich aktiv): `candidate_heads` nimmt die Basis-Köpfe nach Hautton aus dem Haar-Index (ohne Index die Faces im Nachbarordner), `rank_heads` rendert jeden Kopf von vorn, misst die Passung auf dem Foto und sortiert (Wert = Passung + 0,25 × Hautton-Abstand). Eine Auswahlliste zeigt die Köpfe; Auswahl legt das Foto über diesen Kopf. Es wird nichts geschrieben oder verändert; die Wahl des Basis-Kopfes für die Erstellung bleibt Handarbeit (Ordner-ID steht in der Liste).
- 11 neue Texte `cmp_*` in 27 Sprachen (25 von mir übersetzt, nicht von Muttersprachlern geprüft), `tests/test_photo_fit.py` (5 Tests).
- Gemessen: eigenes Face mit seinem Foto 1,7 (gut); zwölf andere Köpfe auf demselben Foto 4,3 bis 8,6, sechs Sekunden für zwölf Köpfe. Im echten Fenster mit Foto 2 geprüft (Passung, Suche über 24 Köpfe, Auswahl, Überlagerung). Der Haar-Index des Quellordners ist leer, der Weg über den Index ist nur mit künstlichem Index getestet. Ob ein „guter“ Kopf im Spiel auch besser aussieht, ist nicht geprüft.
- **Schwellen nachgeprüft (28 echte Paare):** Foto und fertiges Face aus dem Hansa-Rostock-Satz (Mod-Ordner nur lesend, Fotos aus den `_info.json`), alle 28 × 28 Kombinationen gemessen. Eigenes Face: Median 2,1, 90 % ≤ 3,5, Maximum 7,6; fremde Köpfe: Median 4,9, 10 % ≤ 2,6, Maximum 12,9. Der eigene Kopf ist in 18 von 28 Fällen der beste, in 23 unter den besten drei (Rang 1–3). Mit 5/9 hätten 52 % der fremden Köpfe „gut“ bekommen, mit 4/7 nur 34 % bei 89 % „gut“ für die eigenen (4 % schwach: ein Ausreißer, 245439 mit 7,6 bei frontalem Foto, und 205776 mit 6,8 liegt knapp darunter). Deshalb jetzt 4/7; 3/6 hätte 7 % der eigenen Köpfe als schwach eingestuft. Der Passungswert zeigt Proportionen und Ankerpunkte, aber nicht Haarform oder Hautton; er ersetzt die Suche nach Hautton nicht, sondern ergänzt sie.
- **Basis-Kopf übernehmen:** Unter der Kopfliste gibt es den Knopf „Als Basis-Kopf übernehmen“ (aktiv, wenn ein anderer Kopf als das geöffnete Face gezeigt wird). Er setzt das Feld „Basis-Kopf (ID)“ auf der Fotos-Seite auf die Ordner-ID des Kopfes (liegt der Ordner nicht in den aktiven Gesichter-Ordnern, auf den vollen Pfad) und speichert die Einstellungen sofort (`FaceForge.use_base_head`, über den Haken `photo_compare_ui.use_head`). Die Wahl gilt für alle neuen Faces; „Automatisch“ im Feld stellt die Hautton-Suche wieder ein. 2 neue Texte in 27 Sprachen, 3 neue Tests (`UseHeadTests`). Im echten Fenster geprüft (Wahl, Knopf, Rückmeldung); der Schreibweg in die Einstellungsdatei der ganzen Anwendung und eine Erstellung mit dem gewählten Kopf wurden nicht durchgeklickt.
- **Fehler im Spieltest gefunden und behoben (Kopfsuche ohne Haar-Index):** Der erste Spieltest mit dem von der Suche gewählten Basis-Kopf 203206 zeigte graue/blaue Flächen an Mund und Kinn und einen hellen Fleck zwischen den Brauen. Ursache: Ohne Haar-Index nahm die Suche die Nachbarordner mit Hautton-Abstand 0, also ohne den Hautton zu beachten; 203206 hat helle Haut, das Foto dunkle. Jetzt misst `candidate_heads` den Hautton jedes Nachbarkopfes an seiner eigenen Hauttextur (`skin_distance`, gleiche Einheit wie `hairmatch.suggest_base`) und nimmt die n nächsten, danach wird die Form bewertet. Nicht lesbare Ordner entfallen. Foto 3 wählt jetzt 203218 (Hautton-Abstand 17 statt 24, Passung nach der Erstellung 1,4, Nachprüfung „in Ordnung“); Test (`test_photo_fit`) angepasst. Im Spiel nicht geprüft: Variante 3 im Paket `Spieltest-BasisKopf`.

## Phase 30 – Bone structure, beard detection, skin grain (IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED)
- Comparison view measures five more points (cheekbone width, forehead width, chin width, chin height, forehead height) and reports the bone structure apart from the overall fit. Thresholds re-measured on 28 photo/face pairs: 5/9 (own face good 86 %, foreign heads good 29 %; own head first in 18/28).
- Photo beard detection also counts a moustache and a chin tuft (`TUFT_*`); `BEARD_PHOTO_MAX` 0.20. Checked on 33 photos; a test photo now keeps the goatee on the finished face.
- `skintone.add_skin_grain`: the smoothed skin gets fine pore grain (lightness only, up to 1.5 Lab L, reproducible, skin with more detail stays). Seen on the test photo face; in game not verified.
- Tests: 294. Texts: `cmp_m_*`, `cmp_structure` in 27 languages (25 not native-checked).
- Beard colour from the photo: `photo_features` measures `beard_rgb` (moustache/chin zone); `photo2face` recolours the donor's own beard textures with it when the photo shows a beard. Checked on 28 donors: none has beard-only textures (the beard shares the hair texture), so there the beard follows the hair colour; independent colour works for donors with own beard textures only. IMPLEMENTED, no donor to test with.
- Brows: `skintone.deepen_brows` darkens pale, patchy brows on the finished skin (gain 1.8, floor L 10); seen on the test photo face. Tests 295.
- Measuring points added: nose bridge width (counts as bone structure), middle and lower face third, right/left half (symmetry). Re-measured on 28 pairs: thresholds 5/9 stay (own good 86 %, foreign good 24 %); own head first in 16/28, top 3 in 20/28 (slightly less sharp than with 10 points: 18/28 and 21/28).

## Phase 31 – Glanzkarte gegen den hellen Schläfenstreifen (IMPLEMENTED / TESTED, IN-GAME PARTLY)
- Spieltest mit Basis-Kopf 203218: Streifen an der linken Schläfe; die Glanzkarte (face_srm) des Basis-Kopfes unterscheidet sich am Stirnrand und an den Schläfen stark vom Gesicht. Variante 4 (srm vom alten Face) und Variante 5 (srm flach) im Spiel angesehen: auf den Screenshots war bei beiden kein Streifen zu sehen (Einzelbilder, kein Vergleichsbild von Variante 3). Gewählt: flach (Variante 5).
- `skintone.level_gloss` setzt die Glanzkarte auf den typischen Wert der Gesichtshaut, wenn Stirnrand/Schläfen um mehr als 25 abweichen. Gemessen an den 29 Face-Ordnern: der Sprung liegt bei fast allen über 100, die Bedingung greift also praktisch immer, nicht nur bei 203218. Folge: neue Faces haben überall gleichmäßigen Glanz (kein Extra-Glanz an Nase/Stirn). Im Spiel nur bei Basis 203218 gesehen.

## Phase 32 – 3D-Ansicht, Hilfe/Befehle, Ein-Klick, Foto-Details, Hauptfenster (IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED)
- 3D-Arbeitsbereich: das ruhende Bild wird im Hintergrund in zwei Stufen größer gerendert (1,25- und 2-fache Anzeigegröße, höchstens 1600 px) und weich heruntergerechnet (LANCZOS); beim Drehen kommt die schnelle Vorschau (384 px). Gemessen: 512 → 815 → 1304 px. Qualität vor Geschwindigkeit.
- Knopf „Hilfe und Befehle“ immer sichtbar oben rechts im 3D-Fenster. Elf neue Befehle in 27 Sprachen (Haut wärmer/kühler, Ohren größer, Mund breiter/schmaler, Augen näher/weiter, Haut angleichen, Haar/Bart anpassen, Foto vergleichen, Haar tauschen); `touch_panel.py` bleibt unverändert (eingefroren), die Aktionen liegen in `touch_panel_tone.py`.
- Ein-Klick „Automatisch anpassen“ braucht keine Auswahl mehr (nimmt Haar und Bart) und misst ohne Ohr-Referenzpunkte gegen die Gesichtshaut des Kopfes. „Haut angleichen“ nimmt den Hautton des Foto-Originals als Vorbild (Schritt `photo`, höchstens 9 Helligkeits-/10 Farbstufen), wenn die `<id>_info.json` ein vorhandenes Foto nennt.
- Foto zu Face: die feinen Details des unveränderten Fotos (Poren, Sommersprossen, Bartstoppeln; nur Helligkeit, auf ±14 begrenzt) kommen nach dem Entrauschen zurück.
- Passung gemessen an den 28 Paaren (mittlere Abweichung): Kiefer/Wangenknochen/Kinnbreite 1,4–1,9 %, Gesichtsbreite 1,5 %, Nase 3,0 %, Augenabstand 3,5 %, Mundbreite 4,4 %, Kinnhöhe 5,5 %, Stirnhöhe 7,4 %, Gesichtshälften 5,9/6,2 %. Breiten sind also schon gut übernommen; Höhen und Symmetrie weichen am meisten ab (zum Teil Messunschärfe: Haaransatz-Punkt, Blickrichtung).
- Hauptfenster ohne Scrollen: Tabellen, Karten und Abstände verkleinert. Gemessen bei 1920×1080 (sichtbar 939 px): alle sechs Seiten passen ohne Scrollen (Start 927, Fotos 840, Face-Editor 926 px). Auf kleineren Bildschirmen scrollt es weiter.
- Grafikkarte: `faceforge/gpu_raster.py` rasterisiert (Dreiecks-ID, Schwerpunktgewichte, Tiefe, auch Tiefenschälen für Haarschichten) über OpenGL (`moderngl`, in `requirements.txt`, optional) und ersetzt in `raster.rasterize_view` das numpy-Verfahren; ohne Paket/Treiber/Kontext fällt es lautlos auf die CPU zurück. Gemessen auf der RTX 4070 Laptop: Bild gleich (0,0 % der Pixel weichen um mehr als 24 Stufen ab), 1024 px 1,89 → 1,55 s, 1600 px 4,15 → 3,79 s. Texturierung/Schattierung (Interpolation, Textur-Abtastung) laufen weiter auf der CPU; sie machen den größeren Teil der Zeit aus. Wichtig: das Windows-Paket enthält `moderngl` nur, wenn es mit dem Paket gebaut wird; Updates per Update-ZIP bringen keine Pakete mit, dort bleibt es bei der CPU.
- Einstellungen → Leistung: Auswahl „3D-Darstellung“ mit Schnell / Ausgewogen / Höchste Qualität (Standard); steuert Größe beim Drehen (256/384/384), Nachrender-Stufen (0/1/2) und die größte Renderbreite (1024/1280/1600). Modus „CPU“ oder „Energiesparen“ schaltet auch die Grafikkarte ab.
- Versuch „stärkere Formübernahme“ (Stärke 1,0, Kappung 3,5 cm, Gesamtbewegung 6,5 cm) am test photo-Foto: mittlere Abweichung der 15 Maße 5,82 → 6,58 %, also schlechter (Augenabstand 5,5 → 9,4 %); verworfen, Werte bleiben. Kinnhöhe (17,8 %) bleibt die größte Abweichung und ist durch den Spenderkopf begrenzt. Erkennbarkeit im Spiel: IN-GAME NOT VERIFIED.
- Grafikkarte, zweite Stufe: `gpu_raster.interpolate` (Schwerpunkt-Interpolation der UV-/Normalenwerte) und `gpu_raster.texture_lookup` (bilineare Textur-Abtastung des ganzen Bildes) laufen als Shader auf der RTX 4070; `raster.interpolate` und `Head.render` nehmen sie automatisch, sonst CPU. Gemessen (3D-Ansicht, Bild identisch, mittlerer Unterschied 0,005 Stufen): 1024 px 1,86 → 0,8 s, 1600 px 4,2 → 1,84 s. Die Haarschicht-Mischung (`_blend_hair`) und die Lichtberechnung laufen noch auf der CPU (zusammen etwa 0,4 s bei 1024 px).

## Phase 33 – Frisuren-Vorschau mit Kategorien, Ladefortschritt, OK (IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED)
- Frisuren-Fenster des 3D-Editors („Haar tauschen“): eine Schaltfläche je Kategorie aus dem Bestand (Alle, Kurz, Mittellang, Lang, Viel Volumen, Zopf/Dutt, Buzz Cut, ohne Haare, Bart) mit der Zahl der vorhandenen Frisuren; die Vorschaubilder werden im Hintergrund geladen (Fenster bleibt bedienbar), die Berechnung „Vorschau mit meinem Gesicht“ läuft ebenfalls im Hintergrund.
- Ladefortschritt: Balken und Text unter der Auswahl und in der Statusleiste der 3D-Seite (`Workspace.show_progress`); beim Berechnen läuft ein Balken ohne feste Länge.
- Neuer Knopf „OK“: schreibt die gewählte Frisur in eine Kopie (Ordnerwahl wie bei „In Kopie schreiben“) und schließt das Fenster. Das Original bleibt unverändert.
- Geprüft im echten Fenster mit einem Testbestand aus zwei Spenderköpfen: Kategorien und Zahlen, Fortschritt 0/2 → 1/2 → fertig, Vorschau nach 2,4 s. Der Bestand dieses Rechners im Programmordner ist leer; auf deinem Rechner hängt die Auswahl von der Face-Bibliothek ab (Tab Assets).
- Team-ID im Face-Editor: freie Felder „Team-ID“ und „Team-Name“ mit „Übernehmen“ in der Karte „Grundlage“ (gilt für die markierten Faces; leer = Team entfernen; ein schon benutzter Team-ID ergänzt den Namen selbst); im Fenster „Spieler suchen“ (Doppelklick auf eine Zeile) steht das Team neben der Spieler-ID; Doppelklick auf die Spalte „Team“ öffnet „Team zuweisen“.
- Frisuren-Bestand: Knopf „Frisuren-Ordner hinzufügen …“ im Frisuren-Fenster liest einen Ordner mit Face-Ordnern im Hintergrund ein (mit Fortschritt) und fügt die Frisuren allen Kategorien hinzu. Wie viele Frisuren es gibt, hängt von deinen Ordnern ab; das Programm bringt selbst keine mit.
- Tutorial und Rundgang: Kapitel „16. Neu in Version 0.69.1“ in allen 27 Sprachen (scharfe 3D-Ansicht, Grafikkarte, Frisuren-Vorschau, Fortschritt/OK, Team-Felder, Befehle). Neu: Knopf „Rundgang starten“ im Tutorial-Fenster – das Fenster setzt sich neben das Programm und führt in sechs Schritten durch Start, Face-Editor, 3D-Fenster, Assets, Export und Einstellungen: jeder Schritt öffnet die Seite und zeigt das passende Kapitel des Tutorials (Test: alle Kapitel in allen Sprachen vorhanden). IMPLEMENTED / TESTED; die 25 Übersetzungen sind nicht von Muttersprachlern geprüft. Das Tutorial wird ab jetzt mit jeder Funktionsänderung weitergepflegt.
- Frisuren-Bestand dieses Rechners: aus deinen Faces-Ordnern (ModStudio-Dateien/Faces, Face-Ordner des Spiels, Haar-Spender) wurde ein Bestand von 1320 Ordnern eingelesen (1126 nutzbar: Kurz 1079, Mittellang 1079, Lang 1055, Viel Volumen 286, Zopf/Dutt 11, Ohne Haare 47, Bart 191, Buzz Cut 0). Er liegt als `cache/asset-library/index.json` im Programmordner (nur Zwischenspeicher). Für Buzz Cut und Zopf/Dutt gibt es in deinen Ordnern keine/kaum Spender.
- Realistische Augen in der 3D-Vorschau (IMPLEMENTED / TESTED im Programm, nicht im Spiel – es ist nur die Vorschau): `faceforge/eyeballs.py` setzt in jedes Auge einen Augapfel (Kugelkappe, Radius 11,2 mm) mit erzeugter Textur: Lederhaut mit feinen Äderchen und Randabdunklung, Iris mit Fasern, hellem Kragen und dunklem Limbusring, Pupille, Lichtreflex auf der Hornhaut und Schatten des Oberlids. Die Position kommt pro Gesicht aus den Lidlinien (Mitte der Lidöffnung, 5,5 mm hinter dem Lidrand), weil der Augenknochen bei den geprüften Köpfen nur einen Standardwert liefert und die Lider um bis zu etwa 1 cm abweichen. Bei sechs Köpfen angesehen: vier sitzen gut; zwei Köpfe (203193, 129084) haben zusammengefallene Lidlinien und bekommen deshalb keine Augäpfel. Nur Vorschau (`Scene.realistic_eyes`), nichts wird in ein Face geschrieben. Irisfarbe fest Braun, Blick geradeaus.

## Phase 34 – 0.70 Texture Studio, Stufe 1 (IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED)
- Ebenen-Studio: Undo/Redo (`texture_layers.History`, 100 Schritte, ↶ ↷, Strg+Z/Y), Reihenfolge ▲ ▼ (`move`), UV-Ansicht (`uv_map.py`, Dreieckskanten von uv0 über der Textur; Größe/Format/Mips), „3D live“ (Ebenen als `texture_overrides` in der 3D-Vorschau, entprellt, Rücksprung beim Schliessen), `validate()` vor dem Schreiben (unsichtbar/transparent/ausserhalb). Schreiben weiter nur in eine Kopie über `texture_studio.import_png`.
- Mundbreite bei lachenden Fotos (`reshape.py`): Männel-Foto Mund 21,5 → 13,4 %, Mittel 4,97 → 4,40 %; 5 Fotos ohne Lachen unverändert.
- 8 neue Tests (316 gesamt OK); Fenster mit echtem Face durchgeklickt (Ebenen, Undo, UV 6 Teile, Live-Aufruf 1024²). Nicht gebaut: GPU-Compositing der Ebenen (70.4), Spieltest (70.6). Tutorial Kapitel 17 (nur de/en übersetzt, sonst Englisch). Keine neuen Übersetzungstexte (Symbolknöpfe).

## Experiment – eigenes Kopfform-Modell (PCA) aus der Bibliothek (IMPLEMENTED, TESTED, kein Gewinn → standardmässig AUS)
- `faceforge/shape_model.py`: liest lokal (nur lesend) die Haut-Meshes vieler Faces, ordnet sie über das gemeinsame UV-Layout (Nachbar-UV, weil die Eckpunktzahl 1787–1806 schwankt) und bildet Mittel + 40 Hauptrichtungen (1470 Köpfe aus den Quellen Spielordner, ModStudio, PeCho, VirtuaRED; Rekonstruktionsfehler 1,9 mm). Modell nur in `cache/` (git-ignoriert), nicht ausgeliefert.
- Einbindung in `reshape.py` nur per Umgebungsvariable `FACEFORGE_SHAPE` (`mix`/`pca`, `FACEFORGE_SHAPE_PRIOR`), Standard aus.
- Messung an 6 Fotos (mittlere Abweichung %, kleiner = besser): heutige Anpassung 4,13; mix (Prior 0,2) 4,56; pca 5,23; mix Prior 1: 4,59; mix Prior 5: 4,25. Kinnhöhe wurde teils besser (z. B. 18,8 → 12,2), Breiten/Kinnbreite dafür schlechter. Fazit: keine Verbesserung, daher nicht aktiviert.

## Phase 35 – Sculpting: Sperrmaske (IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED)
- Bestand geprüft: Sculpt-Pinsel hatten schon Verschieben/Glätten/Aufblasen/Abflachen, Abfall (weiches Mitziehen), X-Symmetrie, Rückgängig/Wiederholen (50), Wireframe-Ansicht. Neu: Sperrmaske (`Sculptor.freeze/unfreeze`, Kugeln, innen 70 % unberührt, weicher Rand; Symmetrie spiegelt), Knöpfe ❄ / ❄✕ (Symbole, keine neuen Übersetzungstexte), blau gestrichelte Ringe. Echtes Fenster mit echtem Face: im gesperrten Bereich 0,0 mm Bewegung. 2 Tests. Tutorial Kapitel 17 ergänzt (de/en).
- Nicht gebaut: Maske als Pinselfläche (nur Kugeln), Vertex-Gruppen.

## Phase 36 – Blender starten (IMPLEMENTED / TESTED, mit echtem Blender NICHT getestet)
- `faceforge/blender_launch.py`: `find_blender` (gespeicherter Pfad, sonst neueste Standard-Installation, Versionen numerisch), `launch` (nur Programmstart, kein Skript, ändert kein Face). Knopf „Blender ▶“ neben Blender-Export/Import (Seite Export), Pfad wird als `blender_path` in den Einstellungen gemerkt. 2 Tests mit Scheinordnern. Auf diesem Rechner ist Blender nicht installiert: Start mit echtem Blender und das PES-Plugin-Zusammenspiel sind IN-GAME/PRACTICE NOT VERIFIED. Export/Import selbst waren schon vorhanden.

## Phase 37 – Scan-Weg S1–S4 (IMPLEMENTED / TESTED an künstlichem Scan; kein echter Scan, IN-GAME NOT VERIFIED)
- `scan_io.py` (OBJ; PLY u. a. über optionales `trimesh`; Einheiten mm→m, Prüfmeldungen), `scan_register.py` (MeshMonk, optional: `pip install "meshmonk[io]"`, Apache-2.0; Start über Landmarkenpaare oder Frontausschnitt, starr → nichtstarr in mm-Einheiten; Ergebnis zurück in den Kopf-Rahmen), `scan_apply.py` (RBF-Feld über den ganzen Kopf, Grenze 60 mm gegen Fehlausrichtung, schreibt nur in eine neue Kopie, nicht in/auf das Original).
- Messung (künstlicher Scan: Spenderkopf verformt, 8° gedreht, verschoben; Abstand zur dichten Scan-Oberfläche): Vorlage 2,13 mm → registriert 0,83 → ins Face geschrieben 0,87 mm. Hinweis: Punkt-zu-Punkt-Vergleiche mit dem „Original“ sind irreführend, weil die Registrierung Punkte entlang der Oberfläche verschiebt.
- Nicht gebaut: S5 Textur aus Scan, S6 Fenster, Ziel-ID/Umbenennung (Kopie behält die ID des Basis-Face). Echte Scans fehlen noch. 6 Tests (`tests/test_scan.py`, Registrierungstests werden ohne meshmonk übersprungen).

## Script layer (text tattoo) — IMPLEMENTED / TESTED (unit tests); IN-GAME NOT VERIFIED
`texture_layers.text_png` renders a text as a cached transparent PNG; the layer studio button "Aa" adds it as a normal layer
(position, size, rotation, opacity as for any PNG layer). Test: `tests/test_text_layer.py`.
Checked and found already present, not rebuilt: view buttons (front/back/left/right/top/bottom, 3/4) in the 3D window,
guided path with one "next" button, side photos recognised by file name.
Tried and discarded: whole-head auto-smooth (fold guard blocks almost all movement, 0.02 mm mean), removed again.
Skin tone gate for dark skin (`skintone.py`, DARK_*): no visible change on a test photo; tests stay green; the blotches come from the source photo.

## Likeness number (photo vs built face) — IMPLEMENTED / TESTED (unit tests + 2 cases); not in the UI
`faceforge/likeness.py`: DINOv2-small (Apache-2.0, local ONNX in cache/models, not shipped) on the grey face area of both pictures,
cosine similarity. Two real cases: own render 0.749/0.755 vs the other person's render 0.645/0.652. Measures overall look, not identity;
for comparing variants of one person. `faceforge/hair_embed.py` (hair region) is the same idea for hairstyles, still an experiment.

## Comparison measures and best-of hair — IMPLEMENTED / TESTED (unit tests + real builds); not in the UI, IN-GAME NOT VERIFIED
`faceforge/measures.py`: skin (both cheeks + forehead), hair (segmentation) and iris colour as Lab distance photo vs front render, one summary line
("Gesamteindruck 0.75 · Haut mittel (dE 10) · Haar weit (dE 21) · Iris weit (dE 25)"); stored as `measures` and `likeness` in `<id>_info.json`.
`photo2face.py --hair auto --best-of N`: builds the N best hair suggestions and keeps the one with the highest likeness (marek test: 0.844 -> 0.876 with N=2).
Grades (good/fair thresholds in dE) are first guesses, not calibrated.

## Skin from photo (photo -> .ftex skin of an existing face) — IMPLEMENTED / TESTED (real face + one photo, unit tests); IN-GAME NOT VERIFIED
`faceforge/skin_from_photo.py` + button "Skin from photo …" in the face editor (`skin_from_photo_ui.py`): projects the photo onto the face's own head
(phototex), cleans it like a full build, writes face_bsm_alp into a COPY. Shape, hair and eyes stay. Measured on one case: skin dE 31.7 -> 6.5.
A projection onto a head that was not fitted to the person can distort; the head shape is not changed by this command.

## Hairstyle choice by embeddings — measured, NOT switched on
5 photos, top-30 donor candidates, builds with the picked donor, likeness (DINOv2) photo vs render: current choice 0.791, DINOv2 re-rank 0.794,
CLIP image re-rank 0.796, CLIP text-profile re-rank 0.791. Three of five photos pick the same donor in all variants. No clear gain: stays off.
`--best-of N` (build several, keep the most alike) is the direct alternative (marek: 0.844 -> 0.876).

## Skin smoothing option (`--skin-smooth 0..1`) — IMPLEMENTED / TESTED (unit + one posterised photo); default OFF
`skintone.smooth_skin`: pulls mid-scale colour/lightness patches of the face skin towards the local average. A posterised source photo:
cheeks/forehead calmer, but the dark-red zones around the eyes stay (outside the skin mask by design) and the measured skin distance to the photo
gets worse (dE 2 -> 7, likeness 0.76 -> 0.71), because the photo itself is that harsh. Not on by default.

## Skin from photo: share of the photo skin (blend) — IMPLEMENTED / TESTED
`apply_photo_skin(..., blend=0..1)`, asked in percent by the button (27 languages). Real-window test, same face and photo: skin distance 32.0 -> 9.9 at 60 %, 5.8 at 100 %.

## Beard from a second donor — PLANNED, investigated (no build)
`tools/beard_donors.py` (read-only) lists which hair donors carry a beard of their own. First 400 donors of the faces root: 127 have beard triangles
in the hair model, but only 5 have a separate beard texture; the others draw the beard from the same `hair_parts_*` atlas as the hair.
Consequence: "hair of A + beard of B" needs (1) adding meshes to hair_high.fmdl (the writer keeps the file layout, no add-mesh API) and (2) merging
two texture atlases. Not done: it needs format work that cannot be verified without the game. Available now: donor beard yes/no, beard colour.

## Qualitätsrunde mit Foto-Benchmark (7 Fotos) — IMPLEMENTED / TESTED, IN-GAME NOT VERIFIED
`tools/benchmark_photos.py` baut jedes Testfoto und schreibt `bericht.html`; die Messwerte bleiben getrennt.
- Kopfwahl nach Gesichtsform (`--base-match shape`, `faceforge/head_match.py`): kein Gewinn (Gesamteindruck 0,820 → 0,816), **aus**.
- Vollbart des Spenders nur bei Vollbart im Foto (Wangen dunkel und gekörnt; Schwellen an 7 Fotos eingestellt).
- Langes helles Haar wird nicht mehr nachgedunkelt.
- Hautausgleich wirkt nur noch auf die Farbe: Licht/Schatten 0,76 → 0,80, Kontrast 0,70 → 0,77, Haut-dE 1,34 → 1,20.
- Frisurwahl (best-of) bewertet auch Haarfläche und Haarfarbe: Haar-dE 11,9 → 9,7. Offen: Strähnen/Haarreste bei manchen Spendern erkennt kein Messwert.
- Oberfläche: Schalter „Beste aus 8 Frisuren“, Fenster „Varianten vergleichen“ mit Hinweisen je Qualität.
- Nicht gebaut: feinere Haaranalyse (Scheitel, Ansatz, Locken), Bart-Typen/-Länge, vollständige Qualitätsbewertung (Geometrie, Hautstruktur, Bart).

## 0.71.0 (Arbeitsstand, Zweig feature/0.71-realism, nicht veröffentlicht)

- TESTED: gemalte Stirnsträhnen des Basiskopfes entfernen (`skintone.clean_forehead_strands`); greift in den 7 Testfotos nur bei foto1.
- TESTED: helles Blond aus dem hellen Haarteil messen (`hairmatch.hair_tone`); greift nur bei `blond`.
- TESTED: „Qualität prüfen“ (`quality.face_check`), Foto als Vergleich im Varianten-Fenster.
- PLANNED: Haarreste aus der Spender-Geometrie erkennen (foto3, hängende Zöpfe); Naht zwischen Stirn und Kopfhaut; Augenpartie.
- IN-GAME NOT VERIFIED.

## 0.72.0

- TESTED: Frisuren-Spender mit herabhaengendem Haar aussortieren (`photo2face.loose_hair`, `hairmatch.hanging_hair`, Schwelle 0.002).
- IN-GAME NOT VERIFIED.

## 0.73.0

- TESTED: texturierte 3D-Ansicht komplett auf der Grafikkarte (`gpu_view.draw_view`), CPU-Weg unveraendert als Rueckfall.
  Messung (RTX 4070 Laptop, tools/benchmark_view.py): 1024 px 890 -> 33 ms, 1600 px 1767 -> 73 ms; im Fenster beim Drehen
  3,8 Bilder/s (384 px) -> 27 Bilder/s (652 px). Abweichung zum alten Bild: nur die frueheren dunklen Quadrate um Haarkarten.
- OFFEN: Ladezeit eines Faces (ca. 1,3 s), Speicher/VRAM nicht gemessen, Editor-Vorschau (tools/touchup) nicht umgestellt,
  andere Grafikkarten ungetestet.

## 0.74.0

- TESTED: Changelog-Fenster nach Update (faceforge/whats_new.py, Inhalt aus CHANGELOG.md, Englisch, je Version einmal; erneut ueber Hilfe F1), Systeminfo kopieren, gemerkte 3D-Darstellung, gemerkte Ohrposition (faceforge/local_cache.py, cache/): Oeffnen eines bekannten Faces nach Neustart ca. 1,8 -> 0,5 s.
- Geprueft und nicht neu gebaut, weil vorhanden: Pruefung vor dem Export (export_check.py), Schritt-fuer-Schritt-Fuehrung (next_step.py), Qualitaetspruefung (quality.py).
- OFFEN (0.75): Augenfarbe, erstes Laden eines unbekannten Faces, Speichermessung, andere Grafikkarten, Spieltest.
