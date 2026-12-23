"""More ways to compare the photo with the built face: skin tone, hair colour and iris colour as Lab distances
(Delta E, smaller is closer), plus one summary line.  Both pictures go through the same measuring code, so a
bias of the method (lighting, camera) hits photo and render alike."""
import numpy as np

from . import hairmatch

CHEEKS = ((50, 101, 117), (280, 330, 346))          # MediaPipe landmark triples spanning a cheek patch each
FOREHEAD = (9, 107, 336)
IRIS = ((468, 469, 470, 471, 472), (473, 474, 475, 476, 477))      # centre + 4 border points per eye


def _patch(rgb, points, shrink=0.55):
    """Pixels of the triangle between three points, shrunk towards its centre."""
    p = np.asarray(points, np.float64)
    centre = p.mean(0)
    p = centre + shrink * (p - centre)
    h, w = rgb.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    a, b, c = p
    d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(d) < 1e-9:
        return np.zeros((0, 3))
    l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d
    l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
    inside = (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0)
    return rgb[inside][:, :3]


def skin_lab(rgb, landmarks):
    """Median Lab of both cheeks and the forehead (nothing for a hidden face)."""
    L = np.asarray(landmarks)[:, :2]
    pieces = [_patch(rgb, L[list(t)]) for t in (*CHEEKS, FOREHEAD)]
    pixels = np.concatenate([p for p in pieces if len(p)] or [np.zeros((0, 3))])
    return None if len(pixels) < 30 else np.median(hairmatch.lab(pixels), axis=0)


def hair_lab(rgb, segmentation=None):
    """Median Lab of the hair pixels (the brightest half is dropped from highlights: median is used)."""
    mask = (hairmatch._segment(rgb) if segmentation is None else segmentation) == hairmatch.HAIR_CLASS
    return None if mask.sum() < 200 else np.median(hairmatch.lab(rgb[mask][:, :3]), axis=0)


def iris_lab(rgb, landmarks):
    """Median Lab of the iris ring (between pupil and rim) of both eyes; None without iris landmarks."""
    L = np.asarray(landmarks)[:, :2]
    if len(L) < 478:
        return None
    h, w = rgb.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    pixels = []
    for ring in IRIS:
        centre = L[ring[0]]
        radius = float(np.mean([np.linalg.norm(L[i] - centre) for i in ring[1:]]))
        if radius < 2:
            continue
        distance = np.hypot(xs - centre[0], ys - centre[1])
        ring_mask = (distance > 0.45 * radius) & (distance < 0.85 * radius)
        pixels.append(rgb[ring_mask][:, :3])
    pixels = np.concatenate(pixels) if pixels else np.zeros((0, 3))
    return None if len(pixels) < 12 else np.median(hairmatch.lab(pixels), axis=0)


EYES_AND_BROWS = ((70, 63, 105, 66, 107, 133, 153, 145, 33), (336, 296, 334, 293, 300, 263, 374, 380, 362))
LIPS = (61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291, 375, 321, 405, 314, 17, 84, 181, 91, 146)
OVAL = (10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150,
        136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109)


def _common_frame(landmarks, size, left, right, height):
    """Affine map (PIL, output -> input) that puts the eyes level at fixed places, and the landmarks there."""
    L = np.asarray(landmarks)[:, :2].astype(np.float64)
    a, b = (L[33] + L[133]) / 2, (L[362] + L[263]) / 2
    ta, tb = np.array([left, height]) * size, np.array([right, height]) * size
    z = complex(*(b - a)) / complex(*(tb - ta))                 # in = z * (out - ta) + a
    shift = complex(*a) - z * complex(*ta)
    pts = (np.array([complex(*p) for p in L]) - shift) / z
    return (z.real, -z.imag, shift.real, z.imag, z.real, shift.imag), np.stack([pts.real, pts.imag], 1), abs(z)


def hair_overlap(photo_hair, photo_landmarks, face_hair, face_landmarks, size=128):
    """How well the hair of the face covers the photo's hair (masks, aligned by the eyes): intersection over union
    above the chin.  None when neither shows hair."""
    from PIL import Image
    masks = []
    for hair, marks in ((photo_hair, photo_landmarks), (face_hair, face_landmarks)):
        matrix, pts, _ = _common_frame(marks, size, 0.39, 0.61, 0.55)
        out = Image.fromarray(np.asarray(hair, np.uint8) * 255).transform((size, size), Image.AFFINE, matrix,
                                                                          resample=Image.BILINEAR)
        mask = np.asarray(out) > 127
        mask &= np.arange(size)[:, None] < pts[2, 1]            # below the nose it is beard or long hair on a shirt
        masks.append(mask)
    union = (masks[0] | masks[1]).sum()
    return None if union < 50 else float((masks[0] & masks[1]).sum() / union)


HANGING_LIMIT = 0.002       # hair below the nose that the photo does not show, as a share of the face area


def hanging_hair(photo_seg, photo_landmarks, face_alpha, face_landmarks, size=256):
    """Hair of the built face hanging beside and below the nose where the photo shows none (braids or strands of
    the hair donor), as a share of the face area.  face_alpha: hair coverage 0..1 in the pixels of the face
    render.  The face skin of the photo does not count: there a beard is not loose hair."""
    from PIL import Image
    maps = []
    for layer, marks, method in ((photo_seg, photo_landmarks, Image.NEAREST),
                                 (np.clip(face_alpha, 0, 1) * 255, face_landmarks, Image.BILINEAR)):
        matrix, pts, _ = _common_frame(marks, size, 0.39, 0.61, 0.50)
        out = Image.fromarray(np.asarray(layer, np.uint8)).transform((size, size), Image.AFFINE, matrix,
                                                                      resample=method, fillcolor=0)
        maps.append((np.asarray(out), pts))
    (seg, pts), (alpha, _) = maps
    near = seg == hairmatch.HAIR_CLASS
    for _ in range(4):                                  # tolerance: outlines never match exactly
        grown = near.copy()
        grown[1:] |= near[:-1]; grown[:-1] |= near[1:]; grown[:, 1:] |= near[:, :-1]; grown[:, :-1] |= near[:, 1:]
        near = grown
    loose = (alpha > 40) & ~near & (seg != hairmatch.FACE_CLASS) & (np.arange(size)[:, None] > pts[2, 1])
    face = pts[list(OVAL)]
    area = max(np.ptp(face[:, 0]) * np.ptp(face[:, 1]), 1.0)
    return float(loose.sum() / area)


def _light_map(rgb, landmarks, size=128):
    """(broad lightness, mask) of the face in a common frame: eyes level and at fixed places."""
    from PIL import Image, ImageFilter
    from .phototex import polygon_mask
    matrix, pts, scale = _common_frame(landmarks, size, 0.32, 0.68, 0.38)
    grey = Image.fromarray(np.asarray(rgb, np.uint8)[..., :3]).convert('L')
    if scale > 1.5:                                             # large photos: average before sampling
        grey = grey.filter(ImageFilter.BoxBlur(scale / 2))
    out = grey.transform((size, size), Image.AFFINE, matrix, resample=Image.BILINEAR)
    mask = polygon_mask((size, size), pts[list(OVAL)], grow=-0.08) > 0.5
    for region in (*EYES_AND_BROWS, LIPS):
        mask &= ~(polygon_mask((size, size), pts[list(region)], grow=0.25) > 0.5)
    mask &= np.arange(size)[:, None] < pts[2, 1] + 0.04 * size   # above the upper lip: no beard
    return np.asarray(out.filter(ImageFilter.GaussianBlur(3)), np.float64), mask


def shading(photo_rgb, photo_landmarks, face_rgb, face_landmarks):
    """How alike light and shadow lie on forehead, cheeks and nose: (correlation 0..1 of the broad lightness,
    contrast of the face relative to the photo).  None when too little skin is visible."""
    a, ma = _light_map(photo_rgb, photo_landmarks)
    b, mb = _light_map(face_rgb, face_landmarks)
    m = ma & mb
    if m.sum() < 500:
        return None
    x, y = a[m] - a[m].mean(), b[m] - b[m].mean()
    if x.std() < 1e-6 or y.std() < 1e-6:
        return None
    contrast = (b[m].std() / max(b[m].mean(), 1.0)) / (a[m].std() / max(a[m].mean(), 1.0))
    return float((x * y).mean() / (x.std() * y.std())), float(contrast)


def delta_e(a, b):
    return None if a is None or b is None else float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def compare(photo_rgb, photo_landmarks, face_rgb, face_landmarks):
    """{'skin', 'hair', 'iris'}: Delta E photo vs face (None where a measurement is not possible)."""
    photo_rgb, face_rgb = np.asarray(photo_rgb), np.asarray(face_rgb)
    out = {'skin': delta_e(skin_lab(photo_rgb, photo_landmarks), skin_lab(face_rgb, face_landmarks)),
           'iris': delta_e(iris_lab(photo_rgb, photo_landmarks), iris_lab(face_rgb, face_landmarks))}
    overlap = None
    try:
        seg_photo, seg_face = hairmatch._segment(photo_rgb), hairmatch._segment(face_rgb)
        out['hair'] = delta_e(hair_lab(photo_rgb, seg_photo), hair_lab(face_rgb, seg_face))
        overlap = hair_overlap(seg_photo == hairmatch.HAIR_CLASS, photo_landmarks,
                               seg_face == hairmatch.HAIR_CLASS, face_landmarks)
    except Exception:
        out['hair'] = None
    out = {k: (None if v is None else round(v, 1)) for k, v in out.items()}
    light = shading(photo_rgb, photo_landmarks, face_rgb, face_landmarks)
    out['shading'], out['contrast'] = (None, None) if light is None else (round(light[0], 3), round(light[1], 2))
    out['hair_overlap'] = None if overlap is None else round(overlap, 3)
    return out


def issues(measures):
    """What clearly does not match the photo, as keys issue_<name> (empty: nothing found).  Each quality is
    judged on its own, so a good number cannot hide a bad one."""
    m = measures or {}
    found = []
    for key, name, limit, too_high in (('skin', 'skin', 6, True), ('hair', 'hair_colour', 16, True),
                                       ('hair_overlap', 'hair_shape', 0.35, False), ('shading', 'light', 0.6, False)):
        value = m.get(key)
        if value is not None and (value > limit if too_high else value < limit):
            found.append('issue_' + name)
    return found


def grade(value, good, fair):
    return '?' if value is None else ('gut' if value <= good else 'mittel' if value <= fair else 'weit')


def summary(measures, likeness=None):
    """One line: what matches and what does not."""
    parts = []
    if likeness is not None:
        parts.append(f'Gesamteindruck {likeness:.2f}')
    for key, label, good, fair in (('skin', 'Haut', 6, 12), ('hair', 'Haar', 8, 16), ('iris', 'Iris', 10, 20)):
        value = measures.get(key)
        parts.append(f'{label} {grade(value, good, fair)}' + ('' if value is None else f' (dE {value:.0f})'))
    return ' · '.join(parts)
