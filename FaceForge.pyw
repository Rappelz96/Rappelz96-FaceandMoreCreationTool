"""FaceForge beta: 3D faces for PES 2021 / Football Life from photos.

Window in German or English.  Photos of several players are imported at once,
the player ID comes from the file name or Player.bin where available; otherwise
FaceForge assigns an unused face ID, and all faces
are built one after the other with tools/photo2face.py.
"""
import json
import shutil
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import ttk, filedialog, messagebox, simpledialog

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from faceforge.players import read_player_bin, search, from_filename  # noqa: E402

C_BG, C_PANEL, C_FIELD = '#1e1e1e', '#252526', '#303033'
C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = '#1683d8', '#66c5ff', '#f0f0f0', '#b5b5b5', '#414145'
from faceforge.ui_style import PALETTES as THEME_PALETTES

DONATE_URL = 'https://www.paypal.com/paypalme/RobinWiedemann'
APP_NAME = 'Rappelz96 FaceandMoreCreationTool'
VERSION = '0.52.0'
SETTINGS = os.path.join(HERE, 'settings.json')
FLAME_MODEL = os.path.join(HERE, 'models', 'flame2023_open.npz')
PHOTO_TYPES = ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.dds', '.jng')
HAIR_PREVIEW_COUNTS = ('6', '24', '100')
DEFAULTS = {
    'lang': 'de',
    'player_bin': os.path.join(HERE, 'Data', 'Player.bin'),
    'faces': [],
    'out': os.path.join(HERE, 'Output'),
    'base': 'auto',
    'hair': 'auto',
    'hair_previews': 6,
    'hair_colour': '',
    'beard_colour': '',
    'scalp_mode': 'auto',
    'donor_beard': 'auto',
    'recolour': True,
    'reshape': True,
    'use_flame': True,
    'geometry_light': True,
    'render_result': True,
    'render_hair': True,
    'update_repository': 'Rappelz96/Rappelz96-FaceandMoreCreationTool',
    'check_updates_on_start': True,
    'update_prereleases': False,
    'miniface': True,
    'memory_limit_gb': 'dynamic',
    'theme': 'cyber',
    'ui_version': 2,
    'window_size': 'auto',
    'editor_size': 'auto',
    'export_dir': '',
    'layout': 'C',
    'sider_dir': '',
    'sound': True,
    'sound_file': '',
}

T = {
    'title': ('Rappelz96 FaceandMoreCreationTool – Gesichter aus Fotos', 'Rappelz96 FaceandMoreCreationTool – faces from photos'),
    'tab_photos': ('Fotos', 'Photos'),
    'tab_settings': ('Einstellungen', 'Settings'),
    'add_files': ('Fotos hinzufügen …', 'Add photos …'),
    'pre_render': ('Vorab 3D rendern …', '3D pre-render …'),
    'pre_render_bald': ('Vorab rendern – ohne Haare …', 'Pre-render without hair …'),
    'optimize_img': ('Bild verbessern …', 'Enhance image …'),
    'photo_enhance_title': ('Foto Studio – natürliche Verbesserung', 'Photo Studio – natural enhancement'),
    'photo_enhance_desc': ('Vergleiche das Original mit einer nicht-generativen Korrektur. Das Original bleibt unverändert; gespeichert wird eine neue PNG-Kopie.', 'Compare the original with non-generative correction. The original remains unchanged; a new PNG copy is saved.'),
    'photo_enhance_natural': ('Natürliche Korrektur · Stärke', 'Natural correction · strength'),
    'photo_enhance_refresh': ('Vorschau aktualisieren', 'Refresh preview'),
    'photo_enhance_refresh_hint': ('Stärke geändert – Vorschau bitte aktualisieren.', 'Strength changed – refresh the preview before saving.'),
    'photo_enhance_ai': ('AI Reconstruction (nicht verfügbar)', 'AI Reconstruction (unavailable)'),
    'photo_enhance_ai_unavailable': ('KI-Rekonstruktion ist deaktiviert: Es ist kein geprüftes und lizenziertes Gesichts-Restaurationsmodell samt Adapter installiert. Es werden daher keine Gesichtsdetails erfunden.', 'AI reconstruction is disabled: no verified, licensed face-restoration model and adapter are installed. No facial details will be fabricated.'),
    'photo_enhance_before': ('Vorher · Original', 'Before · original'),
    'photo_enhance_after': ('Nachher · natürliche Korrektur', 'After · natural correction'),
    'photo_enhance_processing': ('Foto wird analysiert und korrigiert …', 'Analyzing and correcting photo …'),
    'photo_enhance_saving': ('Neue, unveränderte Originaldatei wird geschrieben …', 'Writing a new copy; the original is untouched …'),
    'photo_enhance_save': ('Verbesserte Kopie übernehmen', 'Save enhanced copy'),
    'photo_enhance_face_detected': ('Gesicht erkannt', 'Face detected'),
    'photo_enhance_face_missing': ('Kein Gesichtsmodell verfügbar – allgemeine, zurückhaltende Korrektur', 'Face model unavailable – conservative general correction'),
    'photo_enhance_shadow_done': ('Schattenkorrektur angewendet', 'Shadow correction applied'),
    'photo_enhance_wb_done': ('Weißabgleich leicht angepasst', 'White balance adjusted slightly'),
    'photo_enhance_error': ('Fehler: {error}', 'Error: {error}'),
    'add_folder': ('Ordner hinzufügen …', 'Add folder …'),
    'photo_sources': ('Spielerfoto suchen …', 'Find player photo …'),
    'source_title': ('Fotoquellen für {name}', 'Photo sources for {name}'),
    'source_note': ('Die Seite öffnet sich im Browser. Foto bitte dort selbst auswählen und herunterladen, sofern du es verwenden darfst; anschließend über „Fotos hinzufügen“ importieren. FaceForge liest diese Seiten nicht automatisch aus.',
                    'The source opens in your browser. Select and download a photo yourself if you are allowed to use it, then import it with “Add photos”. FaceForge does not scrape these sites.'),
    'source_transfermarkt': ('Transfermarkt', 'Transfermarkt'),
    'source_sofascore': ('SofaScore', 'SofaScore'),
    'source_fotmob': ('FotMob', 'FotMob'),
    'source_sortitoutsi': ('Sortitoutsi', 'Sortitoutsi'),
    'source_footyrenders': ('FootyRenders (cut-outs)', 'FootyRenders (cut-outs)'),
    'batch': ('Batch-Modus (Ordner) …', 'Batch mode (folder) …'),
    'batch_none': ('Im Ordner sind keine neuen unterstützten Fotos.',
                   'The folder has no new supported photos.'),
    'batch_log': ('Batch: {n} Fotos aus {d}', 'Batch: {n} photos from {d}'),
    'remove': ('Entfernen', 'Remove'),
    'clear': ('Liste leeren', 'Clear list'),
    'add_side': ('Seitenfoto …', 'Side photo …'),
    'side_pick': ('Erst ein Foto in der Liste wählen, dann sein Seitenfoto (Kopf etwa 20–65° gedreht).',
                  'First select a photo in the list, then its side photo (head turned about 20–65°).'),
    'side_added': ('Seitenfoto {f} gehört zu {p}', 'Side photo {f} belongs to {p}'),
    'sides_n': (' (+{n} seitlich)', ' (+{n} side)'),
    'find_id': ('Spieler suchen …', 'Find player …'),
    'col_photo': ('Foto', 'Photo'),
    'col_id': ('ID', 'ID'),
    'col_name': ('Name', 'Name'),
    'col_status': ('Status', 'Status'),
    'base': ('Basis-Kopf (ID):', 'Base head (ID):'),
    'hair': ('Haare:', 'Hair:'),
    'hair_buzz': ('Millimeterschnitt', 'Buzz cut'),
    'base_auto': ('automatisch', 'automatic'),
    'dbeard': ('Spender-Bart:', 'Donor beard:'),
    'hair_tail': ('Zopf / Dutt', 'Ponytail / bun'),
    'hair_bald': ('ohne Haare', 'Without hair'),
    'hair_undercut': ('Dutt + rasierte Seiten', 'Bun + shaved sides'),
    'colour': ('Haarfarbe:', 'Hair colour:'),
    'hair_auto': ('automatisch', 'automatic'),
    'hair_base': ('vom Basis-Kopf', 'from base head'),
    'hair_category': ('Frisuren-Kategorie:', 'Hairstyle category:'),
    'hair_category_empty': ('Keine passenden Frisuren in dieser Kategorie gefunden.', 'No matching hairstyles in this category.'),
    'hair_preview_source': ('Original-Spendervorschau', 'Original donor preview'),
    'hair_cat_all': ('Alle verfügbaren', 'All available'),
    'hair_cat_short': ('Kurz', 'Short'),
    'hair_cat_medium': ('Mittellang', 'Medium length'),
    'hair_cat_long': ('Lang', 'Long'),
    'hair_cat_high_volume': ('Viel Volumen', 'High volume'),
    'hair_cat_ponytail_bun': ('Zopf / Dutt', 'Ponytail / bun'),
    'hair_cat_buzz': ('Buzz Cut', 'Buzz cut'),
    'hair_cat_bald': ('ohne Haare', 'Without hair'),
    'hair_cat_count': ('{n} Frisuren-Spender aus installierten PES-Gesichtern', '{n} donor heads from installed PES faces'),
    'recolour': ('Haare umfärben', 'Recolour hair'),
    'reshape': ('Kopfform an Foto anpassen', 'Fit head shape to photo'),
    'miniface': ('Miniface als Cut-out erstellen', 'Create cut-out miniface'),
    'window_options': ('Fenstergröße und Ansicht', 'Window size and layout'),
    'window_main': ('Hauptfenster', 'Main window'),
    'window_editor': ('Face Editor', 'Face Editor'),
    'window_auto': ('Automatisch (Bildschirm)', 'Automatic (screen)'),
    'window_hint': ('Auflösung wählen oder z. B. 1600x900 eingeben. Scrollleisten erscheinen bei Bedarf.', 'Choose a resolution or enter e.g. 1600x900. Scrollbars appear when needed.'),
    'memory_limit': ('RAM-Limit für Berechnungen:', 'Memory limit for processing:'),
    'memory_hint': ('Dynamisch oder maximales Arbeitsbudget. Es wird kein RAM fest reserviert.',
                    'Dynamic or maximum working budget. RAM is not reserved exclusively.'),
    'memory_dynamic': ('Dynamisch (max. 4 GB)', 'Dynamic (up to 4 GB)'),
    'memory_2': ('2 GB', '2 GB'),
    'memory_4': ('4 GB', '4 GB'),
    'memory_6': ('6 GB', '6 GB'),
    'memory_8': ('8 GB', '8 GB'),
    'memory_16': ('16 GB', '16 GB'),
    'theme': ('Design:', 'Theme:'),
    'theme_original': ('Original (Graphit/Blau)', 'Original (graphite/blue)'),
    'theme_studio': ('Studio hell', 'Studio light'),
    'theme_studiodark': ('Studio dunkel', 'Studio dark'),
    'theme_dark': ('Dunkel', 'Dark'),
    'theme_light': ('Hell', 'Light'),
    'audit_faces': ('Face-Ordner auf Texturen prüfen …', 'Check face folders for textures …'),
    'audit_hint': ('Prüft FPK, Modelle und referenzierte FTEX-Dateien.',
                   'Checks FPK, models, and referenced FTEX files.'),
    'audit_title': ('Face-Ordner-Prüfung', 'Face folder check'),
    'audit_summary': ('Geprüft: {total} · vollständig: {ok} · unvollständig: {bad}',
                      'Checked: {total} · complete: {ok} · incomplete: {bad}'),
    'audit_no_incomplete': ('Alle geprüften Ordner sind vollständig.', 'All checked folders are complete.'),
    'audit_move': ('Unvollständige Ordner in Sicherung verschieben', 'Move incomplete folders to backup'),
    'audit_confirm': ('{n} unvollständige Face-Ordner werden in einen Sicherungsordner neben dem jeweiligen Face-Ordner verschoben. Fortfahren?',
                      '{n} incomplete face folders will be moved to a backup folder beside each face root. Continue?'),
    'audit_done': ('Verschoben: {n}. Sicherung: {p}', 'Moved: {n}. Backup: {p}'),
    'audit_progress': ('Face-Ordner werden geprüft: {i}/{total}', 'Checking face folders: {i}/{total}'),
    'pv_cmp': ('Vergleich', 'Compare'),
    'export_dir': ('Export-Ordner:', 'Export folder:'),
    'export_hint': ('leer = kein Export, die Gesichter bleiben nur im Ausgabe-Ordner',
                    'empty = no export, the faces stay in the output folder only'),
    'layout': ('Struktur:', 'Layout:'),
    'layout_A': ('A – Sider: …\\Asset\\model\\character\\face\\real\\<ID>',
                 'A – Sider: …\\Asset\\model\\character\\face\\real\\<ID>'),
    'layout_B': ('B – nach Spieler: …\\<Name>_<ID>\\Asset\\…\\real\\<ID>',
                 'B – by player: …\\<Name>_<ID>\\Asset\\…\\real\\<ID>'),
    'layout_C': ('C – kompakt: …\\<ID>', 'C – compact: …\\<ID>'),
    'exported': ('Exportiert nach {p}', 'Exported to {p}'),
    'sider_dir': ('Sider-Ordner (mit sider.ini):', 'Sider folder (with sider.ini):'),
    'install': ('In FL27 / Sider installieren', 'Install into FL27 / Sider'),
    'install_pick': ('Erst die fertigen Spieler in der Liste wählen.', 'First select the finished players in the list.'),
    'install_nosider': ('Im gewählten Ordner liegt keine sider.ini. Bitte den Sider-Ordner wählen '
                        '(z. B. …\\SP Football Life 2027\\SiderAddons).',
                        'The chosen folder has no sider.ini. Please choose the Sider folder '
                        '(e.g. …\\SP Football Life 2027\\SiderAddons).'),
    'install_ask': ('{n} Gesicht(er) nach\n{p}\nkopieren? Vorhandene Ordner werden vorher gesichert.',
                    'Copy {n} face(s) to\n{p}?\nExisting folders are backed up first.'),
    'install_ini': ('In der sider.ini fehlt die Zeile\n{line}\nSoll sie eingetragen werden? '
                    '(Die sider.ini wird vorher gesichert.)',
                    'sider.ini lacks the line\n{line}\nAdd it? (sider.ini is backed up first.)'),
    'install_done': ('Installiert: {ok}, gesichert: {bak}, übersprungen (noch nicht gebaut): {skip}. Ziel: {p}',
                     'Installed: {ok}, backed up: {bak}, skipped (not built yet): {skip}. Target: {p}'),
    'pv_3d': ('3D', '3D'),
    'pv_photo': ('Foto', 'Photo'),
    'pv_light': ('Licht-Test (Stadion)', 'Light test (stadium)'),
    'pv_wait': ('Licht wird berechnet …', 'Rendering light …'),
    'build': ('Alle erstellen', 'Build all'),
    'build_sel': ('Auswahl erstellen', 'Build selected'),
    'stop': ('Anhalten', 'Stop'),
    'open_out': ('Ausgabe öffnen', 'Open output'),
    'player_bin': ('Player.bin:', 'Player.bin:'),
    'player_bin_std': ('Standard', 'Default'),
    'browse': ('Durchsuchen …', 'Browse …'),
    'faces': ('Gesichter-Ordner (face\\real), einer pro Zeile:', 'Face folders (face\\real), one per line:'),
    'out': ('Ausgabe-Ordner:', 'Output folder:'),
    'lang': ('Sprache:', 'Language:'),
    'save': ('Speichern', 'Save'),
    'saved': ('Gespeichert.', 'Saved.'),
    'players_loaded': ('{n} Spieler aus {f} geladen.', '{n} players loaded from {f}.'),
    'players_missing': ('Keine Player.bin gefunden. Sie ist optional; fehlende IDs werden beim Erstellen automatisch vergeben.',
                        'No Player.bin found. It is optional; missing IDs are assigned automatically when building.'),
    'ready': ('bereit', 'ready'),
    'no_id': ('ID fehlt', 'ID missing'),
    'waiting': ('wartet', 'waiting'),
    'running': ('läuft …', 'running …'),
    'done': ('fertig', 'done'),
    'failed': ('Fehler', 'failed'),
    'missing_ids': ('{n} Fotos ohne ID erhalten beim Erstellen eine freie Face-ID.',
                    '{n} photos without IDs will receive a free face ID when built.'),
    'nothing': ('Keine Fotos in der Liste.', 'No photos in the list.'),
    'all_done': ('Fertig: {ok} erstellt, {bad} Fehler. Die Gesichter liegen in {out}.',
                 'Finished: {ok} built, {bad} failed. The faces are in {out}.'),
    'search_title': ('Spieler suchen', 'Find player'),
    'search_hint': ('Name oder ID eingeben:', 'Enter name or ID:'),
    'take': ('Übernehmen', 'Use'),
    'edit_hint': ('Doppelklick auf eine Zeile: ID und Name ändern.', 'Double-click a row: change ID and name.'),
    'sculpt_mode': ('Sculpting', 'Sculpting'),
    'sculpt_size': ('Größe', 'Size'),
    'sculpt_strength': ('Stärke', 'Strength'),
    'sculpt_falloff': ('Abfall', 'Falloff'),
    'sculpt_undo': ('Rückgängig', 'Undo'),
    'sculpt_redo': ('Wiederholen', 'Redo'),
    'sculpt_save': ('Kopie speichern …', 'Save copy …'),
    'sculpt_discard': ('Nicht gespeicherte Formänderungen verwerfen?', 'Discard unsaved shape changes?'),
    'sculpt_saved': ('Kopie gespeichert:', 'Copy saved:'),
    'sculpt_limited': ('Verschiebung begrenzt, um das Mesh zu schützen.', 'Movement limited to protect the mesh.'),
    'sculpt_exists': ('Bitte einen leeren Ordner bzw. eine neue Datei wählen; Originale werden nicht überschrieben.', 'Choose an empty folder or a new file; originals are never overwritten.'),
    'sculpt_hint': ('Links: formen (daneben: drehen) · Mitte: drehen · Rechts: verschieben · Rad: Zoom · Esc: Zug abbrechen', 'Left: sculpt (beside the head: rotate) · Middle: rotate · Right: pan · Wheel: zoom · Esc: cancel stroke'),
    'tp_tab': ('Nacharbeit', 'Touch-up'),
    'tp_info': ('Details', 'Details'),
    'tp_colours': ('Farben', 'Colours'),
    'tp_auto': ('Fehler automatisch beheben', 'Fix faults automatically'),
    'tp_auto_found': ('{n} türkise Fehlerpixel gefunden und in der Vorschau behoben.', 'Found {n} turquoise fault pixels and fixed them in the preview.'),
    'tp_auto_none': ('Keine türkisen Farbfehler gefunden.', 'No turquoise colour faults found.'),
    'tp_off': ('Ohne Pinsel (Kamera)', 'No brush (camera)'),
    'tp_erase': ('Retusche-Pinsel', 'Retouch brush'),
    'tp_save': ('Übernehmen', 'Apply'),
    'tp_saved': ('Gespeichert.', 'Saved.'),
    'tp_unsaved': ('Vorschau – noch nicht gespeichert.', 'Preview – not saved yet.'),
    'tp_hint': ('Änderungen erscheinen direkt am Modell. Erst „Übernehmen“ speichert.', 'Changes show on the model. Only "Apply" saves.'),
    'tp_unavailable': ('Nacharbeit geht nur bei Faces, die mit FaceForge erstellt wurden.', 'Touch-up only works for faces built with FaceForge.'),
    'tp_sculpt_first': ('Erst die Sculpting-Änderungen rückgängig machen oder als Kopie speichern.', 'Undo the sculpting changes or save them as a copy first.'),
    'tp_discard': ('Nicht übernommene Nacharbeit verwerfen?', 'Discard the touch-up that was not applied?'),
    'tp_more': ('Die Nacharbeit geht auch direkt am 3D-Modell (Reiter „Nacharbeit“).', 'You can also touch up right on the 3D model ("Touch-up" tab).'),
    'tp_cmd_title': ('Befehl', 'Command'),
    'tp_cmd_run': ('Ausführen', 'Run'),
    'tp_cmd_unknown': ('Befehl nicht erkannt. Die Liste steht unter „Hilfe und Befehle“.', 'Command not recognised. See the list under "Help and commands".'),
    'tp_cmd_done': ('Ausgeführt: {name}', 'Done: {name}'),
    'tp_help_button': ('Hilfe und Befehle', 'Help and commands'),
    'tp_help': ('3D-Fenster: Links drehen, Mitte drehen, Rechts verschieben, Rad zoomen.\nSculpting: Haken setzen, Pinsel wählen, am Modell ziehen; „Kopie speichern“ ändert das Original nie.\nNacharbeit: Regler wirken sofort am Modell, erst „Übernehmen“ speichert. Rückgängig geht jederzeit.\nRetusche-Pinsel: über Unreinheiten oder Haarreste malen.\nAutomatik: entfernt türkise Farbfehler in der Haut.\nOhne Haare: beim Erstellen unter „Haare“ wählen oder den Befehl nutzen.\nBefehle (ins Feld tippen):', '3D window: left or middle drag rotates, right drag pans, wheel zooms.\nSculpting: tick the box, choose a brush, drag on the model; "Save copy" never changes the original.\nTouch-up: sliders show on the model at once, only "Apply" saves. Undo works any time.\nRetouch brush: paint over blemishes or left-over hair.\nAutomatic fix: removes turquoise colour faults in the skin.\nWithout hair: choose it under "Hair" when building, or use the command.\nCommands (type into the box):'),
    'tp_cmd_hair_off': ('Haare weg|ohne Haare|Glatze', 'remove hair|hair off|without hair|bald'),
    'tp_cmd_hair_on': ('Haare wieder|Haare zurück', 'hair back|restore hair'),
    'tp_cmd_goatee': ('Kinnbart', 'goatee|chin beard'),
    'tp_cmd_goatee_off': ('Kinnbart weg|ohne Kinnbart', 'remove goatee|goatee off|no goatee'),
    'tp_cmd_fix': ('Fehler beheben', 'fix errors'),
    'tp_cmd_lighter': ('Haut heller', 'skin lighter'),
    'tp_cmd_darker': ('Haut dunkler', 'skin darker'),
    'tp_cmd_nose_smaller': ('Nase schmaler|Nase kleiner', 'nose smaller|nose narrower'),
    'tp_cmd_nose_bigger': ('Nase breiter|Nase größer', 'nose bigger|nose wider'),
    'tp_cmd_chin_smaller': ('Kinn kleiner', 'chin smaller'),
    'tp_cmd_chin_bigger': ('Kinn größer', 'chin bigger'),
    'tp_cmd_ears_smaller': ('Ohren kleiner', 'ears smaller'),
    'tp_cmd_undo': ('rückgängig', 'undo'),
    'tp_cmd_reset': ('alles zurück|Original', 'reset all|original'),
    'sculpt_move': ('Verschieben', 'Move'),
    'sculpt_smooth': ('Glätten', 'Smooth'),
    'sculpt_inflate': ('Aufblähen', 'Inflate'),
    'sculpt_flatten': ('Abflachen', 'Flatten'),
    'sculpt_symmetry': ('X-Symmetrie', 'X symmetry'),
    '3d_textured': ('Texturiert', 'Textured'),
    '3d_solid': ('Einfarbig', 'Solid'),
    '3d_wireframe': ('Drahtgitter', 'Wireframe'),
    '3d_material': ('Materialvorschau', 'Material preview'),
    '3d_front': ('Vorne', 'Front'),
    '3d_back': ('Hinten', 'Back'),
    '3d_left': ('Links', 'Left'),
    '3d_right': ('Rechts', 'Right'),
    '3d_top': ('Oben', 'Top'),
    '3d_bottom': ('Unten', 'Bottom'),
    '3d_meshes': ('Meshes', 'Meshes'),
    '3d_isolate': ('Mesh isolieren', 'Isolate mesh'),
    '3d_png': ('PNG speichern (1024)', 'Save PNG (1024)'),
    '3d_turntable': ('Drehteller', 'Turntable'),
    '3d_light': ('Materialbeleuchtung', 'Material lighting'),
    'preview': ('Vorschau', 'Preview'),
    'no_preview': ('(noch keine Vorschau)', '(no preview yet)'),
    'beta_note': ('Beta: Die Gesichter landen im Ausgabe-Ordner. Ins Spiel kopiert wird nur per Klick auf „In FL27 / Sider installieren“ (mit Sicherung).',
                  'Beta: faces go to the output folder. They are only copied into the game when you click “Install into FL27 / Sider” (with backup).'),
    'install_hint': ('Von Hand: Ordner <ID> nach …\\Asset\\model\\character\\face\\real\\ kopieren (vorher sichern).',
                     'By hand: copy folder <ID> to …\\Asset\\model\\character\\face\\real\\ (back up first).'),
    'busy': ('Es läuft noch ein Durchgang.', 'A run is still in progress.'),
    'no_faces': ('Bitte zuerst unter Einstellungen die Gesichter-Ordner (…\\face\\real) deines Spiels eintragen.',
                 'Please enter your game\'s face folders (…\\face\\real) under Settings first.'),
    'col_check': ('Foto-Check', 'Photo check'),
    'q_good': ('gut', 'good'),
    'q_ok': ('geht', 'ok'),
    'q_bad': ('ungeeignet', 'unsuitable'),
    'q_wait': ('prüfe …', 'checking …'),
    'q_hint': ('Foto-Check: Gesicht mindestens 150 px hoch (Bild ab 300 px), gut ab 200 px (z. B. Porträt 300×390). Frontal, scharf, ohne harte Schatten.',
               'Photo check: face at least 150 px high (image from 300 px), good from 200 px (e.g. portrait 300×390). Frontal, sharp, no hard shadows.'),
    'q_all_good': ('Foto gut geeignet.', 'Photo well suited.'),
    'sound': ('Jingle abspielen, wenn alles fertig ist', 'Play jingle when everything is done'),
    'sound_file': ('Eigener Sound (WAV, leer = Standard-Jingle):', 'Own sound (WAV, empty = default jingle):'),
    'sound_test': ('Anhören', 'Play'),
    'wizard': ('Einrichtungs-Assistent …', 'Setup assistant …'),
    'donate': ('♥ Spenden (PayPal)', '♥ Donate (PayPal)'),
    'credits': ('Credits', 'Credits'),
    'help_open': ('Hilfe öffnen (F1)', 'Open help (F1)'),
    'help_missing': ('Die Anleitung wurde nicht gefunden: {path}', 'Guide not found: {path}'),
    'help_title': ('Kurzhilfe', 'Quick help'),
    'help_close': ('Schließen', 'Close'),
    'help_intro': ('Wähle ein Spielerfoto. Eine Spieler-ID im Dateinamen ist optional; wenn keine gefunden wird, vergibt FaceForge eine freie Face-ID. Füge bei Bedarf Seitenfotos derselben Person hinzu.', 'Choose a player photo. A player ID in the filename is optional; FaceForge assigns a free face ID when none is found. Add side photos of the same person when available.'),
    'help_workflow': ('1. PES-Face- und Ausgabeordner in Einstellungen festlegen.  2. Fotos hinzufügen; vorhandene IDs werden erkannt, sonst wird eine freie Face-ID vergeben.  3. Erstellen starten; im Batchmodus kannst du einen Vereinsnamen vergeben.', '1. Set PES face and output folders in Settings.  2. Add photos; existing IDs are detected, otherwise a free face ID is assigned.  3. Start Build; batch mode lets you name a club folder.'),
    'help_quality': ('Für bessere Ergebnisse: scharfes Frontfoto mit gleichmäßigem Licht verwenden; Seitenfotos etwa 20–65° gedreht hinzufügen. Bild verbessern erstellt eine separate Kopie.', 'For better results, use a sharp frontal photo with even light; add side photos turned about 20–65°. Enhance image creates a separate copy.'),
    'help_limits': ('Vorab 3D rendern zeigt mehrere Winkel. Verdeckter Hinterkopf und Ohren werden aus dem Basiskopf geschätzt. Nach dem Erstellen kannst du Frisuren und Texturen im Nachbearbeiten-Fenster anpassen.', '3D pre-render shows several angles. Hidden rear head and ears are estimated from the base head. After building, adjust hairstyles and textures in Touch-up.'),
    'donate_hint': ('freiwillig – fördert die Weiterentwicklung stark', 'voluntary – greatly helps development'),
    'indexing': ('Spieler {n}/{total} · {name} · Frisuren-Index aufbauen (nur beim ersten Mal): {i} / {k} Gesichter',
                 'Player {n}/{total} · {name} · building hairstyle index (first time only): {i} / {k} faces'),
    'stopped': ('angehalten', 'stopped'),
    'stopped_log': ('Angehalten. Der Frisuren-Index wird gespeichert und beim nächsten Mal fortgesetzt.',
                    'Stopped. The hairstyle index is saved and continues next time.'),
    'fail_log': ('Fehler bei {id} – letzte Meldungen:', 'Error with {id} – last messages:'),
    'idle': ('Bereit.', 'Ready.'),
    'elapsed': ('Verstrichene Zeit: {time}', 'Elapsed: {time}'),
    'close_background': ('Fenster schließen – Aufgabe läuft weiter', 'Close window – task keeps running'),
    'custom_id_log': ('Kein Spieler-ID im Foto gefunden; neue Face-ID {id} vergeben. Zum Eintrag ins Spiel später diese ID zuweisen.',
                      'No player ID was found; assigned new face ID {id}. Assign this ID to a player in the game database later.'),
    'task_started': ('Aufgabe läuft im Hauptfenster weiter.', 'Task continues in the main window.'),
    'background_done': ('Hintergrundaufgabe abgeschlossen.', 'Background task completed.'),
    'help_pdf': ('Kurzanleitung öffnen (PDF)', 'Open quick guide (PDF)'),
    'help_troubleshoot': ('Wenn Fotos nicht starten: Unter Einstellungen einen oder mehrere PES-Ordner „face\\real“ eintragen. Fehlt im Dateinamen eine ID, vergibt FaceForge eine freie Face-ID aus 900000–999999; diese ID muss später im Spiel einem Spieler zugewiesen werden. Bei schlechten Ergebnissen ein scharfes Frontfoto nutzen, ein Seitenfoto ergänzen oder „Bild verbessern“ verwenden. Fehlen Frisuren, weitere PES-Face-Ordner mit Haarspendern eintragen. Bei Speicherfehlern RAM-Limit auf Dynamisch oder einen kleineren Wert stellen und den Ausgabeordner auf Schreibrechte prüfen.',
                          'If a build does not start: add one or more PES “face\\real” folders in Settings. If the filename has no ID, FaceForge assigns a free face ID from 900000–999999; assign that ID to a player in the game later. For poor results use a sharp frontal photo, add a side photo, or use “Enhance image”. If hairstyles are missing, add more PES face folders with hair donors. For memory errors, select Dynamic or a lower RAM limit and check write access to the output folder.'),
    'prog': ('Spieler {n}/{total} · {name} · Schritt {k}/{K}: {step}',
             'Player {n}/{total} · {name} · step {k}/{K}: {step}'),
    'step1': ('Foto lesen', 'reading photo'),
    'step2': ('Kopfform anpassen', 'fitting head shape'),
    'step3': ('passende Frisur suchen', 'finding hairstyle'),
    'step4': ('Haare einsetzen', 'fitting hair'),
    'step5': ('Foto auf die Haut legen', 'painting skin from photo'),
    'step6': ('Dateien schreiben', 'writing files'),
    'step7': ('Vorschau rendern', 'rendering preview'),
    'touchup': ('Nachbearbeiten …', 'Touch up …'),
    'shape_box': ('Form', 'Shape'),
    'head_round': ('Kopf runder (%)', 'Rounder head (%)'),
    'cheeks': ('Wangen rein / raus (mm)', 'Cheeks in / out (mm)'),
    'chin': ('Kinn rein / raus (mm)', 'Chin in / out (mm)'),
    'nose': ('Nase runter / hoch (mm)', 'Nose down / up (mm)'),
    'ears': ('Ohren anlegen / abstehend (mm)', 'Ears flat / sticking out (mm)'),
    'forehead_mm': ('Stirn breiter / schmaler (mm)', 'Forehead wider / narrower (mm)'),
    'jaw_mm': ('Kiefer breiter / schmaler (mm)', 'Jaw wider / narrower (mm)'),
    'cheek_depth_mm': ('Wangen vor / zurück (mm)', 'Cheeks forward / back (mm)'),
    'chin_width_mm': ('Kinn breiter / schmaler (mm)', 'Chin wider / narrower (mm)'),
    'chin_height_mm': ('Kinn höher / tiefer (mm)', 'Chin higher / lower (mm)'),
    'nose_width_mm': ('Nase breiter / schmaler (mm)', 'Nose wider / narrower (mm)'),
    'nose_projection_mm': ('Nase vor / zurück (mm)', 'Nose forward / back (mm)'),
    'nose_length_mm': ('Nasenspitze vor / zurück (mm)', 'Nose tip forward / back (mm)'),
    'eye_spacing_mm': ('Augenabstand (mm)', 'Eye spacing (mm)'),
    'eye_editor': ('Augen / Augäpfel …', 'Eyes / eyeballs …'),
    'eye_intro': ('Stellt Größe, Drehung und Position der vom Spiel bereitgestellten Augäpfel ein. Es werden nur die Augenwerte in face_diff.bin geändert; vor dem Speichern wird face.fpk gesichert.',
                  'Adjusts the scale, rotation and position of the eyeballs supplied by the game. Only the eye fields in face_diff.bin are changed; face.fpk is backed up before saving.'),
    'eye_scale': ('Augapfelgröße', 'Eyeball scale'),
    'eye_right': ('Rechtes Auge', 'Right eye'),
    'eye_left': ('Linkes Auge', 'Left eye'),
    'eye_rotation': ('Ausrichtung (Grad)', 'Rotation (degrees)'),
    'eye_vertical': ('Vertikal (hoch / runter)', 'Vertical (up / down)'),
    'eye_horizontal': ('Horizontal (links / rechts)', 'Horizontal (left / right)'),
    'eye_position': ('Position (Spielkoordinaten)', 'Position (game coordinates)'),
    'eye_reset': ('Werte zurücksetzen', 'Reset values'),
    'eye_close': ('Schließen', 'Close'),
    'eye_unchanged': ('Es wurden keine Augenwerte geändert.', 'No eye settings were changed.'),
    'eye_invalid_number': ('{label}: bitte eine gültige Zahl eingeben.', '{label}: enter a valid number.'),
    'eye_value_range': ('{label}: Wert muss zwischen {low} und {high} liegen.',
                        '{label}: value must be between {low} and {high}.'),
    'eye_save_error': ('Die Augenwerte konnten nicht gespeichert werden: {error}',
                       'Could not save eye settings: {error}'),
    'eye_saved': ('Augenwerte gespeichert. Sicherung: {backup}',
                  'Eye settings saved. Backup: {backup}'),
    'eye_height_mm': ('Augen höher / tiefer (mm)', 'Eyes higher / lower (mm)'),
    'eye_tilt_mm': ('Augenwinkel (mm)', 'Eye tilt (mm)'),
    'brow_height_mm': ('Augenbrauen höher / tiefer (mm)', 'Brows higher / lower (mm)'),
    'mouth_width_mm': ('Mund breiter / schmaler (mm)', 'Mouth wider / narrower (mm)'),
    'mouth_height_mm': ('Mund höher / tiefer (mm)', 'Mouth higher / lower (mm)'),
    'lip_projection_mm': ('Lippen vor / zurück (mm)', 'Lips forward / back (mm)'),
    'retouch_btn': ('Radierer / Tupfer …', 'Eraser / dab …'),
    'rt_title': ('Haut ausbessern – {name}', 'Retouch skin – {name}'),
    'rt_erase': ('Radierer (Unreinheit weg)', 'Eraser (remove blemish)'),
    'rt_dab': ('Tupfer (im Hautton übermalen)', 'Dab (paint in skin tone)'),
    'rt_hair': ('Haarlinie malen', 'Paint hairline'),
    'rt_hair_colour': ('Farbe für Haarlinie …', 'Hairline colour …'),
    'rt_hair_erase': ('Haartextur radieren', 'Erase hair texture'),
    'rt_hair_repair': ('Haartextur reparieren', 'Repair hair texture'),
    'rt_pick': ('Pipette (Hautton aufnehmen)', 'Pipette (pick skin tone)'),
    'rt_size': ('Pinselgröße', 'Brush size'),
    'rt_strength': ('Stärke (%)', 'Strength (%)'),
    'rt_undo': ('Rückgängig', 'Undo'),
    'rt_clear': ('Alle Tupfer löschen', 'Remove all dabs'),
    'rt_apply': ('Übernehmen', 'Apply'),
    'rt_wait': ('Ansicht wird vorbereitet …', 'Preparing the view …'),
    'rt_hint': ('Mit der Maus über die Haut malen. Gespeichert wird erst mit „Übernehmen“; '
                'die Farb- und Formregler bleiben erhalten.',
                'Paint over the skin with the mouse. Nothing is saved until “Apply”; '
                'colour and shape sliders stay as they are.'),
    'rt_none': ('Noch kein Tupfer.', 'No dabs yet.'),
    'rt_count': ('{n} Tupfer', '{n} dabs'),
    'touch_title': ('Nachbearbeitung – {id} {name}', 'Touch-up – {id} {name}'),
    'touch_none': ('Für diese Zeile gibt es noch kein fertiges Gesicht. Erst erstellen.',
                   'There is no finished face for this row yet. Build it first.'),
    'colours': ('Farben (schnell, ohne Neubau)', 'Colours (quick, no rebuild)'),
    'skin_contrast': ('Hautkontrast %', 'Skin contrast %'),
    'skin_sat': ('Hautsättigung %', 'Skin saturation %'),
    'skin_hue': ('Hautfarbton °', 'Skin hue °'),
    'skin_sharp': ('Hautschärfe %', 'Skin sharpness %'),
    'ab_tab': ('Assets', 'Assets'),
    'ab_empty_index': ('Noch keine Assets eingelesen. Öffne die Face-Pack-Verwaltung und wähle die Packs oder Faces für den Import.', 'No assets indexed yet. Open face-pack management and select packs or faces to import.'),
    'ab_empty_active': ('In den aktiven Face-Packs sind keine Assets eingelesen. Prüfe die Pack-Auswahl und den Importstatus.', 'No indexed assets in the active face packs. Review the pack selection and import status.'),
    'ab_empty_filter': ('Keine passenden Assets. Ändere die Suche oder die Filter.', 'No matching assets. Adjust the search or filters.'),
    'ab_faces': ('Gesichter', 'Faces'),
    'ab_hair': ('Frisuren', 'Hair'),
    'ab_recent': ('Zuletzt verwendet', 'Recently used'),
    'ab_issues': ('Asset-Fehler', 'Asset issues'),
    'ab_duplicates': ('Doppelte ID', 'Duplicate ID'),
    'ab_filter': ('Filter', 'Filter'),
    'ab_sort': ('Sortieren', 'Sort'),
    'ab_id': ('ID ↑', 'ID ↑'),
    'ab_id_reverse': ('ID ↓', 'ID ↓'),
    'ab_refresh': ('Aktualisieren', 'Refresh'),
    'ab_rebuild': ('Cache neu aufbauen', 'Rebuild cache'),
    'ab_loading': ('Assets werden geprüft…', 'Scanning assets…'),
    'ab_unavailable': ('Asset-Ordner nicht verfügbar', 'Asset folder unavailable'),
    'ab_error': ('Asset-Vorgang fehlgeschlagen.', 'Asset operation failed.'),
    'ab_use_face': ('Als Basisgesicht verwenden', 'Use as base face'),
    'ab_use_hair': ('Als Haarspender verwenden', 'Use as hair donor'),
    'ab_save_category': ('Kategorie speichern', 'Save category'),
    'perf_title': ('Leistung und Hardware', 'Performance and hardware'),
    'perf_mode': ('Verarbeitungsmodus', 'Processing mode'),
    'perf_auto': ('Automatisch', 'Automatic'),
    'perf_cpu': ('CPU-Rendering', 'CPU rendering'),
    'perf_gpu': ('GPU-beschleunigt', 'GPU accelerated'),
    'perf_cpu_threads': ('Max. CPU-Threads (0 = automatisch)', 'Max CPU threads (0 = auto)'),
    'perf_cache_mb': ('Vorschau-Cache (MiB)', 'Preview cache (MiB)'),
    'perf_gpu_memory_mb': ('GPU-Speicherlimit (MiB, 0 = automatisch)', 'GPU memory limit (MiB, 0 = auto)'),
    'perf_energy_saving': ('Energiesparmodus', 'Energy saving mode'),
    'perf_background': ('Automatische Hintergrundscans', 'Automatic background scans'),
    'perf_animations': ('Fortschrittsanimationen', 'Progress animations'),
    'perf_monitor': ('Performance-Monitor anzeigen', 'Show performance monitor'),
    'perf_detecting': ('Hardware wird erkannt …', 'Detecting hardware …'),
    'perf_no_gpu': ('Keine kompatible OpenCL-GPU', 'No compatible OpenCL GPU'),
    'perf_hardware': ('{gpu} · {memory} MiB · {cpu} CPU-Threads | Bildverarbeitung: {photo} | KI: {neural}', '{gpu} · {memory} MiB · {cpu} CPU threads | Image processing: {photo} | AI: {neural}'),
    'perf_active': ('Letzter Bild-Backend: {backend}', 'Last image backend: {backend}'),
    'perf_gpu_usage': ('GPU {gpu}% · VRAM {memory} MiB', 'GPU {gpu}% · VRAM {memory} MiB'),
    'perf_graph': ('Systemauslastung · 90 Sekunden', 'System usage · 90 seconds'),
    'perf_graph_ram': ('RAM {used:.1f}/{total:.1f} GiB', 'RAM {used:.1f}/{total:.1f} GiB'),
    'perf_usage': ('FaceForge-Prozess: CPU {cpu}% · RAM {ram} MiB', 'FaceForge process: CPU {cpu}% · RAM {ram} MiB'),
    'pack_beard_colour': ('Bartfarbe (separate Textur)', 'Beard colour (separate texture)'),
    'pack_colour_preview': ('Farbvergleich und Preset', 'Colour comparison and preset'),
    'pack_before': ('Vorher', 'Before'),
    'pack_after': ('Nachher', 'After'),
    'pack_save_preset': ('Farbpreset speichern', 'Save colour preset'),
    'cancel': ('Abbrechen', 'Cancel'),
    'ok': ('OK', 'OK'),
    'pack_active_limit': ('Maximal aktive Face-Packs (0 = alle)', 'Maximum active face packs (0 = all)'),
    'pack_scan_minutes': ('Automatische Suche (Minuten)', 'Automatic scan (minutes)'),
    'pack_scan_now': ('Jetzt nach neuen Packs suchen', 'Scan for new packs now'),
    'pack_active': ('Aktiv', 'Active'),
    'pack_inactive': ('Inaktiv', 'Inactive'),
    'pack_activate_selection': ('Nur Auswahl aktivieren', 'Activate selection only'),
    'pack_deactivate_selection': ('Auswahl deaktivieren', 'Deactivate selection'),
    'pack_activate_all': ('Alle aktivieren', 'Activate all'),
    'pack_active_count': ('{active}/{total} aktive Packs', '{active}/{total} active packs'),
    'pack_title': ('Face-Pack-Verwaltung', 'Face-pack management'),
    'pack_hint': ('Für die vollständigsten Analyseergebnisse wird empfohlen, alle verfügbaren Faces einzulesen. Ein selektiver Import ist möglich, kann aber dazu führen, dass bestimmte Vergleiche, Zuordnungen oder Analyseergebnisse nicht vollständig sind.', 'For the most complete analysis, import all available faces. Selective imports may limit comparisons, assignments or analysis results.'),
    'pack_status': ('Status', 'Status'),
    'pack_all': ('Alle Faces', 'All faces'),
    'pack_new': ('Nur neue Faces', 'New faces only'),
    'pack_selected': ('Auswahl importieren', 'Import selection'),
    'pack_manual': ('Manuelle Auswahl', 'Manual selection'),
    'pack_imported': ('Bereits eingelesen', 'Imported'),
    'pack_updated': ('Aktualisiert', 'Updated'),
    'pack_error': ('Fehler', 'Error'),
    'pack_excluded': ('Ausgeschlossen', 'Excluded'),
    'pack_confirm': ('{count} ausgewählte Faces einlesen?', 'Index {count} selected faces?'),
    'pack_summary': ('Packs {packs} | Faces {total} | Bekannt {known} | Neu {new} | Auswahl {selected} | Dubletten {duplicates} | Fehler {errors}', 'Packs {packs} | Faces {total} | Known {known} | New {new} | Selected {selected} | Duplicates {duplicates} | Errors {errors}'),
    'pack_detect': ('Automatisch nach neuen Packs suchen', 'Detect new packs automatically'),
    'pack_startup': ('Beim Programmstart suchen', 'Check at startup'),
    'pack_editor': ('Beim Öffnen des Editors suchen', 'Check when opening editor'),
    'pack_auto_import': ('Neue Packs automatisch einlesen', 'Import new packs automatically'),
    'pack_confirm_setting': ('Import zuerst bestätigen', 'Confirm import first'),
    'pack_skip': ('Bereits eingelesene Faces überspringen', 'Skip indexed faces'),
    'pack_duplicates': ('Inhaltsdubletten erkennen', 'Detect content duplicates'),
    'pack_notify': ('Bei neuen Packs benachrichtigen', 'Notify about new packs'),
    'pack_mode': ('Standard-Importmodus', 'Default import mode'),
    'pack_beard_combined': ('Bart und Haare sind in diesem PES-Spender kombiniert.', 'Beard and hair are combined in this PES donor.'),
    'repair_missing': ('Fehlende Textur wiederherstellen', 'Restore missing texture'),
    'repair_no_match': ('Keine eindeutige kompatible Originaltextur gefunden.', 'No unambiguous compatible original texture found.'),
    'repair_confirm': ('Fehlende Textur aus {source} nach {folder} übernehmen?', 'Copy missing texture from {source} to {folder}?'),
    'quality_photo': ('Foto prüfen', 'Analyze photo'),
    'quality_title': ('Qualitätsbericht', 'Quality report'),
    'quality_check': ('Prüfung', 'Check'),
    'quality_detail': ('Befund', 'Finding'),
    'quality_action': ('Lösungsvorschlag', 'Suggested action'),
    'quality_file': ('Datei', 'File'),
    'quality_summary': ('Faces {faces} | Assets {assets} | Probleme {problems} | Erfolgreich {passed}', 'Faces {faces} | Assets {assets} | Problems {problems} | Passed {passed}'),
    'ab_use_beard': ('Als Haar-/Bartspender verwenden', 'Use as hair/beard donor'),
    'pack_new_status': ('Neu', 'New'),
    'ab_beard': ('Bart', 'Beard'),
    'ab_dark': ('Dunkel', 'Dark'),
    'ab_brown': ('Braun', 'Brown'),
    'ab_light': ('Hell', 'Light'),
    'ab_red': ('Rot', 'Red'),
    'ab_grey': ('Grau', 'Grey'),
    'team_import': ('Team importieren', 'Import team'),
    'team_export': ('Team exportieren', 'Export team'),
    'team_name': ('Teamname', 'Team name'),
    'pm_projects': ('Projekte', 'Projects'),
    'pm_new': ('Neu', 'New'),
    'pm_open': ('Öffnen', 'Open'),
    'pm_actions': ('Aktionen', 'Actions'),
    'pm_search': ('Suchen', 'Search'),
    'pm_recent': ('Zuletzt bearbeitet', 'Last edited'),
    'pm_newest': ('Neueste', 'Newest'),
    'pm_favorite': ('Favoriten', 'Favorites'),
    'pm_completed': ('Abgeschlossen', 'Completed'),
    'pm_active': ('Aktiv', 'Active'),
    'pm_edit': ('Projektdaten', 'Project details'),
    'pm_duplicate': ('Duplizieren', 'Duplicate'),
    'pm_delete': ('Löschen', 'Delete'),
    'pm_folder': ('Ordner öffnen', 'Open folder'),
    'pm_export': ('Projekt exportieren', 'Export project'),
    'pm_import': ('Projekt importieren', 'Import project'),
    'pm_versions': ('Versionsverlauf', 'Version history'),
    'pm_check': ('Integrität prüfen', 'Check integrity'),
    'pm_repair': ('Reparieren', 'Repair'),
    'pm_settings': ('Autosave-Einstellungen', 'Autosave settings'),
    'pm_title': ('Projektname', 'Project name'),
    'pm_description': ('Beschreibung', 'Description'),
    'pm_category': ('Kategorie', 'Category'),
    'pm_version': ('Version speichern', 'Save version'),
    'pm_backup': ('Backup erstellen', 'Create backup'),
    'pm_compare': ('Vergleichen', 'Compare'),
    'pm_restore': ('Wiederherstellen', 'Restore'),
    'pm_pending': ('Änderungen ausstehend', 'Unsaved changes'),
    'pm_saved': ('Projekt gespeichert', 'Project saved'),
    'pm_error': ('Der Projektvorgang ist fehlgeschlagen.', 'The project operation failed.'),
    'pm_pause': ('Schließe den Editor oder warte auf den laufenden Vorgang.', 'Close the editor or wait for the current operation.'),
    'pm_confirm': ('Projekt in den Papierkorb verschieben?', 'Move project to the trash?'),
    'pm_restore_confirm': ('Fortfahren? Der aktuelle Stand wird gesichert.', 'Continue? The current state will be backed up.'),
    'pm_interval': ('Autosave-Intervall (Sekunden)', 'Autosave interval (seconds)'),
    'pm_retention': ('Backup-Aufbewahrung (Tage)', 'Backup retention (days)'),
    'pm_same': ('Keine Unterschiede.', 'No differences.'),
    'ed_before': ('Vorher', 'Before'),
    'ed_after': ('Nachher', 'After'),
    'ed_compare': ('Nebeneinander', 'Side by side'),
    'ed_split': ('Trennlinie', 'Split view'),
    'ed_fit': ('Einpassen', 'Fit'),
    'ed_redo': ('Wiederholen', 'Redo'),
    'ed_restore': ('Original wiederherstellen', 'Restore original'),
    'ed_profiles': ('Bearbeitungsprofile', 'Editing profiles'),
    'ed_load': ('Laden', 'Load'),
    'ed_rename': ('Umbenennen', 'Rename'),
    'ed_delete': ('Löschen', 'Delete'),
    'ed_preview_error': ('Die Vorschau konnte nicht erstellt werden.', 'Could not render the preview.'),
    'ed_profile_error': ('Das Profil konnte nicht verarbeitet werden. Prüfe den Namen oder die Profildatei.', 'Could not process the profile. Check the name or profile file.'),
    'ed_save_error': ('Die Änderungen konnten nicht gespeichert werden.', 'Could not save the changes.'),
    'skin_bright': ('Haut Helligkeit %', 'Skin brightness %'),
    'skin_warm': ('Haut Wärme', 'Skin warmth'),
    'hair_bright': ('Haare Helligkeit %', 'Hair brightness %'),
    'hair_warm': ('Haare Wärme', 'Hair warmth'),
    'hair_sat': ('Haare Sättigung %', 'Hair saturation %'),
    'apply': ('Anwenden', 'Apply'),
    'reset': ('Zurücksetzen', 'Reset'),
    'rebuild': ('Neu erstellen (1–2 Min.)', 'Rebuild (1–2 min)'),
    'rebuild_box': ('Neu erstellen mit anderer Frisur oder Basis', 'Rebuild with other hairstyle or base'),
    'suggest_hint': ('Vorschläge aus <ID>_haar_vorschlaege.png, oder eine Spender-ID eintragen.',
                     'Suggestions from <ID>_haar_vorschlaege.png, or enter a donor ID.'),
    'hair_tiles': ('Bis zu 24 Frisur-Vorschläge – anklicken, dann „Neu erstellen“',
                   'Up to 24 hairstyle previews – click one, then “Rebuild”'),
    'hair_none': ('Keine Vorschläge (Frisur nicht automatisch gewählt).',
                  'No suggestions (hair not chosen automatically).'),
    'show_hair': ('Frisur-Vorschläge zeigen', 'Show hairstyle suggestions'),
    'hair_preview_count': ('Frisurenvorschauen', 'Hairstyle previews'),
    'scalp_mode': ('Bemalung am Haaransatz', 'Hairline paint'),
    'scalp_auto': ('Automatisch', 'Automatic'),
    'scalp_donor': ('Vorlage beibehalten', 'Keep source texture'),
    'scalp_photo': ('Nach Foto bemalen', 'Paint from photo'),
    'flame_fit': ('FLAME-Kopfform (experimentell)', 'FLAME head shape (experimental)'),
    'geometry_light': ('3D-Lichtkorrektur', '3D lighting correction'),
    'render_result': ('Ergebnis rendern', 'Render result'),
    'render_hair': ('Frisuren rendern', 'Render hairstyles'),
    'step8': ('Abschließen', 'Finishing'),
    'export_selected': ('Markierte Faces exportieren …', 'Export selected faces …'),
    'export_zip': ('Als Spielordner-ZIP exportieren …', 'Export game-folder ZIP …'),
    'export_replace': ('Vorhandene Spielerordner am Ziel sichern und ersetzen?', 'Back up and replace existing player folders at the destination?'),
    'export_help': ('Ordner und ZIP können frei gewählt werden. A und ZIP enthalten die PES-Spielordnerstruktur. Für ein Spiel, das Faces aus CPK-Archiven lädt, muss diese Struktur mit einem geeigneten CPK-Werkzeug importiert werden.',
                    'Choose any destination folder or ZIP. Layout A and ZIP exports contain the PES game-folder structure. A game loading faces from CPK archives requires importing this structure with a suitable CPK tool.'),
    'blender_export': ('Blender-Kopie exportieren …', 'Export Blender copy …'),
    'blender_requirements': ('Blender 4.5 oder neuer und das Add-on PES Face/Hair Modifier werden zusätzlich benötigt. ZIP in einen eigenen Ordner entpacken. In Blender das Add-on über Einstellungen > Add-ons > Von Festplatte installieren einrichten. Danach unter PES Tools die Datei <ID>/#Win/face.fpk importieren. Externe Frisuren benötigen passende UVs, Texturen, PES-Materialien und Knochenzuweisungen. Der Export liefert eine Arbeitskopie zur weiteren Bearbeitung.',
                             'Requires Blender 4.5 or later and the PES Face/Hair Modifier add-on. Extract the ZIP into its own folder. In Blender install the add-on through Preferences > Add-ons > Install from Disk, then import <ID>/#Win/face.fpk from PES Tools. External hairstyles need suitable UVs, textures, PES materials and bone assignments. The export provides a working copy for editing.'),
    'flame_import': ('FLAME 2023 Open importieren …', 'Import FLAME 2023 Open …'),
    'flame_missing': ('FLAME-Modell fehlt', 'FLAME model missing'),
    'flame_ready': ('FLAME-Modell vorhanden', 'FLAME model available'),
    'hair_preview_gallery': ('Frisur per Doppelklick anwenden', 'Double-click a hairstyle to apply it'),
    'hair_replace_edits': ('Beim Neubau werden die gespeicherten Regler- und Pinseländerungen zurückgesetzt. Frisur anwenden?',
                          'Rebuilding resets saved slider and brush edits. Apply this hairstyle?'),
    'hair_donor_search': ('Spender-ID suchen', 'Search donor IDs'),
    'hair_donor_matches': ('{shown} von {total} Spendern angezeigt', 'Showing {shown} of {total} donors'),
    'hair_donor_preview': ('Spender ansehen', 'Preview donor'),
    'hair_donor_caption': ('Original-Spender {id}', 'Original donor {id}'),
    'hair_donor_pick': ('Wähle eine gültige Spender-ID.', 'Select a valid donor ID.'),
    'working': ('arbeitet …', 'working …'),
    'drop_none': ('Keine Fotos in den abgelegten Dateien gefunden.', 'No photos found in the dropped files.'),
    'drop_added': ('{n} Foto(s) per Drag-and-drop hinzugefügt.', '{n} photo(s) added by drag and drop.'),
    'ui_view_gallery': ('Galerie', 'Gallery'),
    'ui_view_list': ('Liste', 'List'),
    'ui_sub_general': ('Hier stellst du Sprache, Design, Fenstergröße und den Ton nach dem Erstellen ein. Ein anderes Design oder eine andere Sprache wirkt sofort.',
        'Set the language, design, window size and the sound played after building. A new design or language applies at once.'),
    'ui_sub_paths': ('Lege Player.bin, den Ausgabeordner und deine Face-Ordner fest und speichere. „Prüfen“ findet unvollständige Face-Ordner, der Assistent richtet alles Schritt für Schritt ein.',
        'Set Player.bin, the output folder and your face folders, then save. The check finds incomplete face folders and the wizard sets everything up step by step.'),
    'ui_sub_packs': ('Face-Packs sind Sammlungen vorhandener Gesichter. Lege fest, wann neue Packs gesucht und eingelesen werden und wie viele aktiv sein dürfen. Je mehr Faces eingelesen sind, desto besser die Vorschläge.',
        'Face packs are collections of existing faces. Choose when new packs are found and imported and how many may be active. The more faces are imported, the better the suggestions.'),
    'ui_sub_performance': ('Wähle CPU oder GPU und begrenze Threads, Cache und Speicher. Der Energiesparmodus schont den PC, der Performance-Monitor zeigt die Auslastung.',
        'Choose CPU or GPU and limit threads, cache and memory. Energy saving spares the PC and the performance monitor shows the load.'),
    'ui_sub_program': ('Hier suchst du nach Updates, installierst sie oder stellst eine Sicherung wieder her. Außerdem findest du Hilfe und Credits.',
        'Look for updates, install them or restore a backup here. Help and credits are here too.'),
    'ui_sub_editor': ('Regle Farben und Form, die Vorschau zeigt das Ergebnis. Gute Einstellungen sicherst du als Profil. „Anwenden“ baut vom Original neu auf, prüfe danach geänderte Augen.',
        'Adjust colours and shape; the preview shows the result. Keep good settings as a profile. Apply rebuilds from the original, so check changed eyes afterwards.'),
    'ui_sub_enhance': ('Stelle die Stärke ein und vergleiche Vorher und Nachher. Gespeichert wird eine Kopie, dein Originalfoto bleibt unverändert.',
        'Set the strength and compare before and after. A copy is saved and your original photo stays unchanged.'),
    'ui_sub_brush': ('Haken bei „Sculpting“ setzen, Pinsel wählen und mit links ziehen. Größe, Stärke und Abfall steuern die Wirkung. Mit „Kopie speichern“ sicherst du das Ergebnis.',
        'Tick Sculpting, pick a brush and drag with the left button. Size, strength and falloff control the effect. Use Save copy to keep the result.'),
    'ui_home': ('Start & Projekte',
        'Start & Projects'),
    'ui_editor': ('Face Editor',
        'Face Editor'),
    'ui_3d': ('3D Workspace',
        '3D Workspace'),
    'ui_export': ('Export',
        'Export'),
    'ui_quick': ('Schnellzugriff',
        'Quick access'),
    'ui_status': ('Status',
        'Status'),
    'ui_stat_photos': ('Fotos in der Liste',
        'Photos in list'),
    'ui_stat_built': ('Fertige Faces',
        'Finished faces'),
    'ui_stat_projects': ('Projekte',
        'Projects'),
    'ui_ready': ('Alles eingerichtet.',
        'Everything is set up.'),
    'ui_missing': ('Noch nicht eingerichtet: {items}',
        'Not set up yet: {items}'),
    'ui_cat_faces': ('Face-Ordner',
        'Face folders'),
    'ui_cat_general': ('Allgemein',
        'General'),
    'ui_cat_paths': ('Pfade & Spiel',
        'Paths & Game'),
    'ui_cat_performance': ('Leistung',
        'Performance'),
    'ui_cat_program': ('Programm & Updates',
        'Program & Updates'),
    'ui_group_base': ('Grundlage',
        'Basis'),
    'ui_group_hair': ('Haare & Bart',
        'Hair & Beard'),
    'ui_group_shape': ('Form & Licht',
        'Shape & Light'),
    'ui_group_output': ('Vorschau & Ergebnis',
        'Preview & Result'),
    'ui_open_3d': ('3D öffnen',
        'Open 3D'),
    'ui_no_faces': ('Noch keine fertigen Faces. Erstelle sie zuerst im Face Editor.',
        'No finished faces yet. Build them in the Face Editor first.'),
    'ui_pick_face': ('Wähle zuerst ein Face aus der Liste.',
        'Select a face in the list first.'),
    'ui_history': ('Abgeschlossene Vorgänge',
        'Completed operations'),
    'ui_date': ('Datum',
        'Date'),
    'ui_kind': ('Vorgang',
        'Operation'),
    'ui_target': ('Ziel',
        'Target'),
    'ui_to_export': ('Zum Export →',
        'Go to export →'),
    'theme_cyber': ('Cyber Blue',
        'Cyber Blue'),
    'ui_intro_home': ('Dein Ausgangspunkt: Projekte anlegen, öffnen und verwalten und den Stand deiner Arbeit sehen.',
        'Your starting point: create, open and manage projects and see where your work stands.'),
    'ui_intro_editor': ('Fotos hinzufügen, Einstellungen wählen und daraus Faces erstellen.',
        'Add photos, choose the settings and build faces from them.'),
    'ui_intro_assets': ('Deine Bibliothek: vorhandene Gesichter und Face-Packs durchsuchen, filtern und verwenden.',
        'Your library: search, filter and use existing faces and face packs.'),
    'ui_intro_workspace': ('Fertige Faces in 3D ansehen, mit dem Pinsel formen und nacharbeiten.',
        'View finished faces in 3D, shape them with a brush and touch them up.'),
    'ui_intro_export': ('Fertige Faces als Ordner oder ZIP ausgeben oder ins Spiel installieren.',
        'Save finished faces as a folder or ZIP, or install them into the game.'),
    'ui_intro_settings': ('Sprache, Darstellung, Pfade, Face-Packs, Leistung und Updates.',
        'Language, appearance, paths, face packs, performance and updates.'),
    'ui_help_home': ('Neue Projekte legst du mit „Neu“ an, ein Doppelklick öffnet ein Projekt. Unter Aktionen findest du Bearbeiten, Duplizieren, Löschen, Versionen, Team-Import und -Export, Prüfen und Reparieren.',
        'Create a project with New; double-click opens one. Actions offers edit, duplicate, delete, versions, team import and export, check and repair.'),
    'ui_help_editor': ('Die Spieler-ID wird aus dem Dateinamen gelesen. „Erstellen“ baut alle Faces, „Auswahl erstellen“ nur die markierten. Über Nacharbeiten passt du Regler an; ein Rechtsklick auf ein Foto zeigt weitere Aktionen.',
        'The player ID is read from the file name. Build creates all faces, Build selected only the marked ones. Use Touch up to move sliders; right-click a photo for more actions.'),
    'ui_help_assets': ('Mit Suche und Filtern findest du Gesichter schnell. Du kannst sie ansehen, als Favorit merken und als Grundlage verwenden. Face-Packs verwaltest du über die Schaltfläche links.',
        'Search and filters find faces quickly. You can view them, mark favourites and use one as a base. Manage face packs with the button on the left.'),
    'ui_help_workspace': ('Face wählen und „3D öffnen“. Zum Formen gibt es Verschieben, Glätten, Aufblasen und Abflachen, auf Wunsch mit X-Symmetrie und Rückgängig. Im Reiter Nacharbeit änderst du Farben und Form. Gespeichert wird nur eine Kopie.',
        'Pick a face and choose Open 3D. Sculpt with Move, Smooth, Inflate and Flatten, optionally with X symmetry and undo. The Touch up tab changes colours and shape. Only a copy is saved.'),
    'ui_help_export': ('Ein oder mehrere Faces markieren und exportieren. Ordnerstruktur und Sider-Ordner stellst du darunter ein. Bei der Installation werden vorhandene Ordner vorher gesichert. Unten steht der Verlauf.',
        'Mark one or more faces and export them. Set the folder layout and Sider folder below. Installing backs up existing folders first. The history is at the bottom.'),
    'ui_help_settings': ('Trage Player.bin, Ausgabeordner und Face-Ordner unter „Pfade & Spiel“ ein und speichere. Der Einrichtungsassistent führt dich Schritt für Schritt. Updates findest du unter „Programm & Updates“.',
        'Enter Player.bin, the output folder and face folders under Paths & Game, then save. The setup wizard guides you step by step. Updates are under Program & Updates.'),
    'ui_help_keys': ('Tastenkürzel: Strg+1 bis Strg+6 wechselt den Bereich, Strg+O fügt Fotos hinzu, Entf entfernt Fotos aus der Liste (die Dateien bleiben erhalten), F1 öffnet die Hilfe.',
        'Shortcuts: Ctrl+1 to Ctrl+6 switches areas, Ctrl+O adds photos, Delete removes photos from the list (files are kept), F1 opens help.'),
    'ui_help_new': ('Galerie und Liste: Der Umschalter wechselt zwischen Vorschaukacheln und Liste. 3D im Hauptfenster: Ein Face öffnest du in 3D ohne neues Fenster, der Pfeil zurück bringt dich zur Galerie. Drag-and-drop: Ziehe Fotos oder Face-Ordner aus dem Explorer ins Fenster; deine Originale bleiben unverändert.',
        'Gallery and list: the switch toggles between preview tiles and a list. 3D in the main window: open a face in 3D without a new window; the back arrow returns to the gallery. Drag and drop: drag photos or face folders from Explorer into the window; your originals stay unchanged.'),
    '3d_compare': ('Original',
        'Original'),
    '3d_compare_on': ('Der gespeicherte Original-Stand wird gezeigt (ohne deine Änderungen). Haken entfernen, um zu deiner Version zurückzukehren.',
        'The saved original is shown (without your changes). Untick to return to your version.'),
}


LANGS = [('de', 'Deutsch'), ('en', 'English'), ('es', 'Español'), ('fr', 'Français'), ('it', 'Italiano'),
         ('pt', 'Português'), ('nl', 'Nederlands'), ('el', 'Ελληνικά'), ('sv', 'Svenska'), ('da', 'Dansk'),
         ('no', 'Norsk'), ('fi', 'Suomi'), ('pl', 'Polski'), ('cs', 'Čeština'), ('sk', 'Slovenčina'),
         ('hu', 'Magyar'), ('ro', 'Română'), ('bg', 'Български'), ('hr', 'Hrvatski'), ('sr', 'Srpski'),
         ('sl', 'Slovenščina'), ('ru', 'Русский'), ('uk', 'Українська'), ('tr', 'Türkçe'), ('lt', 'Lietuvių'),
         ('lv', 'Latviešu'), ('et', 'Eesti')]
LANG_DE = dict(zip((c for c, _ in LANGS), ('Deutsch','Englisch','Spanisch','Französisch','Italienisch','Portugiesisch','Niederländisch','Griechisch','Schwedisch','Dänisch','Norwegisch','Finnisch','Polnisch','Tschechisch','Slowakisch','Ungarisch','Rumänisch','Bulgarisch','Kroatisch','Serbisch','Slowenisch','Russisch','Ukrainisch','Türkisch','Litauisch','Lettisch','Estnisch')))

def lang_label(code):
    native = dict(LANGS).get(code, 'English')
    german = LANG_DE.get(code, 'Englisch')
    label = native if code == 'de' or native == german else f'{native} ({german})'
    return label


_FLAG_IMAGES = {}


class LanguagePicker(ttk.Frame):
    """Scrollable language picker with real flag images (emoji flags vary by font)."""

    def __init__(self, master, lang, on_select, width=30):
        super().__init__(master)
        self.lang = lang if lang in dict(LANGS) else 'de'
        self.on_select = on_select
        ttk.Style(self).configure('Language.TButton', anchor='w')
        self.button = ttk.Button(self, command=self.open, width=width,
                                 compound='left', style='Language.TButton')
        self.button.pack(fill='x')
        self.update_selection()
        self.popup = None

    def flag(self, code):
        if code not in _FLAG_IMAGES:
            path = os.path.join(HERE, 'assets', 'flags', code + '.png')
            _FLAG_IMAGES[code] = tk.PhotoImage(master=self, file=path)
        return _FLAG_IMAGES[code]

    def update_selection(self):
        self.button.configure(text=lang_label(self.lang), image=self.flag(self.lang))

    def open(self):
        if self.popup and self.popup.winfo_exists():
            self.popup.destroy()
            self.popup = None
            return
        win = tk.Toplevel(self)
        self.popup = win
        win.title('Sprache / Language')
        win.configure(bg=C_BG)
        win.transient(self.winfo_toplevel())
        shell = ttk.Frame(win, padding=4)
        shell.pack(fill='both', expand=True)
        canvas = tk.Canvas(shell, bg=C_BG, highlightthickness=0, borderwidth=0)
        scroll = ttk.Scrollbar(shell, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        rows = ttk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=rows, anchor='nw')
        rows.bind('<Configure>', lambda _e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(window_id, width=e.width))

        def wheel(event):
            canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
            return 'break'

        def choose(code):
            self.lang = code
            self.update_selection()
            win.destroy()
            self.popup = None
            self.on_select(code)

        for code, _name in LANGS:
            row_button = ttk.Button(rows, text=lang_label(code), image=self.flag(code), compound='left',
                                    style='Language.TButton', command=lambda c=code: choose(c))
            row_button.pack(fill='x', padx=2, pady=1)
            row_button.bind('<MouseWheel>', wheel)
        canvas.bind('<MouseWheel>', wheel)
        rows.bind('<MouseWheel>', wheel)

        win.update_idletasks()
        width = max(290, self.winfo_width())
        height = min(390, max(240, win.winfo_screenheight() - 100))
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        if y + height > win.winfo_screenheight():
            y = max(0, self.winfo_rooty() - height)
        win.geometry(f'{width}x{height}+{x}+{y}')
        win.bind('<Escape>', lambda _e: win.destroy())
        win.grab_set()
        win.focus_set()
_LANG_CACHE = {}


def lang_text(lang, key, table, prefix=''):
    """Text of key in lang: German and English from the table, other languages
    from lang\\<code>.json (English where a text is missing)."""
    if lang == 'de':
        return table[key][0]
    if lang != 'en':
        if lang not in _LANG_CACHE:
            try:
                with open(os.path.join(HERE, 'lang', lang + '.json'), encoding='utf-8') as stream:
                    _LANG_CACHE[lang] = json.load(stream)
            except (OSError, ValueError):
                _LANG_CACHE[lang] = {}
        s = _LANG_CACHE[lang].get(prefix + key)
        if s:
            return s
    return table[key][1]


def load_settings():
    cfg = dict(DEFAULTS)
    if os.path.exists(SETTINGS):
        try:
            with open(SETTINGS, encoding='utf-8') as stream:
                stored = json.load(stream)
            if not isinstance(stored, dict):
                raise ValueError('settings.json')
            cfg.update(stored)
            if 'ui_version' not in stored:       # once: show the new design; old themes stay selectable
                cfg['theme'] = 'cyber'
        except (OSError, ValueError) as error:
            import logging
            logging.getLogger(__name__).error('Cannot load settings: %s', error)
            # Preserve the invalid source for recovery before any later settings save.
            try:
                from pathlib import Path
                import hashlib
                source = Path(SETTINGS)
                content = source.read_bytes()
                recovery = source.with_name('settings.invalid-' + hashlib.sha256(content).hexdigest()[:12] + '.json')
                try:
                    with recovery.open('xb') as stream:
                        stream.write(content)
                except FileExistsError:
                    pass
            except OSError:
                logging.getLogger(__name__).exception('Cannot preserve invalid settings')

    for folder in ('Data', 'Faces', 'Output', 'Downloads'):
        os.makedirs(os.path.join(HERE, folder), exist_ok=True)
    if not cfg['faces']:
        from faceforge.setupcheck import find_face_roots
        cfg['faces'] = find_face_roots(os.path.join(HERE, 'Faces'))
    cfg['base'] = base_key(str(cfg.get('base', 'auto')))
    hair = str(cfg.get('hair', 'auto'))
    for language, _ in LANGS:
        for key, value in (('hair_auto', 'auto'), ('hair_base', ''), ('hair_buzz', 'buzz'),
                           ('hair_bald', 'bald'), ('hair_tail', 'tail'), ('hair_undercut', 'undercut')):
            if hair == lang_text(language, key, T):
                cfg['hair'] = value
    return cfg


def flow(frame, gap=4):
    """Re-lay a row of side-by-side widgets so they wrap onto new lines
    instead of being cut off (long labels in some languages)."""
    kids = frame.pack_slaves()
    for k in kids:
        k.pack_forget()
    last = [0]

    def relay(e=None):
        w = frame.winfo_width()
        if w < 50 or w == last[0]:
            return
        last[0] = w
        x = y = rowh = 0
        for k in kids:
            kw, kh = k.winfo_reqwidth(), k.winfo_reqheight()
            if x and x + kw > w:
                x, y, rowh = 0, y + rowh + 2, 0
            k.place(x=x, y=y)
            x += kw + gap
            rowh = max(rowh, kh)
        frame.configure(height=y + rowh + 2)

    frame.configure(height=max((k.winfo_reqheight() for k in kids), default=24) + 2)
    frame.bind('<Configure>', relay)
    return frame


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_settings()
        self.players = {}
        self.rows = {}          # tree item -> {'photo','id','name','status'}
        self.q = queue.Queue()
        self.check_q = queue.Queue()
        threading.Thread(target=self.check_worker, daemon=True).start()
        self.worker = None
        self.stop_flag = threading.Event()
        self.proc = None
        self.run_started = None
        self._update_check_running = False
        from faceforge.update_ui import UpdateUI
        self.updater = UpdateUI(self, HERE, VERSION)
        self.root.protocol('WM_DELETE_WINDOW', self.close_app)
        self._img = None
        self.timed_tasks = {}
        self._elapsed_after = None
        self._progress_spinning = False
        root.bind_all('<F1>', lambda e: self.open_help())
        from faceforge.ui_style import apply_window_size
        apply_window_size(root, self.cfg.get('window_size', 'auto'), center=True)
        from faceforge.project_ui import ProjectManager
        self.projects = ProjectManager(self, os.path.join(HERE, 'Data', 'Projects'))
        self.build_ui()
        try:
            from faceforge import dropfiles
            dropfiles.enable(self.root, self.drop_paths)
        except ImportError:
            pass
        self.load_players()
        if self.cfg.get('setup_done'):
            root.after(350, self.projects.recover)
        root.after(100, self.poll)
        if not self.cfg.get('setup_done'):
            root.after(300, self.open_wizard)
        else:
            root.after(1500, self.check_updates)

    def open_wizard(self):
        def done(cfg):
            self.cfg.update(cfg)
            json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            self.build_ui()
            self.load_players()
            self.root.after(1500, self.check_updates)
        SetupWizard(self, done)

    # ------------------------------------------------------------ helpers
    def t(self, key, **kw):
        s = lang_text(self.cfg['lang'], key, T)
        return s.format(**kw) if kw else s

    def set_beard_colour(self, key):
        self.beard_colour_var.set(colour_label(key, self.cfg['lang']))

    def set_hair_colour(self, key):
        self.colour_var.set(colour_label(key, self.cfg['lang']))

    def log(self, msg):
        self.logbox.configure(state='normal')
        self.logbox.insert('end', msg.rstrip() + '\n')
        self.logbox.see('end')
        self.logbox.configure(state='disabled')

    def persist_options(self):
        self.read_form()
        temporary = SETTINGS + '.tmp'
        with open(temporary, 'w', encoding='utf-8') as stream:
            json.dump(self.cfg, stream, indent=1, ensure_ascii=False)
        os.replace(temporary, SETTINGS)

    def close_app(self):
        if self.updater.active or self.updater.handing_off or (self.worker and self.worker.is_alive()):
            return
        projects = getattr(self, 'projects', None)
        if projects and projects.busy:
            return
        if projects and projects.active:
            projects.flush_then(lambda: None, lambda _: self._close_saved())
            return
        self._close_saved()

    def _close_saved(self):
        self.persist_options()
        if self.projects.active:
            self.projects.active.release()
        self.root.destroy()

    def begin_activity(self, key, task):
        self.timed_tasks[key] = (task, time.monotonic())
        self._refresh_activity_state()
        if self._elapsed_after is None:
            self.update_elapsed()

    def end_activity(self, key):
        finished = self.timed_tasks.pop(key, None)
        self._refresh_activity_state()
        if finished and not key.startswith('photo_check:'):
            from faceforge.job_errors import _MESSAGES
            messages = _MESSAGES.get(self.cfg['lang'], _MESSAGES['en'])
            self.log(messages['finished'])
        if self._elapsed_after is None:
            self.update_elapsed()

    def _refresh_activity_state(self):
        page = getattr(self, 'export_page', None)
        if page and page.progress.winfo_exists():
            page.set_running(any(key in ('manual_export', 'blender_export', 'blender_import')
                                 for key in self.timed_tasks))
        if not hasattr(self, 'progress') or not self.progress.winfo_exists():
            return
        if getattr(self, 'run_started', None) is not None:
            return
        if self.timed_tasks:
            self.status_lbl.configure(text=self.t('working'))
            if not self._progress_spinning and self.cfg.get('performance', {}).get('animations', True):
                self.progress.configure(mode='indeterminate')
                self.progress.start(12)
                self._progress_spinning = True
        else:
            if self._progress_spinning:
                self.progress.stop()
                self.progress.configure(mode='determinate', value=0)
                self._progress_spinning = False
            self.status_lbl.configure(text=self.t('idle'))

    # ------------------------------------------------------------ layout
    def style(self):
        """Apply the shared FaceForge design system to the selected theme."""
        global C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE
        from faceforge.ui_style import apply
        theme = self.cfg.get('theme', 'cyber')
        C_BG, C_PANEL, C_FIELD, C_ACCENT, C_GLOW, C_TEXT, C_DIM, C_LINE = THEME_PALETTES.get(theme, THEME_PALETTES['cyber'])
        self.grade_colors = apply(self.root, theme)

    def header(self, parent=None):
        parent = parent or self.root
        h = ttk.Frame(parent, style='Head.TFrame', padding=(16, 5))
        h.pack(fill='x')
        logo = os.path.join(HERE, 'assets', 'logo.png')
        if os.path.exists(logo):
            try:
                from PIL import Image, ImageTk
                im = Image.open(logo).convert('RGBA')
                im.thumbnail((64, 64))
                self._logo = ImageTk.PhotoImage(im)
                ttk.Label(h, image=self._logo, style='Head.TLabel').pack(side='left', padx=(0, 12))
            except Exception:                  # noqa: BLE001 (logo is decoration)
                pass
        txt = ttk.Frame(h, style='Head.TFrame')
        txt.pack(side='left')
        ttk.Label(txt, text='FaceForge', style='Head.TLabel').pack(anchor='w')
        ttk.Label(txt, text=self.t('title').split('– ')[-1], style='HeadSub.TLabel').pack(anchor='w')
        right = ttk.Frame(h, style='Head.TFrame')
        right.pack(side='right', anchor='ne')
        ttk.Label(right, text=VERSION, style='Badge.TLabel', justify='right').pack(anchor='e')
        actions = ttk.Frame(right, style='Head.TFrame')
        actions.pack(anchor='e', pady=(3, 0))
        ttk.Button(actions, text=self.t('donate'), style='Donate.TButton',
                   command=lambda: webbrowser.open(DONATE_URL)).pack(side='left', padx=(0, 4))
        ttk.Button(actions, text=self.t('credits'), command=self.show_credits).pack(side='left')
        ttk.Label(right, text=self.t('donate_hint'), style='HeadVer.TLabel').pack(anchor='e')
        if self.cfg.get('theme') in ('studio', 'studiodark'):
            tk.Frame(parent, height=1, bg=C_LINE).pack(fill='x')
        else:
            tk.Frame(parent, height=2, bg=C_ACCENT).pack(fill='x')

    def show_credits(self):
        win = tk.Toplevel(self.root)
        win.title(self.t('credits'))
        win.configure(bg=C_BG)
        win.transient(self.root)
        body = ttk.Frame(win, padding=20)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text='Robin Wiedemann alias Rappelz96', style='HeadSub.TLabel').pack(pady=(0, 10))
        ttk.Button(body, text='Support: robin.wiedemann@protonmail.com',
                   command=lambda: webbrowser.open('mailto:robin.wiedemann@protonmail.com')).pack(pady=5)
        ttk.Label(body, text='Made in Germany with Love', style='Hint.TLabel').pack(pady=(10, 0))

    def build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(f"{APP_NAME}  ({VERSION})")
        self.style()
        self._main_scrollbar_visible = False
        self._main_hscrollbar_visible = False
        self._main_scroll_pending = False
        self._active_dimensions = None
        self.sidebar_slot = ttk.Frame(self.root, style='Nav.TFrame')
        self.sidebar_slot.pack(side='left', fill='y')
        self.main_canvas = tk.Canvas(self.root, bg=C_BG, highlightthickness=0, yscrollincrement=24,
                                     xscrollincrement=24)
        self.main_canvas.pack(side='left', fill='both', expand=True)
        self.main_vscroll = ttk.Scrollbar(self.root, orient='vertical', command=self.main_canvas.yview)
        self.main_hscroll = ttk.Scrollbar(self.root, orient='horizontal', command=self.main_canvas.xview)
        self.main_canvas.configure(yscrollcommand=self.main_vscroll.set, xscrollcommand=self.main_hscroll.set)
        self.main_content = ttk.Frame(self.main_canvas)
        self.main_window = self.main_canvas.create_window((0, 0), window=self.main_content, anchor='nw')
        self.main_content.bind('<Configure>', self._schedule_main_scroll)
        self.main_canvas.bind('<Configure>', self._resize_main_content)
        self.root.bind('<MouseWheel>', self._main_mousewheel)
        self.root.bind('<Shift-MouseWheel>', self._main_mousewheel)
        self.root.bind('<Button-4>', self._main_mousewheel)
        self.root.bind('<Button-5>', self._main_mousewheel)
        self.root.bind('<Shift-Button-4>', self._main_mousewheel)
        self.root.bind('<Shift-Button-5>', self._main_mousewheel)
        self.header(self.main_content)
        from faceforge.performance_ui import ResourceGraph
        self.resource_graph = ResourceGraph(self.main_content, self.t)
        nb = ttk.Notebook(self.main_content, style='Shell.TNotebook')
        nb.pack(fill='both', expand=True, padx=8, pady=4)
        keys = ('home', 'editor', 'assets', 'workspace', 'export', 'settings')
        pages = {key: ttk.Frame(nb) for key in keys}
        p, s, assets = pages['editor'], pages['settings'], pages['assets']
        self.project_notebook, self.project_photo_tab = nb, p
        if self.cfg.get('performance', {}).get('monitor'):
            self.resource_graph.pack(before=nb, fill='x', padx=12, pady=(8, 0))
        for key in keys:
            nb.add(pages[key])
        for key in keys:
            intro = ttk.Label(pages[key], text=self.t('ui_intro_' + key), style='Hint.TLabel',
                              padding=(10, 6), justify='left')
            intro.pack(fill='x')
            intro.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))
        self.history_file = os.path.join(HERE, 'Data', 'export-history.json')
        from faceforge.pages import HomePage, WorkspacePage, ExportPage
        self.export_page = ExportPage(self, pages['export'])
        self.build_photos(p)
        self.build_export_options(self.export_page.options)
        self.build_settings(s)
        self.home_page = HomePage(self, pages['home'])
        projects = ttk.Frame(pages['home'])
        projects.pack(fill='both', expand=True)
        self.projects.build(projects)
        from faceforge.asset_browser import AssetBrowser
        self.asset_browser = AssetBrowser(self, assets, nb, p, HERE)
        self.asset_browser.frame.after(1200, lambda browser=self.asset_browser: browser.detect_packs('startup'))
        self.workspace_page = WorkspacePage(self, pages['workspace'])
        from faceforge.shell import Sidebar
        self.sidebar = Sidebar(self.sidebar_slot, self.t, nb, pages, footer=VERSION)
        self.sidebar.pack(fill='y', expand=True)
        for number, key in enumerate(keys, 1):
            self.root.bind(f'<Control-Key-{number}>', lambda e, name=key: self.sidebar.show(name))
        self.root.bind('<Control-o>', lambda e: self.quick_add())
        nb.bind('<<NotebookTabChanged>>', self.refresh_page, add='+')
        nb.bind('<<NotebookTabChanged>>', self._schedule_main_scroll, add='+')
        self.root.after(800, self.refresh_page)
        from faceforge.ui_style import fit_texts
        fit_texts(self.root)
        self._schedule_main_scroll()

    def refresh_page(self, _event=None):
        if not hasattr(self, 'sidebar') or not self.sidebar.winfo_exists():
            return
        from faceforge.ui_style import fit_texts
        fit_texts(self.project_notebook)
        page = {'home': self.home_page, 'workspace': self.workspace_page,
                'export': self.export_page}.get(self.sidebar.current())
        if page:
            page.refresh()
            self._schedule_main_scroll()

    def drop_paths(self, paths):
        """Photos or folders dragged from Explorer onto the window."""
        photos = []
        for path in paths:
            if os.path.isdir(path):
                photos += [os.path.join(path, fn) for fn in sorted(os.listdir(path)) if fn.lower().endswith(PHOTO_TYPES)]
            elif path.lower().endswith(PHOTO_TYPES):
                photos.append(path)
        if not photos:
            self.log(self.t('drop_none'))
            return
        self.sidebar.show('editor')
        for path in sorted(photos, key=lambda p: any(w in self.SIDE_WORDS for w in self._name_words(p))):
            self.add_row(os.path.normpath(path))
        self.log(self.t('drop_added', n=len(photos)))

    def quick_add(self):
        self.sidebar.show('editor')
        self.add_files()

    def quick_new_project(self):
        self.projects.create()

    def missing_setup(self):
        missing = []
        if not os.path.isfile(self.cfg.get('player_bin', '')):
            missing.append('Player.bin')
        if not os.path.isfile(os.path.join(HERE, 'models', 'face_landmarker.task')):
            missing.append('face_landmarker.task')
        if not any(os.path.isdir(folder) for folder in self.cfg.get('faces', [])):
            missing.append(self.t('ui_cat_faces'))
        return missing

    def _resize_main_content(self, event=None):
        if not hasattr(self, 'main_canvas') or not hasattr(self, 'main_window'):
            return
        width = self.main_content.winfo_reqwidth()
        if not self._main_hscrollbar_visible:
            width = max(width, self.main_canvas.winfo_width())
        self.main_canvas.itemconfigure(self.main_window, width=max(1, width))
        self._schedule_main_scroll()

    def _schedule_main_scroll(self, event=None):
        if getattr(self, '_main_scroll_pending', False) or not hasattr(self, 'main_canvas'):
            return
        self._main_scroll_pending = True
        self.root.after_idle(self._update_main_scroll)

    def _update_main_scroll(self):
        self._main_scroll_pending = False
        if not self.main_canvas.winfo_exists():
            return
        self.root.update_idletasks()
        # Notebook normally requests the largest hidden tab; size it to the active one.
        nb = self.project_notebook
        active = nb.nametowidget(nb.select()) if nb.select() else None
        if active is not None:
            dimensions = (active.winfo_reqwidth(), active.winfo_reqheight())
            if getattr(self, '_active_dimensions', None) != dimensions:
                self._active_dimensions = dimensions
                nb.configure(width=dimensions[0], height=dimensions[1])
                self.root.update_idletasks()
        req_w, req_h = self.main_content.winfo_reqwidth(), self.main_content.winfo_reqheight()
        vis_w, vis_h = self.main_canvas.winfo_width(), self.main_canvas.winfo_height()
        show_h = req_w > vis_w + 2
        show_v = req_h > vis_h + 2
        if show_h != self._main_hscrollbar_visible or show_v != self._main_scrollbar_visible:
            self._main_hscrollbar_visible, self._main_scrollbar_visible = show_h, show_v
            if show_v:
                self.main_vscroll.pack(side='right', fill='y')
            else:
                self.main_vscroll.pack_forget()
            if show_h:
                self.main_hscroll.pack(side='bottom', fill='x')
            else:
                self.main_hscroll.pack_forget()
            self._schedule_main_scroll()
            return
        width, height = max(req_w, vis_w), max(req_h, vis_h)
        self.main_canvas.itemconfigure(self.main_window, width=width, height=height)
        self.main_canvas.configure(scrollregion=(0, 0, width, height))
        if not show_h:
            self.main_canvas.xview_moveto(0)
        if not show_v:
            self.main_canvas.yview_moveto(0)

    def _main_mousewheel(self, event):
        shift = bool(event.state & 0x0001)
        horizontal = shift or getattr(event, 'num', None) in (6, 7)
        visible = self._main_hscrollbar_visible if horizontal else self._main_scrollbar_visible
        if not visible:
            return
        num = getattr(event, 'num', None)
        if num in (4, 6):
            amount = -3
        elif num in (5, 7):
            amount = 3
        else:
            amount = -int(event.delta / 120) if event.delta else 0
        if amount:
            self.main_canvas.xview_scroll(amount, 'units') if horizontal else self.main_canvas.yview_scroll(amount, 'units')
            return 'break'

    def build_photos(self, f):
        bar = ttk.Frame(f, style='Toolbar.TFrame', padding=3)
        bar.pack(fill='x', pady=(4, 2))
        for key, cmd in (('add_files', self.add_files), ('add_folder', self.add_folder),
                         ('photo_sources', self.open_photo_sources), ('batch', self.batch),
                         ('add_side', self.add_side),
                         ('optimize_img', self.optimize_image), ('find_id', self.find_player),
                         ('remove', self.remove_sel), ('clear', self.clear)):
            ttk.Button(bar, text=self.t(key), command=cmd).pack(side='left', padx=2)
        ttk.Label(bar, text=self.t('edit_hint'), style='Hint.TLabel').pack(side='left', padx=4)
        flow(bar)

        mid = ttk.PanedWindow(f, orient='horizontal')
        mid.pack(fill='both', expand=True)
        left = ttk.Frame(mid)
        cols = ('photo', 'id', 'name', 'check', 'status')
        self.tree = ttk.Treeview(left, columns=cols, show='headings', selectmode='extended')
        for c, wdt in zip(cols, (230, 75, 170, 95, 95)):
            self.tree.heading(c, text=self.t('col_' + c))
            self.tree.column(c, width=wdt, anchor='w')
        sb = ttk.Scrollbar(left, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(left, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=sb.set, xscrollcommand=hsb.set)
        self.tree.pack(side='left', fill='both', expand=True)
        sb.pack(side='left', fill='y')
        hsb.pack(side='bottom', fill='x')
        self.tree.bind('<Double-1>', lambda e: self.edit_row())
        self.tree.bind('<<TreeviewSelect>>', lambda e: self.show_preview())
        self.tree.bind('<Delete>', lambda e: self.remove_sel())
        menu = tk.Menu(self.tree, tearoff=False)
        for key, command in (('touchup', self.touch_up), ('build_sel', lambda: self.start(True)),
                             ('find_id', self.find_player), ('open_out', self.open_out),
                             ('remove', self.remove_sel)):
            menu.add_command(label=self.t(key), command=command)

        def context(event):
            item = self.tree.identify_row(event.y)
            if not item:
                return
            if item not in self.tree.selection():
                self.tree.selection_set(item)
            menu.tk_popup(event.x_root, event.y_root)
        self.tree.bind('<Button-3>', context)
        from faceforge.ui_style import configure_row_stripes
        configure_row_stripes(self.tree)
        self.tree.tag_configure('good', foreground=self.grade_colors['good'])
        self.tree.tag_configure('ok', foreground=self.grade_colors['ok'])
        self.tree.tag_configure('bad', foreground=self.grade_colors['bad'])
        mid.add(left, weight=3)
        right = ttk.LabelFrame(mid, text=self.t('preview'))
        pbar = ttk.Frame(right)
        pbar.pack(fill='x', padx=4, pady=(2, 0))
        self.pv_mode = tk.StringVar(value='cmp')
        self.pv_light = tk.DoubleVar(value=0)
        self.prev = ttk.Label(right, text=self.t('no_preview'), anchor='center')
        self.prev.pack(fill='both', expand=True)
        self.check_lbl = ttk.Label(right, text='', wraplength=380, justify='left')
        self.check_lbl.pack(fill='x', padx=6, pady=(2, 0))
        ttk.Label(right, text=self.t('q_hint'), style='Hint.TLabel', wraplength=380,
                  justify='left').pack(fill='x', padx=6, pady=(2, 6))
        mid.add(right, weight=2)
        for item, r in list(self.rows.items()):          # language switch: refill
            self.rows.pop(item)
            self.add_row(r['photo'], r['id'], r['name'], r['status'], r.get('check'))
            new_item = next(it for it, row in self.rows.items() if row['photo'] == r['photo'])
            self.rows[new_item].update({k: r[k] for k in ('out', 'status_key', 'source_photo', 'project') if k in r})
            if r.get('project'):
                self.projects.item = new_item
            if r.get('status_key'):
                self.set_row(new_item, status=self.t(r['status_key']))
            if r.get('sides'):
                new = next(it for it, x in self.rows.items() if x['photo'] == r['photo'])
                self.rows[new]['sides'] = list(r['sides'])
                self.set_row(new)

        groups = ttk.Frame(f)
        groups.pack(fill='x', pady=4)
        from faceforge.shell import card
        rows = {}
        for key in ('base', 'hair', 'shape', 'output'):
            outer, body = card(groups, self.t('ui_group_' + key))
            outer.pack(fill='x', pady=2)
            rows[key] = body
        style = ttk.Style(f)
        panel = style.lookup('Panel.TFrame', 'background')
        style.configure('Card.TCheckbutton', background=panel)
        style.map('Card.TCheckbutton', background=[('active', panel)],
                  indicatorbackground=[('selected', C_ACCENT)])
        opt = rows['base']
        ttk.Label(opt, text=self.t('base')).pack(side='left')
        self.base_var = tk.StringVar(value=self.t('base_auto') if self.cfg['base'] == 'auto' else self.cfg['base'])
        ttk.Combobox(opt, textvariable=self.base_var, width=11,
                     values=(self.t('base_auto'), '196381')).pack(side='left', padx=(2, 12))
        opt = rows['hair']
        ttk.Label(opt, text=self.t('hair'), style='Panel.TLabel').pack(side='left')
        self.hair_var = tk.StringVar(value={'auto': self.t('hair_auto'), 'buzz': self.t('hair_buzz'), 'tail': self.t('hair_tail'), 'bald': self.t('hair_bald'), 'undercut': self.t('hair_undercut'), '': self.t('hair_base')}
                                     .get(self.cfg['hair'], self.cfg['hair']))
        ttk.Combobox(opt, textvariable=self.hair_var, width=16,
                     values=(self.t('hair_auto'), self.t('hair_buzz'), self.t('hair_tail'), self.t('hair_undercut'), self.t('hair_bald'), self.t('hair_base'))).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('colour')).pack(side='left')
        self.colour_var = tk.StringVar(value=colour_label(self.cfg.get('hair_colour', ''), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.colour_var, width=12, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('dbeard')).pack(side='left')
        self.dbeard_var = tk.StringVar(value=beard_label(self.cfg.get('donor_beard', 'auto'), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.dbeard_var, width=11, state='readonly',
                     values=beard_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        ttk.Label(opt, text=self.t('pack_beard_colour')).pack(side='left')
        self.beard_colour_var = tk.StringVar(value=colour_label(self.cfg.get('beard_colour', ''), self.cfg['lang']))
        ttk.Combobox(opt, textvariable=self.beard_colour_var, width=12, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(side='left', padx=(2, 12))
        self.rec_var = tk.BooleanVar(value=self.cfg['recolour'])
        ttk.Checkbutton(opt, text=self.t('recolour'), variable=self.rec_var).pack(side='left', padx=4)
        ttk.Label(opt, text=self.t('scalp_mode')).pack(side='left')
        self.scalp_labels = {self.t('scalp_' + key): key for key in ('auto', 'donor', 'photo')}
        scalp_key = self.cfg.get('scalp_mode', 'auto')
        self.scalp_var = tk.StringVar(value=self.t('scalp_' + scalp_key)
                                      if scalp_key in self.scalp_labels.values() else self.t('scalp_auto'))
        ttk.Combobox(opt, textvariable=self.scalp_var, values=list(self.scalp_labels),
                     width=20, state='readonly').pack(side='left', padx=(2, 12))
        opt = rows['shape']
        self.shape_var = tk.BooleanVar(value=self.cfg['reshape'])
        ttk.Checkbutton(opt, text=self.t('reshape'), variable=self.shape_var).pack(side='left', padx=4)
        self.flame_var = tk.BooleanVar(value=self.cfg.get('use_flame', False) and os.path.isfile(FLAME_MODEL))
        self.flame_check = ttk.Checkbutton(opt, text=self.t('flame_fit'), variable=self.flame_var,
                                          command=self.persist_options)
        self.flame_check.pack(side='left', padx=4)
        if not os.path.isfile(FLAME_MODEL):
            self.flame_check.state(['disabled'])
        self.geometry_light_var = tk.BooleanVar(value=self.cfg.get('geometry_light', False))
        ttk.Checkbutton(opt, text=self.t('geometry_light'), variable=self.geometry_light_var,
                        command=self.persist_options).pack(side='left', padx=4)
        opt = rows['output']
        self.render_result_var = tk.BooleanVar(value=self.cfg.get('render_result', False))
        self.render_hair_var = tk.BooleanVar(value=self.cfg.get('render_hair', False))
        for key, variable in (('render_result', self.render_result_var), ('render_hair', self.render_hair_var)):
            ttk.Checkbutton(opt, text=self.t(key), variable=variable, command=self.persist_options).pack(side='left', padx=4)
        self.mini_var = tk.BooleanVar(value=self.cfg.get('miniface', True))
        ttk.Checkbutton(opt, text=self.t('miniface'), variable=self.mini_var).pack(side='left', padx=4)
        ttk.Label(opt, text=self.t('hair_preview_count')).pack(side='left', padx=(6, 2))
        count = str(self.cfg.get('hair_previews', 24))
        self.hair_preview_var = tk.StringVar(value=count if count in HAIR_PREVIEW_COUNTS else '24')
        ttk.Combobox(opt, textvariable=self.hair_preview_var, values=HAIR_PREVIEW_COUNTS,
                     width=4, state='readonly').pack(side='left', padx=(0, 4))
        for body in rows.values():
            for child in body.winfo_children():
                if isinstance(child, ttk.Checkbutton):
                    child.configure(style='Card.TCheckbutton')
                elif isinstance(child, ttk.Label):
                    child.configure(style='Panel.TLabel')
            flow(body)

        act = ttk.Frame(f)
        act.pack(fill='x', pady=2)
        ttk.Button(act, text=self.t('build'), style='Accent.TButton',
                   command=lambda: self.start(False)).pack(side='left', padx=2)
        ttk.Button(act, text=self.t('build_sel'), command=lambda: self.start(True)).pack(side='left', padx=2)
        ttk.Button(act, text=self.t('stop'), style='Danger.TButton', command=self.stop).pack(side='left', padx=2)
        ttk.Button(act, text=self.t('touchup'), style='Accent.TButton',
                   command=self.touch_up).pack(side='left', padx=(14, 2))
        ttk.Button(act, text=self.t('ui_to_export'),
                   command=lambda: self.sidebar.show('export')).pack(side='left', padx=(14, 2))
        flow(act)

        prog = ttk.Frame(f)
        prog.pack(fill='x', pady=(6, 0))
        self.progress = ttk.Progressbar(prog, mode='determinate', maximum=1000, style='Glow.Horizontal.TProgressbar')
        self.progress.pack(fill='x')
        self.status_lbl = ttk.Label(prog, text=self.t('idle'), style='Status.TLabel')
        self.status_lbl.pack(anchor='w', pady=(2, 0))
        self.elapsed_lbl = ttk.Label(prog, text='', style='Hint.TLabel')
        self.elapsed_lbl.pack(anchor='w')
        ttk.Label(f, text=self.t('beta_note') + '  ' + self.t('install_hint'), style='Note.TLabel',
                  wraplength=1050).pack(fill='x', pady=(2, 0))

        self.logbox = tk.Text(f, height=7, state='disabled', font=('Consolas', 9), bg=C_FIELD, fg=C_TEXT,
                              insertbackground=C_TEXT, relief='flat', highlightthickness=1,
                              highlightbackground=C_LINE)
        self.logbox.pack(fill='x', pady=(4, 0))

    def build_export_options(self, parent):
        from faceforge.shell import card
        outer, ex = card(parent, self.t('export_dir').rstrip(':'))
        outer.pack(fill='x', padx=8)
        ex.columnconfigure(1, weight=1)
        ttk.Label(ex, text=self.t('export_dir'), style='Panel.TLabel').grid(row=0, column=0, sticky='w', pady=2)
        self.export_var = tk.StringVar(value=self.cfg.get('export_dir', ''))
        ttk.Entry(ex, textvariable=self.export_var).grid(row=0, column=1, sticky='ew')
        ttk.Button(ex, text=self.t('browse'), command=lambda: self._pick_dir(self.export_var)).grid(row=0, column=2, padx=2)
        ttk.Label(ex, text=self.t('export_hint'), style='CardHint.TLabel').grid(row=1, column=1, sticky='w')
        ttk.Button(ex, text=self.t('help_open'), command=lambda: messagebox.showinfo(
            APP_NAME, self.t('export_help'), parent=self.root)).grid(row=1, column=2)
        ttk.Label(ex, text=self.t('layout'), style='Panel.TLabel').grid(row=2, column=0, sticky='w', pady=2)
        self.layout_var = tk.StringVar(value=self.t('layout_' + self.cfg.get('layout', 'C')))
        ttk.Combobox(ex, textvariable=self.layout_var, state='readonly', width=60,
                     values=[self.t('layout_' + k) for k in 'ABC']).grid(row=2, column=1, sticky='w')
        ttk.Label(ex, text=self.t('sider_dir'), style='Panel.TLabel').grid(row=3, column=0, sticky='w', pady=2)
        self.sider_var = tk.StringVar(value=self.cfg.get('sider_dir', '') or self.guess_sider())
        ttk.Entry(ex, textvariable=self.sider_var).grid(row=3, column=1, sticky='ew')
        ttk.Button(ex, text=self.t('browse'), command=lambda: self._pick_dir(self.sider_var)).grid(row=3, column=2, padx=2)
        ttk.Button(ex, text=self.t('save'), command=self.persist_options).grid(row=4, column=1, sticky='w',
                                                                               pady=(8, 0))

    def build_settings(self, f):
        explain = ttk.Label(f, style='Note.TLabel', padding=(10, 0), justify='left')
        explain.pack(fill='x')
        explain.bind('<Configure>', lambda e: e.widget.configure(wraplength=max(200, e.width - 20)))
        categories = ttk.Notebook(f)
        categories.pack(fill='both', expand=True, padx=4, pady=4)
        tabs = {key: ttk.Frame(categories, padding=10) for key in
                ('general', 'paths', 'packs', 'performance', 'program')}
        for key, frame in tabs.items():
            categories.add(frame, text=self.t('pack_title' if key == 'packs' else 'ui_cat_' + key))
        names = list(tabs)
        def describe(_event=None):
            explain.configure(text=self.t('ui_sub_' + names[categories.index('current')]))
        categories.bind('<<NotebookTabChanged>>', describe)
        describe()
        g = tabs['paths']
        g.columnconfigure(1, weight=1)
        general = tabs['general']
        general.columnconfigure(1, weight=1)
        ttk.Label(general, text=self.t('lang')).grid(row=0, column=0, sticky='w', pady=4)
        self.lang_picker = LanguagePicker(general, self.cfg['lang'], self.switch_lang, width=30)
        self.lang_picker.grid(row=0, column=1, sticky='w')

        ttk.Label(g, text=self.t('player_bin')).grid(row=1, column=0, sticky='w', pady=4)
        self.pb_var = tk.StringVar(value=self.cfg['player_bin'])
        ttk.Entry(g, textvariable=self.pb_var).grid(row=1, column=1, sticky='ew')
        ttk.Button(g, text=self.t('browse'), command=self.pick_player_bin).grid(row=1, column=2, padx=2)
        ttk.Button(g, text=self.t('player_bin_std'),
                   command=lambda: self.pb_var.set(DEFAULTS['player_bin'])).grid(row=1, column=3, padx=2)

        ttk.Label(g, text=self.t('out')).grid(row=2, column=0, sticky='w', pady=4)
        self.out_var = tk.StringVar(value=self.cfg['out'])
        ttk.Entry(g, textvariable=self.out_var).grid(row=2, column=1, sticky='ew')
        ttk.Button(g, text=self.t('browse'), command=lambda: self._pick_dir(self.out_var)).grid(row=2, column=2)

        ttk.Label(g, text=self.t('faces')).grid(row=4, column=0, columnspan=3, sticky='w', pady=(10, 2))
        ttk.Button(g, text=self.t('browse'), command=self.pick_face_folder).grid(row=4, column=3, sticky='e', padx=2)
        faces_frame = ttk.Frame(g)
        faces_frame.grid(row=5, column=0, columnspan=4, sticky='ew')
        self.faces_box = tk.Text(faces_frame, height=4, bg=C_FIELD, fg=C_TEXT, insertbackground=C_TEXT, relief='flat',
                                 highlightthickness=1, highlightbackground=C_LINE)
        faces_scroll = ttk.Scrollbar(faces_frame, command=self.faces_box.yview)
        def faces_scrolled(first, last):
            faces_scroll.set(first, last)
            if float(first) > 0 or float(last) < 1:
                if not faces_scroll.winfo_manager():
                    faces_scroll.pack(side='right', fill='y')
            elif faces_scroll.winfo_manager():
                faces_scroll.pack_forget()
        self.faces_box.configure(yscrollcommand=faces_scrolled)
        self.faces_box.pack(side='left', expand=True, fill='both')
        self.faces_box.insert('1.0', '\n'.join(self.cfg['faces']))
        ttk.Label(general, text=self.t('theme')).grid(row=1, column=0, sticky='w', pady=(10, 2))
        theme_keys = ('cyber', 'studio', 'studiodark', 'original', 'dark', 'light')
        self.theme_labels = {self.t('theme_' + k): k for k in theme_keys}
        selected_theme = self.cfg.get('theme', 'cyber')
        if selected_theme not in theme_keys:
            selected_theme = 'cyber'
        self.theme_var = tk.StringVar(value=self.t('theme_' + selected_theme))
        theme_cb = ttk.Combobox(general, textvariable=self.theme_var, state='readonly', width=28,
                                values=list(self.theme_labels))
        theme_cb.grid(row=1, column=1, sticky='w', pady=(10, 2))
        theme_cb.bind('<<ComboboxSelected>>', lambda e: self.switch_theme())
        ttk.Button(g, text=self.t('audit_faces'), command=self.audit_face_folders).grid(row=7, column=0,
                                                                                         sticky='w', pady=(8, 2))
        ttk.Label(g, text=self.t('audit_hint'), style='Hint.TLabel', wraplength=650,
                  justify='left').grid(row=7, column=1, columnspan=3, sticky='w')
        ttk.Label(g, text=self.t('memory_limit')).grid(row=8, column=0, sticky='w', pady=(10, 2))
        memory_keys = ('dynamic', '2', '4', '6', '8', '16')
        self.memory_labels = {self.t('memory_' + k): k for k in memory_keys}
        selected_memory = str(self.cfg.get('memory_limit_gb', 'dynamic'))
        if selected_memory not in memory_keys:
            selected_memory = 'dynamic'
        self.memory_var = tk.StringVar(value=self.t('memory_' + selected_memory))
        ttk.Combobox(g, textvariable=self.memory_var, state='readonly', width=22,
                     values=list(self.memory_labels)).grid(row=8, column=1, sticky='w', pady=(10, 2))
        ttk.Label(g, text=self.t('memory_hint'), style='Hint.TLabel', wraplength=650,
                  justify='left').grid(row=9, column=1, columnspan=3, sticky='w')
        self.sound_var = tk.BooleanVar(value=self.cfg.get('sound', True))
        ttk.Checkbutton(general, text=self.t('sound'), variable=self.sound_var).grid(row=10, column=0, columnspan=2,
                                                                                     sticky='w', pady=(12, 2))
        ttk.Label(general, text=self.t('sound_file')).grid(row=11, column=0, columnspan=4, sticky='w')
        self.sound_file_var = tk.StringVar(value=self.cfg.get('sound_file', ''))
        ttk.Entry(general, textvariable=self.sound_file_var).grid(row=12, column=0, columnspan=2, sticky='ew')
        ttk.Button(general, text=self.t('browse'), command=lambda: self.sound_file_var.set(
            filedialog.askopenfilename(filetypes=[('WAV', '*.wav')]) or self.sound_file_var.get())
        ).grid(row=12, column=2, padx=2)
        ttk.Button(general, text=self.t('sound_test'), command=lambda: (self.read_form(), self.play_jingle(True))
                   ).grid(row=12, column=3, padx=2)
        footer = ttk.Frame(f)
        footer.pack(fill='x', padx=8, pady=6)
        ttk.Button(footer, text=self.t('save'), style='Accent.TButton', command=self.save_settings).pack(side='left')
        self.set_status = ttk.Label(footer, text='')
        self.set_status.pack(side='left', padx=8)
        from faceforge.face_packs import DEFAULTS as PACK_DEFAULTS
        pack = ttk.Frame(tabs['packs'])
        pack.pack(anchor='nw')
        values = dict(PACK_DEFAULTS, **self.cfg.get('face_packs', {}))
        self.pack_vars = {}
        for index, key in enumerate(k for k, value in PACK_DEFAULTS.items() if isinstance(value, bool)):
            variable = tk.BooleanVar(value=values[key])
            self.pack_vars[key] = variable
            label = 'pack_confirm_setting' if key == 'confirm' else 'pack_' + key
            ttk.Checkbutton(pack, text=self.t(label), variable=variable).grid(row=index // 2, column=index % 2, sticky='w')
        self.pack_modes = {self.t('pack_' + key): key for key in ('all', 'new', 'manual')}
        self.pack_mode_var = tk.StringVar(value=self.t('pack_' + values.get('mode', 'manual')))
        ttk.Label(pack, text=self.t('pack_mode')).grid(row=4, column=0, sticky='w')
        ttk.Combobox(pack, textvariable=self.pack_mode_var, values=list(self.pack_modes), state='readonly').grid(row=4, column=1, sticky='w')
        self.pack_limit_var = tk.StringVar(value=values.get('active_limit', 0))
        self.pack_interval_var = tk.StringVar(value=values.get('scan_minutes', 5))
        for row, key, variable, low, high in ((5, 'pack_active_limit', self.pack_limit_var, 0, 9999),
                                               (6, 'pack_scan_minutes', self.pack_interval_var, 1, 60)):
            ttk.Label(pack, text=self.t(key)).grid(row=row, column=0, sticky='w', pady=2)
            ttk.Spinbox(pack, from_=low, to=high, textvariable=variable, width=8).grid(row=row, column=1, sticky='w', pady=2)
        ttk.Button(pack, text=self.t('pack_scan_now'), command=self.open_pack_management).grid(row=7, column=0, columnspan=2, sticky='ew', pady=(6, 2))
        from faceforge.performance_ui import SettingsPanel
        self.performance_panel = SettingsPanel(tabs['performance'], self)
        self.performance_panel.pack(anchor='nw', fill='x')
        display = ttk.LabelFrame(general, text=self.t('window_options'), padding=5)
        display.grid(row=13, column=0, columnspan=4, sticky='ew', pady=(14, 0))
        from faceforge.ui_style import WINDOW_SIZES
        self.window_labels = {self.t('window_auto'): 'auto', **{size: size for size in WINDOW_SIZES if size != 'auto'}}
        self.window_vars = {}
        for column, key, label in ((0, 'window_size', 'window_main'), (2, 'editor_size', 'window_editor')):
            value = self.cfg.get(key, 'auto')
            variable = tk.StringVar(value=self.t('window_auto') if value == 'auto' else value)
            self.window_vars[key] = variable
            ttk.Label(display, text=self.t(label)).grid(row=0, column=column, sticky='w', padx=4, pady=2)
            ttk.Combobox(display, textvariable=variable, values=list(self.window_labels), width=20).grid(row=0, column=column+1, sticky='ew', pady=2)
        ttk.Label(display, text=self.t('window_hint'), wraplength=600, style='Hint.TLabel').grid(row=1, column=0, columnspan=5, sticky='w', pady=2)
        program = tabs['program']
        program.columnconfigure(0, weight=1)
        ttk.Button(g, text=self.t('wizard'), command=self.open_wizard).grid(row=13, column=0, sticky='w', pady=12)
        ttk.Button(g, text=self.t('flame_import'), command=self.import_flame).grid(row=14, column=0, sticky='w')
        self.flame_status = ttk.Label(g, text=self.t('flame_ready' if os.path.isfile(FLAME_MODEL) else 'flame_missing'))
        self.flame_status.grid(row=14, column=1, sticky='w')
        ttk.Label(program, text=f'{APP_NAME} {VERSION}', style='Hint.TLabel').grid(row=1, column=0, sticky='w', pady=12)
        ttk.Button(program, text=self.t('help_open'), command=self.open_help).grid(row=2, column=0, sticky='w')
        ttk.Button(program, text=self.t('credits'), command=self.show_credits).grid(row=3, column=0, sticky='w', pady=6)
        updates = ttk.LabelFrame(program, text=self.ut('updates'), padding=6)
        updates.grid(row=0, column=0, sticky='ew', pady=4)
        updates.columnconfigure(1, weight=1)
        ttk.Label(updates, text=self.ut('repository')).grid(row=0, column=0, sticky='w', padx=(0, 8))
        self.update_repo_var = tk.StringVar(value=self.cfg.get('update_repository', ''))
        ttk.Entry(updates, textvariable=self.update_repo_var).grid(row=0, column=1, columnspan=2, sticky='ew')
        self.update_start_var = tk.BooleanVar(value=self.cfg.get('check_updates_on_start', True))
        self.update_beta_var = tk.BooleanVar(value=self.cfg.get('update_prereleases', False))
        ttk.Checkbutton(updates, text=self.ut('startup'), variable=self.update_start_var,
                        command=self.persist_options).grid(row=1, column=0, columnspan=3, sticky='w', pady=(8, 0))
        ttk.Checkbutton(updates, text=self.ut('beta'), variable=self.update_beta_var,
                        command=self.persist_options).grid(row=2, column=0, columnspan=3, sticky='w')
        self.update_button = ttk.Button(updates, text=self.ut('check'), command=lambda: self.check_updates(manual=True))
        self.update_button.grid(row=3, column=0, sticky='w', pady=(8, 0))
        self.update_status = ttk.Label(updates, text='', wraplength=540)
        self.update_status.grid(row=3, column=1, columnspan=2, sticky='w', padx=8)
        self.updater.build(updates, flow)
        for control in g.grid_slaves():
            control.grid_configure(pady=2)
        if self._update_check_running:
            self.update_button.state(['disabled'])
            self.update_status.configure(text=self.ut('checking'))

    # ------------------------------------------------------------ settings
    def ut(self, key, **values):
        from faceforge.updates import update_text
        return update_text(self.cfg.get('lang', 'en'), key).format(**values)

    def check_updates(self, manual=False):
        from faceforge.updates import check_release, repository_name, UpdateError
        if self._update_check_running:
            return
        if manual:
            self.persist_options()
        elif not self.cfg.get('check_updates_on_start', True):
            return
        repo = self.cfg.get('update_repository', '').strip()
        if not repo and not manual:
            return
        try:
            repo = repository_name(repo)
        except ValueError:
            if manual:
                messagebox.showinfo(APP_NAME, self.ut('configure'), parent=self.root)
            return
        self._update_check_running = True
        self.update_button.state(['disabled'])
        self.update_status.configure(text=self.ut('checking'))
        self.updater.release = None
        beta = self.cfg.get('update_prereleases', False)

        def work():
            try:
                result = check_release(repo, VERSION, include_prereleases=beta)
            except UpdateError as ex:
                self.q.put(('update_done', manual, None, str(ex)))
            except Exception:
                self.q.put(('update_done', manual, None, 'network'))
            else:
                self.q.put(('update_done', manual, result, None))
        threading.Thread(target=work, daemon=True).start()

    def finish_update_check(self, manual, result, error):
        self._update_check_running = False
        self.update_button.state(['!disabled'])
        if error:
            text = self.ut('missing' if error == 'repository_missing' else
                           'rate' if error == 'rate_limit' else 'error')
        elif result['state'] == 'available':
            text = self.ut('available', version=result['version'])
        else:
            text = self.ut('empty' if result['state'] == 'empty' else 'current')
        self.update_status.configure(text=text)
        self.log(text)
        if not error and result['state'] == 'available':
            self.updater.release = result
            if manual:
                if result.get('asset'):
                    if messagebox.askyesno(APP_NAME, text + '\n\n' + self.ut('download') + '?', parent=self.root):
                        self.updater.download()
                elif messagebox.askyesno(APP_NAME, text + '\n\n' + self.ut('open'), parent=self.root):
                    webbrowser.open(result['url'])
        elif manual:
            messagebox.showinfo(APP_NAME, text, parent=self.root)

    def import_flame(self):
        source = filedialog.askopenfilename(parent=self.root, title=self.t('flame_import'),
                                             filetypes=[('FLAME 2023 Open', '*.zip *.pkl')])
        if not source:
            return
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'import_flame.py'), source]
        try:
            result = subprocess.run(cmd, cwd=HERE, capture_output=True, encoding='utf-8', errors='replace',
                                    timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except (OSError, subprocess.TimeoutExpired) as ex:
            messagebox.showerror(APP_NAME, str(ex), parent=self.root)
            return
        if result.returncode:
            messagebox.showerror(APP_NAME, result.stderr.strip(), parent=self.root)
            return
        self.flame_check.state(['!disabled'])
        self.flame_var.set(True)
        self.persist_options()
        self.flame_status.configure(text=self.t('flame_ready'))

    def open_help(self):
        lang = self.cfg.get('lang', 'en')
        filename = 'Kurzanleitung-DE.pdf' if lang == 'de' else 'Quick-Guide-EN.pdf'
        pdf_path = os.path.join(HERE, 'docs', filename) if lang in ('de', 'en') else ''
        win = tk.Toplevel(self.root)
        win.title(self.t('help_title'))
        win.configure(bg=C_BG)
        win.transient(self.root)
        win.geometry('760x620')
        body = ttk.Frame(win, padding=18)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('help_title'), style='HeadSub.TLabel').pack(anchor='w', pady=(0, 10))
        buttons = ttk.Frame(body)
        buttons.pack(side='bottom', fill='x', pady=(10, 0))
        text = tk.Text(body, wrap='word', height=22, width=88, bg=C_FIELD, fg=C_TEXT, font=('Segoe UI', 10),
                       insertbackground=C_TEXT, relief='flat', padx=10, pady=8,
                       highlightthickness=1, highlightbackground=C_LINE)
        sb = ttk.Scrollbar(body, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=sb.set)
        text.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        text.tag_configure('area', font=('Segoe UI Semibold', 11))
        for area, title in (('home', 'ui_home'), ('editor', 'ui_editor'), ('assets', 'ab_tab'),
                            ('workspace', 'ui_3d'), ('export', 'ui_export'), ('settings', 'tab_settings')):
            text.insert('end', self.t(title) + '\n', 'area')
            text.insert('end', self.t('ui_intro_' + area) + ' ' + self.t('ui_help_' + area) + '\n\n')
        for title, area in (('ui_cat_general', 'general'), ('ui_cat_paths', 'paths'), ('pack_title', 'packs'),
                            ('ui_cat_performance', 'performance'), ('ui_cat_program', 'program'),
                            ('touchup', 'editor'), ('optimize_img', 'enhance'), ('sculpt_mode', 'brush')):
            text.insert('end', self.t(title).rstrip(' \u2026.') + '\n', 'area')
            text.insert('end', self.t('ui_sub_' + area) + '\n\n')
        text.insert('end', self.t('ui_help_keys') + '\n\n')
        text.insert('end', self.t('ui_help_new') + '\n\n')
        for key in ('help_intro', 'help_workflow', 'help_quality', 'help_limits', 'help_troubleshoot', 'tp_help'):
            text.insert('end', self.t(key) + '\n\n')
        text.configure(state='disabled')
        if pdf_path and os.path.isfile(pdf_path):
            ttk.Button(buttons, text=self.t('help_pdf'), command=lambda: os.startfile(pdf_path)).pack(side='left')
        ttk.Button(buttons, text=self.t('help_close'), command=win.destroy).pack(side='right')

    def read_form(self):
        self.cfg['update_repository'] = self.update_repo_var.get().strip()
        self.cfg['check_updates_on_start'] = bool(self.update_start_var.get())
        self.cfg['update_prereleases'] = bool(self.update_beta_var.get())
        self.cfg['player_bin'] = self.pb_var.get().strip()
        self.cfg['out'] = self.out_var.get().strip() or DEFAULTS['out']
        self.cfg['faces'] = [l.strip() for l in self.faces_box.get('1.0', 'end').splitlines() if l.strip()]
        self.cfg['base'] = base_key(self.base_var.get())
        h = self.hair_var.get().strip()
        names = {self.t(k): v for k, v in (('hair_auto', 'auto'), ('hair_buzz', 'buzz'), ('hair_tail', 'tail'),
                                         ('hair_bald', 'bald'), ('hair_undercut', 'undercut'), ('hair_base', ''))}
        h = names.get(h, h)
        self.cfg['hair'] = {T['hair_auto'][0]: 'auto', T['hair_auto'][1]: 'auto',
                            T['hair_buzz'][0]: 'buzz', T['hair_buzz'][1]: 'buzz',
                            T['hair_tail'][0]: 'tail', T['hair_tail'][1]: 'tail',
                            T['hair_bald'][0]: 'bald', T['hair_bald'][1]: 'bald',
                            T['hair_undercut'][0]: 'undercut', T['hair_undercut'][1]: 'undercut',
                            T['hair_base'][0]: '', T['hair_base'][1]: ''}.get(h, h)
        self.cfg['recolour'] = bool(self.rec_var.get())
        self.cfg['hair_colour'] = colour_key(self.colour_var.get())
        self.cfg['beard_colour'] = colour_key(self.beard_colour_var.get())
        self.cfg['scalp_mode'] = self.scalp_labels.get(self.scalp_var.get(), 'auto')
        self.cfg['donor_beard'] = beard_key(self.dbeard_var.get())
        self.cfg['reshape'] = bool(self.shape_var.get())
        self.cfg['use_flame'] = bool(self.flame_var.get()) and os.path.isfile(FLAME_MODEL)
        self.cfg['geometry_light'] = bool(self.geometry_light_var.get())
        self.cfg['render_result'] = bool(self.render_result_var.get())
        self.cfg['render_hair'] = bool(self.render_hair_var.get())
        self.cfg['miniface'] = bool(self.mini_var.get())
        self.cfg['hair_previews'] = int(self.hair_preview_var.get())
        self.cfg['memory_limit_gb'] = self.memory_labels.get(self.memory_var.get(), 'dynamic')
        self.cfg['export_dir'] = self.export_var.get().strip()
        self.cfg['layout'] = next((k for k in 'ABC' if self.t('layout_' + k) == self.layout_var.get()), 'C')
        self.cfg['sider_dir'] = self.sider_var.get().strip()
        self.cfg['sound'] = bool(self.sound_var.get())
        from faceforge.face_packs import bounded_integer
        self.cfg.setdefault('face_packs', {}).update({key: bool(var.get()) for key, var in self.pack_vars.items()})
        self.cfg['face_packs']['mode'] = self.pack_modes.get(self.pack_mode_var.get(), 'manual')
        self.cfg['face_packs']['active_limit'] = bounded_integer(self.pack_limit_var.get(), 0, 0, 9999)
        self.cfg['face_packs']['scan_minutes'] = bounded_integer(self.pack_interval_var.get(), 5, 1, 60)
        self.cfg['performance'] = self.performance_panel.values()
        from faceforge.ui_style import normalize_window_size
        for key, variable in self.window_vars.items():
            self.cfg[key] = normalize_window_size(self.window_labels.get(variable.get(), variable.get()))
        self.cfg['sound_file'] = self.sound_file_var.get().strip()
        self.cfg['theme'] = self.theme_labels.get(self.theme_var.get(), 'original')

    def open_pack_management(self):
        self.persist_options()
        self.asset_browser.open_packs()

    @staticmethod
    def active_face_roots(cfg):
        from faceforge.face_packs import active_roots
        from faceforge.asset_catalog import read_dict
        from pathlib import Path
        rows = read_dict(Path(HERE) / 'Data' / 'face-packs.json')
        return active_roots(cfg.get('faces', []), cfg.get('face_packs', {}), rows)

    @staticmethod
    def task_environment(cfg, **extra):
        env = dict(os.environ, FACEFORGE_FACES=os.pathsep.join(App.active_face_roots(cfg)), **extra)
        from faceforge.performance import environment, threads
        env.update(environment(cfg.get('performance')))
        count = str(threads(cfg.get('performance')))
        env['OMP_NUM_THREADS'] = count
        env['OPENBLAS_NUM_THREADS'] = count
        env['FACEFORGE_MEMORY_LIMIT_GB'] = str(cfg.get('memory_limit_gb', 'dynamic'))
        return env

    def save_settings(self):
        old_pb = self.cfg['player_bin']
        # Window-size preferences are persisted for the next window creation.
        # Applying them here resets Tk geometry and can resize/reposition the
        # active application window merely because the user pressed Save.
        self.persist_options()
        self.set_status.configure(text=self.t('saved'))
        self.asset_browser.filter_changed()
        self.asset_browser.schedule_detection()
        self._schedule_main_scroll()
        if self.cfg['player_bin'] != old_pb:
            self.load_players()

    def switch_theme(self):
        self.read_form()
        json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        self.build_ui()

    def audit_face_folders(self):
        self.read_form()
        roots = [r for r in self.cfg.get('faces', []) if os.path.isdir(r)]
        if not roots:
            messagebox.showinfo(APP_NAME, self.t('no_faces'), parent=self.root)
            return
        self.begin_activity('face_audit', 'working')

        def work():
            from faceforge.setupcheck import scan_face_folders
            try:
                results = scan_face_folders(roots, lambda i, total: self.q.put(('audit_progress', i, total)))
                self.q.put(('face_audit_done', results))
            except Exception as ex:
                self.q.put(('face_audit_error', str(ex)))

        threading.Thread(target=work, daemon=True).start()

    def show_face_audit(self, results):
        win = tk.Toplevel(self.root)
        win.title(self.t('audit_title'))
        win.geometry('860x560')
        win.transient(self.root)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        bad = [r for r in results if r.get('issues')]
        ttk.Label(body, text=self.t('audit_summary', total=len(results), ok=len(results) - len(bad),
                                    bad=len(bad)), style='HeadSub.TLabel').pack(anchor='w', pady=(0, 8))
        text = tk.Text(body, wrap='none', bg=C_FIELD, fg=C_TEXT, insertbackground=C_TEXT,
                       relief='flat', highlightthickness=1, highlightbackground=C_LINE)
        ys = ttk.Scrollbar(body, orient='vertical', command=text.yview)
        xs = ttk.Scrollbar(body, orient='horizontal', command=text.xview)
        text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        text.pack(side='top', fill='both', expand=True)
        ys.pack(side='right', fill='y')
        xs.pack(side='bottom', fill='x')
        if not bad:
            text.insert('end', self.t('audit_no_incomplete') + '\n')
        for result in results:
            text.insert('end', f"{result['id']}  {result['path']}\n")
            for issue in result.get('issues', []):
                text.insert('end', f'    • {issue}\n')
        text.configure(state='disabled')
        buttons = ttk.Frame(body)
        buttons.pack(side='bottom', fill='x', pady=(8, 0))
        ttk.Button(buttons, text=self.t('help_close'), command=win.destroy).pack(side='right')
        if bad:
            def move_incomplete():
                if not messagebox.askyesno(APP_NAME, self.t('audit_confirm', n=len(bad)), parent=win):
                    return
                move_btn.configure(state='disabled')
                self.begin_activity('face_audit_move', 'working')

                def move_work():
                    from faceforge.setupcheck import quarantine_incomplete
                    moved, errors, backups = quarantine_incomplete(bad)
                    self.q.put(('face_audit_moved', moved, errors, backups))
                threading.Thread(target=move_work, daemon=True).start()

            move_btn = ttk.Button(buttons, text=self.t('audit_move'), command=move_incomplete)
            move_btn.pack(side='left')

    def switch_lang(self, code):
        if self.run_started is not None or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        self.read_form()
        self.cfg['lang'] = code if code in dict(LANGS) else 'en'
        json.dump(self.cfg, open(SETTINGS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        self.build_ui()

    def pick_player_bin(self):
        p = filedialog.askopenfilename(filetypes=[('Player.bin', '*.bin'), ('*', '*')])
        if p:
            self.pb_var.set(p)

    def pick_face_folder(self):
        path = filedialog.askdirectory(title=self.t('faces'))
        if not path:
            return
        current = [line.strip() for line in self.faces_box.get('1.0', 'end').splitlines() if line.strip()]
        normalized = os.path.normpath(path)
        if not any(os.path.normcase(os.path.normpath(x)) == os.path.normcase(normalized) for x in current):
            current.append(normalized)
        self.faces_box.delete('1.0', 'end')
        self.faces_box.insert('1.0', '\n'.join(current))
        self.asset_browser.detect_packs()

    def _pick_dir(self, var):
        p = filedialog.askdirectory()
        if p:
            var.set(os.path.normpath(p))

    def load_players(self):
        p = self.cfg['player_bin']
        try:
            self.players = read_player_bin(p)
            self.log(self.t('players_loaded', n=len(self.players), f=p))
        except FileNotFoundError:
            self.players = {}
            self.log(self.t('players_missing'))
        except (OSError, ValueError) as ex:
            self.players = {}
            self.log(self.t('players_missing') + f'  ({type(ex).__name__})')

    # ------------------------------------------------------------ photo list
    def add_row(self, photo, pid='', name='', status=None, check=None):
        if any(r.get('source_photo', r['photo']) == photo or photo in r.get('sides', []) for r in self.rows.values()):
            return
        owner = self.side_owner(photo)
        if owner:
            self.attach_side(owner, photo)
            return
        if not pid or not name:
            fname, fid = from_filename(photo)
            pid = pid or fid
            if pid.isdigit() and int(pid) in self.players:
                name = name or self.players[int(pid)]
            elif fname and not pid:
                hits = search(self.players, fname, 2)
                if len(hits) == 1:
                    pid, name = str(hits[0][0]), hits[0][1]
            name = name or fname
        status = status or (self.t('ready') if pid else self.t('no_id'))
        stripe = 'row_even' if len(self.rows) % 2 == 0 else 'row_odd'
        item = self.tree.insert('', 'end', values=(os.path.basename(photo), pid, name, '', status), tags=(stripe,))
        self.rows[item] = {'source_photo': photo, 'photo': photo, 'id': pid, 'name': name, 'status': status, 'check': check}
        if check:
            self.set_row(item)
        else:
            self.begin_activity('photo_check:' + item, 'task_photo_check')
            self.check_q.put(item)
            self.set_row(item)

    SIDE_WORDS = ('seite', 'seitlich', 'side', 'profil', 'profile', 'links', 'rechts', 'left', 'right')

    @staticmethod
    def _name_words(path):
        import re
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        return [w for w in re.split(r'[^a-z0-9äöüß]+', stem) if w and not w.isdigit()]

    def side_owner(self, photo):
        """A row whose photo has the same name words as this file without its
        side word ('atik seite.jpg' -> 'baris atik.png'), or None."""
        words = self._name_words(photo)
        if not any(w in self.SIDE_WORDS for w in words):
            return None
        rest = {w for w in words if w not in self.SIDE_WORDS}
        if not rest:
            return None
        hits = [it for it, r in self.rows.items() if rest <= set(self._name_words(r['photo']))]
        return hits[0] if len(hits) == 1 else None

    def attach_side(self, item, photo):
        r = self.rows[item]
        if photo not in r.setdefault('sides', []):
            r['sides'].append(photo)
        self.log(self.t('side_added', f=os.path.basename(photo), p=os.path.basename(r['photo'])))
        self.set_row(item)

    def pre_render(self, no_hair=False):
        if not self.cfg.get('render_result'):
            return
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        self.read_form()
        row = self.rows[sel[0]]
        suffix = '_vorab_ohne_haare.png' if no_hair else '_vorab.png'
        out = os.path.join(self.cfg['out'], '_previews', f"{row['id'] or 'player'}{suffix}")
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'prerender.py'),
               '--photo', row['photo'], '--base', self.cfg['base'], '--out', out]
        for side in row.get('sides', []):
            cmd += ['--side', side]
        if no_hair:
            cmd.append('--no-hair')
        if self.cfg['use_flame']:
            cmd.append('--flame')
        if self.cfg['geometry_light']:
            cmd.append('--geometry-light')
        env = self.task_environment(self.cfg)
        self.begin_activity('pre_render', 'task_prerender')
        def work():
            try:
                p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True, encoding='utf-8',
                                   errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                if p.returncode:
                    raise RuntimeError((p.stderr or p.stdout)[-1200:])
                self.root.after(0, lambda: (self.end_activity('pre_render'), os.startfile(out)))
            except Exception as e:
                error = str(e)
                self.root.after(0, lambda: (self.end_activity('pre_render'),
                                            messagebox.showerror(APP_NAME, error)))
        threading.Thread(target=work, daemon=True).start()
    def optimize_image(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        item = sel[0]
        row = self.rows[item]
        src = row['photo']

        def save_copy(image):
            from faceforge.imageprep import save_enhanced_image
            folder = os.path.join(self.cfg['out'], '_optimized')
            stem = os.path.splitext(os.path.basename(src))[0] + '_optimized'
            dest = os.path.join(folder, stem + '.png')
            suffix = 2
            while os.path.exists(dest):
                dest = os.path.join(folder, f'{stem}_{suffix}.png')
                suffix += 1
            return save_enhanced_image(image, dest)

        def done(path):
            self.add_row(path, row.get('id', ''), row.get('name', ''))
            for new_item, new_row in self.rows.items():
                if new_row['photo'] == path:
                    self.tree.selection_set(new_item)
                    self.log('Enhanced copy added; original kept: ' + path)
                    break

        from faceforge.photo_enhance_ui import PhotoEnhanceDialog
        PhotoEnhanceDialog(self, src, save_copy, done)

    def add_side(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('side_pick'))
            return
        for p in filedialog.askopenfilenames(filetypes=[('Fotos / photos', ' '.join('*' + e for e in PHOTO_TYPES)),
                                                         ('*', '*')]):
            self.attach_side(sel[0], os.path.normpath(p))

    def open_photo_sources(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        row = self.rows[sel[0]]
        name = (row.get('name') or '').strip()
        if not name:
            name = os.path.splitext(os.path.basename(row.get('photo', '')))[0]
        from urllib.parse import quote_plus
        q = quote_plus(name)
        sources = (
            ('source_transfermarkt', f'https://www.transfermarkt.com/schnellsuche/ergebnis/schnellsuche?query={q}'),
            ('source_sofascore', f'https://www.sofascore.com/search?q={q}'),
            ('source_fotmob', f'https://www.fotmob.com/search?q={q}'),
            ('source_sortitoutsi', f'https://www.google.com/search?q={quote_plus("site:sortitoutsi.net " + name)}'),
            ('source_footyrenders', f'https://www.google.com/search?q={quote_plus("site:footyrenders.com " + name)}'),
        )
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t('source_title', name=name))
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        dlg.resizable(False, False)
        body = ttk.Frame(dlg, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('source_note'), wraplength=430, justify='left').pack(anchor='w', pady=(0, 10))
        for key, url in sources:
            ttk.Button(body, text=self.t(key), command=lambda u=url: webbrowser.open(u)).pack(fill='x', pady=2)

    def set_row(self, item, **kw):
        r = self.rows[item]
        r.update(kw)
        if r.get('project') and kw.keys() & {'name', 'id', 'photo', 'source_photo', 'sides'}:
            self.projects.mark()
        c = r.get('check')
        side_txt = self.t('sides_n', n=len(r['sides'])) if r.get('sides') else ''
        self.tree.item(item, values=(os.path.basename(r['photo']) + side_txt, r['id'], r['name'],
                                     self.t('q_' + c[0]) if c else self.t('q_wait'), r['status']),
                       tags=(('row_even' if self.tree.index(item) % 2 == 0 else 'row_odd'), c[0]) if c else
                       (('row_even' if self.tree.index(item) % 2 == 0 else 'row_odd'),))

    def add_files(self):
        if self.projects.active and not self.projects.state.get('photo'):
            self.projects.add_photo()
            return
        files = filedialog.askopenfilenames(filetypes=[('Fotos / photos', ' '.join('*' + e for e in PHOTO_TYPES)),
                                                        ('*', '*')])
        for p in sorted(files, key=lambda p: any(w in self.SIDE_WORDS for w in self._name_words(p))):
            self.add_row(os.path.normpath(p))

    def batch(self):
        """Pick a folder, add supported photos and build them with detected or generated IDs."""
        before = set(self.rows)
        d = self.add_folder()
        if not d:
            return
        new = [i for i in self.tree.get_children() if i not in before]
        if not new:
            messagebox.showinfo(APP_NAME, self.t('batch_none'))
            return
        self.log(self.t('batch_log', n=len(new), d=d))
        club = simpledialog.askstring(APP_NAME, 'Club / Verein name for folder and squad overview:', parent=self.root)
        if not club or not club.strip():
            return
        self.tree.selection_set(new)
        def build_when_ready():
            if any('photo_check:' + item in self.timed_tasks for item in new):
                self.root.after(150, build_when_ready)
            elif all(item in self.rows for item in new):
                self.tree.selection_set(new)
                self.start(True, club_name=club.strip())
        build_when_ready()

    def add_folder(self):
        d = filedialog.askdirectory()
        if d:
            for fn in sorted(os.listdir(d), key=lambda fn: (any(w in self.SIDE_WORDS for w in self._name_words(fn)), fn)):
                if fn.lower().endswith(PHOTO_TYPES):
                    self.add_row(os.path.normpath(os.path.join(d, fn)))
        return d

    def remove_sel(self):
        for item in self.tree.selection():
            self.end_activity('photo_check:' + item)
            self.tree.delete(item)
            self.rows.pop(item, None)

    def clear(self):
        for item in list(self.rows):
            self.end_activity('photo_check:' + item)
            self.tree.delete(item)
        self.rows.clear()

    def edit_row(self):
        sel = self.tree.selection()
        if sel:
            self.find_player(sel[0])

    def find_player(self, item=None):
        item = item or (self.tree.selection() or [None])[0]
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t('search_title'))
        dlg.geometry('460x420')
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        ttk.Label(dlg, text=self.t('search_hint')).pack(anchor='w', padx=8, pady=(8, 2))
        q = tk.StringVar(value=self.rows[item]['name'] if item else '')
        e = ttk.Entry(dlg, textvariable=q)
        e.pack(fill='x', padx=8)
        lb = tk.Listbox(dlg, bg=C_FIELD, fg=C_TEXT, selectbackground=C_ACCENT, relief='flat',
                        highlightthickness=1, highlightbackground=C_LINE, font=('Consolas', 10))
        lb.pack(fill='both', expand=True, padx=8, pady=6)
        hits = []

        def refresh(*_):
            hits[:] = search(self.players, q.get(), 200)
            if q.get().strip().isdigit() and not hits:
                hits.append((int(q.get().strip()), ''))
            lb.delete(0, 'end')
            for pid, name in hits:
                lb.insert('end', f'{pid:>8}   {name}')

        def take(*_):
            cur = lb.curselection()
            if not cur or item is None:
                dlg.destroy()
                return
            pid, name = hits[cur[0]]
            self.set_row(item, id=str(pid), name=name or self.rows[item]['name'], status=self.t('ready'))
            dlg.destroy()
        q.trace_add('write', refresh)
        lb.bind('<Double-1>', take)
        e.bind('<Return>', lambda ev: (lb.selection_set(0), take()) if hits else None)
        ttk.Button(dlg, text=self.t('take'), command=take).pack(pady=(0, 8))
        refresh()
        e.focus_set()

    # ------------------------------------------------------------ preview
    def show_preview(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.show_check(sel[0])
        r = self.rows[sel[0]]
        p = os.path.join(r.get('out', self.cfg['out']), f"{r['id']}_vorschau.png")
        src = p if r['id'] and os.path.exists(p) else r['photo']
        try:
            from PIL import Image, ImageTk
            im = Image.open(src).convert('RGB')
            mode = self.pv_mode.get()
            if src == p and mode == 'photo':     # base | front | side | photo
                im = im.crop((1536, 0, im.width, 512))
            elif src == p and mode == 'cmp':     # photo next to the front view
                ph_, fr = im.crop((1536, 0, im.width, 512)), im.crop((512, 0, 1024, 512))
                im = Image.new('RGB', (ph_.width + 512, 512), (128, 128, 128))
                im.paste(ph_, (0, 0)); im.paste(fr, (ph_.width, 0))
            elif src == p:
                im = im.crop((512, 0, 1536, 512))
            w = max(200, self.prev.winfo_width() - 10)
            im.thumbnail((w, 600))
            self._img = ImageTk.PhotoImage(im)
            self.prev.configure(image=self._img, text='')
        except Exception:                      # noqa: BLE001 (preview is optional)
            self.prev.configure(image='', text=self.t('no_preview'))

    def light_test(self):
        if not self.cfg.get('render_result'):
            return
        """Front view of the built face with a floodlight turned by the slider."""
        sel = self.tree.selection()
        if not sel:
            return
        r = self.rows[sel[0]]
        d = os.path.join(r.get('out', self.cfg['out']), r['id'])
        if not (r['id'] and os.path.isdir(d)):
            return
        ang = float(self.pv_light.get())
        self.prev.configure(text=self.t('pv_wait'))
        w = max(200, self.prev.winfo_width() - 10)
        self.begin_activity('light_test', 'task_light')

        def work():
            import math
            from PIL import Image
            from faceforge.head import Head
            try:
                a = math.radians(ang)
                img = Head(d).render(512, hair_layers=8, light_dir=(math.sin(a), 0.35, math.cos(a)))['image']
                im = Image.fromarray(img)
                im.thumbnail((w, 600))
            except Exception:                  # noqa: BLE001 (preview is optional)
                self.q.put(('call', lambda: self.end_activity('light_test')))
                return

            def show():
                from PIL import ImageTk
                self._img = ImageTk.PhotoImage(im)
                self.prev.configure(image=self._img, text='')
                self.end_activity('light_test')
            self.q.put(('call', show))
        threading.Thread(target=work, daemon=True).start()

    # ------------------------------------------------------------ photo check
    def check_worker(self):
        """Grades photos in the background (face detection takes a moment)."""
        from faceforge.photocheck import check, load_rgb
        while True:
            item = self.check_q.get()
            r = self.rows.get(item)
            if r is None:
                continue
            try:
                from PIL import Image
                from faceforge.photocheck import open_source_image
                source = r['photo']
                with open_source_image(source) as image:
                    mini = source.lower().endswith('.dds') or max(image.size) <= 320
                if mini:
                    from faceforge.imageprep import enhance_photo
                    import hashlib
                    key = hashlib.sha256(os.fsencode(source) + str(os.stat(source).st_mtime_ns).encode()).hexdigest()
                    source = enhance_photo(source, os.path.join(HERE, 'cache', 'enhanced', key + '.png'), self.cfg.get('performance'))
                grade, reasons, _ = check(load_rgb(source), mini=mini)
                self.q.put(('enhanced_photo', item, source))
            except Exception as ex:            # noqa: BLE001 (unreadable file)
                grade, reasons = 'bad', [('no_face', {})]
                self.q.put(('log', f"{os.path.basename(r['photo'])}: {ex}"))
            self.q.put(('check', item, (grade, reasons)))

    def show_check(self, item):
        from faceforge.photocheck import describe
        c = self.rows.get(item, {}).get('check')
        if not c:
            self.check_lbl.configure(text=self.t('q_wait'), foreground=C_DIM)
            return
        colour = self.grade_colors[c[0]]
        txt = describe(c[1], self.cfg['lang']) or self.t('q_all_good')
        self.check_lbl.configure(text=f"{self.t('q_' + c[0])}: {txt}", foreground=colour)

    # ------------------------------------------------------------ jingle
    def play_jingle(self, force=False):
        if not (self.cfg.get('sound', True) or force):
            return
        f = self.cfg.get('sound_file') or os.path.join(HERE, 'assets', 'jingle.wav')
        try:
            import winsound
            winsound.PlaySound(f, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:                      # noqa: BLE001 (no sound device)
            self.root.bell()

    def open_out(self):
        selected = self.selected_outputs()
        d = selected[0]['out'] if selected else self.cfg['out']
        os.makedirs(d, exist_ok=True)
        os.startfile(d)

    def guess_sider(self):
        """Sider folder from the face folders (…\\<sider>\\livecpk\\…) if it has a sider.ini."""
        for f in self.cfg.get('faces', []):
            low = f.lower()
            if '\\livecpk\\' in low:
                d = f[:low.index('\\livecpk\\')]
                if os.path.exists(os.path.join(d, 'sider.ini')):
                    return d
        return ''

    def selected_outputs(self):
        self.read_form()
        sidebar = getattr(self, 'sidebar', None)
        page = sidebar.current() if sidebar else 'editor'
        if page in ('export', 'workspace'):
            faces = (self.export_page if page == 'export' else self.workspace_page).faces
            return [dict(row) for row in faces.selected()]
        return [dict(self.rows[item], out=self.rows[item].get('out', self.cfg['out']))
                for item in self.tree.selection() if self.rows[item]['id'].isdigit()]

    def record_history(self, kind, target, ok=True):
        from faceforge.pages import add_history
        add_history(self.history_file, kind, target, ok)
        page = getattr(self, 'export_page', None)
        if page and page.history.winfo_exists():
            page.refresh_history()

    def export_selected(self, as_zip=False):
        from faceforge.delivery import export_player, export_zip
        rows = self.selected_outputs()
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        target = (filedialog.asksaveasfilename(defaultextension='.zip', filetypes=[('ZIP', '*.zip')],
                                               initialfile='FaceForge-Faces.zip') if as_zip
                  else filedialog.askdirectory(title=self.t('save')))
        if not target:
            return
        replace = False
        if not as_zip:
            replace = messagebox.askyesno(APP_NAME, self.t('export_replace'), parent=self.root)
        cfg = dict(self.cfg)
        self.begin_activity('manual_export', 'working')

        def finish(error=None):
            self.end_activity('manual_export')
            self.record_history('export_zip' if as_zip else 'export_selected', target, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                for row in rows:
                    self.projects.record_export(row, target, 'zip' if as_zip else 'pes')
                self.log(self.t('exported', p=target))
                messagebox.showinfo(APP_NAME, self.t('exported', p=target), parent=self.root)

        def work():
            try:
                if as_zip:
                    export_zip(rows, target, 'A')
                else:
                    for row in rows:
                        export_player(row['out'], target, row['id'], row.get('name', ''),
                                      cfg.get('layout', 'C'), replace=replace)
            except Exception as ex:
                self.q.put(('call', lambda error=str(ex): finish(error)))
            else:
                self.q.put(('call', finish))
        threading.Thread(target=work, daemon=True).start()

    def export_blender(self):
        from faceforge.blender_export import export_blender_zip
        rows = self.selected_outputs()
        if self.worker and self.worker.is_alive():
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        if not rows:
            messagebox.showinfo(APP_NAME, self.t('edit_hint'))
            return
        messagebox.showinfo(APP_NAME, self.t('blender_requirements'), parent=self.root)
        row = rows[0]
        target = filedialog.asksaveasfilename(defaultextension='.zip', initialfile=f"{row['id']}-Blender.zip",
                                             filetypes=[('ZIP', '*.zip')])
        if not target:
            return
        self.begin_activity('blender_export', 'working')
        def finish(error=None):
            self.end_activity('blender_export')
            self.record_history('blender_export', target, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                messagebox.showinfo(APP_NAME, self.t('exported', p=target), parent=self.root)
        def work():
            try:
                export_blender_zip(os.path.join(row['out'], row['id']), target,
                                   instructions=self.t('blender_requirements'))
            except Exception as ex:
                self.q.put(('call', lambda error=str(ex): finish(error)))
            else:
                self.q.put(('call', finish))
        threading.Thread(target=work, daemon=True).start()

    def import_blender(self):
        from faceforge.blender_export import import_blender_copy
        player = filedialog.askdirectory(parent=self.root, title='Blender · FPK')
        if not player:
            return
        destination = filedialog.askdirectory(parent=self.root, title=self.t('save'))
        if not destination:
            return
        self.begin_activity('blender_import', 'working')
        def finish(result=None, error=None):
            self.end_activity('blender_import')
            self.record_history('Blender \u2192 PES', result or destination, not error)
            if error:
                messagebox.showerror(APP_NAME, error, parent=self.root)
            else:
                messagebox.showinfo(APP_NAME, self.t('exported', p=result), parent=self.root)
        def work():
            try:
                result = import_blender_copy(player, destination)
            except Exception as error:
                self.q.put(('call', lambda error=str(error): finish(error=error)))
            else:
                self.q.put(('call', lambda: finish(result)))
        threading.Thread(target=work, daemon=True).start()

    def export_face(self, r, cfg):
        from faceforge.delivery import export_player
        if cfg.get('export_dir'):
            return str(export_player(cfg['out'], cfg['export_dir'], r['id'], r.get('name', ''),
                                     cfg.get('layout', 'C'), replace=True))

    def install_sider(self):
        """Only on this click: copy the selected finished faces into
        <sider>\\livecpk\\FaceForge\\Asset\\model\\character\\face\\real\\<ID>, backing up
        existing folders, and offer to add the cpk.root line to sider.ini."""
        import datetime
        self.read_form()
        sel = self.selected_outputs()
        if not sel:
            messagebox.showinfo(APP_NAME, self.t('install_pick'))
            return
        sd = self.cfg.get('sider_dir') or self.guess_sider()
        if not sd or not os.path.exists(os.path.join(sd, 'sider.ini')):
            sd = filedialog.askdirectory(title=self.t('sider_dir'))
            if not sd or not os.path.exists(os.path.join(sd, 'sider.ini')):
                messagebox.showwarning(APP_NAME, self.t('install_nosider'))
                return
            self.cfg['sider_dir'] = os.path.normpath(sd)
            self.sider_var.set(self.cfg['sider_dir'])
        real = os.path.join(sd, 'livecpk', 'FaceForge', 'Asset', 'model', 'character', 'face', 'real')
        if not messagebox.askyesno(APP_NAME, self.t('install_ask', n=len(sel), p=real)):
            return
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        ok = bak = skip = 0
        for row in sel:
            pid = row['id']
            src = os.path.join(row['out'], pid)
            if not os.path.isdir(os.path.join(src, '#Win')):
                skip += 1
                continue
            dst = os.path.join(real, pid)
            if os.path.isdir(dst):
                b = os.path.join(sd, 'livecpk', '_FaceForge_Sicherung', stamp, pid)
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.move(dst, b)
                bak += 1
            shutil.copytree(src, dst)
            ok += 1
        ini = os.path.join(sd, 'sider.ini')
        line = 'cpk.root = ".\\livecpk\\FaceForge"'
        txt = open(ini, encoding='utf-8', errors='replace').read()
        active = [l.strip() for l in txt.splitlines() if not l.strip().startswith(('#', ';'))]
        if not any(l.replace(' ', '').lower().rstrip('\\"').endswith('livecpk\\faceforge') for l in active
                   if l.replace(' ', '').lower().startswith('cpk.root=')):
            if messagebox.askyesno(APP_NAME, self.t('install_ini', line=line)):
                shutil.copy2(ini, ini + f'.vor-FaceForge-{stamp}.bak')
                # first in the list: sider uses the first root that has a file
                lines = txt.splitlines()
                k = next((j for j, l in enumerate(lines) if l.strip().startswith('cpk.root')), len(lines))
                lines.insert(k, line)
                open(ini, 'w', encoding='utf-8', newline='\r\n').write('\n'.join(lines) + '\n')
        self.record_history('install', real, ok > 0)
        self.log(self.t('install_done', ok=ok, bak=bak, skip=skip, p=real))
        messagebox.showinfo(APP_NAME, self.t('install_done', ok=ok, bak=bak, skip=skip, p=real))

    # ------------------------------------------------------------ building
    def next_custom_id(self):
        """Choose an unused six-digit face ID when a source photo has no player ID."""
        used = {str(pid) for pid in self.players}
        used.update(str(r.get('id', '')) for r in self.rows.values())
        out = self.cfg.get('out', '')
        if os.path.isdir(out):
            used.update(n for n in os.listdir(out)
                        if n.isdigit() and os.path.isdir(os.path.join(out, n)))
        # Keep IDs from inactive libraries reserved as well.
        from faceforge.face_packs import available_roots
        from faceforge.asset_catalog import read_dict
        from pathlib import Path
        inventory = read_dict(Path(HERE) / 'Data' / 'face-packs.json')
        for root in available_roots(self.cfg.get('faces', []), inventory):
            if not os.path.isdir(root):
                continue
            try:
                used.update(e.name for e in os.scandir(root) if e.is_dir() and e.name.isdigit())
            except OSError:
                continue
        for number in range(900000, 1000000):
            if str(number) not in used:
                return str(number)
        raise RuntimeError('No free custom face IDs remain in 900000–999999.')

    def start(self, only_selected, club_name=None):
        if self.projects.busy or (self.worker and self.worker.is_alive()):
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        self.persist_options()
        items = list(self.tree.selection()) if only_selected else list(self.tree.get_children())
        if not items:
            messagebox.showinfo(APP_NAME, self.t('nothing'))
            return
        if not self.active_face_roots(self.cfg) and any(not os.path.isdir(self.projects.options_for(
                self.rows[item], self.cfg).get('base', '')) for item in items):
            messagebox.showinfo(APP_NAME, self.t('no_faces'))
            return
        if any('photo_check:' + item in self.timed_tasks for item in items):
            messagebox.showinfo(APP_NAME, self.t('q_wait'))
            return
        try:
            for item in items:
                row = self.rows[item]
                if not str(row.get('id', '')).isdigit():
                    row['id'] = self.next_custom_id()
                    row['status'] = self.t('ready')
                    self.set_row(item)
                    self.log(self.t('custom_id_log', id=row['id']))
        except RuntimeError as ex:
            messagebox.showerror(APP_NAME, str(ex))
            return
        todo = [i for i in items if self.rows[i]['id'].isdigit()]
        if len(todo) < len(items):
            self.log(self.t('missing_ids', n=len(items) - len(todo)))
        for i in todo:
            self.set_row(i, status=self.t('waiting'))
        self.progress.stop()
        self.progress.configure(mode='determinate', value=0)
        self._progress_spinning = False
        self.stop_flag.clear()
        cfg = dict(self.cfg)
        done_cb = None
        if club_name:
            safe = ''.join(c for c in club_name if c.isalnum() or c in ' _-.').strip().strip('.')
            if not safe:
                messagebox.showerror(APP_NAME, 'Please enter a valid club name.')
                return
            cfg['out'] = os.path.join(cfg['out'], safe)
            if cfg['render_result']:
                done_cb = lambda: self.make_squad_overview(cfg['out'], todo)
        jobs = [(i, self.build_cmd(self.rows[i], self.projects.options_for(self.rows[i], cfg))) for i in todo]
        self.run_started = time.monotonic()
        self.worker = threading.Thread(target=self.run_jobs, args=(jobs, cfg), kwargs={'done_cb': done_cb}, daemon=True)
        self.worker.start()

    def make_squad_overview(self, out_dir, items):
        """Create a labelled contact sheet from successful player previews."""
        from PIL import Image, ImageDraw, ImageFont
        cards = []
        for item in items:
            row = self.rows.get(item, {})
            pid = row.get('id', '')
            preview = os.path.join(out_dir, f'{pid}_vorschau.png')
            if not os.path.isfile(preview):
                continue
            try:
                im = Image.open(preview).convert('RGB')
                # photo2face preview strip: base, generated front, side, source
                face = im.crop((512, 0, 1024, 512)).resize((256, 256), Image.Resampling.LANCZOS)
                cards.append((face, f"{row.get('name') or pid}  |  {pid}"))
            except Exception:
                continue
        if not cards:
            self.log('Squad overview skipped: no generated player previews found.')
            return
        cols, cw, ch = 4, 280, 300
        rows = (len(cards) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cw, rows * ch), (18, 30, 52))
        draw = ImageDraw.Draw(sheet)
        for n, (face, label) in enumerate(cards):
            x, y = (n % cols) * cw, (n // cols) * ch
            sheet.paste(face, (x + 12, y + 8))
            draw.text((x + 12, y + 270), label[:38], fill=(240, 245, 255))
        path = os.path.join(out_dir, 'squad_overview.png')
        sheet.save(path)
        self.log(f'Squad overview saved: {path}')
    def python(self):
        py = os.path.join(HERE, '.venv', 'Scripts', 'python.exe')
        return py if os.path.exists(py) else sys.executable.replace('pythonw.exe', 'python.exe')

    def build_cmd(self, r, cfg):
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'photo2face.py'), '--photo', r['photo'],
               '--base', cfg['base'], '--id', r['id'], '--out', cfg['out'], '--name', r.get('name') or '',
               '--hair-previews', str(cfg.get('hair_previews', 24)), '--scalp-mode', cfg.get('scalp_mode', 'auto')]
        for sp in r.get('sides', []):
            cmd += ['--side', sp]
        if cfg['hair']:
            cmd += ['--hair', cfg['hair']]
        if not cfg['recolour']:
            cmd.append('--keep-hair-colour')
        elif cfg.get('hair_colour'):
            cmd += ['--hair-colour', cfg['hair_colour']]
        if cfg.get('beard_colour'):
            cmd += ['--beard-colour', cfg['beard_colour']]
        if cfg.get('donor_beard', 'auto') != 'auto':
            cmd += ['--donor-beard', cfg['donor_beard']]
        if not cfg['reshape']:
            cmd.append('--no-reshape')
        elif cfg.get('use_flame'):
            cmd.append('--flame')
        if cfg.get('geometry_light'):
            cmd.append('--geometry-light')
        if cfg.get('render_result'):
            cmd.append('--render-result')
        if cfg.get('render_hair'):
            cmd.append('--render-hair')
        if not cfg.get('miniface', True):
            cmd.append('--no-miniface')
        return cmd, f"--- {r['id']} {r['name']} ({os.path.basename(r['photo'])})"

    # ------------------------------------------------------------ touch-up
    def touch_up(self):
        self.asset_browser.detect_packs('editor')
        sel = self.tree.selection()
        if not sel:
            return
        self.read_form()
        item = sel[0]
        r = self.rows[item]
        manager = getattr(self, 'projects', None)
        project = manager if manager and item == manager.item else None
        if project and project.busy:
            messagebox.showinfo(APP_NAME, self.t('busy'))
            return
        stored_draft = (project.state.get('draft') or {}) if project else {}
        previous_editor = getattr(self, '_face_editor', None)
        if previous_editor is not None and previous_editor.winfo_exists():
            previous_editor.lift()
            return
        from faceforge.editor import COLOUR_CONTROLS, SHAPE_CONTROLS, History, ProfileStore
        from faceforge.editor_preview import EditorPreview
        from tools.touchup import PreviewRenderer

        player_out = r.get('out', self.cfg['out'])
        info_p = os.path.join(player_out, f"{r['id']}_info.json")
        if not r['id'] or not os.path.exists(info_p):
            messagebox.showinfo(APP_NAME, self.t('touch_none'))
            return
        try:
            with open(info_p, encoding='utf-8') as stream:
                info = json.load(stream)
            if not isinstance(info, dict):
                raise ValueError('face metadata')
        except (OSError, ValueError) as error:
            self.log(str(error))
            messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=self.root)
            return
        dlg = self._face_editor = tk.Toplevel(self.root)
        dlg.title(self.t('touch_title', id=r['id'], name=r['name']))
        from faceforge.ui_style import apply_window_size
        W, H = apply_window_size(dlg, self.cfg.get('editor_size', 'auto'), center=True)
        dlg.transient(self.root)
        dlg.configure(bg=C_BG)
        # right column first (so it is never squeezed out) and scrollable
        wrap = ttk.Frame(dlg)
        wrap.pack(side='right', fill='y')
        scv = tk.Canvas(wrap, bg=C_BG, highlightthickness=0, width=300)
        ssb = ttk.Scrollbar(wrap, orient='vertical', command=scv.yview)
        scv.configure(yscrollcommand=ssb.set)
        scv.pack(side='left', fill='y')
        side = ttk.Frame(scv, padding=6)
        scv.create_window(0, 0, window=side, anchor='nw')
        ttk.Label(side, text=self.t('ui_sub_editor'), style='Hint.TLabel', wraplength=290,
                  justify='left').pack(fill='x', pady=(0, 8))
        def fit_tools(_event=None):
            if not side.winfo_exists():
                return
            scv.configure(scrollregion=scv.bbox('all'), width=side.winfo_reqwidth())
            if side.winfo_reqheight() > scv.winfo_height() + 2:
                if not ssb.winfo_manager():
                    ssb.pack(side='right', fill='y')
            elif ssb.winfo_manager():
                ssb.pack_forget()
                scv.yview_moveto(0)
        side.bind('<Configure>', fit_tools)
        scv.bind('<Configure>', fit_tools)
        dlg.bind('<MouseWheel>', lambda e: scv.yview_scroll(int(-e.delta / 120), 'units'))
        left = ttk.Frame(dlg)
        left.pack(side='left', fill='both', expand=True, padx=6, pady=6)
        preview = EditorPreview(left, self.t, C_PANEL, C_GLOW)
        preview.pack(fill='both', expand=True)
        preview_status = ttk.Label(left, style='Hint.TLabel')
        preview_status.pack(anchor='w')
        editor_workspace = [None]
        def update_workspace(values, strokes):
            workspace = editor_workspace[0]
            if workspace is None or workspace.closed:
                return
            folder = os.path.join(player_out, r['id'])
            if os.path.normcase(os.path.abspath(workspace.folder)) != os.path.normcase(os.path.abspath(folder)):
                return
            retouch = retouch_data(strokes)
            def draft():
                from faceforge.model_viewer import Scene
                from tools.touchup import adjusted_head, preview_textures
                head = adjusted_head(player_out, r['id'], values)
                original = os.path.join(player_out, '_original', r['id'])
                return Scene(folder, head=head, texture_overrides=preview_textures(original, values, retouch))
            workspace.set_draft(draft)

        def open_workspace():
            from faceforge.workspace import Workspace
            workspace = editor_workspace[0]
            if workspace is None or workspace.closed:
                editor_workspace[0] = Workspace(dlg, self.t, os.path.join(player_out, r['id']))
            else:
                workspace.set_folder(os.path.join(player_out, r['id']))
                workspace.win.lift()
            update_workspace(slider_values(), editing['retouch'])
        ttk.Button(left, text='3D · ' + self.t('preview'), command=open_workspace).pack(anchor='w')
        ttk.Label(left, text=self.t('tp_more'), style='Hint.TLabel', wraplength=420).pack(anchor='w')

        gallery_visible = tk.BooleanVar(value=H >= 760)
        tiles_box = ttk.LabelFrame(left, padding=4)

        def toggle_gallery():
            if gallery_visible.get():
                tiles_box.pack(fill='x', pady=(3, 0))
            else:
                tiles_box.pack_forget()

        ttk.Checkbutton(left, text=self.t('hair_preview_gallery'), variable=gallery_visible,
                        command=toggle_gallery).pack(anchor='w')
        toggle_gallery()
        tiles_canvas = tk.Canvas(tiles_box, height=min(188, max(90, H // 4)), bg=C_BG, highlightthickness=0)
        tiles_scroll = ttk.Scrollbar(tiles_box, orient='vertical', command=tiles_canvas.yview)
        tiles_hscroll = ttk.Scrollbar(tiles_box, orient='horizontal', command=tiles_canvas.xview)
        tiles_canvas.configure(yscrollcommand=tiles_scroll.set, xscrollcommand=tiles_hscroll.set)
        tiles_scroll.pack(side='right', fill='y')
        tiles_hscroll.pack(side='bottom', fill='x')
        tiles_canvas.pack(side='left', fill='both', expand=True)
        tiles_inner = ttk.Frame(tiles_canvas)
        tiles_canvas.create_window((0, 0), window=tiles_inner, anchor='nw')
        tiles_inner.bind('<Configure>', lambda e: tiles_canvas.configure(scrollregion=tiles_canvas.bbox('all')))
        box = ttk.LabelFrame(side, text=self.t('colours'), padding=6)
        box.pack(fill='x')
        adj = stored_draft.get('values', info.get('adjust') or {})
        vars_ = {}
        scales = []

        def add_controls(frame, controls):
            for key, low, high in controls:
                ttk.Label(frame, text=self.t(key)).pack(anchor='w')
                value = tk.DoubleVar(value=adj.get(key, 0))
                row = ttk.Frame(frame)
                row.pack(fill='x')
                scale = ttk.Scale(row, from_=low, to=high, variable=value, length=220)
                scale.pack(side='left')
                display = tk.StringVar(value=str(round(value.get())))
                ttk.Label(row, textvariable=display, width=5).pack(side='left')
                value.trace_add('write', lambda *_args, v=value, d=display: d.set(str(round(v.get()))))
                vars_[key] = value
                scales.append(scale)

        add_controls(box, COLOUR_CONTROLS)
        sbox = ttk.LabelFrame(side, text=self.t('shape_box'), padding=6)
        add_controls(sbox, SHAPE_CONTROLS)
        status = ttk.Label(side, text='', style='Status.TLabel')
        dlg_bar = self.dlg_bar = ttk.Progressbar(side, mode='determinate', maximum=1000, length=260,
                                       style='Glow.Horizontal.TProgressbar')

        def run(cmd, title, after=None, cleanup=None):
            if (project and project.busy) or (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                messagebox.showinfo(APP_NAME, self.t('busy'), parent=dlg)
                if cleanup:
                    cleanup()
                return
            live['revision'] += 1
            status.configure(text=self.t('working'))
            if 'touchup.py' in cmd[4]:                 # no steps: running light
                dlg_bar.configure(mode='indeterminate')
                dlg_bar.start(12)
            self.progress.stop()
            self.progress.configure(mode='determinate', value=0)
            self._progress_spinning = False
            self.stop_flag.clear()

            def finish():
                if cleanup:
                    cleanup()
                succeeded = self.rows.get(item, {}).get('status') == self.t('done')
                self.progress.stop()
                self.progress.configure(mode='determinate', value=1000 if succeeded else 0)
                self._progress_spinning = False
                if dlg.winfo_exists():
                    status.configure(text='')
                    dlg_bar.stop()
                    dlg_bar.configure(mode='determinate', value=1000 if succeeded else 0)
                    if succeeded and after:
                        after()
                    if succeeded and project:
                        capture_project_draft()
                        project.next_save = time.monotonic() + 1
                    dlg.after(100, refresh_live)
                self.show_preview()
                if getattr(self, 'run_started', None) is None:
                    self.status_lbl.configure(text=self.t('idle'))

            self.run_started = time.monotonic()
            self.worker = threading.Thread(target=self.run_jobs, args=([(item, (cmd, title))], dict(self.cfg, out=player_out)),
                                           kwargs={'done_cb': finish}, daemon=True)
            self.worker.start()

        live = {'timer': None, 'revision': 0, 'running': False, 'original': None,
                'frame': None, 'generation': 0, 'key': None,
                'renderer': PreviewRenderer(player_out, r['id'])}
        editing = {'gesture': False, 'loading': False, 'retouch': tuple(
            tuple(group) for group in stored_draft.get('retouch', (info.get('retouch') or (),
                                                                   info.get('hair_retouch') or ())))}

        warned = set()

        def retouch_data(strokes):
            return dict(zip(('retouch', 'hair_retouch'), strokes))

        def close_editor():
            capture_project_draft()
            if live['timer'] is not None:
                dlg.after_cancel(live['timer'])
            dlg.destroy()

        dlg.protocol('WM_DELETE_WINDOW', close_editor)

        def report(key, error):
            self.log(f"{self.t(key)} {error}")
            messagebox.showerror(APP_NAME, self.t(key), parent=dlg)

        def slider_values():
            return {key: round(var.get()) for key, var in vars_.items()}

        def snapshot():
            return tuple(slider_values().values()), editing['retouch']

        history = History(snapshot())

        def deserialize(snapshot):
            values, strokes = snapshot
            if type(strokes) is int:
                strokes = stored_draft['history_brushes'][strokes]
            return tuple(values), tuple(tuple(group) for group in strokes)

        if project:
            history.past = [deserialize(entry) for entry in stored_draft.get('undo', [])[-64:]]
            history.future = [deserialize(entry) for entry in stored_draft.get('redo', [])[-64:]]
            viewport_state = stored_draft.get('viewport', {})
            preview.zoom = viewport_state.get('zoom')
            preview.pan = tuple(viewport_state.get('pan', (0, 0)))
            preview.divider = viewport_state.get('divider', .5)
            preview.mode.set(viewport_state.get('mode', 'off'))

        def capture_project_draft():
            if project:
                brush_states = []

                def pack_history(stack):
                    entries = []
                    for values, strokes in stack:
                        if strokes not in brush_states:
                            brush_states.append(strokes)
                        entries.append((values, brush_states.index(strokes)))
                    return entries

                draft = dict(values=slider_values(), retouch=editing['retouch'], undo=pack_history(history.past),
                             redo=pack_history(history.future), history_brushes=brush_states,
                             viewport=dict(zoom=preview.zoom, pan=preview.pan,
                                           divider=preview.divider, mode=preview.mode.get()))
                if 'draft_selection' in rebuild_capture:
                    draft['build'] = rebuild_capture['draft_selection']()
                    draft['build_codes'] = True
                project.mark(draft)

        rebuild_capture = {}
        preview.changed = capture_project_draft

        def update_history_buttons():
            undo_button.state(['!disabled' if history.past else 'disabled'])
            redo_button.state(['!disabled' if history.future else 'disabled'])

        def record():
            history.record(snapshot())
            update_history_buttons()
            capture_project_draft()

        def restore(values, retouch=None, record_change=True):
            editing['loading'] = True
            try:
                for key, value in values.items():
                    vars_[key].set(value)
                if retouch is not None:
                    editing['retouch'] = retouch
            finally:
                editing['loading'] = False
            if record_change:
                record()
            refresh_live()

        def travel(operation):
            values, strokes = operation()
            restore(dict(zip(vars_, values)), strokes, record_change=False)
            update_history_buttons()
            capture_project_draft()
            return 'break'

        def refresh_live(*_):
            live['revision'] += 1
            if live['timer'] is not None:
                dlg.after_cancel(live['timer'])
            live['timer'] = dlg.after(160, render_live)

        def render_live():
            live['timer'] = None
            if live['running']:
                return
            if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                live['timer'] = dlg.after(180, render_live)
                return
            revision, generation = live['revision'], live['generation']
            values = slider_values()
            strokes = editing['retouch']
            key = (generation, tuple(values.values()), strokes)
            if live['key'] == key:
                return
            update_workspace(values, strokes)
            original, frame = live['original'], live['frame']
            renderer = live['renderer']
            live['running'] = True

            def finish(image, before, view_frame, error=None):
                live['running'] = False
                if not dlg.winfo_exists():
                    return
                if generation == live['generation']:
                    live['original'], live['frame'] = before, view_frame
                if revision != live['revision']:
                    if live['timer'] is None:
                        refresh_live()
                    return
                if error:
                    live['key'] = None
                    preview.note = self.t('ed_preview_error')
                    preview_status.configure(text=preview.note if image is not None else '')
                    preview.set_images(image)
                    if error not in warned:
                        warned.add(error)
                        self.log(f"{preview.note} {error}")
                    return
                live['key'] = key
                preview_status.configure(text='')
                preview.set_images(image, before)

            def worker():
                before, view_frame = original, frame
                try:
                    if before is None:
                        before, view_frame = renderer.render({}, baseline=True)
                    if any(values.values()) or any(strokes):
                        image, _ = renderer.render(values, frame=view_frame, retouch=retouch_data(strokes))
                    else:
                        image = before
                except Exception as exc:
                    from PIL import Image
                    fallback = before
                    try:
                        path = os.path.join(player_out, r['id'] + '_vorschau.png')
                        if os.path.isfile(path):
                            with Image.open(path) as saved:
                                fallback = saved.crop((512, 0, 1024, 512)).convert('RGB')
                        elif fallback is None:
                            with Image.open(r['photo']) as source:
                                source.thumbnail((512, 512))
                                fallback = source.convert('RGB')
                    except (OSError, ValueError):
                        pass
                    self.q.put(('call', lambda error=str(exc): finish(fallback, before, view_frame, error)))
                else:
                    self.q.put(('call', lambda: finish(image, before, view_frame)))
            threading.Thread(target=worker, daemon=True).start()

        def value_changed(*_):
            if not editing['loading']:
                if not editing['gesture']:
                    record()
                else:
                    capture_project_draft()
                refresh_live()

        def begin_gesture(_):
            editing['gesture'] = True

        def end_gesture(_):
            editing['gesture'] = False
            record()

        for scale in scales:
            scale.bind('<ButtonPress-1>', begin_gesture, add='+')
            scale.bind('<ButtonRelease-1>', end_gesture, add='+')
        for var in vars_.values():
            var.trace_add('write', value_changed)

        def apply(sliders_only=False, retouch=None):
            if retouch is None and not sliders_only and rebuild_settings() != saved_settings:
                rebuild()
                return
            cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'touchup.py'),
                   '--out', player_out, '--id', r['id'], '--render-result']
            from pathlib import Path
            from tempfile import TemporaryDirectory
            from faceforge.editor import write_json
            if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
                messagebox.showinfo(APP_NAME, self.t('busy'), parent=dlg)
                return
            try:
                payload = TemporaryDirectory(prefix='faceforge-editor-')
                with_file = Path(payload.name) / 'retouch.json'
                write_json(with_file, retouch_data(retouch if retouch is not None else editing['retouch']))
            except (OSError, ValueError) as error:
                report('ed_save_error', error)
                return
            if retouch is not None:
                restore({}, retouch)
            cmd.extend(('--retouch-file', str(with_file)))
            for key, value in slider_values().items():
                cmd += ['--' + key.replace('_', '-'), str(value)]

            def saved():
                live['key'] = None

            run(cmd, f"--- {r['id']} {self.t('touchup')}", after=saved, cleanup=payload.cleanup)

        actions = ttk.Frame(side)
        actions.pack(fill='x', before=box)
        ttk.Button(actions, text=self.t('apply'), command=apply,
                   style='Accent.TButton').pack(side='left')
        undo_button = ttk.Button(actions, text=self.t('rt_undo'), command=lambda: travel(history.undo))
        undo_button.pack(side='left', padx=4)
        redo_button = ttk.Button(actions, text=self.t('ed_redo'), command=lambda: travel(history.redo))
        redo_button.pack(side='left')
        update_history_buttons()
        dlg.bind('<Control-z>', lambda _: travel(history.undo))
        dlg.bind('<Control-y>', lambda _: travel(history.redo))
        from faceforge.ui_style import fit_texts
        dlg.after_idle(fit_texts, dlg)

        ttk.Button(box, text=self.t('reset'),
                   command=lambda: restore({key: 0 for key, _, _ in COLOUR_CONTROLS})).pack(anchor='w')
        ttk.Button(side, text=self.t('ed_restore'),
                   command=lambda: restore(dict.fromkeys(vars_, 0), ((), ()))).pack(anchor='w')
        sbox.pack(fill='x', pady=(8, 0))

        profile_box = ttk.LabelFrame(side, text=self.t('ed_profiles'), padding=6)
        profile_box.pack(fill='x', before=sbox)
        store = ProfileStore(os.path.join(HERE, 'Data', 'editor-profiles.json'))
        selection = tk.StringVar()
        profiles = ttk.Combobox(profile_box, textvariable=selection, state='readonly', width=25)
        profiles.pack(fill='x')

        def list_profiles(data, selected=''):
            profiles.configure(values=sorted(data, key=str.casefold))
            selection.set(selected if selected in data else next(iter(data), ''))

        def profile_action(action):
            name = selection.get()
            try:
                if action == 'load' and name:
                    restore(store.read()[name])
                elif action in ('new', 'rename') and (name or action == 'new'):
                    label = self.t('ed_rename' if action == 'rename' else 'save')
                    chosen = simpledialog.askstring(label, self.t('ed_profiles'), parent=dlg,
                                                    initialvalue=name if action == 'rename' else '')
                    if chosen is not None:
                        chosen = store.name(chosen)
                        data = (store.change(chosen, old=name) if action == 'rename'
                                else store.change(chosen, values=slider_values()))
                        list_profiles(data, chosen)
                elif action == 'delete' and name:
                    if messagebox.askyesno(APP_NAME, f"{self.t('ed_delete')} «{name}»?", parent=dlg):
                        list_profiles(store.change(None, old=name))
            except (OSError, ValueError, KeyError) as error:
                report('ed_profile_error', error)

        for row_actions in ((('ed_load', 'load'), ('save', 'new')),
                            (('ed_rename', 'rename'), ('ed_delete', 'delete'))):
            row = ttk.Frame(profile_box)
            row.pack(fill='x')
            for label, action in row_actions:
                ttk.Button(row, text=self.t(label), command=lambda a=action: profile_action(a)).pack(side='left')
        try:
            list_profiles(store.read())
        except (OSError, ValueError) as error:
            dlg.after_idle(lambda err=error: report('ed_profile_error', err))
        ttk.Button(side, text=self.t('retouch_btn'), style='Accent.TButton',
                   command=lambda: self.open_retouch(dict(r, out=player_out), dlg, apply, editing['retouch'], slider_values())).pack(anchor='w', pady=(8, 0))

        rb = ttk.LabelFrame(side, text=self.t('rebuild_box'), padding=6)
        rb.pack(fill='x', pady=(10, 0))
        ttk.Label(rb, text=self.t('base')).pack(anchor='w')
        base_v = tk.StringVar(value=os.path.basename(info.get('base', '')) or self.cfg['base'])
        base_list = list(dict.fromkeys([os.path.basename(info.get('base', '')), *info.get('base_suggestions', [])]))
        ttk.Combobox(rb, textvariable=base_v, width=18,
                     values=[b for b in base_list if b] + [self.t('base_auto')]).pack(anchor='w')
        ttk.Label(rb, text=self.t('hair')).pack(anchor='w', pady=(4, 0))
        cur_hair = os.path.basename(info.get('hair', ''))
        if info.get('hair_mode') in ('bald', 'undercut'):
            cur_hair = self.t('hair_' + info['hair_mode'])
        hair_v = tk.StringVar(value=cur_hair or self.t('hair_base'))
        hair_categories = {}
        try:
            from faceforge.hairmatch import INDEX as HAIR_INDEX, catalog as hair_catalog
            if os.path.isfile(HAIR_INDEX):
                hair_index = json.load(open(HAIR_INDEX, encoding='utf-8'))
                roots = self.active_face_roots(self.cfg)
                root_keys = {os.path.normcase(os.path.abspath(root)) for root in roots}
                hair_index['heads'] = {path: entry for path, entry in hair_index.get('heads', {}).items()
                                       if os.path.normcase(os.path.abspath(os.path.dirname(path))) in root_keys}
                hair_categories = hair_catalog(hair_index,
                                               exclude=[os.path.join(root, r['id']) for root in roots])
                hair_categories['beard'] = list({entry['id']: entry for group in hair_categories.values()
                                                  for entry in group if entry.get('beard', 0) > 0.02}.values())
        except Exception:  # noqa: BLE001 - manual donor IDs remain available without an index
            hair_categories = {}
        cat_keys = ('short', 'medium', 'long', 'high_volume', 'ponytail_bun', 'buzz', 'bald', 'beard')
        donor_by_cat = {k: list(dict.fromkeys(x.get('id', '') for x in hair_categories.get(k, []) if x.get('id')))
                        for k in cat_keys}
        all_donors = list(dict.fromkeys(x for k in cat_keys for x in donor_by_cat[k]))
        hair_cat_v = tk.StringVar(value=self.t('hair_cat_all'))
        cat_display = {self.t('ab_beard' if k == 'beard' else 'hair_cat_' + k): k for k in cat_keys}
        cat_display[self.t('hair_cat_all')] = 'all'
        ttk.Label(rb, text=self.t('hair_category')).pack(anchor='w', pady=(4, 0))
        cat_cb = ttk.Combobox(rb, textvariable=hair_cat_v, width=22, state='readonly',
                              values=list(cat_display)[-1:] + list(cat_display)[:-1])
        cat_cb.pack(anchor='w')
        active_settings = self.cfg.get('face_packs', {})
        restrict_packs = active_settings.get('active_packs') is not None or bool(active_settings.get('active_limit'))
        suggestions = [pid for pid in info.get('suggestions', []) if not restrict_packs or pid in all_donors]
        all_ids = list(dict.fromkeys([*suggestions, *all_donors]))
        modes = {self.t('hair_' + k): '' if k == 'base' else k
                 for k in ('auto', 'buzz', 'tail', 'undercut', 'bald', 'base')}
        ttk.Label(rb, text=self.t('hair_donor_search')).pack(anchor='w', pady=(4, 0))
        donor_query = tk.StringVar()
        search_entry = ttk.Entry(rb, textvariable=donor_query, width=22)
        search_entry.pack(anchor='w')
        donor_sort = tk.BooleanVar(value=False)
        ttk.Checkbutton(rb, text=self.t('ab_sort') + ' (A–Z)', variable=donor_sort,
                        command=lambda: filter_donors()).pack(anchor='w')
        hair_cb = ttk.Combobox(rb, textvariable=hair_v, width=22)
        hair_cb.pack(anchor='w')
        match_label = ttk.Label(rb, style='Hint.TLabel', wraplength=260)
        match_label.pack(anchor='w')

        known = {os.path.basename(p): p for p in (info.get('base', ''), info.get('hair', ''),
                                                 *info.get('suggestion_dirs', []), *info.get('base_dirs', [])) if p}
        catalog_dirs = {entry['id']: entry['dir'] for group in hair_categories.values() for entry in group}

        def donor_folder(value):
            from faceforge.setupcheck import find_head
            for path in (known.get(value), value):
                if path and os.path.isfile(os.path.join(path, '#Win', 'face.fpk')):
                    return os.path.abspath(path)
            path = find_head(self.active_face_roots(self.cfg), value) if value.isdecimal() else None
            cached = catalog_dirs.get(value)
            if path:
                return path
            if cached and os.path.isfile(os.path.join(cached, '#Win', 'face.fpk')):
                return cached
            return None

        def preview_path(donor):
            category = cat_display.get(hair_cat_v.get(), 'all')
            exact = catalog_dirs.get(donor) if category != 'all' else None
            return exact if exact and os.path.isfile(os.path.join(exact, '#Win', 'face.fpk')) else donor_folder(donor)

        def open_donor_workspace():
            path = donor_folder(hair_v.get().strip())
            if path:
                from faceforge.workspace import Workspace
                Workspace(dlg, self.t, path)
            else:
                messagebox.showinfo(APP_NAME, self.t('hair_donor_pick'), parent=dlg)

        def choose_preview(donor, path):
            if path:
                known[donor] = path
            hair_v.set(donor)

        def apply_preview(donor, path):
            choose_preview(donor, path)
            edited = any((info.get('adjust') or {}).values()) or info.get('retouch') or info.get('hair_retouch')
            if not edited or messagebox.askyesno(APP_NAME, self.t('hair_replace_edits'), parent=dlg):
                rebuild()
            return 'break'

        from faceforge.editor_preview import HairCategoryGallery
        gallery = HairCategoryGallery(tiles_inner, self.t, hair_v, preview_path, choose_preview, apply_preview,
                                       os.path.join(HERE, 'cache', 'asset-library'),
                                       self.cfg.get('performance', {}).get('cache_mb', 256))
        gallery.pack(fill='both', expand=True)

        def filter_donors(*_):
            key = cat_display.get(hair_cat_v.get(), 'all')
            ids = all_ids if key == 'all' else donor_by_cat[key]
            query = donor_query.get().strip()
            matches = [pid for pid in ids if query in pid] if query else ids
            if donor_sort.get():
                matches = sorted(matches, key=str.casefold)
            if query in matches:
                matches = [query, *(pid for pid in matches if pid != query)]
            visible = matches[:100]
            hair_cb.configure(values=visible if query else [*modes, *visible])
            match_label.configure(text=self.t('hair_donor_matches', shown=len(visible), total=len(matches)))
            if key != 'all' or query:
                gallery_visible.set(True)
                toggle_gallery()
            sheet = os.path.join(player_out, f"{r['id']}_haar_vorschlaege.png") if key == 'all' else None
            gallery.set_items(matches, sheet, info.get('suggestions', []) if sheet else ())
            tiles_canvas.yview_moveto(0)
            tiles_canvas.xview_moveto(0)
            return matches

        def select_donor(_event):
            matches = filter_donors()
            query = donor_query.get().strip()
            if query and (len(matches) == 1 or matches and matches[0] == query):
                hair_v.set(matches[0])

        cat_cb.bind('<<ComboboxSelected>>', filter_donors)
        donor_query.trace_add('write', filter_donors)
        search_entry.bind('<Return>', select_donor)
        filter_donors()
        ttk.Label(rb, text=self.t('suggest_hint'), style='Hint.TLabel', wraplength=260).pack(anchor='w')
        ttk.Label(rb, text=self.t('colour')).pack(anchor='w', pady=(4, 0))
        col_v = tk.StringVar(value=colour_label(info.get('hair_colour', self.cfg.get('hair_colour', '')),
                                                self.cfg['lang']))
        ttk.Combobox(rb, textvariable=col_v, width=18, state='readonly',
                     values=colour_labels(self.cfg['lang'])).pack(anchor='w')
        ttk.Label(rb, text=self.t('dbeard')).pack(anchor='w', pady=(4, 0))
        db_v = tk.StringVar(value=beard_label(info.get('donor_beard', 'auto'), self.cfg['lang']))
        ttk.Combobox(rb, textvariable=db_v, width=18, state='readonly',
                     values=beard_labels(self.cfg['lang'])).pack(anchor='w')
        ttk.Label(rb, text=self.t('pack_beard_colour')).pack(anchor='w', pady=(4, 0))
        beard_col_v = tk.StringVar(value=colour_label(info.get('beard_colour', ''), self.cfg['lang']))
        ttk.Combobox(rb, textvariable=beard_col_v, width=18, state='readonly', values=colour_labels(self.cfg['lang'])).pack(anchor='w')
        rec_v = tk.BooleanVar(value=info.get('recolour', True))
        ttk.Checkbutton(rb, text=self.t('recolour'), variable=rec_v).pack(anchor='w')
        ttk.Label(rb, text=self.t('scalp_mode')).pack(anchor='w', pady=(4, 0))
        scalp_key = info.get('scalp_mode', self.cfg['scalp_mode'])
        scalp_v = tk.StringVar(value=self.t('scalp_' + scalp_key)
                              if scalp_key in self.scalp_labels.values() else self.t('scalp_auto'))
        ttk.Combobox(rb, textvariable=scalp_v, values=list(self.scalp_labels), width=20,
                     state='readonly').pack(anchor='w')
        shp_v = tk.BooleanVar(value=info.get('reshape', True))
        ttk.Checkbutton(rb, text=self.t('reshape'), variable=shp_v).pack(anchor='w')
        flame_available = os.path.isfile(FLAME_MODEL)
        flame_v = tk.BooleanVar(value=flame_available and info.get('use_flame', self.cfg['use_flame']))
        flame_check = ttk.Checkbutton(rb, text=self.t('flame_fit'), variable=flame_v)
        flame_check.pack(anchor='w')
        if not flame_available:
            flame_check.state(['disabled'])
        geometry_light_v = tk.BooleanVar(value=info.get('geometry_light', self.cfg['geometry_light']))
        ttk.Checkbutton(rb, text=self.t('geometry_light'), variable=geometry_light_v).pack(anchor='w')

        def preview_donor():
            path = donor_folder(hair_v.get().strip())
            if path is None:
                messagebox.showinfo(APP_NAME, self.t('hair_donor_pick'), parent=dlg)
                return
            preview = tk.Toplevel(dlg)
            preview.title(self.t('hair_donor_caption', id=os.path.basename(path)))
            preview.transient(dlg)
            label = ttk.Label(preview, text=self.t('pv_wait'), padding=8)
            label.pack()
            preview_btn.state(['disabled'])

            def show_result(sheet=None, error=None):
                if preview_btn.winfo_exists():
                    preview_btn.state(['!disabled'])
                if not preview.winfo_exists():
                    return
                if error is not None:
                    label.configure(text=error, wraplength=520)
                    return
                from PIL import ImageTk
                label.image = ImageTk.PhotoImage(sheet)
                label.configure(image=label.image, text='')

            def work():
                try:
                    from PIL import Image
                    from faceforge.head import Head
                    from faceforge.reshape import _yaw
                    head = Head(path)
                    sheet = Image.new('RGB', (640, 320))
                    for x, angle in ((0, 0), (320, 45)):
                        rendered = head.render(320, rotation=_yaw(angle), hair_layers=8)
                        sheet.paste(Image.fromarray(rendered['image']), (x, 0))
                except Exception as ex:
                    self.q.put(('call', lambda error=str(ex): show_result(error=error)))
                else:
                    self.q.put(('call', lambda: show_result(sheet=sheet)))

            threading.Thread(target=work, daemon=True).start()

        preview_btn = ttk.Button(rb, text=self.t('hair_donor_preview'), command=preview_donor)
        preview_btn.pack(anchor='w', pady=(6, 0))
        ttk.Button(rb, text='3D · ' + self.t('hair_donor_preview'), command=open_donor_workspace).pack(anchor='w')


        def rebuild_settings():
            return (base_v.get(), hair_v.get(), rec_v.get(), shp_v.get(), flame_v.get(),
                    geometry_light_v.get(), scalp_v.get(), col_v.get(), db_v.get(), beard_col_v.get())

        saved_settings = rebuild_settings()
        build_variables = (base_v, hair_v, rec_v, shp_v, flame_v, geometry_light_v, scalp_v, col_v, db_v, beard_col_v)
        if project:
            stored_build = stored_draft.get('build', ())
            if len(stored_build) == len(build_variables) - 1:
                stored_build = (*stored_build, '' if stored_draft.get('build_codes') else colour_label('', self.cfg['lang']))
            if len(stored_build) == len(build_variables):
                if stored_draft.get('build_codes'):
                    b, h, rec, shp, flame, light, scalp, colour, beard, beard_colour = stored_build
                    hair_codes = {code: label for label, code in modes.items()}
                    stored_build = (self.t('base_auto') if b == 'auto' else b, hair_codes.get(h, h),
                                    rec, shp, flame and flame_available, light, self.t('scalp_' + scalp),
                                    colour_label(colour, self.cfg['lang']), beard_label(beard, self.cfg['lang']),
                                    colour_label(beard_colour, self.cfg['lang']))
                for variable, value in zip(build_variables, stored_build):
                    variable.set(value)

            def build_codes():
                b, h, rec, shp, flame, light, scalp, colour, beard, beard_colour = rebuild_settings()
                return (base_key(b), modes.get(h, h), rec, shp, flame, light,
                        self.scalp_labels.get(scalp, 'auto'), colour_key(colour), beard_key(beard), colour_key(beard_colour))

            rebuild_capture['draft_selection'] = build_codes
            for variable in build_variables:
                variable.trace_add('write', lambda *_: capture_project_draft())

        def rebuild():
            nonlocal saved_settings
            value = hair_v.get().strip()
            h = modes[value] if value in modes else donor_folder(value) or value
            b = base_key(base_v.get())
            base = known.get(b)
            cfg = dict(self.cfg, out=player_out, base=base if base and os.path.isdir(base) else b, hair=h,
                       recolour=rec_v.get(), reshape=shp_v.get(),
                       use_flame=flame_v.get(),
                       geometry_light=geometry_light_v.get(),
                       scalp_mode=self.scalp_labels.get(scalp_v.get(), 'auto'),
                       hair_colour=colour_key(col_v.get()), beard_colour=colour_key(beard_col_v.get()), donor_beard=beard_key(db_v.get()))
            cfg['render_result'] = True
            cfg['render_hair'] = cfg['render_hair'] or os.path.isfile(
                os.path.join(player_out, r['id'] + '_haar_vorschlaege.png'))
            options = rebuild_settings()
            cmd, title = self.build_cmd(r, cfg)

            def restore_adjustments():
                nonlocal saved_settings
                saved_settings = options
                editing['retouch'] = ((), ())
                history.past.clear()
                history.future.clear()
                history.current = snapshot()
                update_history_buttons()
                live.update(original=None, frame=None, key=None, generation=live['generation'] + 1,
                            renderer=PreviewRenderer(player_out, r['id']))
                # Let the completed worker return before starting the slider pass.
                dlg.after(100, lambda: apply(sliders_only=True))
            run(cmd, title, after=restore_adjustments)
        ttk.Button(rb, text=self.t('rebuild'), command=rebuild).pack(anchor='w', pady=(6, 0))

        def show_hair():
            path = os.path.join(player_out, f"{r['id']}_haar_vorschlaege.png")
            if info.get('suggestions') and os.path.isfile(path):
                os.startfile(path)
                return
            cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'hair_gallery.py'),
                   '--out', player_out, '--id', r['id'], '--count', str(self.cfg['hair_previews'])]

            def refresh_gallery():
                with open(info_p, encoding='utf-8') as stream:
                    updated = json.load(stream)
                for key in ('suggestions', 'suggestion_dirs'):
                    info[key] = updated[key]
                known.update({os.path.basename(path): path for path in info['suggestion_dirs']})
                all_ids[:] = list(dict.fromkeys([*info['suggestions'], *all_donors]))
                filter_donors()
            run(cmd, self.t('show_hair'), after=refresh_gallery)
        ttk.Button(side, text=self.t('show_hair'), command=show_hair).pack(anchor='w', pady=(10, 0))
        dlg_bar.pack(anchor='w', pady=(14, 2))
        status.pack(anchor='w', pady=2)
        refresh_live()

    # ------------------------------------------------------------ retouch brushes
    def open_retouch(self, r, parent, apply, strokes, values):
        out, pid = r.get('out', self.cfg['out']), r['id']
        if (self.worker and self.worker.is_alive()) or 'retouch_map' in self.timed_tasks:
            messagebox.showinfo(APP_NAME, self.t('busy'), parent=parent)
            return
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from faceforge.editor import write_json
        try:
            draft = TemporaryDirectory(prefix='faceforge-brush-')
            file = Path(draft.name) / 'draft.json'
            write_json(file, {'values': values, 'strokes': dict(zip(('retouch', 'hair_retouch'), strokes))})
        except (OSError, ValueError) as error:
            self.log(str(error))
            messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=parent)
            return
        npz = os.path.join(out, '_retouch', pid + '.npz')
        wait = tk.Toplevel(parent)
        wait.title(APP_NAME)
        wait.configure(bg=C_BG)
        ttk.Label(wait, text=self.t('rt_wait'), padding=20).pack()
        state = {'closed': False}
        ttk.Button(wait, text=self.t('close_background'),
                   command=lambda: close_wait()).pack(pady=(0, 10))
        self.begin_activity('retouch_map', 'task_retouch_map')
        cmd = [self.python(), '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'retouch.py'),
               '--out', out, '--id', pid, '--map', '--editor', str(file)]
        res = {}

        def close_wait():
            state['closed'] = True
            self.log(self.t('task_started'))
            if wait.winfo_exists():
                wait.destroy()

        def work():
            try:
                p = subprocess.run(cmd, cwd=HERE, capture_output=True, encoding='utf-8', errors='replace',
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                res['ok'] = p.returncode == 0 and os.path.exists(npz)
                res['err'] = (p.stdout or '')[-400:] + (p.stderr or '')[-400:]
            except Exception as e:
                res['ok'], res['err'] = False, str(e)
            self.q.put(('call', done))

        def done():
            draft.cleanup()
            self.end_activity('retouch_map')
            if wait.winfo_exists():
                wait.destroy()
            if not res.get('ok'):
                self.log(res.get('err', ''))
                messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=self.root)
                return
            if state['closed'] or not parent.winfo_exists():
                self.log(self.t('background_done'))
                return
            try:
                self._retouch_window(r, parent, apply, npz, strokes)
            except (OSError, ValueError, KeyError) as error:
                self.log(str(error))
                messagebox.showerror(APP_NAME, self.t('ed_preview_error'), parent=parent)
        threading.Thread(target=work, daemon=True).start()

    def _retouch_window(self, r, parent, apply, npz, strokes):
        import numpy as np
        from PIL import Image, ImageTk, ImageFilter, ImageDraw
        from faceforge.editor import History

        with np.load(npz) as data:
            base_img = Image.fromarray(data['image'])
            clear_img = Image.fromarray(data['clear_image'])
            uv, albedo = data['uv'], data['albedo']
            hair_uv, hair_id = data['hair_uv'], data['hair_id']
            hair_stems = [str(x) for x in data['hair_stems']]
            hair_tpp = data['hair_tpp']
            tpp = float(data['texels_per_px'])
        history = History((False, ()), limit=32)
        new = []
        state = {'img': base_img.copy(), 'colour': None}
        win = tk.Toplevel(parent)
        win.title(self.t('rt_title', name=r['name'] or r['id']))
        win.configure(bg=C_BG)
        win.transient(parent)
        win.grab_set()
        W, Hh = base_img.size
        side = ttk.Frame(win, padding=8)
        side.pack(side='right', fill='y')
        cv = tk.Canvas(win, width=min(W, max(180, win.winfo_screenwidth() - 380)),
                       height=min(Hh, max(180, win.winfo_screenheight() - 120)),
                       highlightthickness=0, bg=C_PANEL, cursor='circle')
        cv.pack(side='left', fill='both', expand=True, padx=6, pady=6)
        mode = tk.StringVar(value='erase')
        for k, m in (('rt_erase', 'erase'), ('rt_dab', 'dab'), ('rt_hair', 'hair'),
                     ('rt_hair_erase', 'hair_erase'), ('rt_hair_repair', 'hair_repair'), ('rt_pick', 'pick')):
            ttk.Radiobutton(side, text=self.t(k), value=m, variable=mode).pack(anchor='w')
        ttk.Label(side, text=self.t('rt_size')).pack(anchor='w', pady=(8, 0))
        size = tk.DoubleVar(value=8)
        ttk.Scale(side, from_=2, to=40, variable=size, length=200).pack(anchor='w')
        ttk.Label(side, text=self.t('rt_strength')).pack(anchor='w', pady=(6, 0))
        strength = tk.DoubleVar(value=80)
        ttk.Scale(side, from_=10, to=100, variable=strength, length=200).pack(anchor='w')
        swatch = tk.Label(side, text='   ', width=8, bg='#b48c78', relief='flat')
        swatch.pack(anchor='w', pady=(8, 0))
        count = ttk.Label(side, text=self.t('rt_none'))
        count.pack(anchor='w', pady=(8, 0))
        holder = {}

        def redraw(_=None):
            width, height = cv.winfo_width(), cv.winfo_height()
            scale = min(1.0, width / W, height / Hh)
            image_size = max(1, round(W * scale)), max(1, round(Hh * scale))
            x, y = (width - image_size[0]) // 2, (height - image_size[1]) // 2
            image = state['img'] if image_size == (W, Hh) else state['img'].resize(image_size, Image.Resampling.BILINEAR)
            holder.update(tk=ImageTk.PhotoImage(image), transform=(x, y, image_size[0] / W, image_size[1] / Hh))
            cv.delete('img')
            cv.create_image(x, y, image=holder['tk'], anchor='nw', tags='img')
            count.configure(text=self.t('rt_count', n=len(new)) if new else self.t('rt_none'))

        def image_point(event):
            x, y, sx, sy = holder['transform']
            return (event.x - x) / sx, (event.y - y) / sy

        cv.bind('<Configure>', redraw)
        redraw()

        def colour_at(x, y):
            x, y = int(np.clip(x, 0, W - 1)), int(np.clip(y, 0, Hh - 1))
            if np.isnan(uv[y, x, 0]):
                return None
            ys, xs = slice(max(0, y - 2), y + 3), slice(max(0, x - 2), x + 3)
            ok = ~np.isnan(uv[ys, xs, 0])
            return [int(c) for c in np.median(albedo[ys, xs][ok], 0)]

        def dab(x, y):
            if not (0 <= x < W and 0 <= y < Hh):
                return
            xi, yi = int(x), int(y)
            m = mode.get()
            is_hair = m in ('hair_erase', 'hair_repair')
            paint_uv = hair_uv if is_hair else uv
            if np.isnan(paint_uv[yi, xi, 0]):
                return
            rad = float(size.get()) / 2
            if m == 'pick':
                c = colour_at(x, y)
                if c:
                    state['colour'] = c
                    swatch.configure(bg='#%02x%02x%02x' % tuple(c))
                    mode.set('dab')
                return
            if m == 'hair' and state.get('hair_colour') is None:
                from tkinter import colorchooser
                picked = colorchooser.askcolor(parent=win, title=self.t('rt_hair_colour'))[0]
                if not picked: return
                state['hair_colour'] = [int(c) for c in picked]
                swatch.configure(bg='#%02x%02x%02x' % tuple(state['hair_colour']))
            if m == 'dab' and state['colour'] is None:
                c = colour_at(x, y)
                state['colour'] = c
                if c:
                    swatch.configure(bg='#%02x%02x%02x' % tuple(c))
            k = float(strength.get()) / 100
            if is_hair:
                tex_index = int(hair_id[yi, xi])
                if tex_index < 0 or tex_index >= len(hair_stems):
                    return
                stem = hair_stems[tex_index]
                scale = float(hair_tpp[tex_index])
            else:
                stem, scale = None, tpp
            st = {'mode': m, 'u': float(paint_uv[yi, xi, 0]), 'v': float(paint_uv[yi, xi, 1]), 'r': rad * scale,
                  'strength': round(k, 2)}
            if is_hair:
                st['texture'] = stem
            if m == 'dab':
                st['colour'] = state['colour']
            elif m == 'hair':
                st['colour'] = state['hair_colour']
            dab_data = (x, y, rad, st)
            new.append(dab_data)
            stamp(*dab_data)

        def stamp(x, y, rad, st):
            # Approximate the brush locally while drawing. Apply renders the texture.
            img = state['img']
            k = st['strength']
            box = (int(x - 2 * rad), int(y - 2 * rad), int(x + 2 * rad) + 1, int(y + 2 * rad) + 1)
            mask = Image.new('L', (box[2] - box[0], box[3] - box[1]), 0)
            ImageDraw.Draw(mask).ellipse((rad, rad, 3 * rad, 3 * rad), fill=int(255 * k))
            mask = mask.filter(ImageFilter.GaussianBlur(max(1, rad / 2)))
            if st['mode'] in ('erase', 'hair_erase', 'hair_repair'):
                patch = img.crop(box).filter(ImageFilter.GaussianBlur(max(2, rad * 1.2)))
            else:
                lum = img.crop(box).convert('L')
                patch = Image.new('RGB', mask.size, tuple(st.get('colour') or (180, 140, 120)))
                patch = Image.blend(patch, Image.merge('RGB', [lum] * 3), 0.25)
            img.paste(patch, box[:2], mask)

        def press(e):
            point = image_point(e)
            state['last'] = point
            dab(*point)
            redraw()

        def drag(e):
            if mode.get() == 'pick':
                return
            x, y = image_point(e)
            lx, ly = state.get('last', (x, y))
            step = max(1.0, float(size.get()) / 4)
            n = int(max(abs(x - lx), abs(y - ly)) / step)
            for i in range(1, n + 1):
                dab(lx + (x - lx) * i / n, ly + (y - ly) * i / n)
            if n:
                state['last'] = (x, y)
                redraw()
        def update_history_buttons():
            undo_button.state(['!disabled' if history.past else 'disabled'])
            redo_button.state(['!disabled' if history.future else 'disabled'])

        def release(_):
            history.record((history.current[0], tuple(new)))
            update_history_buttons()

        cv.bind('<ButtonPress-1>', press)
        cv.bind('<B1-Motion>', drag)
        cv.bind('<ButtonRelease-1>', release)

        def restore(snapshot):
            cleared, dabs = snapshot
            state['img'] = (clear_img if cleared else base_img).copy()
            new[:] = dabs
            for dab_data in new:
                stamp(*dab_data)
            redraw()
            update_history_buttons()
            return 'break'

        def clear_all():
            history.record((True, ()))
            restore(history.current)

        def save():
            skin, hair = ((), ()) if history.current[0] else strokes
            skin = skin + tuple(st for _, _, _, st in new if not st['mode'].startswith('hair_'))
            hair = hair + tuple(st for _, _, _, st in new if st['mode'].startswith('hair_'))
            win.destroy()
            apply(retouch=(skin, hair))

        bb = ttk.Frame(side)
        bb.pack(anchor='w', pady=(12, 0))
        undo_button = ttk.Button(bb, text=self.t('rt_undo'), command=lambda: restore(history.undo()))
        undo_button.pack(side='left')
        redo_button = ttk.Button(bb, text=self.t('ed_redo'), command=lambda: restore(history.redo()))
        redo_button.pack(side='left', padx=4)
        update_history_buttons()
        ttk.Button(side, text=self.t('rt_clear'), command=clear_all).pack(anchor='w', pady=(4, 0))
        ttk.Button(side, text=self.t('rt_apply'), style='Accent.TButton', command=save).pack(anchor='w', pady=(10, 0))
        ttk.Label(side, text=self.t('rt_hint'), style='Hint.TLabel', wraplength=220,
                  justify='left').pack(anchor='w', pady=(10, 0))
        win.bind('<Control-z>', lambda _: restore(history.undo()))
        win.bind('<Control-y>', lambda _: restore(history.redo()))

    def stop(self):
        self.stop_flag.set()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def run_jobs(self, jobs, cfg, done_cb=None):
        from pathlib import Path
        from faceforge.job_errors import describe_error
        import traceback
        import uuid

        # Only the main thread owns displayed state. Queue order keeps completion
        # after all row updates, including subprocess startup and export failures.
        ok = bad = 0
        self.q.put(('job_started',))
        try:
            env = self.task_environment(cfg)
            for n, (item, (cmd, title)) in enumerate(jobs, 1):
                if self.stop_flag.is_set():
                    break
                job_cfg = dict(cfg, out=cmd[cmd.index('--out') + 1]) if '--out' in cmd else cfg
                label = self.rows.get(item, {}).get('name') or self.rows.get(item, {}).get('id', '')
                self.q.put(('job_row', item, 'running', job_cfg['out']))
                self.q.put(('log', title))
                self.q.put(('step', n, len(jobs), 0, 8, label))
                details = []
                logfile = ''
                code = -1
                try:
                    project_path = self.rows.get(item, {}).get('project')
                    if project_path and any(str(arg).endswith(('photo2face.py', 'touchup.py')) for arg in cmd):
                        project = self.projects.active
                        if project and str(project.path) == project_path:
                            project.checkpoint('backup', 'before build' if any(
                                str(arg).endswith('photo2face.py') for arg in cmd) else 'before editing')
                    folder = Path(job_cfg['out']) / 'logs'
                    folder.mkdir(parents=True, exist_ok=True)
                    logfile = str(folder / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8] + '.log'))
                    with open(logfile, 'w', encoding='utf-8') as diagnostic:
                        self.proc = subprocess.Popen(
                            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                            cwd=HERE, encoding='utf-8', errors='replace',
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                        if self.stop_flag.is_set():
                            self.proc.terminate()
                        for line in self.proc.stdout:
                            diagnostic.write(line)
                            details.append(line)
                            details = details[-30:]
                            if line.startswith(('@@STEP ', '@@INDEX ')):
                                try:
                                    a, b = map(int, line.split()[1].split('/'))
                                    if b > 0:
                                        self.q.put(('index' if line.startswith('@@INDEX ') else 'step',
                                                    n, len(jobs), a, b, label))
                                except (ValueError, IndexError):
                                    pass
                        code = self.proc.wait()
                    if self.stop_flag.is_set():
                        self.q.put(('job_row', item, 'stopped', job_cfg['out']))
                        break
                    if code != 0:
                        raise RuntimeError('Worker exit code ' + str(code))
                    row = dict(self.rows.get(item, {}))
                    if row and not any(str(arg).endswith('hair_gallery.py') for arg in cmd):
                        dst = self.export_face(row, job_cfg)
                        if dst:
                            self.q.put(('log', self.t('exported', p=dst)))
                            self.q.put(('project_export', row, dst))
                    ok += 1
                    self.q.put(('job_row', item, 'done', job_cfg['out']))
                except Exception:
                    bad += 1
                    if code == 0:
                        code = 'EXPORT'
                    details.append(traceback.format_exc())
                    if logfile:
                        try:
                            with open(logfile, 'a', encoding='utf-8') as diagnostic:
                                diagnostic.write(details[-1])
                        except OSError:
                            pass
                    self.q.put(('log', describe_error(cfg.get('lang', 'en'), ''.join(details),
                                                      code, logfile or job_cfg['out'])))
                    self.q.put(('job_row', item, 'failed', job_cfg['out']))
                finally:
                    if self.proc is not None and self.proc.poll() is None:
                        self.proc.terminate()
                        self.proc.wait()
                    if self.proc is not None and self.proc.stdout:
                        self.proc.stdout.close()
                    self.proc = None
                self.q.put(('build_progress', n, len(jobs)))
        finally:
            self.q.put(('job_finished', jobs, ok, bad, self.stop_flag.is_set(), cfg, done_cb))

    def finish_jobs(self, jobs, ok, bad, stopped, cfg, done_cb):
        from faceforge.job_errors import _MESSAGES
        self.run_started = None
        for item, _ in jobs:
            if item in self.rows and self.rows[item].get('status') in (self.t('waiting'), self.t('running')):
                self.set_row(item, status=self.t('stopped') if stopped else self.t('failed'))
        for bar in self.bars():
            bar.stop()
            bar.configure(mode='determinate', value=0 if stopped else 1000)
        self._progress_spinning = False
        self._refresh_activity_state()
        self.log(self.t('all_done', ok=ok, bad=bad, out=cfg['out']))
        if self.projects.active and any(item == self.projects.item for item, _ in jobs):
            self.projects.mark()
            self.projects.next_save = time.monotonic() + 1
        if done_cb:
            try:
                done_cb()
            except Exception as ex:
                self.log(str(ex))
        messages = _MESSAGES.get(self.cfg['lang'], _MESSAGES['en'])
        if done_cb and len(jobs) == 1 and not any(str(arg).endswith('photo2face.py') for arg in jobs[0][1][0]):
            return
        if ok and not stopped:
            self.play_jingle()
        single = (len(jobs) == 1 and ok == 1 and bad == 0 and not stopped
                  and any(str(arg).endswith('photo2face.py') for arg in jobs[0][1][0]))
        text = self.t('all_done', ok=ok, bad=bad, out=cfg['out'])
        if single and not done_cb:
            if messagebox.askyesno(messages['finished'], text + '\n\n' + messages['edit'], parent=self.root):
                item = jobs[0][0]
                if item in self.rows:
                    self.tree.selection_set(item)
                    self.touch_up()
        elif not (single and done_cb):
            messagebox.showinfo(messages['finished'], self.t('stopped_log') if stopped else text, parent=self.root)

    def update_elapsed(self):
        self._elapsed_after = None
        if not hasattr(self, 'elapsed_lbl'):
            return
        started = getattr(self, 'run_started', None)
        if started is None and self.timed_tasks:
            _, started = min(self.timed_tasks.values(), key=lambda x: x[1])
        if started is None:
            self.elapsed_lbl.configure(text='')
            return
        seconds = int(time.monotonic() - started)
        hours, rem = divmod(seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        elapsed = f'{hours:02d}:{minutes:02d}:{seconds:02d}' if hours else f'{minutes:02d}:{seconds:02d}'
        self.elapsed_lbl.configure(text=self.t('elapsed', time=elapsed))
        self._elapsed_after = self.root.after(1000, self.update_elapsed)

    def bars(self):
        out = [self.progress]
        b = getattr(self, 'dlg_bar', None)
        if b is not None and b.winfo_exists():
            out.append(b)
        return out

    def poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == 'update_done':
                    self.finish_update_check(*m[1:])
                elif m[0] == 'job_started':
                    self.run_started = time.monotonic()
                    self.update_elapsed()
                    self.progress.configure(mode='indeterminate')
                    self.progress.start(12)
                    self._progress_spinning = True
                    self.status_lbl.configure(text=self.t('running'))
                elif m[0] == 'job_row':
                    if m[1] in self.rows:
                        self.rows[m[1]].update(out=m[3], status_key=m[2])
                        self.set_row(m[1], status=self.t(m[2]))
                        if m[2] == 'done' and m[1] in self.tree.selection():
                            self.show_preview()
                elif m[0] == 'job_finished':
                    self.finish_jobs(*m[1:])
                elif m[0] == 'project_export':
                    self.projects.record_export(m[1], m[2], 'pes')
                elif m[0] == 'build_progress':
                    self.progress.configure(value=1000 * m[1] / max(1, m[2]))
                elif m[0] == 'log':
                    self.log(m[1])
                elif m[0] == 'row' and m[1] in self.rows:
                    self.set_row(m[1], status=m[2])
                    if m[2] == self.t('done') and m[1] in self.tree.selection():
                        self.show_preview()
                elif m[0] == 'call':
                    m[1]()
                elif m[0] == 'step':
                    _, n, total, k, K, name = m
                    v = 1000 * ((n - 1) + k / K) / total
                    for bar in self.bars():
                        bar.configure(mode='determinate', value=v)
                    self.status_lbl.configure(text=self.t('prog', n=n, total=total, name=name, k=max(k, 1), K=K,
                                                          step=self.t('step%d' % min(8, max(k, 1)))))
                elif m[0] == 'index':
                    _, n, total, i, k, name = m
                    for bar in self.bars():
                        bar.configure(mode='determinate', value=1000 * i / max(k, 1))
                    self.status_lbl.configure(text=self.t('indexing', n=n, total=total, name=name,
                                                          i=f'{i:,}'.replace(',', '.'), k=f'{k:,}'.replace(',', '.')))
                elif m[0] == 'progress':
                    # A photo-check can finish while a face build is still
                    # running. Do not let its progress event reset the build
                    # bar or replace the active build status with “Ready”.
                    if getattr(self, 'run_started', None) is None and not self.timed_tasks:
                        for bar in self.bars():
                            bar.configure(value=1000 * m[1] / m[2])
                        if m[1] == m[2]:
                            self.status_lbl.configure(text=self.t('idle'))
                elif m[0] == 'enhanced_photo':
                    if m[1] in self.rows:
                        self.rows[m[1]]['photo'] = m[2]
                        if m[1] in self.tree.selection():
                            self.show_preview()
                elif m[0] == 'check':
                    self.end_activity('photo_check:' + m[1])
                    if m[1] in self.rows:
                        self.rows[m[1]]['check'] = m[2]
                        self.set_row(m[1])
                        if m[1] in self.tree.selection():
                            self.show_check(m[1])
                elif m[0] == 'audit_progress':
                    _, i, total = m
                    self.progress.stop()
                    self.progress.configure(mode='determinate', maximum=1000,
                                            value=1000 * i / max(total, 1))
                    self._progress_spinning = False
                    self.status_lbl.configure(text=self.t('audit_progress', i=i, total=total))
                elif m[0] == 'face_audit_done':
                    self.end_activity('face_audit')
                    self.show_face_audit(m[1])
                elif m[0] == 'face_audit_error':
                    self.end_activity('face_audit')
                    messagebox.showerror(APP_NAME, m[1], parent=self.root)
                elif m[0] == 'face_audit_moved':
                    _, moved, errors, backups = m
                    self.end_activity('face_audit_move')
                    backup_paths = ', '.join(backups) or self.t('help_close')
                    self.log(self.t('audit_done', n=len(moved), p=backup_paths))
                    for error in errors:
                        self.log(error)
                    messagebox.showinfo(APP_NAME, self.t('audit_done', n=len(moved), p=backup_paths),
                                        parent=self.root)
                elif m[0] == 'jingle':
                    self.play_jingle()
        except queue.Empty:
            pass
        except Exception as ex:
            # Keep draining future completion events even if a preview callback fails.
            self.log(str(ex))
        self.root.after(150, self.poll)


W = {
    'win': ('Einrichtung', 'Setup'),
    'lang_title': ('Willkommen!', 'Welcome!'),
    'lang_text': ('Bitte wähle die Sprache des Programms.\nPlease choose the program language.',
                  'Bitte wähle die Sprache des Programms.\nPlease choose the program language.'),
    'need_title': ('Das wird gebraucht', 'What you need'),
    'need_text': ('In den nächsten Schritten trägst du die Ordner und Dateien ein. Pflicht ist mit ● markiert, '
                  'freiwillig mit ○. Alles lässt sich später unter Einstellungen ändern.',
                  'In the next steps you enter the folders and files. Required items are marked ●, optional ○. '
                  'Everything can be changed later under Settings.'),
    'need': ((
        ('●', 'Gesichter-Ordner', 'Ordner …\\Asset\\model\\character\\face\\real aus deinem Spiel oder Patch. Darin liegt pro '
              'Gesicht ein Ordner mit der ID, z. B. 196381\\#Win\\face.fpk. Liefert Basis-Kopf und Frisuren.'),
        ('●', 'Basis-Kopf', '„auto“ (empfohlen): das Programm wählt je Foto einen Kopf mit passendem Hautton und ohne Bart. '
              'Oder eine Gesichts-ID (Zahl) aus diesen Ordnern, z. B. 196381.'),
        ('○', 'Player.bin', 'Datei Player.bin (PES 2021) aus …\\common\\etc\\pesdb\\. Nur zum Finden von ID und Name.'),
        ('●', 'Ausgabe-Ordner', 'Ein beliebiger Ordner, in den du schreiben darfst. Hier landen die fertigen Gesichter.'),
        ('●', 'Fotos', 'PNG, JPG oder WEBP. Mindestens 300 px, Gesicht ab 150 px hoch, gut ab 200 px (z. B. 300 × 390). '
              'Frontal, scharf, ohne harte Schatten. Spieler-ID im Dateinamen ist optional.'),
        ('✔', 'Erkennungs-Modelle', 'Im Programm enthalten (Ordner models).'),
    ), (
        ('●', 'Face folders', 'Folder …\\Asset\\model\\character\\face\\real from your game or patch. It holds one folder '
              'per face with its ID, e.g. 196381\\#Win\\face.fpk. Provides base head and hairstyles.'),
        ('●', 'Base head', '“auto” (recommended): the program picks a head with matching skin tone and no beard for '
              'each photo. Or a face ID (number) from these folders, e.g. 196381.'),
        ('○', 'Player.bin', 'File Player.bin (PES 2021) from …\\common\\etc\\pesdb\\. Only for finding ID and name.'),
        ('●', 'Output folder', 'Any folder you can write to. The finished faces go here.'),
        ('●', 'Photos', 'PNG, JPG or WEBP. At least 300 px, face from 150 px high, good from 200 px (e.g. 300 × 390). '
              'Frontal, sharp, no hard shadows. A player ID in the filename is optional.'),
        ('✔', 'Detection models', 'Included in the program (folder models).'),
    )),
    'faces_title': ('1. Gesichter-Ordner', '1. Face folders'),
    'faces_text': ('Format: Ordner …\\Asset\\model\\character\\face\\real (darin Unterordner <ID>\\#Win\\face.fpk).\n'
                   'Du kannst auch einen höheren Ordner wählen (z. B. …\\SiderAddons\\livecpk): die face\\real-Ordner '
                   'darunter werden gesucht. Mehrere sind möglich.',
                   'Format: folder …\\Asset\\model\\character\\face\\real (with subfolders <ID>\\#Win\\face.fpk).\n'
                   'You can also pick a higher folder (e.g. …\\SiderAddons\\livecpk): the face\\real folders below '
                   'are searched. Several are possible.'),
    'add_dir': ('Ordner hinzufügen …', 'Add folder …'),
    'remove': ('Entfernen', 'Remove'),
    'searching': ('suche …', 'searching …'),
    'faces_ok': ('✔ {n} Gesichter in {k} Ordner(n)', '✔ {n} faces in {k} folder(s)'),
    'faces_none': ('✖ Noch kein Ordner mit Gesichtern', '✖ No folder with faces yet'),
    'not_found': ('Unter {p} wurde kein face\\real-Ordner mit Gesichtern gefunden.',
                  'No face\\real folder with faces was found below {p}.'),
    'pb_title': ('2. Player.bin (freiwillig)', '2. Player.bin (optional)'),
    'pb_text': ('Format: Datei Player.bin aus PES 2021 / Football Life, meist unter …\\common\\etc\\pesdb\\Player.bin '
                '(normal oder gepackt). Freiwillig zum Finden vorhandener Spieler-IDs und Namen. Ohne Player.bin vergibt FaceForge eine freie Face-ID.',
                'Format: file Player.bin from PES 2021 / Football Life, usually …\\common\\etc\\pesdb\\Player.bin '
                '(plain or packed). Optional, to find existing player IDs and names. Without it, FaceForge assigns a free face ID.'),
    'pb_ok': ('✔ {n} Spieler gefunden', '✔ {n} players found'),
    'pb_bad': ('✖ Keine gültige Player.bin', '✖ Not a valid Player.bin'),
    'pb_none': ('○ Keine Player.bin (geht auch)', '○ No Player.bin (works too)'),
    'out_title': ('3. Ausgabe-Ordner und Basis-Kopf', '3. Output folder and base head'),
    'out_text': ('Ausgabe: ein Ordner mit Schreibrecht, z. B. Desktop\\FaceForge-Ausgabe.\n'
                 'Basis-Kopf: „auto“ (empfohlen) oder eine Gesichts-ID (nur Ziffern) aus einem der Gesichter-Ordner.',
                 'Output: a folder you can write to, e.g. Desktop\\FaceForge-Ausgabe.\n'
                 'Base head: “auto” (recommended) or a face ID (digits only) from one of the face folders.'),
    'out_lbl': ('Ausgabe-Ordner:', 'Output folder:'),
    'base_lbl': ('Basis-Kopf (ID):', 'Base head (ID):'),
    'out_ok': ('✔ Ordner beschreibbar', '✔ Folder is writable'),
    'out_bad': ('✖ Ordner nicht beschreibbar', '✖ Folder is not writable'),
    'base_auto_txt': ('automatisch – passender Hautton, ohne Bart', 'automatic – matching skin tone, no beard'),
    'base_ok': ('✔ Kopf gefunden: {p}', '✔ Head found: {p}'),
    'base_bad': ('✖ Kopf {id} nicht in den Gesichter-Ordnern', '✖ Head {id} not in the face folders'),
    'done_title': ('Fertig!', 'Done!'),
    'done_text': ('Zusammenfassung. Fehlt noch etwas (✖), kannst du zurückgehen oder es später unter Einstellungen '
                  'eintragen.', 'Summary. If something is missing (✖) you can go back or enter it later under Settings.'),
    'back': ('◀ Zurück', '◀ Back'),
    'next': ('Weiter ▶', 'Next ▶'),
    'finish': ('Los geht\'s', 'Let\'s go'),
    'browse': ('Durchsuchen …', 'Browse …'),
    'step': ('Schritt {i} von {n}', 'Step {i} of {n}'),
}


# hair colours: key (photo2face --hair-colour), German, English; '' = from the photo
COLOURS = [('', 'aus dem Foto', 'from the photo'), ('schwarz', 'schwarz', 'black'),
           ('dunkelbraun', 'dunkelbraun', 'dark brown'), ('braun', 'braun', 'brown'),
           ('hellbraun', 'hellbraun', 'light brown'), ('dunkelblond', 'dunkelblond', 'dark blond'),
           ('blond', 'blond', 'blond'), ('hellblond', 'hellblond', 'light blond'), ('rot', 'rot', 'red'),
           ('grau', 'grau', 'grey')]


BEARDS = [('auto', 'automatisch', 'automatic'), ('no', 'ohne', 'without'), ('yes', 'mit', 'with')]


def beard_labels(lang):
    return [b[1] if lang == 'de' else (lang_text(lang, b[0], {b[0]: (b[1], b[2])}, 'B.')) for b in BEARDS]


def beard_label(key, lang):
    return next((lab for b, lab in zip(BEARDS, beard_labels(lang)) if b[0] == key), beard_labels(lang)[0])


def beard_key(label):
    for lang, _ in LANGS:
        for b, lab in zip(BEARDS, beard_labels(lang)):
            if lab == label:
                return b[0]
    return 'auto'


def base_key(text):
    t = text.strip()
    labels = {'auto', *(lang_text(lang, 'base_auto', T).strip().casefold() for lang, _ in LANGS)}
    return 'auto' if t.casefold() in labels else t


def colour_labels(lang):
    return [c[1] if lang == 'de' else (lang_text(lang, c[0] or '_', {c[0] or '_': (c[1], c[2])}, 'C.')) for c in COLOURS]


def colour_label(key, lang):
    return next((lab for c, lab in zip(COLOURS, colour_labels(lang)) if c[0] == key), colour_labels(lang)[0])


def colour_key(label):
    for lang, _ in LANGS:
        for c, lab in zip(COLOURS, colour_labels(lang)):
            if lab == label:
                return c[0]
    return ''


class SetupWizard:
    """First-start assistant: language, what is needed, folders and files with checks."""

    def __init__(self, app, on_done):
        from faceforge import setupcheck
        self.sc = setupcheck
        self.app, self.on_done = app, on_done
        self.cfg = dict(app.cfg)
        self.faces = list(self.cfg.get('faces') or [])
        self.win = tk.Toplevel(app.root)
        self.win.title(f'{APP_NAME} – {W["win"][0]} / {W["win"][1]}')
        self.win.geometry('820x620')
        self.win.configure(bg=C_BG)
        self.win.transient(app.root)
        self.win.grab_set()
        self.win.protocol('WM_DELETE_WINDOW', self.finish)
        self.page = 0
        self.pages = [self.p_lang, self.p_need, self.p_faces, self.p_pb, self.p_out, self.p_done]
        self.body = ttk.Frame(self.win, padding=18)
        self.body.pack(fill='both', expand=True)
        self.nav = ttk.Frame(self.win, padding=(18, 0, 18, 14))
        self.nav.pack(fill='x')
        self.show()

    def w(self, key, **kw):
        s = lang_text(self.cfg['lang'], key, W, 'W.')
        return s.format(**kw) if kw else s

    def show(self):
        for c in self.body.winfo_children() + self.nav.winfo_children():
            c.destroy()
        self.pages[self.page]()
        if self.page > 0:
            ttk.Label(self.nav, text=self.w('step', i=self.page, n=len(self.pages) - 1),
                      style='Hint.TLabel').pack(side='left')
            last = self.page == len(self.pages) - 1
            ttk.Button(self.nav, text=self.w('finish') if last else self.w('next'), style='Accent.TButton',
                       command=self.finish if last else self.next).pack(side='right')
            ttk.Button(self.nav, text=self.w('back'), command=self.back).pack(side='right', padx=6)

    def next(self):
        self.page += 1
        self.show()

    def back(self):
        self.page -= 1
        self.show()

    def title(self, key, text_key=None):
        ttk.Label(self.body, text=self.w(key), font=('Segoe UI Semibold', 17), foreground=C_GLOW).pack(anchor='w')
        if text_key:
            ttk.Label(self.body, text=self.w(text_key), wraplength=760, justify='left').pack(anchor='w', pady=(6, 12))

    # ---- pages
    def p_lang(self):
        logo = os.path.join(HERE, 'assets', 'logo.png')
        if os.path.exists(logo):
            from PIL import Image, ImageTk
            im = Image.open(logo).convert('RGBA')
            im.thumbnail((220, 220))
            self._logo = ImageTk.PhotoImage(im)
            ttk.Label(self.body, image=self._logo).pack(pady=(4, 10))
        ttk.Label(self.body, text='Willkommen! / Welcome!', font=('Segoe UI Semibold', 18),
                  foreground=C_GLOW).pack()
        ttk.Label(self.body, text=self.w('lang_text'), justify='center').pack(pady=(4, 16))
        picker = LanguagePicker(self.body, self.cfg.get('lang', 'de'), self.pick_lang, width=34)
        picker.pack(pady=(12, 0))

    def pick_lang(self, lang):
        self.cfg['lang'] = lang
        self.next()

    def p_need(self):
        self.title('need_title', 'need_text')
        grid = ttk.Frame(self.body)
        grid.pack(fill='x')
        grid.columnconfigure(2, weight=1)
        for i, (mark, name, text) in enumerate(self.w('need')):
            colour = {'●': '#ffc857', '○': C_DIM, '✔': '#5be37d'}[mark]
            ttk.Label(grid, text=mark, foreground=colour, font=('Segoe UI', 13)).grid(row=i, column=0, sticky='nw', padx=(0, 8))
            ttk.Label(grid, text=name, font=('Segoe UI Semibold', 10)).grid(row=i, column=1, sticky='nw', padx=(0, 12), pady=3)
            ttk.Label(grid, text=text, wraplength=560, justify='left').grid(row=i, column=2, sticky='nw', pady=3)

    def p_faces(self):
        self.title('faces_title', 'faces_text')
        self.lb = tk.Listbox(self.body, height=7, bg=C_FIELD, fg=C_TEXT, selectbackground=C_ACCENT, relief='flat',
                             highlightthickness=1, highlightbackground=C_LINE, font=('Consolas', 9))
        self.lb.pack(fill='x')
        for f in self.faces:
            self.lb.insert('end', f)
        row = ttk.Frame(self.body)
        row.pack(fill='x', pady=8)
        ttk.Button(row, text=self.w('add_dir'), command=self.add_faces).pack(side='left')
        ttk.Button(row, text=self.w('remove'), command=self.remove_faces).pack(side='left', padx=6)
        self.fstat = ttk.Label(self.body, text='', font=('Segoe UI Semibold', 11))
        self.fstat.pack(anchor='w', pady=6)
        self.update_faces()

    def add_faces(self):
        d = filedialog.askdirectory(parent=self.win)
        if not d:
            return
        self.fstat.configure(text=self.w('searching'), foreground=C_DIM)
        self.win.update()
        roots = self.sc.find_face_roots(d)
        if not roots:
            messagebox.showwarning(APP_NAME, self.w('not_found', p=os.path.normpath(d)), parent=self.win)
        for r in roots:
            if r not in self.faces:
                self.faces.append(r)
                self.lb.insert('end', r)
        self.update_faces()

    def remove_faces(self):
        for i in reversed(self.lb.curselection()):
            self.faces.pop(i)
            self.lb.delete(i)
        self.update_faces()

    def update_faces(self):
        n = sum(self.sc.count_faces(f) for f in self.faces)
        if n:
            self.fstat.configure(text=self.w('faces_ok', n=n, k=len(self.faces)), foreground='#5be37d')
        else:
            self.fstat.configure(text=self.w('faces_none'), foreground='#ff6b6b')

    def pb_state(self):
        p = self.cfg.get('player_bin', '')
        if not p or not os.path.exists(p):
            return self.w('pb_none'), C_DIM
        try:
            return self.w('pb_ok', n=len(read_player_bin(p))), '#5be37d'
        except (OSError, ValueError, Exception):     # noqa: BLE001
            return self.w('pb_bad'), '#ff6b6b'

    def p_pb(self):
        self.title('pb_title', 'pb_text')
        v = tk.StringVar(value=self.cfg.get('player_bin', ''))
        row = ttk.Frame(self.body)
        row.pack(fill='x')
        ttk.Entry(row, textvariable=v).pack(side='left', fill='x', expand=True)
        stat = ttk.Label(self.body, text='', font=('Segoe UI Semibold', 11))

        def upd(*_):
            self.cfg['player_bin'] = v.get().strip()
            t, c = self.pb_state()
            stat.configure(text=t, foreground=c)

        def browse():
            f = filedialog.askopenfilename(parent=self.win, filetypes=[('Player.bin', '*.bin'), ('*', '*')])
            if f:
                v.set(os.path.normpath(f))
        ttk.Button(row, text=self.w('browse'), command=browse).pack(side='left', padx=6)
        stat.pack(anchor='w', pady=10)
        v.trace_add('write', upd)
        upd()

    def base_state(self):
        b = str(self.cfg.get('base', ''))
        if b == 'auto':
            return self.w('base_auto_txt') if self.faces else None
        return self.sc.find_head(self.faces, b) if b.isdigit() else None

    def p_out(self):
        self.title('out_title', 'out_text')
        g = ttk.Frame(self.body)
        g.pack(fill='x')
        g.columnconfigure(1, weight=1)
        ov = tk.StringVar(value=self.cfg.get('out', ''))
        bv = tk.StringVar(value=self.cfg.get('base', ''))
        ttk.Label(g, text=self.w('out_lbl')).grid(row=0, column=0, sticky='w', pady=4)
        ttk.Entry(g, textvariable=ov).grid(row=0, column=1, sticky='ew', padx=6)
        ttk.Button(g, text=self.w('browse'), command=lambda: ov.set(
            os.path.normpath(filedialog.askdirectory(parent=self.win) or ov.get()))).grid(row=0, column=2)
        ost = ttk.Label(g, text='')
        ost.grid(row=1, column=1, sticky='w', padx=6)
        ttk.Label(g, text=self.w('base_lbl')).grid(row=2, column=0, sticky='w', pady=(14, 4))
        ttk.Entry(g, textvariable=bv, width=12).grid(row=2, column=1, sticky='w', padx=6, pady=(14, 4))
        bst = ttk.Label(g, text='', wraplength=600)
        bst.grid(row=3, column=1, sticky='w', padx=6)

        def upd(*_):
            self.cfg['out'], self.cfg['base'] = ov.get().strip(), bv.get().strip()
            ok = bool(self.cfg['out']) and self.sc.writable(self.cfg['out'])
            ost.configure(text=self.w('out_ok' if ok else 'out_bad'), foreground='#5be37d' if ok else '#ff6b6b')
            self.cfg['base'] = base_key(self.cfg['base'])
            h = self.base_state()
            bst.configure(text=self.w('base_ok', p=h) if h else self.w('base_bad', id=self.cfg['base']),
                          foreground='#5be37d' if h else '#ff6b6b')
        ov.trace_add('write', upd)
        bv.trace_add('write', upd)
        upd()

    def p_done(self):
        self.title('done_title', 'done_text')
        n = sum(self.sc.count_faces(f) for f in self.faces)
        h = self.base_state()
        ok_out = bool(self.cfg.get('out')) and self.sc.writable(self.cfg['out'])
        pb, pbc = self.pb_state()
        rows = [(self.w('faces_ok', n=n, k=len(self.faces)) if n else self.w('faces_none'), '#5be37d' if n else '#ff6b6b'),
                (pb, pbc),
                (self.w('out_ok' if ok_out else 'out_bad') + f"  ({self.cfg.get('out', '')})",
                 '#5be37d' if ok_out else '#ff6b6b'),
                (self.w('base_ok', p=h) if h else self.w('base_bad', id=self.cfg.get('base', '')),
                 '#5be37d' if h else '#ff6b6b')]
        for t, c in rows:
            ttk.Label(self.body, text=t, foreground=c, font=('Segoe UI Semibold', 11), wraplength=760).pack(anchor='w', pady=4)

    def finish(self):
        self.cfg['faces'] = self.faces
        self.cfg['setup_done'] = True
        self.win.grab_release()
        self.win.destroy()
        self.on_done(self.cfg)


def main():
    try:                                   # own taskbar entry with our icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Rappelz96.FaceandMoreCreationTool')
    except Exception:                      # noqa: BLE001
        pass
    root = tk.Tk()
    ico = os.path.join(HERE, 'assets', 'icon.ico')
    if os.path.exists(ico):
        try:
            root.iconbitmap(default=ico)
        except tk.TclError:
            pass
    try:
        root.tk.call('tk', 'scaling', root.winfo_fpixels('1i') / 72.0)
    except tk.TclError:
        pass
    App(root)
    root.mainloop()


if __name__ == '__main__':
    pending_update = os.path.join(HERE, '.faceforge-update', 'pending.json')
    if os.path.isfile(pending_update):
        subprocess.Popen([sys.executable, '-I', '-X', 'utf8', os.path.join(HERE, 'tools', 'install_update.py'),
                          '--recover', '--gui', '--restart', '--wait-pid', str(os.getpid())], cwd=HERE,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    else:
        main()




























