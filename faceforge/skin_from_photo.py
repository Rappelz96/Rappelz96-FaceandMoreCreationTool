"""Skin of an existing face from a photo: the photo is projected onto the face's own head (shape, eyes, hair and the
other textures stay as they are), cleaned like in a full build, and written into a COPY of the face."""
import json
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from . import texture_studio
from .head import Head

STEM = 'face_bsm_alp'
INDEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'hair_index.json')


def reference_uvs(face_dir=None, index_path=INDEX):
    """The UV landmarks the skin clean-up works with: read from the face itself, else from the hair index."""
    if face_dir is not None:
        try:
            from .hairmatch import reference_uvs as read
            return read(str(face_dir))
        except Exception:                       # noqa: BLE001 (fall back to the index)
            pass
    with open(index_path, encoding='utf-8') as handle:
        return json.load(handle)['ref_uv']


def blend_skin(original, new, blend):
    """Mix the colours of `new` into `original` (PIL RGBA, same size): blend 1 = all new, 0 = all original; alpha stays the
    original's.  Returns a PIL RGBA image."""
    blend = float(np.clip(blend, 0.0, 1.0))
    old = np.asarray(original.convert('RGBA'), np.float32)
    fresh = np.asarray(new.convert('RGBA').resize(original.size), np.float32)
    out = old.copy()
    out[..., :3] = old[..., :3] * (1.0 - blend) + fresh[..., :3] * blend
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), 'RGBA')


def make_skin(face_dir, photo, ref_uv, info=None):
    """The new skin texture (PIL RGBA, the size of the face's own) for `photo` (PIL or array).  info receives numbers."""
    from .phototex import photo_texture
    from .skinlight import blood
    from .skintone import calm_eye_surround, even_skin_tone
    info = {} if info is None else info
    head = Head(str(face_dir))
    if head.texture(STEM) is None:
        raise ValueError('the face has no %s texture' % STEM)
    tex = photo_texture(head, photo, debug=info)
    tex = Image.fromarray(np.clip(blood(np.asarray(tex, np.float32), ref_uv) + 0.5, 0, 255).astype(np.uint8), 'RGBA')
    try:
        from tools.touchup import fix_speckles, speckle_mask
        if speckle_mask(np.asarray(tex)).sum():
            tex = Image.fromarray(fix_speckles(np.asarray(tex)), 'RGBA')
    except ImportError:
        pass
    toned, tone = even_skin_tone(np.asarray(tex), ref_uv)
    info['skin_even'] = tone
    if tone['changed'] >= 0.75:
        tex = Image.fromarray(toned, 'RGBA')
    calmed, calm = calm_eye_surround(np.asarray(tex), ref_uv)
    if calm['changed'] >= 1.0:
        tex = Image.fromarray(calmed, 'RGBA')
    from .eyeshade import soften_eye_sockets
    return soften_eye_sockets(tex, head.texture(STEM), ref_uv)


def apply_photo_skin(face_dir, photo, destination, ref_uv=None, blend=1.0):
    """Write a copy of the face at `destination` (new or empty) whose skin comes from `photo`.  Returns the new .ftex.
    blend (0..1): share of the photo skin in the result (1 = replace, less = mixed with the face's own skin).
    The original is never touched; texture_studio.import_png refuses a destination inside it or in use."""
    ref_uv = ref_uv or reference_uvs(face_dir)
    image = photo if isinstance(photo, Image.Image) else Image.open(photo)
    skin = make_skin(face_dir, image.convert('RGB'), ref_uv)
    if blend < 1.0:
        own = Head(str(face_dir)).texture(STEM)
        own = own if isinstance(own, Image.Image) else Image.fromarray(np.asarray(own, np.uint8))
        skin = blend_skin(own, skin, blend)
    with tempfile.TemporaryDirectory(prefix='faceforge-skin-') as scratch:
        png = Path(scratch) / 'skin.png'
        skin.save(png)
        return texture_studio.import_png(face_dir, STEM, png, destination)


def compare(face_dir, new_dir, photo):
    """Colour measures (skin, hair, iris; Delta E to the photo, smaller = closer) of the front view before and after."""
    from . import landmarks, likeness, measures
    from .raster import rasterize_view
    image = np.asarray((photo if isinstance(photo, Image.Image) else Image.open(photo)).convert('RGB'))
    photo_marks = landmarks.detect(np.ascontiguousarray(image))
    out = {}
    for tag, folder in (('before', face_dir), ('after', new_dir)):
        render = Head(str(folder)).render(384, hair_layers=4, rasterizer=rasterize_view)['image']
        marks = landmarks.detect(np.ascontiguousarray(render))
        out[tag] = {} if photo_marks is None or marks is None else measures.compare(image, photo_marks, render, marks)
        if likeness.available() and photo_marks is not None and marks is not None:
            out[tag]['likeness'] = round(likeness.likeness(likeness.vector(image, photo_marks),
                                                           likeness.vector(render, marks)), 3)
    return out
