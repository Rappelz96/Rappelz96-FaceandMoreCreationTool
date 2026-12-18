"""Body skin stage (1 light .. 6 dark) for a face texture.

The body (arms, legs) does not use the face texture: PES takes its colour
from the player's appearance record (PlayerAppearance.bin, stage 1-6).  The
cuts below are the midpoints between the median face-skin lightness (CIE L*)
of each stage, measured on 5461 faces whose appearance record is known.
Stages 1-3 overlap strongly; about three quarters of the faces land within
one stage.
"""
import numpy as np

from .hairmatch import lab, texture_skin_colour

CUTS = (57.8, 56.5, 52.8, 44.3, 36.2)       # L* between stage k and k+1


def stage_of_rgb(rgb):
    L = float(lab(np.asarray(rgb, np.float64)[None])[0][0])
    return 1 + int(sum(L < c for c in CUTS)), L


def texture_stage(tex, ref_uv):
    """(stage, L*) of a skin texture, or (None, None)."""
    s = texture_skin_colour(np.asarray(tex, np.float32), ref_uv)
    return (None, None) if s is None else stage_of_rgb(s)
