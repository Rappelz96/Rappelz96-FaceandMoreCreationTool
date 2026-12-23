# Development status 0.82.0 (2026-12-23)

## 3D view (view_schedule.py, workspace.py)
- IMPLEMENTED, TESTED. One face, canvas 1115x802, quality "best", pictures/s and CPU before -> after:
  - graphics card: drag 29.5 -> 29.8, turntable 25.3 -> 20.3 (capped, CPU 88 -> 72 %), memory 360 -> 287 MB.
  - processor only: drag 3.2 -> 12.4, turntable 1.0 -> 12.8, idle CPU 52 -> 5 %, memory 896 -> 170 MB.
- Not done: no change to the GPU renderer.

## Hair Studio (hair_studio.py, hair_studio_ui.py)
- IMPLEMENTED, TESTED by script with 24 copied library heads: preview, recolour, undo, position, save, originals unchanged.
  Preview build about 2 to 4 s; idle CPU with the tab open 2 %.
- Saved copy: same models and face ids, same face mesh layout; textures the new hair does not use are not copied.
- IN-GAME NOT VERIFIED. Not clicked by hand.
- PLANNED / not possible from the asset data: finer categories, separate beard parts, gloss, natural variation.

## Single-photo reconstruction
- Existing: 1-click face, photo check, shape sliders (Touch-up tab). Added: expression warning.
- Measured, synthetic FLAME heads (n=40), depth error at the landmarks: average face 2.04 mm, FLAME fitted to the
  front view 2.05 mm, current photo depth 3.79 mm. Biased towards FLAME; not a reason to change real-photo depth yet.
  A test with real front and side photos of the same person is missing.
- Not done: skin pore / hairline improvements, new ear or rear-head estimation.
