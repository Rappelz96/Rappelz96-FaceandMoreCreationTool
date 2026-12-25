"""Suggest hair donors that fit a photo.

Both sides are described by the same few numbers, in units of the face
height H (forehead top, landmark 10, to chin, landmark 152):

  colour  mean hair colour in CIE Lab
  top     how far the hair rises above the forehead top
  side    how far the hair stands out beside the face at forehead height
  beard   share of the lower face covered by beard (0..1)

Photo: MediaPipe's multiclass selfie segmenter (Apache-2.0, models/
selfie_multiclass_256x256.tflite) marks hair pixels; the face landmarks give
the face frame.  Donor heads: all PES heads share the skin UV layout, so the
landmark positions are found on any head through UVs measured once on a
reference head; the hair is the alpha-tested hair meshes of hair_high.fmdl.

The donor numbers are cached in cache/hair_index.json (by folder and file
date), so only new or changed heads are measured again.
"""
import json
import os
import time

import numpy as np

from pesfmt import FaceFpk
from pesfmt.ftex import Ftex

from . import parallel
from .landmarks import detect, FACE_OVAL, yaw_degrees
from .raster import min_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEG_MODEL = os.path.join(ROOT, 'models', 'selfie_multiclass_256x256.tflite')
INDEX = os.path.join(ROOT, 'cache', 'hair_index.json')
INDEX_VERSION = 3

# landmarks used for the face frame: forehead top, chin, nose tip, face sides, brows
LM = {'top': 10, 'chin': 152, 'nose': 1, 'right': 234, 'left': 454, 'brow_r': 105, 'brow_l': 334,
      'mouth': 13}
SKIN = 'fox_skin_mat'
HAIR_CLASS, FACE_CLASS = 1, 3

HAIR_BAND = (10, 60)          # hair colour from the darker part: highlights are light, not colour
LIGHT_BAND = (40, 85)         # ... but in blond hair the darker part is the roots and the shadow between strands
LIGHT_HAIR = (80, 125)        # light hair: luminance of the HAIR_BAND colour and of the LIGHT_BAND colour above these
NEUTRAL_SKIN = np.array([200.0, 160.0, 135.0])      # reference skin tone for relative hair colour
RECOLOUR_UNIT = 40.0          # colour matters less when the hair is recoloured to the photo
SAVE_EVERY = 30               # seconds: how much of a long index build a stop or crash can cost
MEASURE_PROCESSES = 8         # measured: 32 ms a head with 8, 44 ms with 4, 143 ms in one
TUFT_DARK = 0.78                      # a moustache or chin pixel darker than this share of the cheek's lightness counts as beard
TUFT_WEIGHT, STACHE_WEIGHT = 0.4, 0.25   # how much a chin tuft and a moustache count towards the beard share
WEIGHTS = {'colour': 18.0, 'top': 0.07, 'side': 0.08, 'beard': 0.3}   # one unit of difference


class HairMatchError(RuntimeError):
    pass


# ------------------------------------------------------------------ colour
def lab(rgb):
    """sRGB 0..255 (..., 3) -> CIE Lab (D65)."""
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_to_rgb(L):
    """CIE Lab (D65) -> sRGB 0..255 (clipped)."""
    L = np.asarray(L, np.float64)
    fy = (L[..., 0] + 16) / 116
    fx, fz = fy + L[..., 1] / 500, fy - L[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    c = np.clip(xyz @ M.T, 0, 1)
    c = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255, 0, 255)


def recolour(tex, current, target, hue=0.5):
    """Shift the donor's reference colour with a monotonic lightness curve.

    The curve fixes black and white, and the chroma shift fades near those
    extremes to retain shadows and highlights. Alpha is copied verbatim.
    """
    lc, lt = lab(current), lab(target)
    out = np.array(tex, np.float32, copy=True)
    if np.allclose(lc, lt):
        return out
    mid = np.clip(lc[0] / 100, 0.01, 0.99)
    goal = np.clip(lt[0] / 100, 0.01, 0.99)
    gamma = np.log(goal) / np.log(mid) if abs(lc[0] - lt[0]) > 1e-6 else 1.0
    chroma = hue * (lt[1:] - lc[1:])
    for row in range(0, len(out), 128):
        part = out[row:row + 128, :, :3]
        colour = lab(part)
        lightness = np.clip(colour[..., 0] / 100, 0, 1)
        result = lightness ** gamma
        weight = np.minimum(np.clip(result / 0.15, 0, 1), np.clip((1 - result) / 0.25, 0, 1))
        colour[..., 0] = 100 * result
        colour[..., 1:] += weight[..., None] * chroma
        part[:] = lab_to_rgb(colour)
    return out


KEEP_VARIATION = 0.6   # how much of the texture's own colour variation (strands, shading) around its median stays


def recolour_exact(tex, target, keep=KEEP_VARIATION, median=None):
    """Recolour a hair texture (float RGBA array) so that its typical colour (the median over the opaque pixels)
    becomes `target` (RGB 0..255).

    Unlike `hairmatch.recolour` this measures the typical colour in the texture itself (not an estimate from the
    render) and moves the chroma fully to the target's, so black does not keep the donor's brown cast and dark brown
    is not left lighter than asked.  Lightness follows a monotonic curve that keeps black and white;
    the colour variation around the median is kept by `keep`.  `median` overrides the measured typical colour.
    Alpha is copied as it is."""
    out = np.array(tex, np.float32, copy=True)
    pixels = out[..., :3]
    opaque = out[..., 3] > 128 if out.shape[-1] == 4 else np.ones(out.shape[:2], bool)
    if opaque.sum() < 64:
        opaque = np.ones(out.shape[:2], bool)
    if median is None:
        median = np.median(pixels[opaque], axis=0)
    lc, lt = lab(median), lab(np.asarray(target, np.float64))
    mid, goal = np.clip(lc[0] / 100, 0.01, 0.99), np.clip(lt[0] / 100, 0.01, 0.99)
    gamma = np.log(goal) / np.log(mid)
    for row in range(0, len(out), 128):
        part = pixels[row:row + 128]
        colour = lab(part)
        lightness = np.clip(colour[..., 0] / 100, 0, 1) ** gamma
        colour[..., 0] = 100 * lightness
        colour[..., 1] = lt[1] + (colour[..., 1] - lc[1]) * keep
        colour[..., 2] = lt[2] + (colour[..., 2] - lc[2]) * keep
        part[:] = lab_to_rgb(colour)
    return out


# fixed hair colours (texture RGB, as PES hair textures paint them)
HAIR_COLOURS = {'schwarz': (20, 18, 17), 'dunkelbraun': (45, 33, 25), 'braun': (80, 58, 40),
                'hellbraun': (120, 90, 60), 'dunkelblond': (150, 120, 82), 'blond': (185, 155, 105),
                'hellblond': (215, 192, 145), 'rot': (135, 66, 34), 'grau': (140, 137, 132)}


LONG_HAIR_TOP = 0.42      # hair this high above the forehead (face heights) is not a crop showing the scalp
HAIR_SKIN_RATIO = 0.40   # dark hair is at most this bright (luminance) relative to the skin next to it


def hair_below_skin(colour, skin):
    """Short or thin hair photographed with the scalp showing through measures too bright: the measured colour is the
    mix of hair and scalp.  When the hair is darker than the skin but not clearly so (above HAIR_SKIN_RATIO of the
    skin's luminance), it is darkened to that ratio.  Hair that is brighter than the skin (grey, blond on dark skin)
    and clearly dark hair stay as measured."""
    lum = lambda c: float(np.asarray(c, np.float64) @ [0.299, 0.587, 0.114])
    yc, ys = lum(colour), lum(skin)
    if ys <= 0 or yc >= ys or yc <= HAIR_SKIN_RATIO * ys:
        return np.asarray(colour, np.float64)
    return np.asarray(colour, np.float64) * (HAIR_SKIN_RATIO * ys / yc)


def texture_target(photo_feats, skin_rgb):
    """The hair texture colour that, next to a skin texture of colour skin_rgb,
    looks like the photo's hair next to the photo's skin."""
    f = dict(photo_feats)
    if f.get('skin') is None or skin_rgb is None:
        return np.asarray(f['colour'], np.float64)
    if f.get('top', 0.0) < LONG_HAIR_TOP:          # longer hair covers the scalp: blond stays blond
        f['colour'] = hair_below_skin(f['colour'], f['skin'])
    t = np.clip(np.asarray(f['colour']) / np.maximum(np.asarray(f['skin']), 1) * np.asarray(skin_rgb), 0, 255)
    # dark hair stays dark: next to a lighter skin texture the ratio would make
    # black hair on dark skin grey.  Never much lighter than the photo shows it.
    lum = lambda c: float(np.asarray(c, np.float64) @ [0.299, 0.587, 0.114])
    cap = max(lum(f['colour']) * 1.25, 18.0)
    if lum(t) > cap:
        t = t * (cap / lum(t))
    return t


def hair_tone(pixels):
    """Colour of the hair pixels: from the darker part, for clearly light hair from the brighter part."""
    dark = _robust_mean(pixels, band=HAIR_BAND)
    light = _robust_mean(pixels, band=LIGHT_BAND)
    lum = lambda c: float(np.asarray(c, np.float64) @ [0.299, 0.587, 0.114])
    if dark is None or light is None or lum(dark) <= LIGHT_HAIR[0] or lum(light) <= LIGHT_HAIR[1]:
        return dark
    return light


def _robust_mean(rgb, weights=None, band=(20, 85)):
    """Mean colour of the middle of the brightness range (no highlights, no deep shadow)."""
    rgb = np.asarray(rgb, np.float64).reshape(-1, 3)
    w = np.ones(len(rgb)) if weights is None else np.asarray(weights, np.float64).reshape(-1)
    if len(rgb) == 0 or w.sum() <= 0:
        return None
    y = rgb @ [0.299, 0.587, 0.114]
    lo, hi = np.percentile(y, band)
    k = (y >= lo) & (y <= hi) & (w > 0)
    if not k.any():
        k = w > 0
    return (rgb[k] * w[k, None]).sum(0) / w[k].sum()


# ------------------------------------------------------------------ photo
_segmenter = None


def _segment(rgb):
    global _segmenter
    import mediapipe as mp
    if _segmenter is None:
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import ImageSegmenter, ImageSegmenterOptions
        if not os.path.exists(SEG_MODEL):
            raise FileNotFoundError('MediaPipe model missing: ' + SEG_MODEL)
        _segmenter = ImageSegmenter.create_from_options(ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=SEG_MODEL), output_category_mask=True))
    res = _segmenter.segment(mp.Image(image_format=mp.ImageFormat.SRGB,
                                      data=np.ascontiguousarray(rgb[..., :3], np.uint8)))
    m = np.asarray(res.category_mask.numpy_view()).copy()
    return m.reshape(m.shape[:2])


def _frame(P):
    """Face frame from landmarks (N, 2+): origin at the forehead top, x along
    the eye line (to the image's right), y up the face, unit = face height."""
    top, chin = P[LM['top'], :2], P[LM['chin'], :2]
    ex = P[LM['left'], :2] - P[LM['right'], :2]
    ex = ex / np.linalg.norm(ex)
    H = abs(np.dot(top - chin, np.array([-ex[1], ex[0]])))
    ey = np.array([ex[1], -ex[0]])          # image y points down: up the face is -y
    if np.dot(top - chin, ey) < 0:
        ey = -ey
    return top, ex, ey, H


JAW_PATCHES = ((212, 216, 207, 192, 213, 138, 135, 169, 210), (432, 436, 427, 416, 433, 367, 364, 394, 430))
JAW_DARK_SHARE = 0.15     # full beard: this much of the lower cheeks is dark ...
JAW_GRAIN = 1.9           # ... and this much grainier than cheek and forehead (a shadow is smooth)


def full_beard(rgb, L, hair, cheek_luma):
    """Does the photo show a beard on the lower cheeks (not only moustache or chin)?"""
    from PIL import Image as _Im, ImageFilter as _If
    from .measures import CHEEKS, FOREHEAD
    from .phototex import polygon_mask
    size = hair.shape

    def area(*patches):
        return np.logical_or.reduce([polygon_mask(size, L[list(p), :2]) > 0.5 for p in patches])
    jaw, smooth = area(*JAW_PATCHES), area(*CHEEKS, FOREHEAD)
    if jaw.sum() < 30 or smooth.sum() < 30:
        return False
    if hair[jaw].mean() > 0.3:
        return True
    y = np.asarray(rgb[..., :3], np.float64) @ [0.299, 0.587, 0.114]
    scale = 200.0 / max(float(np.linalg.norm(L[234, :2] - L[454, :2])), 1.0)     # same grain at every photo size
    small = _Im.fromarray(y.astype(np.uint8)).resize((max(1, int(size[1] * scale)), max(1, int(size[0] * scale))))
    fine = np.abs(np.asarray(small, np.float32) - np.asarray(small.filter(_If.GaussianBlur(2)), np.float32))
    fine = np.asarray(_Im.fromarray(np.clip(fine * 8, 0, 255).astype(np.uint8)).resize(size[::-1]), np.float32)
    grain = np.median(fine[jaw]) / max(float(np.median(fine[smooth])), 1.0)
    return bool((y[jaw] < cheek_luma * 0.70).mean() > JAW_DARK_SHARE and grain > JAW_GRAIN)


def photo_features(rgb, debug=None):
    """Hair numbers of a photo (uint8 (H, W, 3))."""
    L = detect(rgb)
    if L is None:
        raise HairMatchError('no face found in the photo')
    seg = _segment(rgb)
    h, w = seg.shape
    top, ex, ey, H = _frame(L)
    yy, xx = np.mgrid[0:h, 0:w]
    rel = np.stack([xx + 0.5 - top[0], yy + 0.5 - top[1]], -1)
    u = (rel @ ex) / H                       # across the face
    v = (rel @ ey) / H                       # up from the forehead top
    Lu = ((L[:, :2] - top) @ ex) / H
    Lv = ((L[:, :2] - top) @ ey) / H
    half = (Lu[LM['left']] - Lu[LM['right']]) / 2
    mid = (Lu[LM['left']] + Lu[LM['right']]) / 2
    hair = seg == HAIR_CLASS

    # top: highest hair above the face (within the face width)
    col = hair & (np.abs(u - mid) < half * 0.8)
    top_h = float(v[col].max()) if col.any() else 0.0
    top_h = max(top_h, 0.0)
    # side: hair beside the face at forehead height
    band = hair & (np.abs(v + 0.05) < 0.06)
    side = float(max(0.0, (np.abs(u[band] - mid).max() - half))) if band.any() else 0.0
    # colour: hair above the brows
    brow_v = min(Lv[LM['brow_r']], Lv[LM['brow_l']])
    up = hair & (v > brow_v + 0.03)
    colour = hair_tone(rgb[up]) if up.sum() > 40 else None
    # beard: lower face (below the nose, inside the jaw line) covered by hair or dark
    from .phototex import polygon_mask
    oval = polygon_mask((h, w), L[FACE_OVAL, :2]) > 0.5
    low = oval & (v < Lv[LM['nose']] - 0.04) & (np.abs(u - mid) < half * 0.85)
    mouth = np.hypot(u - Lu[LM['mouth']], (v - Lv[LM['mouth']]) * 1.8) < 0.09
    low &= ~mouth
    cheek = oval & (v < brow_v - 0.12) & (v > Lv[LM['nose']]) & ~hair
    skin_px = cheek & (seg == FACE_CLASS)
    skin = _robust_mean(rgb[skin_px]) if skin_px.sum() > 40 else None
    # keep away from the jaw line: the shadow under the chin and along the
    # jaw is not a beard (shrink the oval by ~6 % of the face height)
    from PIL import Image as _Im, ImageFilter as _If
    face_px = float(np.hypot(*(L[LM['top'], :2] - L[LM['chin'], :2])))
    k = max(3, int(face_px * 0.06) | 1)
    inner = np.asarray(min_filter(_Im.fromarray((oval * 255).astype(np.uint8)), k)) > 127
    low &= inner
    beard = 0.0
    if low.sum() > 30:
        y = rgb[..., :3].astype(np.float64) @ [0.299, 0.587, 0.114]
        # darkness against the cheek of the same side (one side may lie in shadow)
        dark = np.zeros_like(low)
        for half_m in (u < mid, u >= mid):
            ch = cheek & half_m
            ref = np.median(y[ch]) if ch.sum() > 30 else (np.median(y[cheek]) if cheek.sum() > 30
                                                          else np.median(y[oval]))
            # dark skin: lips, stubble and shading lie closer together, a beard
            # must be relatively darker to count
            rel = float(np.clip(0.62 - 0.004 * (140.0 - ref), 0.4, 0.62))
            dark |= (y < ref * rel) & low & half_m
        beard = float(max((hair & low).sum(), dark.sum()) / low.sum())
    # moustache and chin tuft: small beards that the share of the whole lower face hardly shows
    stache = tuft = 0.0
    beard_px = np.zeros_like(low)
    y_all = rgb[..., :3].astype(np.float64) @ [0.299, 0.587, 0.114]
    ref_y = float(np.median(y_all[cheek])) if cheek.sum() > 30 else float(np.median(y_all[oval]))
    rel_y = TUFT_DARK
    across = np.abs(u - mid) < half * 0.45
    mouth_v, nose_v, chin_v = Lv[LM['mouth']], Lv[LM['nose']], Lv[LM['chin']]
    for name, box in (('stache', across & (v > mouth_v + 0.05) & (v < nose_v - 0.03)),
                      ('tuft', across & oval & (v < mouth_v - 0.06) & (v > chin_v + 0.02))):
        if box.sum() > 30:
            share = float(((y_all < ref_y * rel_y) | hair)[box].mean())
            beard_px |= box & ((y_all < ref_y * rel_y) | hair)
            stache, tuft = (share, tuft) if name == 'stache' else (stache, share)
    beard = max(beard, TUFT_WEIGHT * tuft + STACHE_WEIGHT * stache)
    beard_rgb = _robust_mean(rgb[beard_px], band=HAIR_BAND) if beard_px.sum() > 60 else None
    f = {'colour': None if colour is None else [float(c) for c in colour],
         'skin': None if skin is None else [float(c) for c in skin],
         'top': top_h, 'side': side, 'beard': beard, 'stache': stache, 'tuft': tuft,
         'beard_rgb': None if beard_rgb is None else [float(c) for c in beard_rgb],
         'full_beard': full_beard(rgb, L, hair, ref_y)}
    if debug is not None:
        debug.update(seg=seg, landmarks=L, hair_pixels=int(hair.sum()))
    return f


# ------------------------------------------------------------------ donor heads
_REF_UV = None


def reference_uvs(ref_dir):
    """UVs of the skin under the landmarks in LM, measured on one head."""
    from .head import Head
    from .phototex import head_landmarks
    head = Head(ref_dir)
    head.parts = [p for p in head.parts if not p.alpha_test]      # no beard in front of the chin
    pts, _ = head_landmarks(head)
    skin = [p for p in head.parts if p.material == SKIN]
    pos = np.concatenate([p.pos for p in skin])
    uv = np.concatenate([p.uv for p in skin])
    out = {}
    for k, i in LM.items():
        if np.isnan(pts[i]).any():
            raise HairMatchError('landmark %s not on the skin of the reference head' % k)
        out[k] = uv[np.argmin(((pos - pts[i]) ** 2).sum(1))].tolist()
    return out


def texture_skin_colour(tex, ref_uv):
    """Skin colour of a face texture: both cheeks, between nose and face sides."""
    th, tw = tex.shape[:2]
    pix = []
    for side_k in ('left', 'right'):
        c = np.array(ref_uv['nose']) * 0.55 + np.array(ref_uv[side_k]) * 0.45
        x0, y0 = int(c[0] * tw), int(c[1] * th)
        r = max(2, tw // 64)
        pix.append(np.asarray(tex)[max(0, y0 - r):y0 + r, max(0, x0 - r):x0 + r, :3].reshape(-1, 3))
    return _robust_mean(np.concatenate(pix))


def hair_part_material(name):
    """Materials a hair model may hold so that it can go on another head."""
    n = name.lower()
    return name == SKIN or 'hair' in n or 'head_shell' in n


def _hair_meshes(model):
    return [i for i, _ in enumerate(model.meshes)
            if 'hair' in model.material_of(i)['name'].lower() and 'uv0' in model.meshes[i].vertices]


def _hang(hm, hair_meshes, s_pos, P, H):
    """How far down the hair hangs, how much of it is below the ears and how far it stands off the skin,
    all without the beard."""
    from .hair import _nearest
    behind = min(P['left'][2], P['right'][2]) - 0.01
    heights, area = [], 0.0
    for i in hair_meshes:
        mesh = hm.meshes[i]
        points = mesh.positions().astype(np.float64)
        heights.append(points[points[:, 2] < behind, 1])
        t = points[mesh.triangles.astype(np.int64)]
        centre = t.mean(1)
        low = (centre[:, 2] < behind) & (centre[:, 1] < P['top'][1] - EAR_LINE * H)
        area += float(np.linalg.norm(np.cross(t[low, 1] - t[low, 0], t[low, 2] - t[low, 0]), axis=1).sum()) / 2
    heights = np.concatenate(heights or [np.empty(0)])
    drop = float((P['top'][1] - np.percentile(heights, 2)) / H) if len(heights) else 0.0
    cap = np.concatenate([hm.meshes[i].positions() for i in hair_meshes] or [np.empty((0, 3))]).astype(np.float64)
    cap = cap[(cap[:, 2] < behind) | (cap[:, 1] > P['top'][1] - 0.15 * H)]
    cap = cap[::max(1, len(cap) // 1500)]
    off = float(np.percentile(_nearest(cap, s_pos)[1], 95) / H) if len(cap) else 0.0
    return drop, float(area / H ** 2), off


def hang_features(face_dir, ref_uv):
    """Only the length numbers of a face folder (models alone, no textures), for an index built without them."""
    f = FaceFpk.read(os.path.join(face_dir, '#Win', 'face.fpk'))
    hm, fm = f.model('hair_high.fmdl'), f.model('face_high.fmdl')
    skin = [mesh for model in (fm, hm) for i, mesh in enumerate(model.meshes) if model.material_of(i)['name'] == SKIN]
    s_pos = np.concatenate([m.positions() for m in skin]).astype(np.float64)
    s_uv = np.concatenate([m.uvs(0) for m in skin]).astype(np.float64)
    P = {k: s_pos[np.argmin(((s_uv - np.array(uv)) ** 2).sum(1))] for k, uv in ref_uv.items()}
    H = P['top'][1] - P['chin'][1]
    return dict(zip(('drop', 'low', 'off'), _hang(hm, _hair_meshes(hm), s_pos, P, H)))


def donor_features(face_dir, ref_uv):
    """Hair numbers of a face folder, or None when it has no usable hair model
    (no hair_high.fmdl, or no scalp in it, so it cannot be transplanted)."""
    f = FaceFpk.read(os.path.join(face_dir, '#Win', 'face.fpk'))
    if 'hair_high.fmdl' not in f.model_names() or 'face_high.fmdl' not in f.model_names():
        return None
    hm, fm = f.model('hair_high.fmdl'), f.model('face_high.fmdl')
    from .hair import drop_eye_parts, missing_textures, scalp_in_face
    eyes = drop_eye_parts(hm)
    if missing_textures(face_dir, hm) or eyes and scalp_in_face(hm, ref_uv):
        return None              # textures gone, or (hair with eyes only) a scalp that reaches into the face
    mats = [hm.material_of(i)['name'] for i in range(len(hm.meshes))]
    if SKIN not in mats:
        return None
    if not all(hair_part_material(m) for m in mats):
        return None              # eye lines etc. in the hair model belong to the donor's face, not ours
    skin = [mesh for model in (fm, hm) for i, mesh in enumerate(model.meshes)
            if model.material_of(i)['name'] == SKIN]
    s_pos = np.concatenate([m.positions() for m in skin]).astype(np.float64)
    s_uv = np.concatenate([m.uvs(0) for m in skin]).astype(np.float64)
    P = {k: s_pos[np.argmin(((s_uv - np.array(uv)) ** 2).sum(1))] for k, uv in ref_uv.items()}
    H = P['top'][1] - P['chin'][1]
    if H <= 0.05:
        return None
    mid = (P['left'][0] + P['right'][0]) / 2
    half = abs(P['left'][0] - P['right'][0]) / 2
    hi = _hair_meshes(hm)
    feats = {'top': 0.0, 'side': 0.0, 'beard': 0.0, 'tail': 0.0, 'colour': None, 'skin': None}
    fp = os.path.join(face_dir, 'sourceimages', '#windx11', 'face_bsm_alp.ftex')
    if os.path.exists(fp):
        s = texture_skin_colour(np.asarray(Ftex.read(fp).image(), np.float32), ref_uv)
        feats['skin'] = None if s is None else [float(x) for x in s]
    if hi:
        hp = np.concatenate([hm.meshes[i].positions() for i in hi]).astype(np.float64)
        front = hp[:, 2] > min(P['left'][2], P['right'][2]) - 0.01
        col = np.abs(hp[:, 0] - mid) < half * 0.8
        if col.any():
            feats['top'] = float(max(0.0, (hp[col, 1].max() - P['top'][1]) / H))
        band = np.abs(hp[:, 1] - (P['top'][1] - 0.05 * H)) < 0.06 * H
        if band.any():
            feats['side'] = float(max(0.0, (np.abs(hp[band, 0] - mid).max() - half) / H))
        feats['tail'] = _tail(hm, hp, s_pos, P, H)
        feats['drop'], feats['low'], feats['off'] = _hang(hm, hi, s_pos, P, H)
        # beard: lower-face skin points with hair just in front of them
        low = (s_pos[:, 1] < P['nose'][1] - 0.04 * H) & (s_pos[:, 1] > P['chin'][1] - 0.02 * H) \
            & (np.abs(s_pos[:, 0] - mid) < half * 0.85) & (s_pos[:, 2] > P['right'][2])
        mouth = np.hypot(s_pos[:, 0] - P['mouth'][0], (s_pos[:, 1] - P['mouth'][1]) * 1.8) < 0.09 * H
        low &= ~mouth
        hb = hp[front & (hp[:, 1] < P['nose'][1])]
        if low.any() and len(hb):
            lp = s_pos[low]
            near = np.zeros(len(lp), bool)
            for j in range(0, len(hb), 1500):
                d = ((lp[:, None] - hb[None, j:j + 1500]) ** 2).sum(-1).min(1)
                near |= d < 0.008 ** 2
            feats['beard'] = float(near.mean())
        # colour: the hair texture under the hair (above the nose), alpha weighted
        cols, wts = [], []
        beard_cols, beard_wts = [], []
        beard_stems, other_stems = set(), set()
        tdir = os.path.join(face_dir, 'sourceimages', '#windx11')
        cache = {}
        for i in hi:
            mesh = hm.meshes[i]
            base = next((t for k, t in hm.material_of(i)['textures'].items() if k.startswith('Base_Tex')), '')
            stem = os.path.splitext(os.path.basename(base))[0]
            p = os.path.join(tdir, stem + '.ftex')
            if not os.path.exists(p):
                continue
            if stem not in cache:
                cache[stem] = np.asarray(Ftex.read(p).image(), np.float32)
            tex = cache[stem]
            th, tw = tex.shape[:2]
            pos = mesh.positions()
            tri = mesh.triangles.astype(np.int64)
            uv = mesh.uvs(0).astype(np.float64)
            centers = pos[tri].mean(1)
            above = centers[:, 1] > P['nose'][1]
            below = ((centers[:, 1] < P['nose'][1]) & (centers[:, 1] > P['chin'][1] - .02 * H)
                     & (np.abs(centers[:, 0] - mid) < half * .85) & (centers[:, 2] > P['right'][2]))
            if below.any():
                beard_stems.add(stem)
            if (~below).any():
                other_stems.add(stem)
            bc = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]], np.float64)
            bc /= bc.sum(1, keepdims=True)
            for keep, colors, weights in ((above, cols, wts), (below, beard_cols, beard_wts)):
                if not keep.any():
                    continue
                q = np.einsum('sk,tkc->tsc', bc, uv[tri[keep]]).reshape(-1, 2)
                xi = np.clip((q[:, 0] % 1.0) * tw, 0, tw - 1).astype(int)
                yi = np.clip((q[:, 1] % 1.0) * th, 0, th - 1).astype(int)
                c = tex[yi, xi]
                colors.append(c[:, :3]); weights.append(c[:, 3] / 255.0)
        feats['beard_only_textures'] = sorted(beard_stems - other_stems)
        if beard_cols:
            c = _robust_mean(np.concatenate(beard_cols), np.concatenate(beard_wts) ** 2, band=HAIR_BAND)
            feats['beard_colour'] = None if c is None else [round(float(x)) for x in c]
        if cols:
            c = _robust_mean(np.concatenate(cols), np.concatenate(wts) ** 2, band=HAIR_BAND)
            feats['colour'] = None if c is None else [float(x) for x in c]
            feats['hair_textures'] = sorted(cache)
    return feats


def _tail(hm, hp, s_pos, P, H):
    """Ponytail / bun: how much further the hair stands off the skull at the
    back than at the sides (in face heights).  Long or big hair stands off
    everywhere; a tail or bun only at the back."""
    scalp = [m for i, m in enumerate(hm.meshes) if hm.material_of(i)['name'] == SKIN]
    sp = np.concatenate([m.positions() for m in scalp]).astype(np.float64)
    c = np.array([(P['left'][0] + P['right'][0]) / 2, P['nose'][1] + 0.1 * H, sp[:, 2].mean()])
    ds = np.concatenate([s_pos, sp]) - c
    rs = np.linalg.norm(ds, axis=1)
    ds /= np.maximum(rs, 1e-9)[:, None]
    cos = np.cos(np.radians(8))

    def stand_off(pts):
        if not len(pts):
            return 0.0
        dv = pts - c
        rv = np.linalg.norm(dv, axis=1)
        dv /= np.maximum(rv, 1e-9)[:, None]
        o = np.full(len(pts), -1.0)
        for j in range(0, len(pts), 2000):
            r = np.where(dv[j:j + 2000] @ ds.T > cos, rs[None], 0).max(1)
            ok = r > 0
            o[j:j + 2000][ok] = (rv[j:j + 2000][ok] - r[ok]) / H
        return float(np.percentile(o, 99.5))
    back = stand_off(hp[hp[:, 2] < c[2] - 0.15 * H])
    side = stand_off(hp[(np.abs(hp[:, 0] - c[0]) > 0.3 * H) & (np.abs(hp[:, 2] - c[2]) < 0.15 * H)])
    return back - side


def recoloured_hair_textures(donor_dir, donor_feats, target, exact=True):
    """{stem: recoloured texture} for the donor's hair base textures.

    exact=True (default) measures the typical colour in the texture and reaches the target; exact=False is the
    older estimate-based `recolour`."""
    out = {}
    if donor_feats.get('colour') is None:
        return out
    for stem in donor_feats.get('hair_textures', []):
        p = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
        if os.path.exists(p):
            tex = np.asarray(Ftex.read(p).image(), np.float32)
            out[stem] = recolour_exact(tex, target) if exact else recolour(tex, donor_feats['colour'], target)
    return out


def recoloured_beard_textures(donor_dir, features, target, exact=True):
    """Use independently referenced beard textures only; shared textures remain intact.

    exact=True (default) measures the typical colour in the texture itself and reaches the target, as the hair does;
    exact=False is the older estimate-based `recolour`."""
    if not features or not features.get('beard_colour') or not features.get('beard_only_textures'):
        raise HairMatchError('This donor does not have independently recolourable beard textures.')
    result = {}
    for stem in features['beard_only_textures']:
        path = os.path.join(donor_dir, 'sourceimages', '#windx11', stem + '.ftex')
        if not os.path.isfile(path):
            raise HairMatchError('Missing beard texture: ' + stem)
        tex = np.asarray(Ftex.read(path).image(), np.float32)
        result[stem] = recolour_exact(tex, target) if exact else recolour(tex, features['beard_colour'], target)
    return result


def _key(face_dir):
    p = os.path.join(face_dir, '#Win', 'face.fpk')
    t = os.path.join(face_dir, 'sourceimages', '#windx11')
    m = os.path.getmtime(p)
    if os.path.isdir(t):
        m = max([m] + [os.path.getmtime(os.path.join(t, n)) for n in os.listdir(t) if n.startswith('hair')])
    return round(m, 1)


def _measure_head(job):
    """(features, None) of one face folder, or (None, the reason it cannot be read)."""
    face_dir, ref_uv = job
    try:
        return donor_features(face_dir, ref_uv), None
    except Exception as ex:                   # a broken folder must not stop the index
        return None, str(ex)


def _measure_heads(folders, ref_uv):
    """_measure_head for every folder, in order; on several processes when there is enough to do."""
    jobs = [(d, ref_uv) for d in folders]
    number = parallel.processes(len(jobs), limit=MEASURE_PROCESSES)
    done = 0
    if number:
        for f, error in parallel.ordered(_measure_head, jobs, number):
            if error:                             # several processes share the memory: once more on its own
                f, error = _measure_head(jobs[done])
            yield f, error
            done += 1
    for job in jobs[done:]:                       # too few for processes, or they could not be used
        yield _measure_head(job)


def build_index(roots, ref_dir, progress=None, index_path=INDEX):
    """Measure every face folder under roots (cached).  Returns the index dict."""
    idx = {'version': INDEX_VERSION, 'ref_uv': None, 'heads': {}}
    if os.path.exists(index_path):
        with open(index_path, encoding='utf-8') as fh:
            old = json.load(fh)
        if old.get('version') == INDEX_VERSION:
            idx = old
            # one spelling per folder (C:/a vs C:\a): otherwise a different
            # spelling of the same face folders re-measures every head
            idx['heads'] = {os.path.normpath(d): e for d, e in idx['heads'].items()}
    if idx['ref_uv'] is None:
        idx['ref_uv'] = reference_uvs(ref_dir)
    roots = [os.path.normpath(r) for r in roots]
    dirs = []
    for r in roots:
        if os.path.isdir(r):
            dirs += [os.path.join(r, d) for d in sorted(os.listdir(r))
                     if os.path.exists(os.path.join(r, d, '#Win', 'face.fpk'))]
    seen, changed = set(), idx['ref_uv'] is None or not idx['heads']
    todo = {}                                     # folder -> key: new or changed heads
    saved = time.monotonic()

    def save_now_and_then():
        nonlocal saved
        if time.monotonic() - saved >= SAVE_EVERY:
            _save(idx, index_path)
            saved = time.monotonic()

    for n, d in enumerate(dirs):
        seen.add(d)
        try:
            k = _key(d)
        except OSError:
            continue
        e = idx['heads'].get(d)
        if e is not None and e.get('key') == k and (e.get('features') is None or 'tail' in e['features']):
            if e.get('features') is None or 'off' in e['features']:
                continue
            try:
                e['features'].update(hang_features(d, idx['ref_uv']))
                changed = True
                if progress and n % 10 == 0:
                    progress(n, len(dirs), d, None)
                save_now_and_then()
                continue
            except Exception:  # noqa: BLE001 (measure the whole head again below)
                pass
        todo[d] = k
    done = len(dirs) - len(todo)
    for (d, k), (f, error) in zip(todo.items(), _measure_heads(list(todo), idx['ref_uv'])):
        if error and progress:
            progress(done, len(dirs), d, 'Fehler: %s' % error)
        idx['heads'][d] = {'key': k, 'features': f}
        changed = True
        done += 1
        if progress and done % 10 == 0:
            progress(done, len(dirs), d, None)
        save_now_and_then()
    for d in list(idx['heads']):
        if d not in seen and any(os.path.normcase(os.path.abspath(os.path.dirname(d))) == os.path.normcase(os.path.abspath(r)) for r in roots):
            del idx['heads'][d]
            changed = True
    if changed:
        _save(idx, index_path)
    if progress:
        progress(len(dirs), len(dirs), '', None)
    # The cache can contain other face libraries, including paths from an
    # older installation. Automatic selection may only rank current heads.
    return dict(idx, heads={d: idx['heads'][d] for d in dirs if d in idx['heads']})


def _save(idx, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import time
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(idx, fh)
    for i in range(20):                    # another run may be reading or writing it
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.5)
    os.remove(tmp)                         # keep the old index; the next run saves again


def relative_hair_colour(f):
    """Hair colour as if the skin were a fixed neutral tone: removes the
    light and camera of a photo (and of the texture), keeps how much darker,
    redder or yellower the hair is than the skin."""
    h = np.maximum(np.asarray(f['colour'], np.float64), 1.0)
    if f.get('skin') is None:
        return h
    s = np.maximum(np.asarray(f['skin'], np.float64), 1.0)
    return np.clip(h / s * NEUTRAL_SKIN, 0, 255)


def colour_difference(a, b):
    """CIE Lab distance of the skin-relative hair colours."""
    return float(np.linalg.norm(lab(relative_hair_colour(a)) - lab(relative_hair_colour(b))))


def distance(a, b, colour_unit=None):
    """How unlike two hair descriptions are (0 = same)."""
    d = 0.0
    if a['colour'] is not None and b['colour'] is not None:
        d += (colour_difference(a, b) / (colour_unit or WEIGHTS['colour'])) ** 2
    else:
        d += 1.0
    for k in ('top', 'side', 'beard'):
        d += ((a[k] - b[k]) / WEIGHTS[k]) ** 2
    return float(np.sqrt(d))


BUZZ_TOP, BUZZ_SIDE = 0.05, 0.03     # 'Millimeterschnitt': hair at most this far above / beside the head
# Length, in face heights below the forehead top (the beard in front of the face sides does not count):
LONG_DROP = 0.95          # 'Lang': the hair reaches down to this
EAR_LINE = 0.6            # roughly the ear lobes
MEDIUM_AREA = 1.0         # 'Mittellang': at least this much hair surface below EAR_LINE (in face heights squared)
BUZZ_OFF = 0.073          # 'Buzz Cut': 95 % of the hair lies this close to the skin (in face heights)
TAIL_MIN = 0.25                      # 'Zopf / Dutt': hair stands off this much more at the back


def is_buzz(f):
    if 'off' in f:                  # 'top' contains the skull's own height, so it cannot tell a buzz cut
        return f['off'] <= BUZZ_OFF
    return f['top'] <= BUZZ_TOP and f['side'] <= BUZZ_SIDE


def catalog(index, exclude=()):
    """Group available PES donor heads by observable shape/length.

    These are geometric categories, not a claim that PES ships a fixed number
    of hairstyles. Each installed face folder can contribute another donor.
    """
    groups = {k: [] for k in ('short', 'medium', 'long', 'high_volume', 'ponytail_bun', 'buzz', 'bald')}
    ex = {os.path.normcase(os.path.abspath(e)) for e in exclude}
    seen = set()
    for folder, entry in index.get('heads', {}).items():
        f = entry.get('features') or {}
        if not f or os.path.normcase(os.path.abspath(folder)) in ex:
            continue
        pid = os.path.basename(folder)
        if pid in seen:
            continue
        seen.add(pid)
        top, side, tail = float(f.get('top', 0)), float(f.get('side', 0)), float(f.get('tail', 0))
        item = {'id': pid, 'dir': os.path.abspath(folder), 'top': top, 'side': side, 'tail': tail,
                'beard': float(f.get('beard', 0))}
        # exactly one length per head; an index without the length numbers (older build) counts as short
        groups['bald' if top < 0.015 and side < 0.015 else 'buzz' if is_buzz(f)
               else 'long' if float(f.get('drop', 0)) >= LONG_DROP or tail >= TAIL_MIN
               else 'medium' if float(f.get('low', 0)) >= MEDIUM_AREA else 'short'].append(item)
        if top >= 0.25 and side >= 0.12:
            groups['high_volume'].append(item)
        if tail >= TAIL_MIN:
            groups['ponytail_bun'].append(item)
    return {k: v for k, v in groups.items() if v}


def skin_busyness(tex, ref_uv):
    """How much fine detail (tattoos, scars, painted stubble) the skin below
    the brows has: spread of the high-passed brightness (0 = smooth)."""
    from PIL import Image as _Im, ImageFilter as _If
    t = np.asarray(tex, np.float32)
    y = t[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    im = _Im.fromarray(np.clip(y, 0, 255).astype(np.uint8)).resize((256, 256))
    a = np.asarray(im, np.float32)
    hp = a - np.asarray(im.filter(_If.GaussianBlur(6)), np.float32)
    brow = int(min(ref_uv['brow_r'][1], ref_uv['brow_l'][1]) * 256) + 4
    return float(np.abs(hp[brow:]).mean() / max(a[brow:].mean(), 1.0))


def suggest_base(photo_feats, index, n=5, exclude=()):
    """[(distance, folder)] of base heads for the photo: skin tone closest to
    the photo's (hue and saturation count more than brightness, which the
    camera changes), no beard (its painted shadow would show)."""
    if photo_feats.get('skin') is None:
        return []
    ps = lab(photo_feats['skin'])
    ex = {os.path.normcase(os.path.abspath(e)) for e in exclude}
    out = []
    for d, e in index['heads'].items():
        f = e.get('features')
        if not f or f.get('skin') is None or f['beard'] > 0.03 or os.path.normcase(os.path.abspath(d)) in ex:
            continue
        diff = lab(f['skin']) - ps
        out.append((float(np.sqrt((0.5 * diff[0]) ** 2 + diff[1] ** 2 + diff[2] ** 2)), d))
    out.sort()
    picked, ids = [], set()
    for t in out:
        if os.path.basename(t[1]) not in ids:
            ids.add(os.path.basename(t[1]))
            picked.append(t)
        if len(picked) == n:
            break
    return picked


def suggest(photo_feats, index, n=6, exclude=(), recolour=False, buzz=False, tail=False, undercut=False):
    """[(distance, folder, features)] of the n closest donors.  buzz: only
    heads with a buzz cut (hair painted on the scalp or lying flat on it),
    matched on colour and beard."""
    if buzz:
        photo_feats = dict(photo_feats, top=0.0, side=0.0)
    # tail: hair tied back looks flat from the front, so height and width of
    # the photo say nothing; match on colour and beard
    ex = {os.path.normcase(os.path.abspath(e)) for e in exclude}
    out = []
    for d, e in index['heads'].items():
        f = e.get('features')
        if not f or os.path.normcase(os.path.abspath(d)) in ex:
            continue
        if buzz and not is_buzz(f):
            continue
        if tail and f.get('tail', 0.0) < TAIL_MIN:
            continue
        pf = dict(photo_feats, top=f['top'], side=f['side']) if tail else photo_feats
        if undercut:      # sides get shaved: only the hair on top must match the photo
            pf = dict(photo_feats, side=f['side'])
        out.append((distance(pf, f, RECOLOUR_UNIT if recolour else None), d, f))
    out.sort(key=lambda t: t[0])
    picked, ids = [], set()
    for t in out:                       # the same head can sit in several patch folders
        if os.path.basename(t[1]) not in ids:
            ids.add(os.path.basename(t[1]))
            picked.append(t)
        if len(picked) == n:
            break
    return picked


CLOSED_EDGES = 0.15       # a piece of the hair model with fewer open edges than this is a closed body, not a hair card
STRANDS = 30              # this many closed long pieces: dreadlocks, twists or braids
GEAR_PIECES = 8           # ... and this many in a long, closed model: head guard or hair band


def hair_style(face_dir, features=None):
    """'strands' (dreadlocks, twists, braids), 'gear' (head guard, hair band) or '' for ordinary hair.

    Hair is made of flat cards with open edges all round; strands and padding are closed tubes.  Measured on 4000
    heads: the rule for strands found only such styles, the one for gear only head guards and hair bands."""
    model = FaceFpk.read(os.path.join(face_dir, '#Win', 'face.fpk')).model('hair_high.fmdl')
    total = closed = strands = 0
    for i, mesh in enumerate(model.meshes):
        name = model.material_of(i)['name']
        if name == SKIN or 'shell' in name:
            continue
        pos = mesh.positions()
        corners = mesh.triangles.astype(np.int64)
        _, welded = np.unique(np.round(pos, 4), axis=0, return_inverse=True)
        tri = welded.ravel()[corners]
        parent = list(range(int(tri.max()) + 1)) if len(tri) else []

        def root(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for x, y, z in tri.tolist():
            r = root(x)
            parent[root(y)] = r
            parent[root(z)] = r
        piece_of = np.array([root(x) for x in tri[:, 0].tolist()])
        for piece in np.unique(piece_of):
            own = piece_of == piece
            t = tri[own]
            total += len(t)
            if len(t) < 12:
                continue
            edges = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
            _, count = np.unique(edges, axis=0, return_counts=True)
            if (count == 1).sum() >= CLOSED_EDGES * len(count):
                continue
            closed += len(t)
            spread = np.sort(np.maximum(np.linalg.eigvalsh(np.cov(pos[np.unique(corners[own])].T)), 1e-14))
            strands += bool(spread[2] > 4.0 * spread[1])            # more than twice as long as wide
    if not total:
        return ''
    if strands >= STRANDS and closed >= 0.5 * total:
        return 'strands'
    if strands >= GEAR_PIECES and closed >= 0.8 * total and (features or {}).get('drop', 0.0) >= 0.6:
        return 'gear'
    return ''


def plain_hair_first(candidates, own=()):
    """The suggestions for the automatic choice: head guards and hair bands are left out, dreadlocks and braids go
    to the end, because nothing tells that the player in the photo wears them.  The player's own head (`own`) stays."""
    plain, strands = [], []
    for candidate in candidates:
        _, folder, features = candidate
        try:
            style = '' if folder in own else hair_style(folder, features)
        except Exception:  # noqa: BLE001 (an unreadable donor is sorted out by the compatibility check)
            style = ''
        if style != 'gear':
            (strands if style == 'strands' else plain).append(candidate)
    return plain + strands


def rank_by_silhouette(candidates, photo_debug, ref_uv, size=96):
    """Compare visible donor hair with a frontal photo in face-height units."""
    from .head import Head

    landmarks = photo_debug['landmarks']
    if abs(yaw_degrees(landmarks)) > 22:
        return candidates, {}
    top, ex, ey, height = _frame(landmarks)
    if not np.isfinite(height) or height < 40:
        return candidates, {}

    span = 1.65
    centre_y = 0.10
    v, u = np.mgrid[:size, :size]
    u = ((u + 0.5) / size - 0.5) * span
    v = (0.5 - (v + 0.5) / size) * span + centre_y
    xy = top + height * (u[..., None] * ex + v[..., None] * ey)
    seg = photo_debug['seg']
    x, y = np.floor(xy).astype(np.intp).transpose(2, 0, 1)
    visible = (x >= 0) & (x < seg.shape[1]) & (y >= 0) & (y < seg.shape[0])
    # Keep side hair while excluding the mouth and beard from the comparison.
    brow = ((landmarks[[LM['brow_l'], LM['brow_r']], :2] - top) @ ey).min() / height
    cheek = ((landmarks[[LM['left'], LM['right']], :2] - top) @ ex) / height
    visible &= (v > brow) | ((v > -0.65) & ((u < cheek.min()) | (u > cheek.max())))
    photo_mask = (seg[y.clip(0, seg.shape[0] - 1), x.clip(0, seg.shape[1] - 1)] == HAIR_CLASS) & visible
    crown = photo_mask & (v > 0.08)
    if np.count_nonzero(crown) < size**2 * 0.0037:
        return candidates, {}

    overlaps = {}
    for _, folder, _ in candidates[:32]:
        try:
            head = Head(folder)
            skin = head.skin_parts()
            xyz = np.concatenate([p.pos for p in skin])
            uv = np.concatenate([p.uv for p in skin])
            anchors = {k: xyz[np.argmin(((uv - ref_uv[k]) ** 2).sum(1))]
                       for k in ('left', 'right', 'top', 'chin')}
            h = anchors['top'][1] - anchors['chin'][1]
            if h < 0.05:
                continue
            cx = (anchors['left'][0] + anchors['right'][0]) / 2
            cy = anchors['top'][1] + centre_y * h
            alpha = head.front_hair_mask(size, (np.array([cx, cy]), span * h / size))
            donor_mask = (alpha >= 0.25) & visible
            overlaps[folder] = float(np.count_nonzero(photo_mask & donor_mask)
                                     / np.count_nonzero(photo_mask | donor_mask))
        except Exception:  # an unreadable donor remains eligible for the existing compatibility check
            continue
    scored = [c for c in candidates if c[1] in overlaps]
    if len(scored) < 3 or max(overlaps.values()) < 0.25:
        return candidates, {}
    scored.sort(key=lambda c: c[0] + 4.0 * (1 - overlaps[c[1]]))
    return scored + [c for c in candidates if c[1] not in overlaps], overlaps


BEARD_MARGIN = 0.05         # the face outline, grown by this much, is beard and not loose hair
CHIN_WIDTH = 0.36           # ... and so is everything under the chin: this share of the face width each side
HANGING_LIMIT = 0.002       # hair below the nose that the photo does not show, as a share of the face area


def hanging_hair(photo_seg, photo_landmarks, face_alpha, face_landmarks, size=256):
    """Hair of the built face hanging beside and below the nose where the photo shows none (braids or strands of
    the hair donor), as a share of the face area.  face_alpha: hair coverage 0..1 in the pixels of the face
    render.  Hair on the face itself does not count (a beard along the jaw is not loose hair), only hair beside it."""
    from PIL import Image
    from .phototex import polygon_mask
    from .measures import OVAL, _common_frame         # here: measures imports this module
    maps = []
    for layer, marks, method in ((photo_seg, photo_landmarks, Image.NEAREST),
                                 (np.clip(face_alpha, 0, 1) * 255, face_landmarks, Image.BILINEAR)):
        matrix, pts, _ = _common_frame(marks, size, 0.39, 0.61, 0.50)
        out = Image.fromarray(np.asarray(layer, np.uint8)).transform((size, size), Image.AFFINE, matrix,
                                                                      resample=method, fillcolor=0)
        maps.append((np.asarray(out), pts))
    (seg, pts), (alpha, own) = maps
    near = seg == HAIR_CLASS
    for _ in range(4):                                  # tolerance: outlines never match exactly
        grown = near.copy()
        grown[1:] |= near[:-1]; grown[:-1] |= near[1:]; grown[:, 1:] |= near[:, :-1]; grown[:, :-1] |= near[:, 1:]
        near = grown
    face_area = polygon_mask((size, size), own[list(OVAL)], grow=BEARD_MARGIN) > 0.5      # where a beard sits
    loose = (alpha > 40) & ~near & (seg != FACE_CLASS) & ~face_area & (np.arange(size)[:, None] > pts[2, 1])
    face = pts[list(OVAL)]
    centre = (face[:, 0].max() + face[:, 0].min()) / 2
    loose &= np.abs(np.arange(size)[None, :] - centre) > CHIN_WIDTH * np.ptp(face[:, 0])
    area = max(np.ptp(face[:, 0]) * np.ptp(face[:, 1]), 1.0)
    return float(loose.sum() / area)
