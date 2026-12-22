# Rappelz96 FaceandMore CreationTool v0.66.0b1 – Beta 1 (Complete 3D Studio, erste Stufe)

**Dies ist eine Beta.** Im Spiel bestätigt (Face 125831): Augen-Achsen X/Y, Textur-Import des Textur-Studios, Miniface-Datei. Alles andere ist getestet, aber **nicht im Spiel geprüft**.

## Neu
- **Augen-Kalibrierung:** Editor neu auf einem Augenmodell: Rechts/Links verknüpfen, Spiegeln, Mitteln, Rückgängig/Wiederholen (Strg+Z/Y), laufende Diagnose, Achsenbeschriftung (Höhe / Tiefe / Abstand). Schrittweite 0,005. Neues Fenster **3D-Ansicht …** mit fünf Ansichten (vorn, Seite, schräg, rechtes, linkes Auge).
- **Cyber-Blue-Theme** (bestehendes Theme „cyber“ überarbeitet).
- **3D-Viewport-Overlay:** Ansichts-Chips (Vorn/Links/Rechts/Oben) und Werkzeugleiste (Zurücksetzen, Zoom, Drahtgitter, PNG).
- **Foto-Hilfslinien:** Oval, Augen, Mittellinie und Drittel-Linien über dem Foto.
- **Dashboard:** zuletzt bearbeitete Faces und Projekte, letzte Exporte, Systemdiagnose, Schnellzugriff.
- **Export-Prüfung** vor jedem Ordner-/ZIP-Export: kaputte Faces, fehlende Texturen, doppelte oder ungültige IDs, bestehende Ziele.
- **Textur-Studio** (im 3D-Arbeitsbereich): Texturliste mit Vorschau-Leiste, Kanäle RGBA/RGB/R/G/B/A (roh), Vorher/Nachher, PNG-Export, PNG-Import nur in eine Kopie und nur in gleicher Größe.
- **Miniface-Studio** (im 3D-Arbeitsbereich): Ansicht des vorhandenen Minifaces, neu aus Foto mit Zoom und Verschiebung, Speichern (256×256 DXT5) mit Sicherung des alten.
- Neue Texte in allen 27 Sprachen (Übersetzungen nicht muttersprachlich geprüft).

- **Tutorial-Button** in der Seitenleiste: Anfänger-Tutorial in allen 27 Sprachen (Übersetzungen nicht von Muttersprachlern geprüft), Englisch als Ersatz.
- **Dein Weg** auf der Startseite: zeigt Schritt für Schritt Foto → Gesicht → 3D → Export, markiert den nächsten logischen Schritt und nennt die Exportmöglichkeiten.
- **Spiel-Integration** (Export-Seite, „Ins Spiel installieren …“): sucht Mod-Ordner, installiert Gesichter und Miniface mit Sicherung und Journal, „Letzte Installation rückgängig“. **Im Spiel bestätigt** (Face 125831 mit Miniface installiert → im Spiel sichtbar → rückgängig, Mod danach wie vorher).
- **Ebenen-Studio** (3D-Seite, „Ebenen (Tattoos, Narben) …“): PNG-Ebenen mit Position, Größe, Drehung, Deckkraft und Mischmodus über einer Gesichtstextur, Live-Vorschau, Ergebnis nur in eine Kopie. Alphakanal der Textur bleibt unverändert. **Im Spiel bestätigt** (Ebenen sichtbar).
- **Miniface-Stapel** (Export-Seite, „Minifaces aus CSV …“): CSV `id;foto;zoom;dx;dy`, Vorlage zum Speichern, vorhandene überspringen oder ersetzen (mit Sicherung), Bericht pro Zeile. Getestet; Format ist dasselbe wie im Miniface-Studio.
- Sprachprüfung: 7 nicht übersetzte Texte und ein fehlerhafter Platzhaltertext in 25 Sprachen korrigiert; Test sichert das ab.

## Bekannte Grenzen
- Augen: X = oben und Y = nach hinten sind im Spiel bestätigt; Z (seitlich, gespiegelt) ist aus Bildern abgeleitet.
- Haar-Spiegeln ist **nicht** enthalten (Bart und Haar teilen Vertices und Knochen; Zuordnung nicht belegt).
- PNG-Import und Miniface-Datei sind im Spiel bestätigt; Block-Kompression rauscht beim Neu-Kodieren leicht. Das Miniface-Fenster mit Foto statt Render ist im Spiel nicht geprüft.

## Installation
- **Einstellungen → FaceForge-Updates**. Vorher Faces sichern.

# Rappelz96 FaceandMore CreationTool v0.66.0b1 – Beta 1 (Complete 3D Studio, first stage)

**This is a beta.** Verified in game (face 125831): eye axes X/Y, the Texture Studio's texture import, the miniface file. Everything else is tested but **not verified in game**.

## New
- **Eye calibration:** editor rebuilt on an eye model: link right/left, mirror, average, undo/redo (Ctrl+Z/Y), live diagnosis, axis labels (height / depth / distance). Step 0.005. New **3D view …** window with five views (front, side, angled, right eye, left eye).
- **Cyber Blue theme** (existing "cyber" theme reworked).
- **3D viewport overlay:** view chips (front/left/right/top) and tool bar (reset, zoom, wireframe, PNG).
- **Photo guides:** oval, eyes, centre line and thirds lines over the photo.
- **Dashboard:** recent faces and projects, latest exports, system diagnostics, quick navigation.
- **Export check** before every folder/ZIP export: broken faces, missing textures, duplicate or invalid IDs, existing targets.
- **Texture Studio** (in the 3D workspace): texture list with thumbnail strip, channels RGBA/RGB/R/G/B/A (raw), before/after, PNG export, PNG import only into a copy and only at the same size.
- **Miniface Studio** (in the 3D workspace): view the existing miniface, rebuild it from a photo with zoom and shift, save (256×256 DXT5) with a backup of the old one.
- New texts in all 27 languages (translations not reviewed by native speakers).

## Known limits
- Eyes: X = up and Y = backward are verified in game; Z (lateral, mirrored) is inferred from pictures.
- Hair mirroring is **not** included (beard and hair share vertices and bones; assignment not verified).
- PNG import and the miniface file are verified in game; re-encoding block compression adds slight noise. The Miniface Studio window with a photo instead of a render is not verified in game.

## Installation
- **Settings → FaceForge updates**. Back up your faces first.
