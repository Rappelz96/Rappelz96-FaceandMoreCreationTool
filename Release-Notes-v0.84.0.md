# Rappelz96 FaceandMore CreationTool V 0.84.0

**Windows 64-bit** · PES 2021 / Football Life

# v0.84.0 — 2026-12-23

## New Features
- Own hairstyle from the facepack: with hair set to "automatic", the hair of the recognised player's face in your installed facepacks is used when it is usable and does not clearly contradict the photo. Can be switched off.
- Your choice of a player is remembered locally (Data/player-matches.json) and reused.

## Improvements
- Player recognition from file names: initials, swapped first and last name, names written together, ue/oe/ae spellings, letters such as ł or ø, extra words.
- Every doubtful hit is marked in the status column with a reliability score; several possible players are offered for you to choose instead of being guessed.

## Bug Fixes
- A year in a file name ("Name 2022.jpg") is no longer taken for the player ID.

## Performance
- Recognising one photo takes 2 ms instead of 83 ms with a list of 73,823 players (the lookup is built once per batch, 0.6 s).

## Known limitations
- The facepack hair can be older than your photo; it is not compared by age.
- In a sample of 150 facepack heads 128 (85 %) could technically donate their hair; the others fall back to the choice by photo (the log says why). The plausibility check against the photo can reject more.
- Typing errors are only offered, never assigned automatically. Nicknames are only known after you have chosen the player once.
- The "uncertain" mark is not kept inside saved projects.
- IN-GAME NOT VERIFIED.
