# Stand 0.77 (Version 0.77.0)

## Punkt 2: Hardware-Presets – IMPLEMENTED / TESTED

- `performance.py`: Presets Sparsam / Ausgewogen / Hohe Qualität; "Automatisch" richtet sich nach CPU-Threads, RAM, Grafikspeicher (Windows-Registry) und Bildschirmbreite. Erkennung einmal je Start, ohne OpenCV/ONNX (8 ms auf dem Test-PC).
- Preset setzt 3D-Darstellung und Vorschau-Cache. Eigene Änderung an einem der beiden Werte = "Benutzerdefiniert". Alte Einstellungen: unverändert = Automatisch, geändert = Benutzerdefiniert. Wer "Höchste Qualität" (bisheriger Standard) bewusst gewählt hatte, gilt als unverändert.
- Fertige Faces (Texturauflösung, Geometrie) sind in jedem Preset gleich.
- Geprüft: alle Tests; Einstellungsseite bei 1536×800 und 1920×1080 ohne Scrollen. Schwächere PCs nur mit vorgegebenen Werten geprüft, nicht auf echter Hardware.

## Offen (PLANNED)

Punkt 3 Vollbild/3D-Workspace, 4 einheitlicher Fortschritt, 5 kompakte Dialoge.
