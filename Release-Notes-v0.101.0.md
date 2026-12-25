# Rappelz96 FaceandMore CreationTool V 0.101.0

**Windows 64-bit** · PES 2021 / Football Life

## New Features
- Quality report on the "Export" page: one list for the selected (otherwise all) faces with face files, textures, DDS minifaces, differences from the photo (hair colour and shape, skin, light), team and name problems and export targets. Each line says what to do; buttons select the faces in the editor, open the folder or create missing minifaces.
- "Whole team": before the start you choose what stays in the team folders besides the player folders and "Screenshots" (previews, hair suggestions, build data, logs, minifaces). Removed only after a fully successful build; everything stays by default.

## Performance
- The report runs in the background, one face at a time; faces whose files did not change are not read again.

## Technical Changes
- The report reuses the existing checks and only reads; it changes nothing by itself.
