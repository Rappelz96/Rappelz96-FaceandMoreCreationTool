"""One number from 0 to 100 for how well a built face matches its photo, from the measures of the build.

Every part has its own scale: 100 = no difference to speak of, 50 = the limit from which measures.issues reports it,
0 = far off.  The worst part counts extra, so that one bad part is not hidden by good ones.  The number compares
the program's own picture with the photo; it says nothing about the look in the game.  Read-only, no window code.
(measures.py stays as released: the updaters of 0.70-0.87 reject a changed one.)"""
from . import measures as base

WORST = 0.3               # share of the worst part in the number
NEEDED = 3                # fewer measured parts: no number
# part: (weight, value for 100, for 50, for 0)
SCALE = {'skin': (2, 2.0, 6.0, 18.0), 'hair': (2, 4.0, 16.0, 40.0), 'hair_overlap': (3, 0.75, 0.35, 0.0),
         'shading': (1, 0.95, 0.6, 0.0), 'beard': (2, 0.05, 0.2, 0.5)}
BEARD_LIMIT = 0.20        # from this share of the lower face on it is a beard (hair.BEARD_PHOTO_MAX) ...
BEARD_NONE = 0.10         # ... and below this one it is none; in between nothing is reported


def beard_issue(measures):
    """'issue_beard_missing' / 'issue_beard_extra', or None (also when it was not measured)."""
    photo, face = measures.get('beard_photo'), measures.get('beard_face')
    if photo is None or face is None:
        return None
    if photo >= BEARD_LIMIT and face < BEARD_NONE:
        return 'issue_beard_missing'
    if face >= BEARD_LIMIT and photo < BEARD_NONE:
        return 'issue_beard_extra'
    return None


def issues(measures):
    """measures.issues and the beard."""
    beard = beard_issue(measures or {})
    return base.issues(measures) + ([beard] if beard else [])


def beards(photo_rgb, face_rgb):
    """Share of the lower face covered by beard (0..1) on photo and face, for the measures of a build; both None
    unless both can be measured."""
    from .hairmatch import photo_features
    try:
        shares = [round(float(photo_features(rgb)['beard']), 3) for rgb in (photo_rgb, face_rgb)]
    except Exception:                                    # noqa: BLE001 (no face or no model: not measured)
        shares = [None, None]
    return dict(zip(('beard_photo', 'beard_face'), shares))


def parts(measures):
    """{part: 0..100} of everything that was measured."""
    values = dict(measures or {})
    if values.get('beard_photo') is not None and values.get('beard_face') is not None:
        values['beard'] = abs(values['beard_photo'] - values['beard_face'])
    out = {}
    for part, (_, best, limit, worst) in SCALE.items():
        value = values.get(part)
        if value is None:
            continue
        near = (limit - value) / (limit - best)         # 1 at the best value, 0 at the limit
        far = (worst - value) / (worst - limit)         # 1 at the limit, 0 at the worst value
        out[part] = min(100.0, 50 + 50 * near) if near >= 0 else max(0.0, 50 * far)
    return out


def score(measures):
    """0..100, or None when too little was measured."""
    found = parts(measures)
    if len(found) < NEEDED:
        return None
    weights = {part: SCALE[part][0] for part in found}
    mean = sum(found[part] * weight for part, weight in weights.items()) / sum(weights.values())
    return round((1 - WORST) * mean + WORST * min(found.values()))
