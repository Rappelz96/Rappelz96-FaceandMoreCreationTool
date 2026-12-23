# Rappelz96 FaceandMore CreationTool V 0.75.0

**Windows 64-bit** · PES 2021 / Football Life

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

## Known limitations
- Eye colour is not transferred. The new install step was tested with a test Sider folder only. Not verified in game.
