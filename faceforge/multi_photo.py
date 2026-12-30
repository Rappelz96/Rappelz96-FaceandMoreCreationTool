"""Several front photos of one player, one face shape.

A single photo carries its own mistakes into the head: a slight turn, the lens, a grin, a blurred edge, and what the
landmark detector gets wrong on it.  Other front photos of the same player have other mistakes.  Their landmarks are
brought into one frame (similarity transform on the bony points, robust) and averaged point by point.  A photo that
is far off is left out, but this does NOT recognise persons: two people can be closer to each other than two photos
of one.  Which photos belong together is the user's choice.

Only the shape uses the result.  Skin, light and colours still come from the main photo alone, so nothing is
blended or smeared.  Without extra photos everything is as before.

Measured on 26 rendered heads of known shape, whole reshape with the real detector and depth model: four photos leave
11 to 14 % less error in the face than one, for 85 % of the heads.  Most of the gain comes with the first two or three
extra photos.  Not yet measured on real players."""
import numpy as np

from .landmarks import IRIS, LEFT_EYE, LIPS_INNER, RIGHT_EYE, yaw_degrees
from .phototex import umeyama

VERSION = 1               # part of the fit cache key
YAW_FRONT = 18.0          # up to here a photo counts as a front photo (sidephoto.YAW_MIN takes over from there)
MIN_FACE = 90             # px from forehead to chin
MOST = 8                  # extra photos looked at
# hardly moved by expression: forehead, temples, bridge of the nose, corners of the eyes, cheekbones
BONY = (10, 338, 109, 297, 67, 9, 8, 168, 6, 197, 195, 5, 151, 108, 337, 33, 133, 362, 263, 127, 356, 234, 454,
        162, 389, 21, 251, 54, 284, 103, 332, 227, 447, 116, 345)
DIFFERENT = 0.045         # typical distance (share of the face height) from which something is wrong with a photo
MOBILE_SHARE = 0.85       # how much a full grin takes away from a photo's say about mouth, cheeks and jaw


def height(L):
    return float(np.linalg.norm(L[10] - L[152]))


def _space(L):
    return np.stack([L[:, 0], -L[:, 1], -L[:, 2]], 1)


def align(L, main, ids=BONY):
    """The landmarks L in the frame of `main` (both as from landmarks.detect)."""
    ids = np.asarray(ids)
    a, b = _space(L), _space(main)
    keep = np.ones(len(ids), bool)
    for _ in range(3):                                        # points that do not fit lose their say
        s, R, t = umeyama(a[ids[keep]], b[ids[keep]])
        off = np.linalg.norm((s * a[ids] @ R.T + t - b[ids])[:, :2], axis=1)
        keep = off <= max(2.5 * np.median(off), 1e-6)
    moved = s * a @ R.T + t
    return np.stack([moved[:, 0], -moved[:, 1], -moved[:, 2]], 1)


def distance(L, main):
    """How far an aligned face is from the main one: median over the points the shape uses, share of its height."""
    ids = np.setdiff1d(np.arange(468), LIPS_INNER)
    return float(np.median(np.linalg.norm(L[ids, :2] - main[ids, :2], axis=1)) / height(main))


def _mobile(count):
    from .reshape import EXPRESSION_ZONE, LIPS_OUTER
    zone = np.zeros(count, bool)
    zone[EXPRESSION_ZONE + LIPS_OUTER + LIPS_INNER + LEFT_EYE + RIGHT_EYE] = True
    return zone


def _say(L, strength):
    """Weight of every landmark of one photo: turned heads and grins count less, the far side least."""
    yaw = yaw_degrees(L)
    weight = np.full(len(L), 1.0 / (1.0 + (yaw / 12.0) ** 2))
    middle, half = (L[234, 0] + L[454, 0]) / 2, abs(L[454, 0] - L[234, 0]) / 2 + 1e-6
    side = np.clip((L[:, 0] - middle) / half, -1, 1) * np.sign(L[454, 2] - L[234, 2])        # +1: turned away
    weight *= 1.0 - 0.6 * np.clip(side, 0, 1) * min(1.0, abs(yaw) / YAW_FRONT)
    weight[_mobile(len(L))] *= 1.0 - MOBILE_SHARE * strength
    return weight


def fuse(main, others, corrected=False):
    """(landmarks for the shape, frame, [reason or None per photo]).

    main, others: landmarks as from landmarks.detect; None for a photo without a face.  frame: the photo the result
    is laid over, 0 = main, n = others[n - 1]; it is the one that looks most straight and neutral into the camera
    (measured: closer to the true shape than always taking the main photo).  corrected: eyes and mouth of the main
    photo were set by hand, so it stays the frame and keeps those points.
    Reasons: 'no_face', 'small', 'turned', 'different', 'many'.  Without a usable extra photo the result is `main`."""
    from .reshape import LIPS_OUTER, expression_strength
    others = list(others)
    reasons = [('many' if n >= MOST else 'no_face' if L is None else 'small' if height(L) < MIN_FACE else
                'turned' if abs(yaw_degrees(L)) >= YAW_FRONT else None) for n, L in enumerate(others)]
    for n, L in enumerate(others):
        if reasons[n] is None and distance(align(L, main), main) > DIFFERENT:
            reasons[n] = 'different'
    used = [0] + [n + 1 for n, reason in enumerate(reasons) if reason is None]
    if len(used) == 1:
        return main, 0, reasons
    faces = [main] + others
    strength = {n: expression_strength(faces[n]) for n in used}
    frame = 0 if corrected else min(used, key=lambda n: abs(yaw_degrees(faces[n])) + 20.0 * strength[n])
    points = np.stack([faces[n] if n == frame else align(faces[n], faces[frame]) for n in used])
    weights = np.stack([_say(faces[n], strength[n]) for n in used])
    centre = np.average(points, axis=0, weights=np.repeat(weights[..., None], 3, 2))
    scale = 0.012 * height(faces[frame])
    for _ in range(4):                                        # single points that are far off count less
        off = np.linalg.norm((points - centre)[..., :2], axis=2)
        robust = weights * np.minimum(1.0, scale / np.maximum(off, 1e-9))
        centre = np.average(points, axis=0, weights=np.repeat(robust[..., None], 3, 2))
    own = list(IRIS) + (LEFT_EYE + RIGHT_EYE + LIPS_OUTER + LIPS_INNER if corrected else [])
    centre[own] = faces[frame][own]                           # the irises only say where a photo looks
    return centre, frame, reasons


def landmarks_of(rgb):
    """Landmarks of an extra photo; the points corrected by hand belong to the main photo and are not applied."""
    from . import landmarks
    return landmarks._run(landmarks._get, np.asarray(rgb))


def is_front(rgb):
    """A front photo that can help with the shape (sidephoto takes the turned ones)?"""
    L = landmarks_of(rgb)
    return L is not None and abs(yaw_degrees(L)) < YAW_FRONT


def shape_view(photo, extra, debug=None):
    """What reshape measures: (photo, its own landmarks, landmarks for the shape), or None without a usable extra
    photo.  debug gets 'front_photos' (used, with the main one) and 'front_left_out' (reasons)."""
    from . import photo_points
    from .landmarks import detect
    main = detect(np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8))
    if main is None or not len(extra):
        return None
    marks = [landmarks_of(rgb) for rgb in extra]
    size = np.asarray(photo).shape[1::-1]
    corrected = photo_points._active is not None and photo_points._active[0] == tuple(size)
    shape, frame, reasons = fuse(main, marks, corrected)
    if debug is not None:
        debug['front_photos'] = 1 + reasons.count(None)
        debug['front_left_out'] = reasons
    if None not in reasons:
        return None
    return ([photo] + list(extra))[frame], ([main] + marks)[frame], shape


NUMBER = 20               # "name 2.jpg" up to this number is another photo; longer numbers are player IDs


def numbered(path):
    """(name words, number) of a file like "Max Müller 2.jpg" or "max_mueller (3).png"; number None without one."""
    import os
    import re
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    found = re.fullmatch(r'(.*?[^\W\d].*?)[\s_\-.(]*?(?<!\d)(\d{1,2})\)?', stem)
    number = int(found.group(2)) if found and 1 <= int(found.group(2)) <= NUMBER else None
    return tuple(re.findall(r'[^\W_]+', found.group(1) if number else stem)), number


def same_player(path, photos):
    """Index of the photo in `photos` this numbered file belongs to, or None.  Only for names of at least two words
    ("Müller 2.jpg" may be another Müller) and only when exactly one photo has the same name."""
    words, number = numbered(path)
    if number is None or len(words) < 2 or any(word.isdigit() for word in words):
        return None
    hits = [i for i, other in enumerate(photos) if numbered(other)[0] == words]
    return hits[0] if len(hits) == 1 else None
