# FaceForge v0.65.1b5 – Beta 5

## Neu
- **Output-Ordner einlesen …** (Fotos-Seite): liest fertige Faces aus einem Ausgabeordner (Ordner mit ID-Namen, `<ID>`) wieder in die Fotoliste ein. Steht in `<ID>_info.json` das Originalfoto, wird es übernommen; sonst wird das Face nur angezeigt und beim Erstellen übersprungen.
- **Sitzung wird gemerkt:** Die Fotoliste wird beim Schließen in `Data\session.json` gespeichert und beim nächsten Start wiederhergestellt.
- **Export-Layout D – nach ID:** `…\<ID>\Asset\…\real\<ID>` (wie B, aber der äußere Ordner trägt nur die ID).

## Behoben
- Update von **0.50.0, 0.50.1 und 0.51.0** klappt wieder (seit Beta 3 abgelehnt: „Unknown existing file: faceforge/touch_panel.py“).

## Installation
- Ab 0.48: **Einstellungen → FaceForge-Updates**. Dies ist eine Beta.

## New
- **Load output folder …** (Photos page): reads finished faces from an output folder (ID-named folders, `<ID>`) back into the photo list. If `<ID>_info.json` names the original photo, it is used; otherwise the face is only shown and skipped when building.
- **Session is remembered:** the photo list is saved to `Data\session.json` on close and restored on the next start.
- **Export layout D – by ID:** `…\<ID>\Asset\…\real\<ID>` (like B, but the outer folder carries only the ID).

## Fixed
- Updating from **0.50.0, 0.50.1 and 0.51.0** works again (refused since beta 3: "Unknown existing file: faceforge/touch_panel.py").
