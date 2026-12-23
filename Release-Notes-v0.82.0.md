# Rappelz96 FaceandMore CreationTool V 0.82.0

**Windows 64-bit** · PES 2021 / Football Life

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

## Known limitations
- IN-GAME NOT VERIFIED: faces written by the Hair Studio have not been checked in Football Life / PES.
- Only categories that the library can tell are offered (short, medium, long, high volume, ponytail/bun, buzz, bald, beard). Fade, undercut, quiff and similar are not detected.
- Beards come with the donor's hairstyle; there is no separate choice of moustache, goatee or sideburns. A beard without its own texture keeps its colour.
- No gloss or natural-variation control. Position, size and rotation are limited to small steps so hair stays on the skin.
- Face reconstruction from one photo works as before. FLAME did not give better depth from a frontal photo in a test on 40 synthetic heads, so it was not changed. Invisible areas are estimates.
- The speed figures come from one PC and one face. With a graphics card dragging was already smooth and stays so.
