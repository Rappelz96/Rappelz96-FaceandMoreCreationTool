# Rappelz96 FaceandMore CreationTool V 0.95.0

**Windows 64-bit** · PES 2021 / Football Life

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
