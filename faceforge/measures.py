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


def _light_map(rgb, landmarks, size=128):
    """(broad lightness, mask) of the face in a common frame: eyes level and at fixed places."""
    from PIL import Image, ImageFilter
    from .phototex import polygon_mask
    L = np.asarray(landmarks)[:, :2].astype(np.float64)
    a, b = (L[33] + L[133]) / 2, (L[362] + L[263]) / 2
    ta, tb = np.array([0.32, 0.38]) * size, np.array([0.68, 0.38]) * size
    z = complex(*(b - a)) / complex(*(tb - ta))                 # output -> input: in = z * (out - ta) + a
    shift = complex(*a) - z * complex(*ta)
    matrix = (z.real, -z.imag, shift.real, z.imag, z.real, shift.imag)
    grey = Image.fromarray(np.asarray(rgb, np.uint8)[..., :3]).convert('L')
    if abs(z) > 1.5:                                            # large photos: average before sampling
        grey = grey.filter(ImageFilter.BoxBlur(abs(z) / 2))
    out = grey.transform((size, size), Image.AFFINE, matrix, resample=Image.BILINEAR)
    pts = np.array([complex(*p) for p in L])
    pts = (pts - shift) / z
    pts = np.stack([pts.real, pts.imag], 1)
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
    try:
        out['hair'] = delta_e(hair_lab(photo_rgb), hair_lab(face_rgb))
    except Exception:
        out['hair'] = None
    out = {k: (None if v is None else round(v, 1)) for k, v in out.items()}
    light = shading(photo_rgb, photo_landmarks, face_rgb, face_landmarks)
    out['shading'], out['contrast'] = (None, None) if light is None else (round(light[0], 3), round(light[1], 2))
    return out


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
