# Rappelz96 FaceandMore CreationTool V 0.96.0

**Windows 64-bit** · PES 2021 / Football Life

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
