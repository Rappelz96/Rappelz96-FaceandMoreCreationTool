"""Fit the skin tone of a built face to the photo: render the face, measure the skin (cheeks, forehead) like the
comparison line does, and move the colour (Lab) of the skin texture by the difference; repeat once or twice.
Only the mean tone moves, detail and patterns stay.  The face folder is rewritten in place (its own texture)."""
import numpy as np
from PIL import Image

from . import landmarks, measures, skintone
from .head import Head

STEM = 'face_bsm_alp'


def _measure(folder):
    from .raster import rasterize_view
    render = Head(str(folder)).render(384, hair_layers=4, rasterizer=rasterize_view)['image']
    marks = landmarks.detect(np.ascontiguousarray(render))
    return None if marks is None else measures.skin_lab(render, marks)


def shift_skin(texture, delta, ref_uv, floor=0.35):
    """Move the Lab colour of an RGBA array by `delta` (L, a, b): fully on the face, `floor` of it elsewhere."""
    import cv2
    tex = np.array(texture, np.uint8)
    h, w = tex.shape[:2]
    weight = np.clip(cv2.resize(skintone.face_weights(skintone.WORK, ref_uv), (w, h)), 0.0, 1.0)
    weight = floor + (1.0 - floor) * weight
    lab = skintone._lab(tex[..., :3].astype(np.float32) / 255.0)
    lab += np.asarray(delta, np.float32) * weight[..., None]
    lab[..., 0] = np.clip(lab[..., 0], 0.0, 100.0)
    tex[..., :3] = np.clip(skintone._unlab(lab) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return tex


def fit(face_dir, texture, write, photo_rgb, photo_marks, ref_uv, steps=2, tolerance=3.0, strength=1.0):
    """texture: PIL RGBA of the skin as it is in the folder; write(texture) stores a PIL texture into the folder.
    Returns (texture, info) with the skin distance before/after (Delta E) - the texture is left alone when the
    photo or the render has no measurable face."""
    target = None if photo_marks is None else measures.skin_lab(np.asarray(photo_rgb), photo_marks)
    first = _measure(face_dir) if target is not None else None
    if target is None or first is None:
        return texture, {'fitted': False}
    current, have = texture, first
    for _ in range(steps):
        gap = (target - have) * float(strength)
        if np.linalg.norm(target - have) < tolerance:
            break
        current = Image.fromarray(shift_skin(np.asarray(current), gap, ref_uv), 'RGBA')
        write(current)
        have = _measure(face_dir)
        if have is None:
            break
    return current, {'fitted': True, 'before': round(float(np.linalg.norm(target - first)), 1),
                     'after': None if have is None else round(float(np.linalg.norm(target - have)), 1)}
