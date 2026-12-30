# v0.112.0 — 2026-12-30

## New Features
- Several photos, one face: further front photos of a player ("More photos …", formerly "Side photo …") now improve the head shape together instead of being skipped. Skin, light and colours still come from the main photo; turned photos add cheek and jaw as before. In tests with 26 rendered heads of known shape, four photos left 11 to 14 % less error than one; not yet measured on real players.
- Files like "Max Miller 2.jpg" are added to "Max Miller.jpg" automatically. The log says how many photos were used and why one was not. The program cannot tell reliably whether two photos show the same person.

# v0.111.0 — 2026-12-30

## New Features
- "Create face pack" on the "Export" page: a ZIP ready to share for a team or all chosen faces, with the game files for Sider, minifaces, a preview picture, the player list and instructions in German and English. Faces with errors stay out after a question; photos, backups and working files are never included. The preview picture is also saved next to the ZIP.
- Gap finder: "Adopt teams" enters the teams of the player list in the program, so that new faces go into the right team folder. It asks first and keeps a backup (Data/face-teams.json.bak).

# v0.110.0 — 2026-12-30

## New Features
- Gap finder on the "Export" page: load a player list (CSV with name or ID, team and an optional rating) and see for each team who still has no face, the strongest first. Finished faces, photos in the list and your face folders are taken into account. Image search and Ctrl+V bring in the photo of the marked player; the missing ones can be saved as CSV.
- Squad overview on the "Export" page: all finished faces of a team as pictures with their score and a traffic light, the weakest first, with filters by team and level. A click opens the editor; pointing at a face says what does not match.
- "Improve automatically" in the rebuild window: tries other settings for beard, hair colour and light beside the finished face, measures each result against the photo and shows only what is better, next to the face as it is. Nothing is replaced before you click "Use this one". Takes several minutes (also as --refine). Hairstyle and head are not changed; the comparison uses the program's own picture, not the game.

## Bug Fixes
- The gallery of finished faces and the side-by-side comparison showed the base head instead of the finished face.

# v0.107.0 — 2026-12-30

## New Features
- Score: the quality report, "Compare variants" and the quality check of a face show how well it matches the photo, from 0 to 100 (skin tone, hair colour, hair shape, light, beard). The report lists the worst faces first. Works for existing faces with comparison values; it says nothing about the look in the game.
- Beard check: notes when the photo shows a beard and the face does not, or the other way round (faces built from now on with "Render result").

# v0.106.0 — 2026-12-30

## New Features
- Beard from a second donor: take the whole beard, the moustache only or chin and cheeks only (rebuild window, or --beard-part).

## Bug Fixes
- Projects: the editor draft could not be saved since 0.103.0 because the second beard donor made the program reject it ("invalid build codes").

# v0.105.0 — 2026-12-30

## New Features
- Beard picker: "Matches the photo" recognises moustache, chin beard or full beard on the player's photo and lists such donors from the searched face stock, those with the same parts first.

## Bug Fixes
- Hair swap: with "Remove headband" ticked, "Moustache only" and "Chin and cheeks only" were ignored and the whole beard was taken.

# v0.104.0 — 2026-12-26

## New Features
- Beard picker: moustache, chin beard and full beard from the whole face stock, which is searched once.

# v0.103.0 — 2026-12-26

## New Features
- Beard from a second donor: in the rebuild window (or with --beard-from) the hairstyle stays and only the beard comes from another face. The donors with a beard of their own can be picked by picture.

# v0.102.0 — 2026-12-25

## New Features
- Quality report: checks meshes and whether the eyeballs follow the eyelids, rings eyes and hair in the 3D view, can correct the eyes (with backup and undo) and opens the eye editor. Errors, warnings and notes are separated.
- Before an export, eye, mesh and texture findings are shown together with the export check.

## Improvements
- Team folders are named like the team, without "_" (for example "FSV Zwickau"). Existing folders are not renamed.

# v0.101.1 — 2026-12-25

## Bug Fixes
- Players no longer look cross-eyed after the face was fitted to the photo: the eyeballs now move along with the reshaped eyelids. This applies to faces built from now on; donor faces without usable eyelid lines stay as before.

# v0.101.0 — 2026-12-25

## New Features
- Quality report on the "Export" page: one list for the selected (otherwise all) faces with face files, textures, DDS minifaces, differences from the photo (hair colour and shape, skin, light), team and name problems and export targets. Each line says what to do; buttons select the faces in the editor, open the folder or create missing minifaces.
- "Whole team": before the start you choose what stays in the team folders besides the player folders and "Screenshots" (previews, hair suggestions, build data, logs, minifaces). Removed only after a fully successful build; everything stays by default.

## Performance
- The report runs in the background, one face at a time; faces whose files did not change are not read again.

## Technical Changes
- The report reuses the existing checks and only reads; it changes nothing by itself.

# v0.100.5 — 2026-12-25

## Improvements
- "One folder per team" exports now name the folder like the team in the game ("1. FC Lokomotive Leipzig"), without the team ID and underscores. Without a team name the ID is used.

# v0.100.4 — 2026-12-25

## Improvements
- Head guards and hair bands are no longer chosen automatically; dreadlocks, twists and braids only when nothing else fits or the player's own head has them.

## Bug Fixes
- Cross-eyed look in the game: fitting the head to a photo now leaves both eyes at the same distance from the middle, at the same height and depth. Build earlier faces again.

# v0.100.3 — 2026-12-25

## Improvements
- The remaining time of a build run is much closer: it uses the time whole faces take instead of their very unequal steps, also with several faces side by side, and remembers the time per face for the next run.

# v0.100.2 — 2026-12-25

## Performance
- The hairstyle index is built on several processor cores: about 5 times faster on many new faces (measured on 1202 heads: 33 s instead of 172 s, same result).

## Bug Fixes
- A stopped index build keeps its work: the index is saved every 30 seconds.
- "Stop" no longer leaves helper processes behind that kept holding memory.

# v0.100.1 — 2026-12-25

## Bug Fixes
- Full screen: when a preview picture made a page taller than the window, its bottom (build buttons, log) was cut off and could not be scrolled to.

# v0.100.0 — 2026-12-25

## New Features
- "Build all" and "Build selected" put a face with a team into its own folder, output/<team ID>_<team name>.
- "Whole team" adds a Screenshots folder to each team's folder: one picture per player and squad_overview.png with all of them (needs "Render result"). The overview moved there from the team folder.

## Improvements
- The main window's scroll bar is always there, also in full screen.

# v0.99.0 — 2026-12-25

## New Features
- Several faces are built at the same time (up to 4, depending on free memory and processor cores): four faces in 144 s instead of 233 s on the test PC, with identical files. Not with "best of 8", power saving or in projects. Pause lets the running faces finish.

# v0.98.0 — 2026-12-25

## New Features
- "Whole team" can read several folders at once: after the first folder it asks whether to add another. With several folders, a folder without sub-folders is a team of its own, named after the folder.

## Performance
- The hair search checks the candidates on several processor cores (one face with 24 previews, without best of 8: 115 s -> 61 s on the test PC), with the same result. Power saving keeps one after another.
- The face folders are looked through once per build instead of twice.

# v0.97.1 — 2026-12-25

## Performance
- Drawing heads for the hair search and previews is faster (one face with best of 8: 139 s -> 125 s on the test PC), with the same result.
- "Pick the best of 8 hairstyles" builds the comparison hairstyles on several processor cores (228 s -> 139 s on the test PC), with the same result. Power saving keeps one after another.

# v0.97.0 — 2026-12-25

## New Features
- "Shut down when done" next to Stop: after building faces the PC shuts down after a 60 second countdown that can be cancelled. Off at every start; nothing happens after Stop.

## Improvements
- "Batch mode" is now called "Whole team".

# v0.96.1 — 2026-12-24

## Improvements
- Uses more of your processor for big amounts of face folders: reading new folders (53 ms -> 36 ms per folder) and the first template search (28 s -> 9 s for 1,225 hairstyles, measured on a 10-core PC). The performance setting applies; power saving uses one process.
- Building a face is about 9 % faster (17.2 s -> 15.6 s on the test PC), with identical output.

## Fixes
- With a low memory limit in the settings, hair could silently go unrecognised.

# v0.96.0 — 2026-12-24

## New
- Link a hairstyle library you already have (Assets): its hairstyles are used where they are, nothing is copied.
- 19 included hairstyle templates (numbers only). If you do not have the original hairstyle, the most similar one of yours is used, or none if nothing fits. The first search takes a while (34 s for 1,320 hairstyles on the test PC), later ones are quick.
- Hairstyles without their own skin texture are accepted.
- Automatically chosen hairstyles are mirrored to match the parting in the photo and are used without a headband. When swapping hair, "Remove headband" is a checkbox.
- Take the whole beard, only the moustache, or only chin and cheeks (beards with their own 3D parts).
- Saved presets also keep mirroring, headband and beard part.
- The hairstyle categories show how many styles they hold.

## Improvements
- Reading the library for the first time takes about 51 ms per face (0.95.2: 56 ms on the same 600 faces).

## Fixes
- Swapped hair keeps the colour of your face; four more donors work, and hairstyles that cannot be swapped are hidden.
- The face library is read once again after this update.

# v0.95.2 — 2026-12-24

## Improvements
- Opening the face library is faster: faces whose hair cannot be classified are no longer read again every time (1.7 s -> 0.7 s with 1,320 faces on the test PC).
- Reading the library for the first time uses up to 8 threads, following your performance setting (about 15-20 % faster).

# v0.95.1 — 2026-12-24

## Improvements
- Building a face and saving textures is faster again: 0.95.0 had become about one second slower per face. The files are byte for byte the same.

# v0.95.0 — 2026-12-24

## New Features
- Hairstyle library: before and after side by side, step through the styles with the arrow keys; identical hairstyles are shown once ("+1").
- Assets: the filter "Not usable as a hairstyle" lists those faces and says why.
- Texture Studio: UV lines over the texture, with a note about triangles outside it.
- Before a texture is saved, the program shows format, resolution, file size and the changed area.
- Layer Studio remembers the layers per face folder and texture, outside the facepack.
- Footer: while two or more tasks run, each one is listed with its progress.
- Settings: "Sharp display" for 125/150 % Windows scaling (off by default).

## Improvements
- Saving a texture recomputes only the changed 4×4 blocks; the rest stays byte for byte.
- About 100 more faces can be used as a hairstyle (hair models that also hold the eyes).
- What was saved in Blender is checked before it is taken back, and the model bounds are updated.
- The header uses the full width.

## Fixes
- Replacing a hair model keeps the face's own eyes.
- Texture Studio opens after the Hair Studio tab was used.
- Texture Studio fits screens 1366 pixels wide.

## Known limitations
- IN-GAME: only one swapped hairstyle with kept eyes was checked in the game. Everything else is NOT VERIFIED in the game.
- A few offered hairstyles still abort on swapping or discolour the face.
- A hairstyle swap also replaces the beard cards of the face.
- "Sharp display" makes text sharp; pictures look smaller in comparison. Not tried on a real 125/150 % screen.
- Only building faces has a stop button in the task list.

# v0.91.0 — 2026-12-24

## New Features
- Import a face pack from a ZIP you downloaded yourself; nothing is overwritten.
- Photo search: open image searches in the browser and paste a picture with Ctrl+V. A turned head is added as a side photo.
- "Edit in Blender": open face and hair with one click, save with Ctrl+S and take the change over into a copy.

## Improvements
- The remaining time of a face build learns how long each step takes on your computer.
- Faces that use textures of other players are read again only when those change.
- The program shows its full name, Rappelz96 FaceandMore CreationTool.
- Tidied up: one version label, clearer labels, the export hint is visible without a button.

## Known limitations
- Editing in Blender takes over moved vertices only, not added or deleted ones or painted textures. IN-GAME NOT VERIFIED.
- ZIP import reads ZIP files only (no RAR or 7z).
- The program does not collect pictures itself; use only photos you are allowed to use.

# v0.90.0 — 2026-12-24

## New Features
- 3D workspace: "Photo beside" shows the photo large next to the 3D head.
- Match skin: wrinkles / age from 0 to 100, optionally also as relief in the normal texture.
- Match skin: pick the target skin colour from a picture.
- Swap hair: mirror a hairstyle, so parting and shaved side change sides.
- Settings: see how much room the cache takes and delete preview pictures.

## Improvements
- "1-click face" sits at the top of the left bar.
- Face Editor: the photo buttons are grouped into two menus; the page fits the window again.
- With the window size "Automatic" the program starts maximized.

## Known limitations
- Wrinkle relief and mirrored hairstyles are IN-GAME NOT VERIFIED; the 3D view does not show the relief.
- Mirroring is offered in "Swap hair" only and is not stored in hair presets.

# v0.89.0 — 2026-12-24

## New Features
- Hairstyle categories of your own in the Hair Studio (crew cut, French crop, textured crop, middle part, side part, undercut, fade, high fade, low fade, mullet, slick back, curly, wavy).
- "Swap hair": a gallery with categories, hairstyles on a neutral head, front or back view and three sizes. A click shows the style on your face; writing still goes into a copy.
- Hair Studio: a hair editor (length, texture, volume, front, parting, sides and neck, tied back) with "Random style" and "Reset". It picks existing hairstyles, it does not shape new ones.
- 458 style suggestions, judged from pictures and matched by face folder name. They are marked as suggestions; your own choice always wins, also "none".

## Improvements
- Categories without a single hairstyle are not listed.
- Reading the library also shows in the progress line of the main window.
- The gallery shows fewer columns on narrow screens (for example at 150 % scaling).
- The background face pack check rebuilds the asset list only when something changed; it no longer jumps back to page 1.

## Bug Fixes
- "Short", "Medium" and "Long" are decided by how far the hair hangs; the beard does not count.
- "Buzz cut" finds hairstyles again, also when building from photos.
- Hair swap: some long haired heads no longer keep a flap in the nape after a short hairstyle.

## Technical Changes
- New modules hair_categories, hair_gallery, hair_suggest, hair_editor; all listed for the updater.
- Library schema 5: the next library scan reads every face again.

# v0.88.0 — 2026-12-23

## New Features
- Design "Graphite": a calm, flat, dark look (Settings, Design). Your chosen design stays until you change it.
- 3D workspace: large view (F) hides both side columns; zoom to face (G); view changes glide smoothly.
- "Photo tools": turn, mirror, straighten, crop, brightness, contrast, sharpness. Eyes and mouth can be corrected by hand and the build uses the correction. A copy is saved; the original is never changed.
- "Pause" for a running batch: the current face is finished first.
- Export page: "Check minifaces" (missing ones and identical pictures) and "Compare faces" (two to four side by side).
- Asset browser: right click sets a favourite, favourites can be sorted first, a tile can be dragged onto the preview or "Face Editor".

## Bug Fixes
- The empty-list note on the start page is no longer cut off.

## Technical Changes
- New modules view_motion, photo_points, photo_tools, photo_tools_ui, pause, miniface_check, face_check_ui; all listed for the updater.

# v0.87.1 — 2026-12-23

## Improvements
- The reasons of the photo check are shown in the program language (before: German or English).
- The light list shows "Custom light" when the light was set with the sliders.
- A photo chosen with "Other photo" in the 3D view is remembered with the face.
- The key list names rotation and tilt instead of "Rotate" twice.

## Bug Fixes
- The updater now knows all program files. A freshly downloaded 0.87.0 updates to this version normally.

# v0.87.0 — 2026-12-23

## New Features
- Batch by team: a second folder level is the league (<output>/<league>/<team>/<ID>).
- Batch preview: replace a photo before building. Batch report: build the failed faces again.
- 3D workspace: "Before | after" shows the saved face and the working state in one picture; drag the side photo with the mouse.

## Improvements
- The "Camera" tab scrolls as a whole, so the key list stays readable in a low window.

## Bug Fixes
- Clicking the 3D view now gives it the keyboard; the keys added in 0.85.0 did not react after a mouse click.

# v0.86.0 — 2026-12-23

## New Features
- Batch by team ends with a final report: built, failed, stopped and skipped faces with reasons; open the folder or show the row. It is also saved as a text file in the output folder.
- The batch preview shows the photo check of every photo, marks weak ones and says why.
- 3D workspace: a side photo for any non-front view, aligned by hand (size, shift, tilt) and remembered next to the face.

# v0.85.0 — 2026-12-23

## New Features
- Batch by team: sub-folders of the chosen folder are teams. A preview shows every photo with team and state; set or rename teams, move or exclude photos, choose players. Faces are built to <output>/<team>/<ID>, with a squad overview per team.
- 3D workspace, new "Camera" tab: sliders and number fields for rotation, tilt, zoom and shift, and a list of all keys and mouse actions.
- Keyboard control of the 3D view (arrows, Shift+arrows, + -, 1-8, 0, W, T) once the view has been clicked.
- "Camera" tab: free light direction, the face's photo in the corner or half-transparent over the head (front view, aligned on eyes and chin).

## Improvements
- A repeated batch skips faces that are already built (can be switched off), so an interrupted batch can be continued.
- The team of a batch is now remembered, so "one folder per team" in the export knows it.

## Bug Fixes
- New own face IDs no longer collide with faces in team folders of the output.
- The name lookup tables of 0.84.0 are freed after every way of adding photos (about 60 MB).

# v0.84.0 — 2026-12-23

## New Features
- Own hairstyle from the facepack: with hair set to "automatic", the hair of the recognised player's face in your installed facepacks is used when it is usable and does not clearly contradict the photo. Can be switched off.
- Your choice of a player is remembered locally (Data/player-matches.json) and reused.

## Improvements
- Player recognition from file names: initials, swapped first and last name, names written together, ue/oe/ae spellings, letters such as ł or ø, extra words.
- Every doubtful hit is marked in the status column with a reliability score; several possible players are offered for you to choose instead of being guessed.

## Bug Fixes
- A year in a file name ("Name 2022.jpg") is no longer taken for the player ID.

## Performance
- Recognising one photo takes 2 ms instead of 83 ms with a list of 73,823 players (the lookup is built once per batch, 0.6 s).

# v0.83.1 — 2026-12-23

## Bug Fixes
- The expression correction of 0.83.0 was inactive for everyone using the FLAME file that comes with the program. The expression shapes are now part of the program: no new FLAME import is needed.

# v0.83.0 — 2026-12-23

## Improvements
- With the FLAME option, a smile or open mouth recognised in the photo is partly taken out of the head shape. The gain is small. Neutral photos give the same head as before.

## Technical Changes
- The FLAME import now also stores 50 expression shapes. Import your FLAME 2023 Open file once again (Settings) to use the correction; an older import keeps working as before.

# v0.82.0 — 2026-12-23

## New
- Hair Studio tab in the 3D workspace: pick a hairstyle from your installed face library (textured previews, categories, search, colour filter, sorting, favourites) and see it on the open face. No photo is needed.
- Hair colour, beard colour, brightness, saturation, hue and contrast; position, size and rotation; remove hair, hide hair in the view, undo and redo.
- Hair presets can also be renamed, duplicated, imported and exported, and keep the new settings.
- The photo check now warns about an open mouth or a broad smile.

## Improvements
- Without a graphics card the 3D view is much smoother: measured while dragging 3 -> 12 pictures per second, memory in that test 896 -> 170 MB.
- A hidden 3D view is no longer drawn, the turntable runs at most 25 pictures per second.

## Technical Changes
- New modules `view_schedule.py`, `hair_studio.py`, `hair_studio_ui.py`. The studio writes copies only; the face and the donor are not changed.
- Old preset files are read unchanged.

# v0.81.0 — 2026-12-23

## New
- "1-click face" button on the start page and above the photo list: pick photos and get built faces with automatic base head and hairstyle. Nothing is installed into the game.

## Improvements
- Clearly underexposed photos are brightened and strong warm colour casts are reduced before colours are read, so skin and hair colour come closer to the real ones.
- A hard shadow on one side of the face is lightened.
- Phone photos stored sideways are read the right way up.

## Technical Changes
- A normally lit photo is used as before; the photo file itself is never changed. `tools/photo2face.py --no-light-fix` switches the correction off.

# v0.80.0 — 2026-12-23

## Improvements
- Dialogs and tool windows open where you left them. Resizable ones also keep their size.
- A window is never smaller than its content, never larger than the screen and never off the desktop.

## Technical Changes
- The places are stored in cache/windows.json, which is safe to delete. Face building is unchanged.

# v0.79.0 — 2026-12-23

## Improvements
- After an action the status line shows for a few seconds whether it finished or failed. Before, a failed action was also logged as finished.
- The face check and the export into a folder show the real percentage. Actions without a count show a moving bar.
- Saving, importing, exporting and repairing projects use the same status bar.
- The "Install into game" window has a progress bar that moves with each face.

## Technical Changes
- Face building is unchanged.

# v0.78.0 — 2026-12-23

## Improvements
- On small or scaled screens (for example Full HD at 150 %) the Face Editor page fits without sideways scrolling.
- Eye editor, hair swap, texture layers and the face pack window no longer cut off controls; a side column scrolls where the screen is too low.
- In the 3D workspace the undo, redo, save and help buttons move to a second line when the window is narrow. In low windows the hint text is hidden so that the picture gets the room.
- Help, tutorial, setup assistant and other windows are never larger than the screen.
- Long explanation texts wrap instead of widening the window.

## Technical Changes
- Face building is unchanged.

# v0.77.0 — 2026-12-23

## New Features
- Performance presets under Settings > Performance: Light, Balanced, High quality and Automatic. Automatic follows the processor, memory, graphics memory and screen width of the PC.

## Improvements
- Changing the 3D view quality or the preview cache yourself switches the preset to "Custom"; your values are then left alone.
- Saved settings with changed values stay as they are. Settings that still have the old default values follow the automatic preset.

## Performance
- On weaker PCs the automatic preset draws the 3D view faster and a little less sharp than the previous default. PCs rated high keep the sharpest view; their preview cache grows from 256 to 512 MiB.

## Technical Changes
- The PC is looked at once per start, without loading OpenCV or ONNX Runtime. Built faces are the same with every preset.

# v0.76.0 — 2026-12-23

## Improvements
- The face pack window shows the stored list at once. It checks the folders again only when the last check is older than the scan interval, when new or changed faces were found, or with "Scan for new packs now".
- Opening the Assets page no longer scans the folders again each time when nothing has been imported yet.
- The background search keeps the duplicate marks of earlier checks.

## Performance
- Checking face packs for changes is much faster: 29,197 faces took 32 s before and 9 s now on the test PC (nothing changed, files already in the Windows file cache). Results are identical.

## Technical Changes
- Face files are read with one directory listing per folder. The stored scan data keeps its format. Face building is unchanged.

# v0.75.0 — 2026-12-23

## New Features
- The program looks for updates at most every 12 hours. A newer version shows as a button at the bottom right, also after a restart; nothing is installed without your consent.

## Improvements
- One way into the game: "Install into game" now also picks the Sider folder, skips faces that are not built yet and offers to add the missing line to sider.ini. Replaced faces are saved inside the mod folder and the step can be undone.
- Buttons that existed twice were removed (page buttons on the start page and in the Face Editor, "Refresh" on the Assets page, "Credits" and "Help" in the program settings).
- In low windows the layout is tighter (intro texts, subtitle, donation hint and the version badge are hidden), so that less scrolling is needed.

## Performance
- OpenCV and ONNX Runtime are loaded only when needed. Memory after start went from 219 MB to 67 MB on the test PC; start time is unchanged.

## Technical Changes
- Unused code was removed (clip_embed.py and a few functions). Face building is unchanged.

# v0.74.0 — 2026-12-23

## New Features
- After an update a "What's new" window shows the changes of the installed version once. It can be opened again from the help window (F1).
- "Copy system info" in the help window puts version, Windows, Python and graphics card on the clipboard for bug reports (no names, no paths).

## Improvements
- The 3D view remembers the chosen display mode (textured, solid, wireframe, material).

## Performance
- A face that was opened before loads its hair parts much faster after a program restart (measured on one face: about 1.8 s to 0.5 s; the ear position is remembered in the cache folder).

## Technical Changes
- Release notes are read from CHANGELOG.md. Face building is unchanged.

# v0.73.0 — 2026-12-23

- Neu: texturierte 3D-Ansicht komplett auf der Grafikkarte, beim Drehen in voller Aufloesung; dunkle Quadrate um Haarkarten entfallen. Ohne Grafikkarte wie bisher.
- New: the textured 3D view is drawn entirely on the graphics card, full resolution while turning; dark squares around hair cards are gone. Without a card as before.

# v0.72.0

- Neu: Die Frisurwahl sortiert Spender mit herabhängenden Zöpfen oder Strähnen aus, wenn das Foto keine zeigt. Nicht im Spiel geprüft.
- New: the hairstyle choice leaves out donors with hanging braids or strands when the photo shows none. Not verified in game.

# v0.71.0

- Neu: Gemalte Haarsträhnen auf der Stirn des Basiskopfes werden entfernt, helles Blond wird aus dem hellen Haarteil gemessen, Knopf „Qualität prüfen“ im Face-Editor, Foto als Vergleich im Varianten-Fenster, Tutorial-Kapitel 18 (27 Sprachen). Nicht im Spiel geprüft.
- New: painted hair strands on the base head's forehead are removed, light blond is measured from the light part of the hair, "Check quality" button in the Face Editor, the photo as reference in the variants window, tutorial chapter 18 (27 languages). Not verified in game.

# v0.70.0 (Stable Release)

- Neu: Bart nur passend zum Foto, langes helles Haar bleibt hell, Licht und Schatten bleiben beim Hautausgleich, Beste aus 8 Frisuren mit Varianten-Fenster, Haut aus Foto, vier Haut-Schalter, Ebenen-Studio-Werkzeuge mit Schrift-Ebene, Sperrmaske, Blender-Knopf, Scan-Übertragung, Tutorial-Kapitel 17 (27 Sprachen). Nicht im Spiel geprüft.
- New: beard only when the photo has one, long light hair stays light, skin evening keeps light and shadow, best of 8 hairstyles with a variants window, skin from photo, four skin options, layer studio tools with text layer, freeze mask, Blender button, scan transfer, tutorial chapter 17 (27 languages). Not verified in game.

# v0.69.2 (Stable Release)

- Neu: Grafikkarte auch für Interpolation und Texturen, realistische Augen in der 3D-Vorschau, Frisuren-Fenster mit Kategorien/Ladefortschritt/OK/Ordner hinzufügen, Team-ID-Felder im Face-Editor, Tutorial-Kapitel 16 und Rundgang (27 Sprachen), Hauptfenster ohne Scrollen.
- New: graphics card also for interpolation and textures, realistic eyes in the 3D preview, hairstyle window with categories/progress/OK/add folder, team ID fields in the Face Editor, tutorial chapter 16 and guided tour (27 languages), main window without scrolling.

# v0.69.1 (Stable Release)

- Neu: schärfere 3D-Ansicht (Nachrendern in Stufen, Einstellung Schnell/Ausgewogen/Höchste Qualität), optionale Grafikkarten-Beschleunigung (moderngl, CPU-Rückfall), Hilfe-Knopf und elf neue Befehle, Ein-Klick-Anpassung immer verfügbar, Hautton aus dem Foto, Foto-Details, flache Glanzkarte, Hauptfenster ohne Scrollen.
- New: sharper 3D view (staged re-render, Fast/Balanced/Highest setting), optional graphics-card acceleration (moderngl, CPU fallback), help button and eleven new commands, one-click fit always available, skin tone from the photo, photo detail, flat gloss map, main window without scrolling.

# v0.69.0 (Stable Release)

- Neu: Vergleichsansicht mit Passungswert, Knochenstruktur, Gesichtsdritteln und Symmetrie, Kopfsuche und „Als Basis-Kopf übernehmen“. Foto zu Face: Oberlippen-/Kinnbart erkannt, Bartfarbe aus dem Foto (bei eigener Bart-Textur), Hautporen, kräftigere Brauen.
- New: comparison view with fit value, bone structure, face thirds and symmetry, head search and "Use as base head". Photo to face: moustache/chin tuft detected, beard colour from the photo (with own beard texture), skin pores, stronger brows.

# v0.68.0 (Stable Release)

- Neu: Haartausch mit Haarfarbe, Vorher/Nachher, Vorlagen; Vollbart des Spenders wird bei „Bart aus“ entfernt. Haut angleichen (3D-Editor). Haar / Bart automatisch anpassen (1 Klick). Vergleichsansicht Vorher/Nachher. Foto-Haut: Glanz und Farbton an Brauen und Lidern. Tutorials in 27 Sprachen ergänzt.
- New: hair swap with colour, before/after, presets; a donor's full beard is removed with "beard off". Match skin (3D editor). Automatic hair/beard fit (1 click). Before/after comparison view. Photo skin: shine and hue on brows and lids. Tutorials extended in 27 languages.
- Enthält alle Neuerungen der Betas 0.65.1 und 0.66.0 / includes all changes of betas 0.65.1 and 0.66.0.


# v0.66.0b1 (Beta)

- Neu: Augen-Kalibrierung auf eigenem Augenmodell (Verknüpfen, Spiegeln, Mitteln, Undo/Redo, Diagnose) mit 3D-Ansichtsfenster; Cyber-Blue-Theme; 3D-Viewport-Overlay; Foto-Hilfslinien; Dashboard; Export-Prüfung; Textur-Studio; Miniface-Studio; alle neuen Texte in 27 Sprachen.
- New: eye calibration on its own eye model (link, mirror, average, undo/redo, diagnosis) with a 3D view window; Cyber Blue theme; 3D viewport overlay; photo guides; dashboard; export check; Texture Studio; Miniface Studio; all new texts in 27 languages.
- Nicht enthalten / not included: Haar-Spiegeln (blockiert), Spieltest der neuen Funktionen (auf Augen-Achsen begrenzt).


# v0.65.1b6 (Beta)

- Neu: **Team zuweisen …** im Rechtsklick-Menü der Fotoliste. Team-ID (nur Ziffern) und Teamname werden vom Nutzer eingetragen und pro Spieler-ID in `Data/face-teams.json` gespeichert; bekannte Teams stehen nach Team-ID sortiert zur Auswahl. Neue Spalte „Team“ in Fotoliste und Export-Seite.
- Neu: **Export mit einem Ordner pro Team** (`<Team-ID>_<Teamname>`, abschaltbar in den Export-Einstellungen) für Export, ZIP-Export und automatischen Export nach dem Erstellen.
- New: **Assign team …** in the photo list's right-click menu. Team ID (digits only) and team name are typed by the user and stored per player ID in `Data/face-teams.json`; known teams are offered sorted by team ID. New "Team" column in the photo list and on the Export page.
- New: **export with one folder per team** (`<team ID>_<team name>`, switchable in the export settings) for export, ZIP export and the automatic export after building.


# v0.65.1b5 (Beta)

- Neu: **Output-Ordner einlesen …** auf der Fotos-Seite. Fertige Faces (Ordner mit ID-Namen) kommen wieder in die Fotoliste. Das Originalfoto wird aus `<ID>_info.json` übernommen; fehlt es, wird die Zeile nur angezeigt und bei „Alle erstellen“ übersprungen, damit ein fertiges Face nicht aus seinem eigenen Vorschaubild neu gebaut wird.
- Neu: **Sitzung wird gemerkt.** Die Fotoliste wird beim Schließen in `Data/session.json` gespeichert und beim Start wiederhergestellt.
- Neu: **Export-Layout D – nach ID:** `…\<ID>\Asset\…\real\<ID>`.
- New: **Load output folder …** on the Photos page. Finished faces (ID-named folders) go back into the photo list. The original photo is taken from `<ID>_info.json`; without it the row is only shown and skipped by "Build all", so a finished face is not rebuilt from its own preview render.
- New: **session is remembered.** The photo list is saved to `Data/session.json` on close and restored on start.
- New: **export layout D – by ID:** `…\<ID>\Asset\…\real\<ID>`.
- Behoben: Updates ab Beta 3 wurden von den Update-Funktionen in 0.50.0, 0.50.1 und 0.51.0 abgelehnt („Unknown existing file: faceforge/touch_panel.py“). `touch_panel.py` ist wieder unverändert wie in 0.51.0; die Hautfleck-Prüfung von „Fehler automatisch beheben“ steckt jetzt in `faceforge/touch_panel_tone.py`.
- Fixed: updates since beta 3 were refused by the updaters of 0.50.0, 0.50.1 and 0.51.0 ("Unknown existing file: faceforge/touch_panel.py"). `touch_panel.py` is unchanged from 0.51.0 again; the skin-patch check of "Fix faults automatically" now lives in `faceforge/touch_panel_tone.py`.


# v0.65.1b4 (Beta)

- Neu: **Hinweisliste am Ende eines Laufs:** Was bei einem Face noch nicht zum Foto passt (Mund im Foto offen, Frisur unsicher, Foto ungleichmäßig beleuchtet, Kopfform nur ungefähr), steht gesammelt im Abschlussfenster und als `check.hints` in der Info-Datei.
- Neu: **Strengere Frisur-Auswahl:** Spender mit hochgebundenen/langen Haaren (obwohl das Foto keine zeigt), viel breiterem oder höherem Haar, schlechter Umriss-Überdeckung oder (ohne Umfärben) stark abweichender Farbe werden übersprungen; sind alle schlecht, wird der beste genommen und als „unsicher“ gemeldet.
- New: **list of hints at the end of a run:** what does not match the photo yet on a face (mouth open in the photo, hairstyle unsure, unevenly lit photo, head shape only rough) is shown together in the final window and stored as `check.hints` in the info file.
- New: **stricter hairstyle choice:** donors with hair tied back/long although the photo shows none, much wider or higher hair, a poor outline overlap or (without recolouring) a very different colour are skipped; if all are poor, the best is used and reported as "unsure".
- Neu: **Automatische Nachprüfung.** Jedes fertig gebaute Face wird gleich danach geprüft (Hautflecken, türkise Fehlerpixel) und bei Bedarf automatisch nachgebessert; das Ergebnis steht als `check` in der Info-Datei und im Protokoll („Nachprüfung: …“). Abschaltbar mit `--no-check`.
- New: **automatic post-build check.** Every face is checked right after it was built (skin patches, turquoise fault pixels) and repaired automatically if needed; the result is stored as `check` in the info file and in the log ("Nachprüfung: …"). Can be switched off with `--no-check`.
- Behoben: Die Frisur-Automatik wählte bei dunklen Haaren teils einen Spender mit weißem Haarband im Haar (z. B. lange, glatt gekämmte Haare statt kurzer, zerzauster). Spender mit hellen Streifen über der Stirn werden jetzt im Vorschaubild erkannt und übersprungen, der nächstbeste wird genommen.
- Fixed: the hairstyle automation sometimes picked a donor with a white band in the hair for dark-haired people (e.g. long slicked-back hair instead of short, tousled). Donors showing bright streaks above the forehead are now detected in the preview render and skipped; the next best is used.


# v0.65.1b3 (Beta)

- Neu: **Hautton ausgleichen**. Große helle oder rote Flecken im Gesicht (entstehen bei ungleichmäßig beleuchteten Fotos) werden beim Erstellen automatisch geglättet; gleichmäßige Haut bleibt unverändert. Abschaltbar in „Form & Licht“ (`--no-skin-even`).
- Neu: „Fehler automatisch beheben“ im 3D-Fenster gleicht jetzt auch Hautflecken aus, nicht nur türkise Pixel.
- Neu: `tools/fix_faces.py` prüft einen ganzen Face-Ordner und bessert auffällige Faces automatisch aus (mit `--dry-run` nur Bericht). Frühere Nachbearbeitungen bleiben erhalten.
- Neu: **Ergonomischere Kopfformen / Lächeln und offener Mund.** Bei breitem Lächeln oder offenem Mund im Foto werden Kiefer, Wangen und Nasenflügel in der Formanpassung gedämpft, jede Anpassungsstufe darf den Kopf weniger weit vom Spender-Kopf wegschieben (Obergrenze 45 mm), und Lachfalten und Mundverzerrung werden nicht mehr auf den neutralen Kopf gemalt (Lippen- und Schnurrbartbereich bleiben). Der Mund selbst behält die geschlossene Form des Spender-Kopfs: seine Lippenpunkte bleiben fest, die Verschiebung wird um den Mund sanft ausgeblendet und die Lippen kommen aus der Spender-Textur, ohne Zähne und Zunge aus dem Foto.
- New: **even out skin tone**. Large pale or red patches (from unevenly lit photos) are smoothed automatically when building; even skin stays unchanged. Can be switched off in "Shape & light" (`--no-skin-even`).
- New: "Fix faults automatically" in the 3D window now also levels skin patches, not only turquoise pixels.
- New: `tools/fix_faces.py` checks a whole face folder and repairs conspicuous faces automatically (`--dry-run` only reports). Earlier touch-ups are kept.
- New: **more plausible head shapes / smiles and open mouths.** With a broad smile or open mouth in the photo, jaw, cheeks and nose wings are damped in the shape fit, every fit pass may push the head less far from the donor head (45 mm limit), and smile lines and mouth distortion are no longer painted onto the neutral head (lips and moustache area are kept). The mouth itself keeps the donor head's closed shape: its lip points stay fixed, the displacement fades out around the mouth and the lips come from the donor texture, without teeth and tongue from the photo.


# v0.65.1b2 (Beta)

- Behoben: Die Restzeit-Schätzung misst die Geschwindigkeit ab dem ersten Fortschrittswert. Ein fortgesetzter Frisuren-Index (nach „Anhalten“) zeigte vorher eine viel zu kurze Restzeit.
- Fixed: the remaining-time estimate measures speed from the first progress value on. A resumed hairstyle index (after "Stop") used to show a far too short remaining time.


# v0.65.1b1 (Beta)

- Neu: Fortschrittsleiste, Status und Zeitanzeige liegen jetzt fest am unteren Fensterrand und sind auf jeder Seite und bei jeder Fensterhöhe sichtbar (vorher unter den Schaltflächen und bei kleinen Fenstern abgeschnitten).
- Neu: Restzeit-Anzeige („Restzeit: ca. mm:ss“) neben der verstrichenen Zeit: beim Erstellen der Faces, beim einmaligen Aufbau des Frisuren-Index, bei der Face-Ordner-Prüfung, im Nachbearbeiten-Fenster, beim Einlesen der Assets sowie in den Face-Pack- und Qualitätsfenstern. Texte in allen 27 Sprachen.
- New: progress bar, status and timer are now fixed at the bottom edge of the window and visible on every page and window height (before they sat below the buttons and were cut off in small windows).
- New: remaining-time display ("Remaining: about mm:ss") next to the elapsed time: when building faces, during the one-off hairstyle index build, in the face-folder check, in the touch-up window, when reading assets and in the face-pack and quality windows. Texts in all 27 languages.


# v0.65.0

- Neu: Teile-Ansicht im 3D-Fenster (Kopfhaut, Haar, Bart getrennt sichtbar); Bart und Haar lassen sich auf einer Arbeitskopie leicht anpassen (Experiment, im Spiel nur an einem Face geprüft); Bart-Erkennung auch für Bärte, die mit Koteletten zusammenhängen.
- New: parts view in the 3D window (scalp, hair, beard shown separately); hair and beard can be adjusted slightly on a working copy (experimental, checked in the game on one face only); beard detection also for beards connected to sideburns.


# v0.60.0

- Neu: Haken „Original“ im 3D-Fenster zeigt den gespeicherten Stand; neuer Hilfe-Abschnitt zu Galerie, 3D im Hauptfenster und Drag-and-drop; Messwerkzeug; Hauptprogramm aufgeteilt (Verhalten unverändert).
- New: "Original" toggle in the 3D window shows the saved state; new help section on gallery, 3D in the main window and drag and drop; measuring tool; main program split into modules (behaviour unchanged).


# v0.52.0

- Neue Designs Studio hell/dunkel, Galerie, 3D im Hauptfenster, Drag-and-drop, automatische Reparatur türkiser Hautpixel.
- New Studio light/dark designs, gallery, 3D in the main window, drag and drop, automatic repair of turquoise skin pixels.


# v0.51.1

- Erklärungstexte für Unterfenster, neue Hilfe-Abschnitte, Übersetzungslücken und abgeschnittene Texte behoben.
- Explanations for subwindows, new help sections, translation gaps and cut-off texts fixed.


# v0.50.1

- **Dunkle Augen bei neu erstellten Faces:** Schatten aus dem Foto in den Augenhöhlen werden beim Erstellen aufgehellt. Bereits erstellte Faces dafür neu erstellen.
- **Fixed:** dark eyes on new faces; shadows the photo brings into the eye sockets are lifted while building. Rebuild existing faces to apply.


# v0.50.0 – Stable Release

- **3D-Sculpting:** Verschieben, Glätten, Aufblasen, Abflachen, X-Symmetrie, Rückgängig; gespeichert wird immer als Kopie.
- **Nacharbeit im 3D-Fenster:** Farb- und Formregler, Retusche-Pinsel direkt am Modell, Rückgängig, „Übernehmen“.
- **Befehlsfeld:** z. B. „Haare weg“, „Kinnbart“, „Nase schmaler“; Hilfe mit Befehlsliste in 27 Sprachen.
- **Automatik:** entfernt türkise Farbfehler in der Hauttextur.
- **Ohne Haare** (früher „Glatze“): entfernt jetzt auch die gemalten Haare.
- Formregler brechen bei Köpfen mit Pony nicht mehr ab.


# v0.50.0b9 – Beta 9 (Foto Studio in allen Sprachen)

- Foto Studio: alle Texte sind jetzt in den 27 Sprachen von FaceForge vorhanden.
- Photo Studio: all texts are now available in all 27 FaceForge languages.

# v0.50.0b8 – Beta 8 (Schattenkorrektur)

- Foto Studio: Schatten im Gesicht werden deutlich stärker aufgehellt; die Augen bleiben wie im Original.
- Photo Studio: stronger face shadow lift; eyes are kept as in the source.

# v0.50.0b7 – Beta 7 (Foto Studio und Update-Reparatur)

- Update von älteren Versionen repariert: Das Release enthält kein Manifest mit abweichenden Prüfsummen mehr; es wird das vollständige Update-ZIP geladen.
- Update repaired for older versions: no more manifest with mismatching checksums; the full update ZIP is downloaded.

## V 0.51

### Neu
- Neues Design „Cyber Blue“ mit fester Seitenleiste und sechs Bereichen: Start & Projekte, Face Editor, Assets, 3D Workspace, Export, Einstellungen.
- Startseite mit Schnellzugriff, Status und Projektverwaltung.
- Face Editor mit gruppierten Optionen (Grundlage, Haare & Bart, Form & Licht, Vorschau & Ergebnis).
- 3D Workspace: alle fertigen Faces aus der Liste und dem Ausgabeordner direkt in 3D öffnen.
- Eigener Export-Bereich mit Fortschrittsanzeige und Verlauf der Vorgänge.
- Einstellungen in Kategorien.
- Erklärungstext in jedem Bereich und neue Abschnitte in der Hilfe (F1), in allen 27 Sprachen.
- Tastenkürzel: Strg+1 bis Strg+6, Strg+O, Entf (entfernt nur aus der Liste). Kontextmenü in der Fotoliste.

### Behoben
- Die Schaltflächen der Hilfe werden nicht mehr aus dem Fenster gedrängt.

### Hinweise
- Beim ersten Start wird einmalig das neue Design gewählt. Die bisherigen Designs bleiben unter Einstellungen → Allgemein wählbar.
- Projekte, Faces und Einstellungen bleiben erhalten. Update von allen Versionen ab 0.44.
- Die neuen Übersetzungen sind nicht muttersprachlich geprüft.
- Nicht im Spiel getestet.

## Deutsch

- Der Dialog **Bild verbessern** zeigt Original und natürliche Korrektur nebeneinander und bietet einen Stärke-Regler mit aktualisierbarer Vorschau.
- Lokale Schatten werden auf der LAB-Luminanz zurückhaltend angehoben; neutrale Bildbereiche können für einen milden Weißabgleich genutzt werden. Bei verfügbarem MediaPipe-Modell wird die bestehende gesichtsbezogene Lichtnormalisierung wiederverwendet.
- Das Original bleibt unverändert. Verbesserte Bilder werden atomar als separate PNG-Kopie in `_optimized` gespeichert. Vorschau und Speicherung laufen im Hintergrund.
- AI Reconstruction ist sichtbar, aber deaktiviert, bis ein geprüftes Modell samt Adapter und Lizenzfreigabe integriert wurde. Es werden keine Gesichtsdetails synthetisiert.
- Technische Bestandsaufnahme und Grenzen sind in `docs/Phase-1-Audit-und-Phase-2-Fotoverbesserung.md` dokumentiert.

## English

- **Enhance image** now opens a before/after comparison for natural correction, with an adjustable strength and refreshable preview.
- Broad shadows are conservatively lifted in LAB luminance; neutral image regions may be used for a mild white-balance adjustment. When the MediaPipe model is available, the existing face-aware light normalization is reused.
- The source remains untouched. Enhanced images are atomically saved as separate PNG copies in `_optimized`. Preview and saving run in background threads.
- AI Reconstruction is visible but disabled until a verified model, adapter and license review are in place. No facial details are synthesized.
- The technical audit and limitations are documented in `docs/Phase-1-Audit-und-Phase-2-Fotoverbesserung.md`.

# v0.50.0b6 – Beta 6 (Bugfixes and native eye settings)

## Deutsch

- Der Speichervorgang der Einstellungen wendet die konfigurierte Fenstergröße nicht mehr sofort auf das laufende Haupt- oder Editorfenster an. Die Fenstergrößen-Vorgaben werden gespeichert und bei der nächsten Fenstererstellung verwendet; dadurch bleibt die aktuelle Größe und Position beim Speichern erhalten.
- Initialisierung des Alpha-Kanals in der Bildverbesserung korrigiert. RGB-Bilder ohne Alphakanal können auch im Vergrößerungspfad verarbeitet werden; RGBA-, LA- und Palettenbilder mit Transparenz behalten ihren Alphakanal.
- Face-Pack-Verwaltung erhält eine OK-Schaltfläche neben Abbrechen. OK bleibt während Hintergrundoperationen deaktiviert und schließt anschließend ohne erneute Indexierung oder unnötige Schreibvorgänge.
- Der 3D Workspace erhält einen Augen-Editor für native PES-`face_diff.bin`-Werte: Augapfel-Skalierung, vertikale/horizontale Ausrichtung und Position beider Augen. Gespeichert wird nur in den bekannten FACE-v5-Feldern; vor jedem Schreibvorgang wird `face.fpk` mit Zeitstempel gesichert. Die vom Spiel extern bereitgestellte Augapfel-Geometrie wird in der aktuellen Vorschau noch nicht gerendert und muss im Spiel geprüft werden.

## English

- Saving settings no longer reapplies the configured window size to the live main or editor window. Window-size preferences are persisted for the next window creation, preserving the current size and position when Save is pressed.
- Fixed alpha-channel initialization in image enhancement. RGB images without alpha now work on the upscaling path; RGBA, LA and palette images with transparency retain their alpha channel.
- Added an OK button beside Cancel in Face Pack Manager. OK is disabled while background work is running and then closes without an extra index scan or unnecessary writes.
- The 3D Workspace adds an editor for native PES `face_diff.bin` values: eyeball scale, vertical/horizontal rotation and both eye positions. Only known FACE v5 fields are written; `face.fpk` is backed up with a timestamp before each write. The eyeball geometry supplied externally by the game is not rendered by the current preview and still requires in-game verification.

# v0.50.0b5 – 3D Workspace Hotfix (Beta 5)

## Deutsch

- Behebt einen `KeyError: '3d_png'` beim Öffnen der 3D-Vorschau auf Deutsch oder Englisch. Alle fünf neuen Workspace-Beschriftungen sind in der Hauptprogramm-Übersetzungstabelle ergänzt.
- Sprachdateien werden beim Laden zuverlässig geschlossen. Der Regressionstest prüft die tatsächliche Übersetzungsfunktion des Hauptprogramms in allen 27 Sprachen.
- Praktisch geprüft: 3D-Fenster und Gesichts-/Haartextur des nativen Faces 2388.

## English

- Fixes `KeyError: '3d_png'` when opening the 3D preview in German or English. All five new workspace labels are now included in the main application's translation table.
- Language files are closed reliably after loading. Regression coverage exercises the application's actual translation function in all 27 languages.
- Verified with native face 2388 in the desktop workspace, including face and hair textures.

# v0.50.0b4 – Player Creation Studio (Beta 4)

## Deutsch

- Auswahl und Isolation einzelner nativer renderbarer Meshes bei gleichbleibender Kamera.
- UV0-Overlay auf der Basistextur, Mesh-Statistiken und vier Lichtpositionen für Materialvorschau.
- Automatische Kamera-Drehung und asynchrone PNG-Ausgabe mit 1024 × 1024 Pixeln; vorhandene Dateien werden geschützt.
- Scrollbare Mesh- und Texturlisten; neue Beschriftungen in allen 27 Sprachen.
- Architektur-Audit und Plan für das Player Creation Studio in `docs/Player-Creation-Studio.md`.

## English

- Select and isolate individual native renderable meshes while retaining the camera framing.
- UV0 overlay on the base texture, mesh statistics and four material-preview light positions.
- Turntable rotation and asynchronous 1024 × 1024 PNG export with exclusive file creation.
- Scrollable mesh and texture lists; new labels in all 27 languages.
- Player Creation Studio architecture audit and implementation roadmap.

# v0.50.0b3 – 3D Workspace (Beta 3)

## Deutsch

- Nativer 3D-Arbeitsbereich im Face Editor und Asset-Browser, mit freier Rotation, acht Kameraansichten, Zoom und Pan.
- Textur-, Solid-, Drahtgitter- und Materialvorschau, native Mesh- und Texturinformationen. FPK-/FMDL-Dateien und Face-Ordner auswählbar.
- Temporäre Editor-Form- und Farbkorrekturen werden in der 3D-Vorschau aktualisiert. Aktive Asset-Browser-Auswahl synchronisiert das offene Fenster.
- CPU-Rasterizer für Vorschauen mit gebündelter Dreiecksverarbeitung; keine neue Pflichtabhängigkeit.
- Bartfilter und optionale alphabetische Sortierung der Editor-Galerie; einheitliche texturierte Asset-Vorschauen.
- Face-Pack-Suche, alphabetische Liste, Status-/Fehler-/Dublettenauswahl; vollständige Pack-Dubletten bei verfügbaren Inhaltsdigests.
- Sicherer Rückimport einer nativen Blender-Arbeitskopie in ein neues PES-Zielverzeichnis.
- Neue 3D-Beschriftungen in allen 27 Sprachen.

## English

- Native 3D workspace in the editor and asset browser, with free rotation, eight camera presets, zoom and pan.
- Textured, solid, wireframe and material views, mesh/texture information and selection of native face folders, FPK and FMDL files.
- Live preview of temporary editor shape and colour changes; open workspace tracks the asset browser selection.
- Batched CPU triangle rasterizer for previews. No new required dependency.
- Beard filter and optional alphabetical editor gallery sorting; consistent textured asset previews.
- Pack search, alphabetical listing, status/issues/duplicate filters, full-pack duplicate matching when content digests are available.
- Validated Blender native output import into a new PES directory.
- New 3D labels in all 27 languages.

Limitations: preview uses simplified CPU lighting and native base textures. Game shaders and arbitrary independent native mesh combinations are not implemented. Blender itself and game integration require external applications.

# v0.50.0b2 – Hairstyle previews and responsive window layout

- DE: Direkt passende texturierte Vorschauen für Kurz, Mittellang, Lang, Volumen, Zopf/Dutt, Buzz Cut und Glatze, mit Suchfilter und Seitenwechsel. Originalvorschläge bleiben in Alle verfügbar. Einstellbare Fenstergrößen für Hauptfenster und Face Editor. Responsive, kompaktere Einstellungen und bedarfsabhängige Scrollleisten; überlappende Einstellungsgruppen behoben.
- DE: Aktive Face-Packs individuell auswählbar, optionales Mengenlimit und automatische periodische Suche mit einstellbarem Intervall. Neue Packs können direkt aus Einstellungen erkannt werden; inaktive Packs bleiben gespeichert. Aufgefrischtes globales Designsystem, neue Karten, Auswahlzustände und Pack-Fortschritt. Leere Asset-Ansicht mit direktem Einstieg in die Pack-Verwaltung; fehlenden Abbrechen-Übersetzungsschlüssel korrigiert.
- EN: Textured category previews, paginated results, selection in the existing editor and asset browser. Adjustable main/editor window dimensions, responsive settings, and scrollbars only where needed. Fixed overlapping update and pack settings. Active face-pack selection and configurable limit, periodic discovery and direct settings scan. Refreshed all themes, branding, panel cards, selected tiles and pack progress dashboard; explicit import entry when the Assets index is empty and fixed missing cancel translation.

# v0.50.0b1 – Hair, Quality, Packs & Performance

## Deutsch

- Erweiterte Haar- und Bartansicht mit Farbvergleich, Farbpresets, separater Bartfarbe für geeignete Texturen und Qualitätsbericht.
- Selektives Einlesen von Packs und einzelnen Faces, automatische Erkennung, Inhaltsdubletten und dauerhaft gespeicherte Auswahl.
- Sichere Ergänzung fehlender FTEX aus einem eindeutig passenden Original-FPK nach Bestätigung.
- Datei-Dry-Run, SHA-256-Abgleich, selektive Sicherung und Installation; optionale Manifest-Downloads.
- Modernisierte Tk-Oberfläche, drei Themes, größere Editor-Vorschau, 27 Sprachressourcen.
- CPU/GPU/Automatik, vorhandenes OpenCL, CPU-Fallback, CPU-Parallelität, Cache-Limit, RAM-Arbeitsbudget bis 16 GB und optionales CPU/GPU/RAM-Verlaufsdiagramm.

## English

- Advanced hair and beard browsing, colour comparison and presets, independently referenced beard textures, quality reports and safe missing-texture repair.
- Selective face-pack indexing, content duplicate checks, automatic recognition and persistent preferences.
- File dry-run, SHA-256 comparison, selective backup and installation with optional manifest downloads.
- Refreshed Tk design, all three themes, larger editor preview and 27 language resources.
- Automatic/CPU/GPU processing, OpenCL and CPU fallback, CPU parallelism, preview cache budget, 16 GB RAM option and optional CPU/GPU/RAM chart.

# v0.49.2

- Update backups now cover only replaced program files and the settings file needed for rollback. Personal libraries, projects, models and output folders remain in place.
- Update-Sicherungen enthalten nur ersetzte Programmdateien und die Einstellungsdatei für die Rücknahme.

# v0.49.1

## Deutsch

- Radierer und Tupfer im Face-Editor funktionieren wieder. Der separat gestartete Vorschauprozess lädt das Retuschemodul auch im isolierten Python-Modus.

## English

- Restored the Eraser and Dab tools in the Face Editor. The separate preview process now loads the retouch module in isolated Python mode.

# v0.49

- Import and export multiple FaceForge projects as a named team archive, keeping their assets and saved project history.

- New Face & Hair Asset Browser for configured native PES libraries, with search, filters, previews, validation, favourites, categories and recently used assets.
- Apply an exact asset folder as base face or a compatible hair donor through the existing build controls.

- Complete portable Windows and source archives, separate in-place update and SHA-256 checksums.
- German and English translation resources included alongside the other 25 languages.

# v0.48

- ZIP-Updates direkt aus den Einstellungen installieren. Die Windows-Dateiauswahl öffnet den konfigurierten Windows-Download-Ordner.
- Stabile GitHub-Releases können passende Update-ZIPs herunterladen und durch dieselbe Prüfung und Installation führen.
- Versioniertes Updateformat mit SHA-256, strikter Dateiliste und direkten Versionssprüngen ab 0.44 beta.
- Verifiziertes Backup für Programmdateien und Benutzerdaten, Fortschrittsanzeige, Update-Verlauf, Wiederherstellung und Neustart.
- Die Windows-Startdatei kann nach einem unterbrochenen Dateiaustausch die vorherige Installation wiederherstellen.
- Neue Update-Oberfläche in 27 Sprachen und den drei vorhandenen Themes.

# v0.47

- Neuer Projekt-Tab mit Vorschau, Suche, Sortierung, Filtern und Projektmetadaten.
- Face-Projekte übernehmen Fotos, FPK- und FTEX-Dateien, verwendete Donors, Regler, Retusche, Zoom, Bildposition und Editorhistorie.
- Einstellbares Autosave ohne erneute Schreibvorgänge für unveränderte Stände und Wiederaufnahme des zuletzt geöffneten Projekts.
- Benannte Versionen, automatische Versionsstände, Backups, Vergleich und Wiederherstellung mit Sicherung des aktuellen Stands.
- Portables Projektarchiv (.ffproject), formatgeprüfter Import mit eigener ID sowie Integritätsprüfung und Reparatur anhand verifizierbarer Arbeitsdateien.
- Projektverwaltung in allen 27 Sprachen und den vorhandenen drei Themes. Tests für Projektformat, Autosave, Dateizugriffe, Versionen und Editor-Regressionen.

# v0.46

- Vorher/Nachher nebeneinander oder mit beweglicher Trennlinie. Die Ansichten teilen Zoom, Position und Renderausschnitt.
- Einpassen, 100 % sowie Zoom per Mausrad oder Schaltfläche. Die Vorschau verwendet für Ansichtsänderungen vorhandene Renderbilder.
- Undo/Redo mit Strg+Z und Strg+Y für Farb- und Formregler und für Retusche. Reglerbewegungen per Maus zählen jeweils als eine Änderung.
- Hautkontrast, Sättigung, Farbton und Schärfe ergänzen die vorhandene Helligkeit und Farbtemperatur. Farbwerte und Originalzustand sind separat rücksetzbar.
- Bearbeitungsprofile für Farb- und Formwerte mit versionierter JSON-Datei, Namensverwaltung und Validierung.
- Farb-, Form- und Retuschewerte werden beim Anwenden auf Basis der gesicherten Originaldateien verarbeitet. Unveränderte FTEX- und FPK-Dateien werden bytegenau übernommen.
- Nachbearbeitung in allen 27 Sprachen und den drei vorhandenen Themes. Automatisierte Tests für Vorschau, Dateispeicherung, Profile, Eingabeprüfung und bestehende Retusche.

# v0.45.1

- Die automatische Frisurensuche berücksichtigt nur Spender aus den aktuell eingestellten Face-Ordnern. Alte Cache-Pfade blockieren den Build nicht mehr.

# v0.45

- Vorschau für Form- und Farbregler in der Nachbearbeitung, mit kurzer Verzögerung während des Ziehens.
- Anwenden speichert Form und Farbwerte. Frisurwechsel und Glatze bauen das Gesicht mit der gewählten Einstellung neu und übernehmen die Reglerwerte.
- Vorhandene Ergebnisbilder und Frisurenkacheln bleiben sichtbar. Fehlende Frisurenkacheln können in der Nachbearbeitung erzeugt werden.
- Kleine Bilder und DDS-Minifaces werden beim Import verbessert. Der Team-Import wartet auf die Aufbereitung.
- Neue Installationen verwenden Data, Faces und Output. Downloads nimmt das Update-Archiv auf.
- Update-ZIP zum Überkopieren. update.bat sichert ersetzte Dateien und entfernt das installierte Archiv aus Downloads.
- Verbesserter Textkontrast im hellen Design.
