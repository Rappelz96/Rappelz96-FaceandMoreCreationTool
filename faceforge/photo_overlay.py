"""Guide lines over a face photo: face oval, eyes, eye line, centre line and facial thirds.

Pure drawing on MediaPipe landmarks (see landmarks.py); the guides only help the eye
judge tilt, symmetry and proportions of the photo, they do not change any file.
"""
import numpy as np
from PIL import Image, ImageDraw

from .landmarks import FACE_OVAL, LEFT_EYE, RIGHT_EYE, IRIS

BLUE = (85, 170, 255)
GREEN = (50, 201, 149)
ORANGE = (245, 166, 35)
THIRDS = (10, 9, 2, 152)      # forehead top, between the brows, nose base, chin


def iris_centres(L):
    """(first iris centre, second iris centre) as x, y; None if the landmark set has no iris points."""
    if len(L) < 478:
        return None
    return L[IRIS[:5], :2].mean(0), L[IRIS[5:], :2].mean(0)


def _extend(a, b, width, height):
    """Endpoints of the line through a and b, cut at the picture border."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    if not np.hypot(*d):
        return tuple(a), tuple(b)
    ts = []
    for axis, size in ((0, width), (1, height)):
        if d[axis]:
            ts += [(0 - a[axis]) / d[axis], (size - a[axis]) / d[axis]]
    lo = max(t for t in ts if t <= 0) if any(t <= 0 for t in ts) else 0
    hi = min(t for t in ts if t >= 0) if any(t >= 0 for t in ts) else 1
    return tuple(a + d * lo), tuple(a + d * hi)


def draw_guides(image, L):
    """Copy of the PIL image with guide lines drawn from landmarks L (N, 3)."""
    out = image.convert('RGB').copy()
    draw = ImageDraw.Draw(out)
    w, h = out.size
    width = max(2, round(min(w, h) / 300))
    pts = lambda idx: [tuple(L[i, :2]) for i in idx]
    for i in THIRDS:                                    # thin dashed proportion lines first, so the rest stays on top
        y = L[i, 1]
        for x in range(0, w, 12):
            draw.line(((x, y), (min(x + 6, w), y)), fill=BLUE, width=1)
    draw.line(pts(FACE_OVAL + FACE_OVAL[:1]), fill=BLUE, width=width)
    for eye in (LEFT_EYE, RIGHT_EYE):
        draw.line(pts(eye + eye[:1]), fill=GREEN, width=width)
    draw.line(_extend(L[10, :2], L[152, :2], w, h), fill=ORANGE, width=width)
    iris = iris_centres(L)
    if iris is not None:
        a, b = iris
        draw.line(_extend(a, b, w, h), fill=ORANGE, width=width)
        for c in (a, b):
            r = max(2, width * 2)
            draw.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=ORANGE, width=width)
    return out


def tilt_degrees(L):
    """Angle of the eye line against the horizontal (None without iris points)."""
    iris = iris_centres(L)
    if iris is None:
        return None
    (x0, y0), (x1, y1) = sorted(iris, key=lambda p: p[0])
    return float(np.degrees(np.arctan2(y1 - y0, x1 - x0)))
