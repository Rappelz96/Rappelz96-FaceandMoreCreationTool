# Rappelz96 FaceandMore CreationTool V 0.76.0

**Windows 64-bit** · PES 2021 / Football Life

# v0.76.0 — 2026-12-23

## Improvements
- The face pack window shows the stored list at once. It checks the folders again only when the last check is older than the scan interval, when new or changed faces were found, or with "Scan for new packs now".
- Opening the Assets page no longer scans the folders again each time when nothing has been imported yet.
- The background search keeps the duplicate marks of earlier checks.

## Performance
- Checking face packs for changes is much faster: 29,197 faces took 32 s before and 9 s now on the test PC (nothing changed, files already in the Windows file cache). Results are identical.

## Technical Changes
- Face files are read with one directory listing per folder. The stored scan data keeps its format. Face building is unchanged.

## Known limitations
- Eye colour is not transferred: in-game tests showed that the face textures are hardly visible. Changes to face files that Windows does not show in the folder listing (hard links) could be noticed late. Not verified in game.
