# FaceForge – Repository-Audit und Phase 2: Fotoverbesserung

Stand der Arbeitskopie: Quellarchiv `v0.50.0b6` (ZIP-SHA256 `7bdb99ff754e44d0603efa64c9af4cf2b5bc6078795e3350b7c125e931ebbf8c`).

## 1. Technische Bestandsaufnahme

### Projekt und Architektur

- Programmversion: `0.50.0b6`, gesetzt in `FaceForge.pyw`.
- GUI: Tkinter/ttk; `FaceForge.pyw` orchestriert die Oberfläche, Hintergrund-Threads und isolierte Python-Unterprozesse für umfangreiche Face-Build-Aufgaben.
- Fachlogik liegt in `faceforge/`; PES-Binärverarbeitung liegt getrennt in `pesfmt/`; Werkzeuge und Build-/Import-Helfer liegen in `tools/`.
- Vorhanden sind 27 Sprachcodes samt Sprachdateien und Flaggen.
- Pflichtabhängigkeiten aus `requirements.txt`: MediaPipe, NumPy, Pillow, OpenCV-contrib, ONNX Runtime und `packaging`. Es wurde für Phase 2 keine Pflichtabhängigkeit hinzugefügt.

### Foto, Landmarken und FLAME

- `faceforge/photocheck.py`: Fotoqualität anhand von Gesichtshöhe, Blickrichtung, Neigung, Schärfe, Helligkeit und Helligkeitsunterschied der Gesichtshälften.
- `faceforge/landmarks.py`: MediaPipe Face Landmarker mit 478 Landmarken; Modellpfad `models/face_landmarker.task`.
- `faceforge/imageprep.py`: bisherige nicht-generative Basisverbesserung und Vergrößerung; kein Vorher/Nachher-Dialog.
- `faceforge/phototex.py`: projiziert das Foto über Landmarken und native Kopfgeometrie auf die Haut-UV-Textur.
- `faceforge/skinlight.py`: vorhandene LAB-basierte Beleuchtungsnormalisierung (`delight`), geometriegestützte Lichtkorrektur (`geometry_delight`) und weitere Hautshader-Helfer. Diese Korrekturen wurden bislang im Hauttextur-Build genutzt.
- `faceforge/flame_prior.py`: lädt FLAME 2023 Open über `models/flame2023_open.npz`, bildet Landmarken auf die neutrale FLAME-Geometrie ab und regularisiert XY-Identitätsbewegungen mit den vorhandenen Shape-Modi. Der bestehende native PES-Kopf bleibt die Zielgeometrie; FLAME ersetzt den PES-Kopf nicht.
- `tools/import_flame.py`: separater Import-/Konvertierungspfad für das Open-Modell.

### 3D, Haare und Blender

- `faceforge/workspace.py` und `faceforge/model_viewer.py`: 3D-Vorschau mit Kamera-Steuerung, Rendering, Material-/Wireframe-/Solid-Modi, Mesh-Auswahl, Isolation und UV-Vorschau.
- `faceforge/hair.py`, `hairmatch.py`, `scalp.py` und `tools/hair_gallery.py`: Haarspender-Suche und -Matching, Haar-/Bart-Farbverarbeitung, Scalpbemalung und Vorschau vorhandener Assets.
- Ein eigenständiger Generator für Strands, Hair Cards und optimierte PES-Hair-Cluster ist im Quellcode nicht vorhanden.
- `faceforge/blender_export.py`: exportiert eine native Arbeitskopie mit relevanten FMDL-/Texturdateien als ZIP und validiert einen separaten Blender-Rückimport. Blender selbst und der PES Face/Hair Modifier sind externe Programme/Add-ons; es ist keine eingebettete Blender-Runtime.
- Ein interaktiver Sculpting-Brush-Editor mit Vertex-/Inflate-/Smooth-/Move-Brushes ist im geprüften Workspace nicht vorhanden.

### PES und Updates

- `pesfmt/fpk.py`, `fmdl.py`, `ftex.py`, `face.py` und `face_diff.py` enthalten Parser und Writer für die jeweils implementierten Strukturen.
- FMDL-Records enthalten dokumentierte unbekannte Felder; Rohblöcke werden für nicht interpretierte Inhalte vorgehalten. Der Quellcode dokumentiert, dass einige Layouts aus Referenzdateien abgeleitet wurden. Das ist keine Garantie für alle PES-/Football-Life-Varianten.
- `face_diff.py` bearbeitet bekannte FACE-v5-Werte. Der Beta-6-Augeneditor sichert vor dem Schreiben `face.fpk`.
- `faceforge/updates.py` und `update_installer.py` implementieren Manifest-/Hash-Prüfung, Pfadvalidierung, Backup/Transaktionsjournal und Rollback.
- `faceforge/editor.py` enthält eine History für Profil-/Editorzustände. Diese ist kein universelles Mesh-Sculpting-Undo-System.

### Modelldateien im gelieferten Material

Das Source-ZIP enthält `models/README.md`, aber keine `.task`, `.tflite`, `.onnx`- oder `.npz`-Gewichte. Sein SHA-256 stimmt mit dem Eintrag für das Source-ZIP in `SHA256SUMS.txt` überein; dieses Archiv ist daher die Audit-Basis. Das zusätzlich gelieferte allgemeine ZIP und TAR sind untereinander inhaltsgleich (jeweils 162 Dateien), unterscheiden sich aber in mehreren Dateien vom Source-ZIP. Keines davon ist das in `SHA256SUMS.txt` bezeichnete `...-Windows.zip`. Der offizielle Windows-Portable-Download wurde nicht mitgeliefert und konnte deshalb nicht auf Modellgewichte geprüft werden. `models/README.md` beschreibt, dass die Windows-Ausgabe die Modelle enthalten soll.

## 2. Phase 2 – Implementierte Fotoverbesserung

### Natural Mode

- Vorher/Nachher-Vorschau direkt über den bestehenden Button **Bild verbessern**.
- Stärke-Regler mit erneuter Vorschau.
- Helligkeitskorrektur in LAB-Luminanz; lokale, weiche Aufhellung dunkler Schattenbereiche.
- Sehr zurückhaltender Weißabgleich nur dann, wenn ausreichend neutrale Bildpixel vorliegen.
- Wenn MediaPipe-Landmarken verfügbar sind, wird `skinlight.delight` mit begrenzter Stärke auf die Gesichtsumgebung angewendet. Die vorhandene Lichtkorrektur wird damit auch als kontrollierbare Foto-Vorschau nutzbar.
- Wenn Landmark-Modell oder MediaPipe nicht installiert/verfügbar ist, läuft eine allgemeine konservative Korrektur weiter; die GUI zeigt an, dass keine Gesichtserkennung aktiv war.
- Dezente Kontrast-/Schärfeanpassung nach der Lichtkorrektur; keine generative Änderung von Gesichtsmerkmalen.
- Unterstützte Transparenz bleibt erhalten. Die vorhandene Vergrößerungslogik bleibt bestehen.
- Speichern als neue PNG-Datei unter `Output/_optimized/`; Original bleibt unverändert. Speichern erfolgt über eine temporäre Datei und atomare Ersetzung des Zielpfads.
- Vorschau- und Speichervorgänge laufen in Hintergrund-Threads; die Tkinter-Oberfläche bleibt währenddessen bedienbar.

### AI Reconstruction

Der Modus wird in der Oberfläche sichtbar, ist jedoch deaktiviert. Der Grund: In den bereitgestellten Archiven befindet sich kein geprüfter Gesichtsrekonstruktionsadapter samt Gewichten. Ein bloßer GAN-/Inpainting-Aufruf wäre keine verifizierte Identitätsrekonstruktion und würde geschätzte Merkmale nicht zuverlässig von echten Bildinformationen trennen.

Die vom Nutzer verlinkte GitHub-Topic-Seite ist ein Verzeichnis, keine konkrete Modellauswahl. Zwei konkrete Kandidaten wurden geprüft:

- GFPGAN: Apache-2.0, benötigt zusätzlich PyTorch, BasicSR/FaceXLib und separate Gewichte. Die Projektbeschreibung weist bei den Modellvergleichen auf mögliche leichte Identitätsänderungen hin. Das ist für FaceForge ein Risiko und macht GFPGAN ungeeignet als stillen Standardfilter.
- CodeFormer: bietet eine Fidelity-Gewichtung und dokumentierte Face-Inpainting-Funktionen, steht aber unter der NTU S-Lab License 1.0. Vor einer Weitergabe/Integration müssen deren Bedingungen geprüft werden; außerdem sind separate Gewichte und eine zusätzliche PyTorch-Umgebung nötig.

Daher werden beide nicht als Pflichtabhängigkeit eingebaut und keine synthetischen Gesichtsdaten als natürliche Korrektur ausgegeben.

## 3. Regression und Grenzen

- Bestehende Tests vor Phase 2: 81/81 bestanden.
- Neue Tests: Fallback ohne Landmark-Modell, lokale Schattenkorrektur, Stärke 0, Alphakanal, unveränderte Originaldatei/atomisches Speichern und Aufruf des vorhandenen Landmark-/Delight-Pfads.
- Die konkrete Ausführung mit echtem MediaPipe-Modell, Windows-Python-3.12-Paket und echten Spielerporträts muss zusätzlich auf dem Zielsystem erfolgen.
- Hair segmentation und AI Reconstruction bleiben aus; die Meta-Information markiert beides explizit als nicht ausgeführt.
- Kein FMDL-/FPK-Code wurde für Phase 2 verändert.

## Abschluss Phase 2 (v0.50.0b9)

Die Texte des Foto Studios liegen in allen 27 Sprachen vor: Deutsch und Englisch in `FaceForge.pyw`, die übrigen in `lang/*.json`. Ein Test prüft Vollständigkeit und den Platzhalter `{error}`.
