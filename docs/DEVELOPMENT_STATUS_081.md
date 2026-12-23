# Development status 0.81.0 (2026-12-23)

## Photo reading (faceforge/photo_light.py)
- IMPLEMENTED, TESTED: exposure, warm cast and side shadow correction, used by tools/photo2face.py; EXIF orientation in photo2face and the photo check.
- IN-GAME NOT VERIFIED.
- Measured on 8 test photos degraded on purpose; mean Delta E to the original skin / hair colour:
  strong underexposure 23/12 -> 5/2, hard side shadow 11/10 -> 6/4, warm cast 12/6 -> 8/4.
  Cold casts and overexposure barely change. Single photos can get slightly worse.
- Two unchanged test photos have a real side shadow and are now lifted (intended).

## 1-click face
- IMPLEMENTED, TESTED by script (throwaway copy: dark photo built, picture without a face skipped).
- Not clicked by hand. Settings are overridden for that run only; nothing is installed into the game.

## Open
- No switch for the correction in the window (command line: --no-light-fix).
