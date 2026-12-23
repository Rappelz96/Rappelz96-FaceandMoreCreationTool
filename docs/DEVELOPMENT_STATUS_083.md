# Development status 0.83.0 (2026-12-23)

## FLAME expression correction (flame_prior.expression_offsets, reshape._view_constraints)
- IMPLEMENTED, TESTED on synthetic FLAME heads. Only with the FLAME option and a photo with expression_strength > 0.05.
- 0.83.1: the expression modes ship as faceforge/flame_expression.json (0.83.0 needed a new import and was
  inactive with the bundled file).
- Real pipeline, distance of the fitted head from the one fitted to the neutral picture (lower face):
  neutral 0.00 -> 0.00 mm, strong expression 1.74 -> 1.66 mm (active in 5 of 20, never worse).
  Without the threshold: 1.47 mm, but neutral photos change (synthetic 0.22 mm, two real photos 0.6 / 1.1 mm).
- Biased towards FLAME. No real neutral/smiling pair of the same person was tested. IN-GAME NOT VERIFIED.
