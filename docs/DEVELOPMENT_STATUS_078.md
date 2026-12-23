# Stand 0.78 (Version 0.78.0)

## Punkt 3: Vollbild und 3D-Workspace – IMPLEMENTED / TESTED (gemessen, nicht am Bildschirm angesehen)

Die App ist nicht DPI-bewusst (Windows vergrößert sie als Ganzes): nutzbar sind z. B. bei 1920×1080 mit 150 % nur 1280×720. Gemessen mit vorgegebener Bildschirmgröße bei 1093×614, 1280×720, 1366×768, 1920×1080.

Behoben: Face-Editor-Seite bei 1280×720 (rechts abgeschnitten); Augen-Editor, Frisur-Tausch, Textur-Ebenen, Pack-Verwaltung (Knöpfe außerhalb); 3D-Werkzeugzeilen; feste Dialoggrößen auf den Bildschirm begrenzt.
Helfer in `ui_style.py`: column_width, wrapping, wrap_tail, scroll_column, keep_on_screen, fit_geometry.

Offen: Bei 1093×614 (1366×768 mit 125 %) brauchen Start, Face-Editor, Assets und Export weiter den waagerechten Scrollbalken; das 3D-Bild ist dort klein (155 px hoch). `whats_new.py` und `touch_panel.py` unverändert (nicht änderbar).

## Danach (PLANNED)
Punkt 4 einheitlicher Fortschritt, Punkt 5 kompakte Dialoge.
