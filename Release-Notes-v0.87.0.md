# Rappelz96 FaceandMore CreationTool V 0.87.0

**Windows 64-bit** · PES 2021 / Football Life

# v0.87.0 — 2026-12-23

## New Features
- Batch by team: sub-folders of the chosen folder are teams, a second level is the league. Faces are built to <output>/<league>/<team>/<ID>, with a squad overview per team.
- Batch preview before anything is built: team, player, state and photo check; set teams, exclude photos, choose players, replace a photo.
- Batch report afterwards: built, failed and skipped faces with reasons; build the failed ones again. It is also saved as a text file.
- 3D workspace, new "Camera" tab: sliders for rotation, tilt, zoom, shift and light direction, and a list of all keys and mouse actions.
- Keyboard control of the 3D view (arrows, Shift+arrows, + -, 1-8, 0, W, T) once the view has been clicked.
- The face's photo in the corner of the 3D view or half-transparent over the head (front view).
- A side photo for any other view, aligned by hand or dragged with the mouse, remembered next to the face.
- "Before | after": the saved face and the working state in one picture.

## Improvements
- A repeated batch skips faces that are already built (can be switched off), so an interrupted batch can be continued.
- The team of a batch is remembered, so "one folder per team" in the export knows it.

## Bug Fixes
- New own face IDs no longer collide with faces in team folders of the output.
- The name lookup tables of 0.84.0 are freed after every way of adding photos (about 60 MB).

## Known limitations
- Clubs and leagues are not read from the game; they come from folder names or your input.
- Uncertain players are not built until you choose them. The photo check warns but does not stop a build.
- The side photo is aligned by hand and only fits the view it was chosen in.
- IN-GAME NOT VERIFIED.
