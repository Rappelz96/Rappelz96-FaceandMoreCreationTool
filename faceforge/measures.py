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
    return {k: (None if v is None else round(v, 1)) for k, v in out.items()}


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
