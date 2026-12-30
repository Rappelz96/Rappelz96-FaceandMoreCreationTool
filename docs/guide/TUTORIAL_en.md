# Rappelz96 FaceandMore CreationTool – Beginner's tutorial

**Rappelz96 FaceandMore CreationTool** builds faces for PES 2021 / Football Life (Windows) from photos. This tutorial takes you from installation to a finished face in the game. It describes version **0.69.0 (beta)**.
German: [TUTORIAL_de.md](TUTORIAL_de.md)

> **Please note**
> - The program needs **your own PES face folders** (faces and hairstyles). Game files, `Player.bin` and player photos are not included.
> - Rappelz96 FaceandMore CreationTool **never touches your game folder**. You copy finished faces into it yourself. Make a backup first.
> - Menu names can differ slightly in your language or version. There are 27 languages (Settings → General).

---

## 1. Installation

1. Download the complete Windows package from **Releases** on GitHub and extract the **whole folder** to a place you can write to (not "Program Files").
2. Start `Rappelz96-FaceandMoreCreationTool.exe` or `Start_FaceForge.bat`. You do not need to install Python.
3. For a new beta use a **new folder** so your old version stays intact.

## 2. First start: settings

Open **Settings**. The wizard sets everything up step by step. These matter most:

- **Paths:** face folders (the PES faces Rappelz96 FaceandMore CreationTool takes heads and hairstyles from), the **output folder** for finished faces, and optionally `Player.bin`. "Check" finds incomplete face folders.
- **Face packs:** the more faces are read in, the better the suggestions for head and hairstyle.
- **Performance:** CPU or GPU, memory and cache limits.
- **General:** language and design (including **Cyber Blue**).

The **home page (dashboard)** then shows recently edited faces and projects, latest exports and a system diagnosis. Red marks there show missing parts, for example a model.

## 3. Building a face from a photo

1. Open the **Photos page** and drag photos into the list (or add them).
2. Enter the **player ID** and name for each photo. The ID becomes the face's folder name.
3. Pick a **good photo**: frontal, evenly lit, face large in the picture, mouth closed. Side photos help additionally.
4. **"Guides"** over the photo show whether the face sits straight (oval, eye line, centre line, thirds lines). If the photo is tilted, the tilt is shown.
5. Start **Build** for the selected faces or **Build all**. Progress and estimated time left are shown at the bottom. The remaining time gets more accurate after the first finished face; the program remembers the time per face.
6. At the end a window lists **hints**, for example "mouth open in the photo" or "hairstyle unsure". Take them seriously: they tell you where the face does not match the photo yet.

Finished faces are in the **output folder**, one folder per ID. **"Load output folder …"** brings them back into the list later.

## 4. Touch-up (editor)

Right-click a face → **Touch up**.

- Sliders for **colour** (brightness, contrast, warmth, saturation, hue, sharpness, hair) and **shape** (head roundness, chin, nose, eye spacing …).
- **Before/after** shows your changes side by side or split.
- All values are **always absolute from the original state**. Nothing adds up, and setting everything to zero brings the face back.
- **Profiles:** save good settings as a profile and load them on other faces.
- **Profile on several faces:** select several faces in the photo list → right-click → **"Apply profile to selection …"** → choose a profile. You get progress and a report, and **Undo** restores the old values.
- **Retouch brush**, **fix skin blotches automatically** and **even out skin tone** are available for the skin.
- After shape changes, check the **eyes** (see 6).

## 5. The 3D window

Open a face in the **3D workspace**.

- **Controls:** left mouse button rotates, right moves, mouse wheel zooms. View chips (front/left/right/top) are at the top right, a small bar with reset, zoom, wireframe and PNG at the bottom.
- **Compare** (check box) shows the saved state.
- **Parts:** scalp, hair and beard can be shown separately.
- **Adjust hair / beard:** small moves, scaling and rotation with protection against gaps to the skin. Deliberately limited (±5 mm, 95–105 %, ±5°).
- **Sculpting brush:** tick the box, choose a brush, drag with the left button, save with **"Save copy"**. Your original is not overwritten.

## 6. The eyes

In the 3D workspace open the **eye editor**. The values are **game offsets** of the eye bones.

- **Height (X):** positive = **up**, negative = down. *Verified in game.*
- **Depth (Y):** positive = **backward**. *Verified in game.*
- **Distance (Z):** opposite for right and left eye. *Inferred from pictures, not measured in game.*
- A step of 0.005 is already clearly visible. **Link** makes the left eye follow the right one mirrored. There are also mirror, average, undo/redo (Ctrl+Z / Ctrl+Y) and a diagnosis.
- **"3D view …"** shows five views (front, side, angled, right eye, left eye). Grey dots are the starting state, blue ones the current state. The dots mark the eye bones, not the visible eyelid opening; the two can be about a centimetre apart.
- A **backup** of `face.fpk` is written before saving (folder `FaceForge-backups`).

## 7. Texture Studio

In the 3D workspace: **"Texture Studio …"**.

- On the left the list of all of the face's textures, at the bottom a strip of small thumbnails (a click selects).
- **Channel** RGBA / RGB / R / G / B / A shows the raw data. What the channels of the normal, specular and roughness textures mean is not interpreted by the program.
- **Before/after slider** (if an original texture exists).
- **Export as PNG** and **Import PNG into a copy**: edit the PNG in an image editor. The import creates a **copy of the face** and replaces the texture there, only at the **same size**. The original stays untouched.
- *Verified in game:* an imported texture (blue-tinted skin) shows up in the game. Rewriting changes pixels only slightly (compression noise).

## 8. Miniface Studio

The miniface is the small player picture in the line-up and the player card. In the 3D workspace: **"Miniface …"**.

1. On the left you see the current miniface, on the right the new one.
2. **Choose photo …** The program finds the face and cuts the person out.
3. Use **Zoom** and **Shift** to set the framing.
4. **Save** writes `player_<ID>.dds` (256×256, DXT5). An existing miniface is first backed up as `.backup-<time>`.
- *Verified in game:* format, path and transparency work. In a mod the file lives at `common\render\symbol\player\<ID>.dds`.

## 9. Assets, projects, teams

- **Assets:** browse existing faces and hairstyles with previews, search, categories, colour filter and favourites. One click takes over a hairstyle.
- **Projects:** store faces with their sources and editor state, with autosave and versions. Projects can be passed on as an archive.
- **Assign team …** (right-click): you type team ID and team name yourself, Rappelz96 FaceandMore CreationTool does not read teams from the game. On export this can become **one folder per team**.

## 10. Export

Open the **Export page**, select the faces and choose:

- **To a folder** or as a **ZIP**. The **layout** sets the folder structure (A to D, for example by ID). If a miniface exists it is copied along.
- Before every export the **export check** runs: broken or incomplete faces, missing textures, duplicate or invalid IDs and existing targets. **Errors** stop the export, **notes** ask first. An existing target is replaced only after confirmation, the old version stays next to it as a `.backup` folder.
- Then **you** copy the face folder into your game's mod folder, for example `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`. Reload in the game; if in doubt, leave the player screen and open it again.

## 11. Updates and backups

- **Settings → Rappelz96 FaceandMore CreationTool updates:** look for updates, install from the web or from a ZIP. A backup is made before installing, and a backup can be restored.
- **This is a beta.** Back up important faces yourself first.

## 12. When something goes wrong

| Problem | What helps |
|---|---|
| Face does not look like the photo | Read the hint list, use a better photo (frontal, even light), correct it in the editor. |
| Skin has blotches or turquoise spots | "Fix faults automatically", even out skin tone, retouch brush. |
| Hairstyle does not fit | Pick another one in the Assets browser, or "Adjust hair / beard" for small corrections. |
| Eyes look wrong | Eye editor, small steps, check with the 3D view. |
| Export stops | Work through the check's list (missing texture, duplicate ID, target exists). |
| Nothing changes in the game | File in the right mod folder? Right ID? Leave the player screen and open it again. |
| Models missing (dashboard shows ✗) | Add the model files to the package's `models` folder as described in the help. |

## 13. What is verified in the game

Status 0.69.0, checked on one face:

- **Verified:** eye axis X (up) and Y (backward), the Texture Studio's texture import, the miniface file.
- **Tested but not verified in game:** all other features, including adjust hair / beard, profiles for several faces, export check.
- **Not included yet:** hair mirroring (hair and beard share vertices and bones, the assignment is not verified).

Please report feedback and bugs as an issue on GitHub.

## 14. New in version 0.68

- **Hair swap:** Puts the hair (and, if you want, the beard) of another face on your face. The hair colour can be chosen, also freely with the colour picker. “Before / after” toggles the view, and good settings can be saved as a preset. With “Take the donor’s beard” off, even a full beard stays away.
- **Match skin:** In the 3D workspace the button “Match skin …”. It evens out skin tone, shine and colour on brows and lids, shows a preview on the 3D head and writes the result into a copy.
- **Adjust hair / beard automatically:** The button “Adjust automatically (1 click)” sets the sliders for you. Undo it with Ctrl+Z.
- **Comparison view:** Photo and face can be laid over each other or side by side. It also shows, as before / after, what a change did to the face.
- **Skin from photos:** Shine and orange tones on brows and lids are toned down when a face is made, and the colour is matched to the rest of the skin.
- **State of testing:** Confirmed in game: skin shine and colour on brows and lids, hair swap with and without a full beard. Only tested, not seen in game: Match skin, the automatic slider fit, the comparison view, hair swap presets.

## 15. New in version 0.69

- **Fit in the comparison view:** one value shows how well the head fits the photo, with the bone structure (cheekbones, forehead, chin, nose bridge), face thirds and symmetry apart.
- **Search for a better head:** skin tone first, then shape. "Use as base head" sets the found head as the base for new faces.
- **Photo to face:** moustache and chin tuft are detected, the skin gets fine pores, pale brows become stronger. The beard colour from the photo only applies to donors with their own beard texture.
- **Status:** seen in game: head search with matching skin tone. Only tested: pores, brows, beard colour, new measuring points.

## 16. New in version 0.69.1

- **Sharper 3D view:** when you stop turning, the picture is re-rendered larger in the background in two stages. In Settings → Performance choose "3D view": Fast, Balanced or Highest quality.
- **Graphics card:** with the `moderngl` package the graphics card helps draw the 3D picture; otherwise the CPU is used automatically. Mode "CPU" or "Energy saving" switches the graphics card off.
- **Hairstyle preview:** in the 3D window "Swap hair" pick a category (Short, Medium, Long, High volume, Ponytail/bun, Buzz cut, Bald, Beard), see previews and put a hairstyle on your face. "Add hairstyle folder …" fills the categories with more folders.
- **Loading progress and OK:** while previews load and while a style is computed, a bar in the window and in the status line of the 3D page shows the progress. "OK" writes the chosen hairstyle into a copy and closes the window; the original stays unchanged.
- **Team in the Face Editor:** in the "Base" card type the team ID and team name and click "Take" – it applies to the marked faces. In "Find player" the team sits next to the player ID; double-clicking the "Team" column opens "Assign team".
- **Commands and help in the 3D window:** the "Help and commands" button is always visible. Type e.g. "warmer skin", "bigger ears", "wider mouth", "eyes closer", "match skin" or "swap hair". "Fit automatically" works with one click, also without a selection.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Fit skin tone to the photo** / **Soften brows** (on by default): after the build the skin tone is measured against the photo and adjusted, brows that are too dark are softened.
- **Smooth skin patches** / **Even out eye rings** (off by default): for high-contrast photos; smooths skin patches and evens out dark eye rings.
- **Beard, hair, light:** your face gets the hair donor’s full beard only when the photo itself shows one; moustache and chin beard come from the photo. Long light hair is no longer darkened. Evening the skin tone now keeps the photo’s light and shadow.
- **Pick the best of 8 hairstyles (takes longer):** With automatic hair the tool builds 8 variants (about 4 minutes per face) and keeps the best match.
- **Compare variants** – in the Face Editor: shows all variants with notes on what differs from the photo. “Use this one” rebuilds the face with that hairstyle.

## 18. New in version 0.71

- Automatic: hair strands painted on the base head's forehead are removed. Light blond is measured from the light part of the hair.
- **Check quality** (Face Editor): shows whether the files are complete, what differs from the photo and what you can do. It does not confirm the look in the game.
- The variants window shows your photo first for comparison.

## 19. New in version 0.72

- Hairstyle choice: donors with hanging braids or strands are left out when your photo shows none.

## 20. New in version 0.73

- With a graphics card the 3D view is much faster and stays sharp while turning. Without one it works as before.

## 21. New in version 0.74

- After an update a window shows what is new; open it again from Help (F1). A button there copies system information for bug reports.

## 22. New in version 0.75

- On the “Export” page only the “Install into game” button installs into the game now: it keeps replaced files, can undo, and offers to add the missing line to sider.ini.
- Buttons that existed twice are gone: use the sidebar, the header and F1.
- Updates are looked for at most every 12 hours; a new version shows as a button at the bottom right.
- In low windows the layout is tighter, so that less scrolling is needed.

## 23. New in version 0.76

- The face pack window shows the stored list at once and checks for changes much faster. "Scan for new packs now" checks again on request.

## 24. New in version 0.77

- Settings now have a "Performance preset". "Automatic" follows your PC; if you change the 3D view or the cache yourself, your values stay. Built faces are the same with every preset.

## 25. New in version 0.78

- On small or scaled screens, windows and 3D tools now fit: buttons move to a second line and tall columns can be scrolled.

## 26. New in version 0.79

- After an action the status line shows whether it finished or failed, with a percentage where something is counted. Installing into the game has a progress bar.

## 27. New in version 0.80

- Dialogs and tool windows open where you left them; resizable ones also keep their size.

## 28. New in version 0.81

- "1-click face" (start page and photo bar): pick photos and get finished faces. Nothing is installed into the game.
- Too dark or warm-tinted photos and hard shadows on one side of the face are evened out before colours are read; your photo file stays unchanged.

## 29. New in version 0.82

- The 3D workspace has a “Hair Studio” tab: pick a hairstyle from your face library, set colour, position and size, keep it as a preset and save it with “Write to a copy”. Without a graphics card the head now turns much more smoothly.

## 30. New in version 0.83

- With the FLAME option, a smile or open mouth in the photo is partly taken out of the head shape.

## 31. New in version 0.84

- Players are recognised better from the file name (spellings, word order, initials). The status column shows uncertain or ambiguous hits; double-click to choose the player and Rappelz96 FaceandMore CreationTool remembers it. With “Own hairstyle from the facepack” (hair “automatic”) the hair of that player's face is used when it is usable. It may be older than your photo.

## 32. New in version 0.85

- Whole team: sub-folders are teams. A preview shows what will be built; you can set teams, exclude photos and choose players. Faces go to output/team/ID; existing ones are skipped. 3D workspace: the “Camera” tab has sliders and lists all keys.
- **Several folders:** After the first folder, “Whole team” asks whether to add another. With several folders, a folder without sub-folders is a team of its own, named after the folder.
- **Several faces at once:** When several faces are built, up to 4 are built at the same time if memory and processor allow it. Not with “best of 8”, power saving or in projects.
- In the “Camera” tab: turn the light freely (material preview), show the photo in the corner or lay it half-transparent over the head in the “Front” view.

## 33. New in version 0.86

- The whole-team preview shows the photo check of every photo, and a report follows the build (also saved as a text file). In the “Camera” tab you can choose a side photo for a side view and align it with four sliders.

## 34. New in version 0.87

- League folders: league/team/photo. You can swap a photo in the preview and build failed faces again from the report. In the 3D workspace “Before | after” shows both states side by side, and the side photo can be dragged with the mouse.

## 35. New in version 0.87.1

- The reasons of the photo check appear in your language. The light list shows “Custom light”, a picture chosen with “Other photo” is remembered with the face, and the key list tells rotation and tilt apart.

## 36. New in version 0.88

- **Theme:** Graphite (premium dark).
- **3D Workspace:** Large view (F), Zoom to face (G).
- **Photo tools:** Mirror, Straighten, Crop (drag a frame), Brightness, Contrast, Sharpness; Correct eyes and mouth. A copy is saved; the original stays as it is.
- **Pause:** Paused. "Resume" builds the next face.
- **Check minifaces:** Without miniface; Same picture for several players.
- **Compare faces:** Select two to four faces.
- **Assets:** Right click: favourite. Drag a tile onto the preview or onto "Face Editor" to use it.

## 37. New in version 0.89

- **Hair Studio:** New hairstyle categories: Crew Cut, French Crop, Textured Crop, Middle part, Side part, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Curly, Wavy.
- To assign: click a hairstyle and choose under “Own category”. The new categories stay empty until you assign; one per hairstyle. The asset browser and “Change hair” use them too.
- Short, medium and long are now decided by the hair length; the beard does not count. Rescan the library once in the asset browser.
- “Buzz cut” finds hairstyles again, also when building from photos.
- **Hairstyle library:** Categories on the left, hairstyles on a plain head, front or back view, three sizes. One click shows the style on your face; nothing is written until you save a copy.
- **Hair swap:** some long haired heads no longer keep a flap in the nape after a short hairstyle.
- Many hairstyles are now pre-sorted by style (a **suggestion**, judged from pictures). Your own choice always wins, also "none".
- Categories without a single hairstyle are no longer shown.
- The background face pack check rebuilds the asset list only when something changed; it no longer jumps back to page 1.
- Reading the library now also shows in the progress line at the bottom of the main window, on every page.
- Inside a style category, a **?** under a picture means the style is only a suggestion.
- **Hair editor** in the Hair Studio: choose length, texture, volume, front, parting, sides/neck and tied back. Only combinations with at least one hairstyle can be chosen; plus "Random style" and "Reset". It picks existing hairstyles, it does not shape new ones.

## 38. New in version 0.90

- **⚡ 1-click face** is now at the top of the left bar, reachable from every page.
- **Face Editor:** the buttons are grouped into "Add photos" and "Edit photo"; the page fits the window again.
- With the window size **Automatic** the program starts maximized.
- **Photo beside** (3D workspace): shows the photo large next to the 3D head, to compare while working.
- **Wrinkles / age** (Match skin): a slider from 0 to 100, written into a copy. "Also as relief" also changes the normal texture; check it in game.
- **Colour picker** (Match skin): click a picture and use that skin colour as the target.
- **Mirror hairstyle** (Swap hair): parting and shaved side change sides.
- **Cache** (Settings → Performance): see how much room it takes and delete preview pictures.
- **Import face pack from ZIP …**
- **Paste picture from the clipboard (Ctrl+V)**
- **Edit in Blender:** Blender opens with face and hair. Shape what you like and save with Ctrl+S. Rappelz96 FaceandMore CreationTool then offers to take the change over. Do not add or delete vertices.
- **Edit in Blender:** Not taken over – the face stays as it is: An object is missing or was renamed; Faces or the order of the vertices were changed. The face has changed meanwhile. Please open it in Blender again.
- **+1:** Same hairstyle also in
- **Not usable as a hairstyle:** This filter in Assets lists these faces; click one to read the reason.
- Some heads are built differently from the others. If the scalp does not fit, the hairstyle is not offered; the filter gives the reason.
- **Link a hairstyle library:** The files stay where they are; nothing is copied.
- **Remove headband:** When the program chooses the hairstyle itself, it mirrors it to match the photo and leaves out a headband.
- **Moustache only:** When taking the beard you can also take only the moustache or only the chin and cheek beard (only for beards with their own 3D parts).
- **Presets (included):** Included templates hold numbers only, no hairstyle. If you lack the original, the most similar one from your folders is chosen, or none if nothing fits. The first search can take a few minutes with many hairstyles.
- Eye parts inside a hair model are left out when swapping. The face keeps its own eyes.
- **Before and after side by side:** In the hairstyle library the arrow keys step through the styles.
- **Lossless saving:** Saving a texture recomputes only the changed 4×4 blocks; the rest stays unchanged.
- Before a texture is saved, the program shows format, resolution, file size and the share of changed area.
- In the Texture Studio the UV lines show where the models lie on the texture and how many triangles lie outside it.
- The Layer Studio remembers the layers per face and texture and shows them again next time; the facepack stays unchanged.
- **Sharp display:** Applies from the next start. At 125 or 150 % Windows scaling the text becomes sharp; pictures look smaller in comparison.
- When several tasks run at once, the footer lists each one; a stop button is offered for building faces.
- **Shut down when done:** tick box next to “Stop”. After building, the PC shuts down after a 60 second countdown; “Do not shut down” cancels. After “Stop” the PC stays on. The box is off at every program start.
- **Club folder:** A face with a team (enter team ID/name, “Use”) is built into `output\<team name>`, otherwise straight into the output folder. Faces already built are not moved.
- **Team pictures:** After “Whole team”, the team’s folder has `Screenshots` with one picture per player and `squad_overview.png` with all of them (needs “Render result”).
- **Choice of hair:** Head guards and hair bands are no longer chosen automatically; dreadlocks, twists and braids only when nothing else fits or the player’s own head has them. In the hair window you can still choose any hairstyle.
- **Eyes:** When the head is fitted to the photo, both eyes stay the same distance from the middle, at the same height and depth, so the player does not look cross-eyed in the game. Rebuild faces made earlier.
- **Quality report:** On "Export", "Quality report" checks the selected (otherwise all) faces: files, textures, minifaces, differences from the photo, teams and export target. Only what you click is changed.
- **What should stay in the team folder?** When starting "Whole team" you choose what stays in the team folder besides the player folders and "Screenshots". Files are deleted only after a fully successful build.
- The "Quality report" also checks meshes and eyeballs, rings eyes and hair in 3D and can correct the eyes with a backup. Errors are shown again before exporting.
- **Beard from a second donor:** In the rebuild window enter an ID at "Beard from another donor". The hairstyle stays, only the beard comes from that donor. („Pick a beard by picture“) Moustache · Chin beard · Full beard: „Search the whole stock“. „Matches the photo“ recognises the kind of beard on the player's photo and shows matching beards first. Below it you choose whether the whole beard, the moustache only or chin and cheeks only are taken.
- **Score:** The "Quality report" shows how well each face with comparison values matches its photo (0 to 100, worst first) and reports a missing or surplus beard. The beard needs a rebuild with "Render result". The number says nothing about the look in the game.
- **Improve automatically:** In the rebuild window the program tries other settings for beard, hair colour and light and shows only what is closer to the photo. Your face changes only when you click "Use this one". Beards need the stock to be searched once ("Pick a beard by picture").
- **Squad overview:** On "Export" it shows all finished faces of a team as pictures with score and traffic light, the weakest first. A click opens the editor. Grey means there are no comparison values: rebuild the face with "Render result".
- **Gap finder:** CSV list with name or ID, plus team and, if you like, a rating. Without an ID the program looks up the name in Player.bin. A double click opens the image search. On "Export" you see for each team who has no face yet, the strongest first. A copied picture goes in with Ctrl+V as the photo of the marked player.
- **Create face pack:** The ZIP holds the game files, minifaces, a preview picture, the player list and instructions in German and English. Photos are not included.
- **Adopt teams:** In the "Gap finder" you enter the teams of your player list in the program, after a question. New faces then go into the right team folder.
- **Several photos, one face:** With "More photos …" you give a player further pictures. Front views improve the head shape together, turned ones add cheek and jaw. Two to four front photos with a calm face are enough. Files like "Max Miller 2.jpg" are assigned automatically. Make sure yourself that all pictures show the same player: the program cannot tell reliably.
