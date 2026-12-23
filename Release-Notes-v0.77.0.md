# Rappelz96 FaceandMore CreationTool V 0.77.0

**Windows 64-bit** · PES 2021 / Football Life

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

## Known limitations
- Weaker PC classes were tested with simulated values only, not on real hardware. Graphics memory can be unknown for built-in graphics; such PCs get at most the balanced preset. Not verified in game.
