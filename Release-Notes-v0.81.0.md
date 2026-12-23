# Rappelz96 FaceandMore CreationTool V 0.81.0

**Windows 64-bit** · PES 2021 / Football Life

# v0.81.0 — 2026-12-23

## New
- "1-click face" button on the start page and above the photo list: pick photos and get built faces with automatic base head and hairstyle. Nothing is installed into the game.

## Improvements
- Clearly underexposed photos are brightened and strong warm colour casts are reduced before colours are read, so skin and hair colour come closer to the real ones.
- A hard shadow on one side of the face is lightened.
- Phone photos stored sideways are read the right way up.

## Technical Changes
- A normally lit photo is used as before; the photo file itself is never changed. `tools/photo2face.py --no-light-fix` switches the correction off.

## Known limitations
- Overexposed photos and cold colour casts are hardly improved, and single photos can come out slightly worse.
- The correction was measured on 8 test photos made worse on purpose, not on a large set of bad photos. Faces built from corrected photos have not been checked in the game.
- There is no switch for the photo correction in the program window.
