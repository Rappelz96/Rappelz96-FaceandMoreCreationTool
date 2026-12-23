# Stand 0.80 (Version 0.80.0)

## Punkt 5: Fenstergrößen und Dialoge – IMPLEMENTED / TESTED

Neu `faceforge/window_memory.py` (gemeinsamer Helfer, Ablage `cache/windows.json`, löschbar):
- Dialoge und Werkzeugfenster öffnen dort, wo sie zuletzt waren; frei skalierbare Fenster auch in der letzten Größe.
- Nie kleiner als der Inhalt, nie größer als der Bildschirm, immer auf dem Desktop (auch nach Monitorwechsel).
- Größe wird bei maximierten Fenstern und in der geführten Tour nicht übernommen.

Getestet bei 1280×720 und 1920×1080 (Position bleibt, nichts abgeschnitten). Retusche- und separates 3D-Fenster
nutzen denselben Helfer, wurden aber nicht einzeln durchgespielt. Kleine Zeilen-Dialoge, Spenden-, Einrichtungs-
und Neuigkeiten-Fenster unverändert. Eine zweite Bildschirm-Anordnung wurde nur simuliert.

Kompakte Dialoge und sichtbarer Fortschritt: aus 0.78 und 0.79 (nicht erneut geändert).
