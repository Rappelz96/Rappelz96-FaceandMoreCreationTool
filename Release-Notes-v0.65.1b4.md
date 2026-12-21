# FaceForge v0.65.1b4 – Beta 4

## Neu
- **Automatische Nachprüfung:** Jedes fertige Face wird gleich geprüft (Hautflecken, türkise Pixel) und bei Bedarf automatisch nachgebessert (`--no-check` schaltet es ab).

## Behoben
- Frisur-Automatik: Spender mit weißem Haarband im Haar werden bei dunklen Haaren erkannt und übersprungen, der nächstbeste Spender wird genommen.

## Aus Beta 3
- Hautton ausgleichen, „Fehler automatisch beheben“ für Hautflecken, `tools/fix_faces.py`, geschlossener Mund bei Lächeln / offenem Mund.

## Installation
- Ab 0.48: **Einstellungen → FaceForge-Updates**. Dies ist eine Beta.

## New
- **Automatic post-build check:** every finished face is checked right away (skin patches, turquoise pixels) and repaired automatically if needed (`--no-check` switches it off).

## Fixed
- Hairstyle automation: donors with a white band in the hair are detected for dark-haired people and skipped; the next best donor is used.

## From beta 3
- Even skin tone, "Fix faults automatically" for skin patches, `tools/fix_faces.py`, closed mouth for smiles / open mouths.
