"""Skin matching of a finished face: the skin steps of the photo pipeline as one command for an existing face.

Three steps, each can be switched off:
  tone   even out blotchy skin colour (`skintone.even_skin_tone`; even skin stays untouched by its own gate)
  shine  bring down bright patches on the brow ridge and lids (`skintone.calm_eye_surround`)
  hue    pull the colour of the band over the eyes to the skin's (`skintone.match_eye_hue`)
Only the skin texture `face_bsm_alp` is changed, its alpha stays; the result is written into a copy of the face."""
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from pesfmt.ftex import Ftex

from . import skintone
from . import wrinkles as age_lines
from . import texture_studio as ts

SKIN_TEXTURE = 'face_bsm_alp'
NORMAL_TEXTURE = 'face_nrm'
STEPS = ('tone', 'shine', 'hue', 'photo')   # 'photo' runs only when the skin colour of the photo is given


class SkinMatchError(RuntimeError):
    pass


def match_skin(texture, ref_uv, steps=STEPS, photo_rgb=None, wrinkles=0.0):
    """texture: RGBA image/array.  Returns ``(rgba uint8 array, info)``; info has one entry per step that ran
    (``tone``: before/after/changed, ``shine``: changed, ``hue``: True) and ``changed`` = whether any pixel differs."""
    unknown = set(steps) - set(STEPS)
    if unknown:
        raise SkinMatchError('unknown step: ' + ', '.join(sorted(unknown)))
    original = np.array(Image.fromarray(np.asarray(texture)).convert('RGBA') if not isinstance(texture, np.ndarray)
                        else texture, np.uint8)
    rgba, info = original.copy(), {}
    if 'tone' in steps:
        rgba, info['tone'] = skintone.even_skin_tone(rgba, ref_uv)
    if 'shine' in steps:
        rgba, info['shine'] = skintone.calm_eye_surround(rgba, ref_uv)
    if 'hue' in steps:
        rgba = skintone.match_eye_hue(rgba, ref_uv)
        info['hue'] = True
    if 'photo' in steps and photo_rgb is not None:
        rgba, shift = skintone.pull_to_tone(rgba, ref_uv, photo_rgb)
        info['photo'] = {'lightness': shift[0], 'colour': shift[1]}
    if wrinkles > 0:
        rgba = age_lines.colour(rgba, ref_uv, wrinkles)
        info['wrinkles'] = True
    info['changed'] = bool((rgba != original).any())
    return rgba, info


def write_copy(face_dir, destination, steps=STEPS, ref_uv=None, photo_rgb=None, wrinkles=0.0, relief=False):
    """Write a copy of `face_dir` at `destination` whose skin texture is matched.  Returns ``(destination, info)``.
    Raises SkinMatchError when the face has no skin texture or the result would be identical."""
    face_dir = Path(face_dir)
    source = ts.texture_dir(face_dir) / (SKIN_TEXTURE + '.ftex')
    if not source.is_file():
        raise SkinMatchError(f'{SKIN_TEXTURE}.ftex not found')
    if ref_uv is None:
        from .hairmatch import reference_uvs
        ref_uv = reference_uvs(str(face_dir))
    rgba, info = match_skin(Ftex.read(source).image(), ref_uv, steps, photo_rgb, wrinkles)
    if not info['changed']:
        raise SkinMatchError('nothing')
    with tempfile.TemporaryDirectory(prefix='faceforge-skinmatch-') as scratch:
        png = Path(scratch) / 'skin.png'
        Image.fromarray(rgba, 'RGBA').save(png)
        ts.import_png(face_dir, SKIN_TEXTURE, png, destination)
    if relief and wrinkles > 0:                                  # into the copy only
        normal = ts.texture_dir(destination) / (NORMAL_TEXTURE + '.ftex')
        info['relief'] = False
        if normal.is_file():
            texture = Ftex.read(normal)
            try:
                texture.write_with(age_lines.relief(texture.image(), ref_uv, wrinkles), normal)
                info['relief'] = True
            except ValueError:                                   # a format that cannot be written
                pass
    return Path(destination), info
