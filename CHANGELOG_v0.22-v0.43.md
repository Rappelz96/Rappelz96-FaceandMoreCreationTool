# Changelog: v0.22 → v0.43

## Deutsch

### Seit v0.22

- Mehransichten-Passform mit zusätzlichen Seitenfotos und 20 Reglern für Kopfform und Gesichtszüge.
- Frisurenkatalog aus den lokal installierten PES-Face-Ordnern; Kategorien nach Länge und Volumen.
- Manuelle Fotoquellen-Suche, stabilerer Haartransfer sowie JPG/JPEG, PNG, WEBP, BMP, DDS und JNG als Fotoeingaben.
- 3D-Vorabansichten aus Front- und Seitenfotos; unsichtbare Bereiche werden anhand des gewählten Basis-Kopfes geschätzt.
- Haartextur-Radierer und Reparaturpinsel mit weichen Übergängen.
- Nicht-destruktive Bildverbesserung, Laufzeitanzeige für längere Vorgänge und Team-Batch-Erstellung samt Vereinsordner und Übersichtsscreenshot.
- Haarlose Vorschau mit entfernter Haargeometrie und hautfarbener Kopfhaut; Glatzen-Builds stellen bis zu 100 passende Frisuren zur späteren Auswahl bereit.
- Bilder mit geöffnetem Mund werden vor dem Texturieren behandelt, damit Zähne nicht auf den geschlossenen PES-Mund übertragen werden.
- 27 Sprachen, F1-/Einstellungen-Hilfe, Flaggen und landestypische Sprachnamen; Credits, Supportadresse und Spendenlink.

### v0.43

- Fotos können ohne Spieler-ID und ohne `Player.bin` gebaut werden. FaceForge sucht eine freie Face-ID im Bereich `900000–999999`; diese ID muss später einem Spieler im Spiel zugeordnet werden. Lokale PES-Face-Ordner bleiben die Quelle für Basis-Köpfe und Frisuren.
- Ein einziger Miniface-Schalter erstellt den transparenten 256×256-DDS-Freisteller. Beim Export kommt er in `Minifaces\common\render\symbol\player\<ID>.dds`.
- Einstellungen für Original-, Dunkel- und Hell-Design.
- Automatische vertikale und horizontale Scrollleisten im Hauptfenster sowie horizontales Scrollen bei langen Listen.
- RAM-Auswahl: dynamisch oder 2/4/6/8 GB maximales Arbeitsbudget. Der Wert reserviert keinen RAM und wird am aktuell freien Speicher begrenzt.
- Timer für Vorabrender, Fotoverbesserung, Qualitätsprüfung, Lichtvorschau und Face-Ordner-Scan; der Build-Timer bleibt erhalten.
- Frisuren-Neuerstellung schließt das Unterfenster und zeigt den Fortschritt im offenen Hauptfenster.
- Face-Ordner-Prüfung für FPK, Modelle und referenzierte FTEX-Texturen. Unvollständige Ordner können nach Bestätigung in einen datierten Sicherungsordner verschoben werden.
- Durchsuchen-Schaltfläche für PES-Face-Ordner, mehr Fehlersuche-Tipps in der F1-Hilfe und aktualisierte Texte in allen 25 zusätzlichen Sprachdateien.
- `Rappelz96-FaceandMoreCreationTool.exe` mit dem Projekt-Icon als zusätzlicher Startweg; BAT-Start bleibt verfügbar.
- Fortschrittsanzeige korrigiert: Ein gleichzeitig endender Foto-Check setzt einen laufenden Build nicht mehr fälschlich auf „Bereit“ oder 100 %.

## English

### Since v0.22

- Multi-view fitting from side photos and 20 controls for head shape and facial features.
- Hairstyle catalog built from locally installed PES face folders, grouped by length and volume.
- Manual photo-source search, more stable hair transfer, and JPG/JPEG, PNG, WEBP, BMP, DDS and JNG photo inputs.
- 3D pre-renders from frontal and side photos; hidden areas are estimated from the selected base head.
- Hair-texture eraser and repair brush with softened edges.
- Non-destructive image enhancement, elapsed-time display for long operations, and team batch creation with a club folder and squad overview screenshot.
- Bald preview with hair geometry removed and a skin-coloured scalp; bald builds prepare up to 100 compatible hairstyles for later selection.
- Open-mouth photos are processed before texturing so teeth are not painted onto the game's closed mouth.
- 27 languages, F1/Settings help, flags and native language names; updated credits, support address and donation link.

### v0.43

- Photos can be built without a player ID or `Player.bin`. FaceForge finds a free face ID in `900000–999999`; assign that ID to a player in the game later. Local PES face folders remain the source of base heads and hairstyles.
- One miniface switch creates the transparent 256×256 DDS cut-out. Export places it at `Minifaces\common\render\symbol\player\<ID>.dds`.
- Original, dark and light themes in Settings.
- Automatic vertical and horizontal scrolling in the main window, plus horizontal scrolling for long lists.
- RAM choices: dynamic or a 2/4/6/8 GB maximum working budget. This does not reserve RAM and is capped according to currently available memory.
- Timers for pre-rendering, image enhancement, photo checks, light previews and face-folder scans; the build timer remains.
- Hairstyle rebuild closes its child window and reports progress in the still-open main window.
- Face-folder audit checks FPK archives, models and referenced FTEX textures. With confirmation, incomplete folders can be moved to a dated backup folder.
- Browse button for PES face folders, expanded F1 troubleshooting help and updated text in all 25 additional language files.
- `Rappelz96-FaceandMoreCreationTool.exe` launcher with the project icon, alongside the BAT launcher.
- Fixed progress reporting so a photo check finishing in parallel cannot mark a face build as ready or 100% complete.
