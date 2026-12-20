# V 0.50 Stable: Audit-Stand und MOVE-Brush

Stand 20.12.2026, Grundlage v0.50.0b9. Veröffentlicht als V 0.50 auf Wunsch des Nutzers; offene Punkte stehen in den Release Notes.

## Rendering und GPU (geprüft)

- Die 3D-Darstellung ist ein NumPy-Software-Rasterizer (`faceforge/raster.py`). Es gibt kein OpenGL, Direct3D oder CUDA, also keine GPU-Beschleunigung der Darstellung.
- GPU wird nur optional für KI-Inferenz über ONNX Runtime genutzt (`faceforge/performance.py`).
- MOVE-Berechnungen laufen auf der CPU: ein Zug-Schritt 2–3 ms (zwei echte Faces).
- Bildaufbau (Face 129084, 7.049 Vertices), Messrechner des Nutzers: texturiert 163 ms bei 256 px (während der Bewegung), 534 ms bei 512 px; einfarbig 41 ms bzw. 122 ms.
- Flüssigeres Formen: Ansicht „Einfarbig“. Ein GPU-Renderer wäre ein eigener Schritt.

## MOVE-Brush

- Engine: `faceforge/sculpt.py`, Oberfläche: `faceforge/workspace.py`.
- Geändert werden nur Position, Normale und Tangente. UVs, Indizes, Bones, Weights und Materialien bleiben.
- Schutz: Zug höchstens halber Pinselradius; Dreiecke dürfen nicht umklappen oder unter 10 % ihrer Fläche fallen.
- Speichern nur als Kopie in einen leeren Ordner bzw. eine neue Datei; Bounding-Boxen werden nur vergrößert.

### Geprüft

Automatisch (`tests/test_sculpt.py`) und über das Tk-Fenster mit Kopien zweier echter Faces (129084, 165274), Maus-Ereignisse simuliert: Picking, Cursor, Zug, Abbruch, Undo/Redo, Kamera (Drehen, Verschieben, Zoom), Speichern als Kopie, Original per SHA-256 unverändert.

### Offen und bekannte Grenzen

- Vom Nutzer am 20.12.2026 mit der Maus abgenommen. Im Spiel noch nicht getestet.
- `face_diff.bin` (Augenpositionen) wird nicht angepasst; starke Änderungen an den Augen können im Spiel abweichen.
- Das Picking trifft auch durchsichtige Teile der Haarflächen; dann Mesh isolieren.
- Beim isolierten Mesh bewegen sich Nachbar-Meshes nicht mit.
- SMOOTH, INFLATE, FLATTEN und X-Symmetrie sind eingebaut (20.12.2026), automatisch und an 129084 und 165274 geprüft; zusätzlich von Claude mit echter Maus an 129084 getestet (alle vier Brushes mit Symmetrie, Rückgängig). Abnahme durch den Nutzer offen.
- X-Symmetrie spiegelt räumlich an x = 0; die Faces selbst sind nicht exakt spiegelgleich.
- Verschieben startet mit 50 % Stärke, die anderen Brushes mit 100 %.
- SMOOTH hält offene Ränder fest. INFLATE kann nur aufblähen, nicht eindrücken.

## Noch nicht geprüft (Master-Prompt)

Vollständiges Repository-Audit (Altlasten, Abhängigkeiten, Projektverwaltung), Migrationen und Kompatibilitätsmatrix für V 0.50 Stable.
