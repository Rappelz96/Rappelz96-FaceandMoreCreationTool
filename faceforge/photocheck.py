"""Is a photo good for a face?  Grade and reasons, before building.

Checks, all on the face MediaPipe finds:
- size of the face in pixels (top of forehead to chin): at least MIN_FACE px,
  good from GOOD_FACE px.  For a head-and-shoulders portrait that means an
  image of at least 300 px width, about 300x390 px (face ~230 px) and more is good.
  Calibrated on game results: 192 px minifaces (face ~120 px) gave visible errors,
  300x390 portraits gave good faces.
- turned head (left/right) and tilted head
- sharpness (fine detail in the face)
- expression: open mouth or broad smile (changes mouth and cheeks of the face built)
- light: too dark, too bright, one side much darker than the other (hard shadows)
"""
import numpy as np
from PIL import Image, ImageOps

from .landmarks import detect

MIN_FACE, GOOD_FACE = 150, 200           # face height in px (landmark 10 to 152)
MIN_SIDE = 300                           # shorter image side in px

GOOD, OK, BAD = 'good', 'ok', 'bad'

REASONS = {
    'no_face': ('Kein Gesicht gefunden', 'No face found'),
    'tiny_image': ('Bild zu klein ({w}×{h} px, mindestens {m} px)', 'Image too small ({w}×{h} px, at least {m} px)'),
    'small_face': ('Gesicht klein ({f} px hoch, gut ab {g} px)', 'Face small ({f} px high, good from {g} px)'),
    'tiny_face': ('Gesicht zu klein ({f} px hoch, mindestens {m} px)', 'Face too small ({f} px high, at least {m} px)'),
    'turned': ('Kopf zur Seite gedreht', 'Head turned to the side'),
    'turned_much': ('Kopf stark gedreht, Foto von vorn nehmen', 'Head turned a lot, use a frontal photo'),
    'tilted': ('Kopf schief ({a:.0f}°)', 'Head tilted ({a:.0f}°)'),
    'expression': ('Mund offen oder breites Lächeln (besser ein neutrales Gesicht)',
                   'Open mouth or broad smile (a neutral face is better)'),
    'blurry': ('Unscharf', 'Blurry'),
    'dark': ('Zu dunkel', 'Too dark'),
    'bright': ('Überbelichtet', 'Overexposed'),
    'shadow': ('Harte Schatten auf einer Gesichtshälfte (werden zu Flecken)',
               'Hard shadow on one side of the face (turns into patches)'),
}


def check(rgb, mini=False):
    """rgb (H, W, 3) uint8 -> (grade, [(reason key, values)], numbers)."""
    rgb = np.asarray(rgb)
    h, w = rgb.shape[:2]
    issues = []
    if min(h, w) < MIN_SIDE and not mini:
        issues.append(('tiny_image', dict(w=w, h=h, m=MIN_SIDE), BAD))
    L = detect(rgb)
    if L is None:
        issues.append(('no_face', {}, BAD))
        return _grade(issues), [(k, v) for k, v, _ in issues], {}
    face_h = float(np.linalg.norm(L[152, :2] - L[10, :2]))
    if face_h < MIN_FACE and not mini:
        issues.append(('tiny_face', dict(f=int(face_h), m=MIN_FACE), BAD))
    elif face_h < GOOD_FACE:
        issues.append(('small_face', dict(f=int(face_h), g=GOOD_FACE), OK))
    # turn: nose tip between the face outline at the ears (0.5 = straight)
    r, l, nose = L[234, 0], L[454, 0], L[1, 0]
    turn = abs((nose - r) / max(l - r, 1e-6) - 0.5)
    if turn > 0.22:
        issues.append(('turned_much', {}, BAD))
    elif turn > 0.10:
        issues.append(('turned', {}, OK))
    # tilt: line through the eye corners
    a = np.degrees(np.arctan2(L[263, 1] - L[33, 1], L[263, 0] - L[33, 0]))
    if abs(a) > 8:
        issues.append(('tilted', dict(a=abs(a)), OK))
    from .reshape import expression_strength       # on first photo only
    expression = expression_strength(L)
    if expression > 0.5:
        issues.append(('expression', {}, OK))
    # face box for light and sharpness
    x0, x1 = int(max(0, L[234, 0])), int(min(w, L[454, 0]))
    y0, y1 = int(max(0, L[10, 1])), int(min(h, L[152, 1]))
    grey = np.asarray(Image.fromarray(rgb).convert('L'), np.float32)
    face = grey[y0:y1, x0:x1]
    nums = dict(face_px=round(face_h), turn=round(turn, 3), tilt=round(float(a), 1), expression=round(expression, 2))
    if face.size > 100:
        # sharpness: fine detail relative to contrast, on a face scaled to 256 px height
        f = np.asarray(Image.fromarray(face.astype(np.uint8)).resize(
            (max(8, int(face.shape[1] * 256 / face.shape[0])), 256), Image.BILINEAR), np.float32)
        lap = f[1:-1, 1:-1] * 4 - f[:-2, 1:-1] - f[2:, 1:-1] - f[1:-1, :-2] - f[1:-1, 2:]
        sharp = float(lap.std() / max(f.std(), 1))
        mean = float(face.mean())
        # cheeks: below the eyes, beside the nose
        cy0, cy1 = int(L[1, 1] - 0.1 * face_h), int(L[1, 1] + 0.08 * face_h)
        cr = grey[max(0, cy0):cy1, int(L[234, 0] + 0.1 * (L[1, 0] - L[234, 0])):int(L[1, 0] - 0.25 * (L[1, 0] - L[234, 0]))]
        cl = grey[max(0, cy0):cy1, int(L[1, 0] + 0.25 * (L[454, 0] - L[1, 0])):int(L[454, 0] - 0.1 * (L[454, 0] - L[1, 0]))]
        side = float(max(cr.mean(), cl.mean()) / max(min(cr.mean(), cl.mean()), 1)) if cr.size and cl.size else 1.0
        nums.update(sharp=round(sharp, 3), brightness=round(mean), side_ratio=round(side, 2))
        if sharp < 0.09:
            issues.append(('blurry', {}, OK if sharp > 0.06 else BAD))
        if mean < 55:
            issues.append(('dark', {}, OK))
        elif mean > 215:
            issues.append(('bright', {}, OK))
        if side > 1.6:
            issues.append(('shadow', {}, OK if side < 2.3 else BAD))
    return _grade(issues), [(k, v) for k, v, _ in issues], nums


def open_source_image(path):
    """Load Pillow formats and try OpenCV as a fallback for JNG."""
    try:
        return Image.open(path)
    except Exception:
        if path.lower().endswith('.jng'):
            import cv2
            data = np.fromfile(path, dtype=np.uint8)
            decoded = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
            if decoded is None:
                raise ValueError('Unsupported or invalid JNG image')
            if decoded.ndim == 3:
                if decoded.shape[2] == 4:
                    decoded = cv2.cvtColor(decoded, cv2.COLOR_BGRA2RGBA)
                else:
                    decoded = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
            return Image.fromarray(decoded)
        raise
def load_rgb(path):
    """Photo as RGB array; cut-outs put on light grey (as the build does)."""
    im = ImageOps.exif_transpose(open_source_image(path))
    if im.mode in ('RGBA', 'LA', 'PA') or (im.mode == 'P' and 'transparency' in im.info):
        im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, (235, 235, 235, 255))
        im = Image.alpha_composite(bg, im)
    return np.asarray(im.convert('RGB'))


def _grade(issues):
    g = [s for _, _, s in issues]
    return BAD if BAD in g else OK if OK in g else GOOD


def describe(reasons, lang='de'):
    i = 0 if lang == 'de' else 1
    return '; '.join(REASONS[k][i].format(**v) for k, v in reasons)


