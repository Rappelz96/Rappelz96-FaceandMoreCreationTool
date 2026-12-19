# FLAME model audit – FaceForge compatibility and licensing

Audit date: 2026-12-19  
Project baseline: FaceForge v0.50.0b6

## Executive finding

The three user-supplied archives contain the regular academic FLAME releases (2019, 2020 and 2023). They do **not** contain the separately released FLAME 2023 Open model file named `flame2023_Open.pkl` that the current FaceForge importer requires.

The archives have not been copied into this repository, committed, converted or redistributed.

## Archive inventory

| Archive | Model files found | Compatibility with the current FaceForge importer |
|---|---|---|
| `FLAME2019.zip` | `female_model.pkl`, `generic_model.pkl`, `male_model.pkl` | Not accepted |
| `FLAME2020.zip` | `female_model.pkl`, `generic_model.pkl`, `male_model.pkl` | Not accepted |
| `FLAME2023.zip` | `flame2023.pkl`, `flame2023_no_jaw.pkl` | Not accepted |

The ZIP inventory was read without loading or unpickling the binary model files.

## Current importer contract

`tools/import_flame.py` explicitly accepts only:

- A standalone file named `flame2023_open.pkl`, or
- A ZIP containing exactly one member whose basename is `flame2023_open.pkl`.

The importer also validates the expected model layout: template vertices `(5023, 3)`, shape directions `(5023, 3, 400)`, valid triangle indices and finite numeric arrays. It then exports the neutral mesh and the first 40 identity modes to `models/flame2023_open.npz`.

`faceforge/flame_prior.py` loads only `models/flame2023_open.npz` with `allow_pickle=False`.

Consequently, renaming `flame2023.pkl` to `flame2023_open.pkl` would be incorrect. The official FLAME site distinguishes the normal 2023 model from the Open model and specifically lists conversion code for expression parameters; the Open model is a separate release. A filename change is not a license change or a model conversion.

## Licensing and distribution

The official FLAME model-license page states:

- FLAME 2017, 2019, 2020 and regular FLAME 2023 are under the Academic Model License. The grant is for non-commercial scientific research, non-commercial education or non-commercial artistic projects. Commercial products/services and commercial output are prohibited under that license.
- The same license prohibits making the model/data available to third parties and prohibits copying or distributing it, except for one archival copy, without prior written permission.
- The Open Model License applies **only** to FLAME 2023 Open. It is a Creative Commons Attribution license and permits sharing/adaptation, including commercial use, subject to attribution, license-link and indication-of-changes requirements and the additional use restrictions on the official page.

Official sources:
- FLAME model-license terms: https://flame.is.tue.mpg.de/modellicense.html
- FLAME project news identifying the normal-to-Open conversion release and noting that previous versions are only for non-commercial research: https://flame.is.tue.mpg.de/index.html

This document is a technical project audit, not legal advice. Before using any model, the person who obtained it must comply with the applicable terms they accepted.

## Safe next steps

1. Keep the 2019, 2020 and regular 2023 user model archives outside the public Git repository and release packages.
2. Obtain the official `flame2023_Open.pkl` from the FLAME portal under its applicable terms.
3. Use FaceForge's existing importer against the official Open file (not a renamed academic model).
4. Confirm the converted `models/flame2023_open.npz` metadata and validate the neutral mesh and identity modes before fitting.
5. Keep the user-supplied academic models available only for any separate use that is permitted by their own license; do not make them a dependency of distributed FaceForge builds.

## Phase-2 / CI relation

This model audit does not change the Phase-2 photo-enhancement implementation. It clarifies why the uploaded model archives are not a valid input for the current FaceForge FLAME adapter. No FLAME code, binary model data or PES FPK/FMDL data is changed by this note.
