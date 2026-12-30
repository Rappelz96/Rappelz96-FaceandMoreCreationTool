"""Suggestions that bring a built face closer to its photo: which settings to try, and which results are better.

Only beard, hair colour and light are tried (no other hairstyle, no other head).  Everything is built beside the
face; the face itself is never changed here, taking a suggestion is the user's click.  No window code."""
import numpy as np

from . import face_score, hairmatch

TRY_BELOW = 70          # a part (0..100, face_score.parts) at least this good is left alone
MARGIN = 3              # points a result must gain: less is noise of the measuring
LIKENESS_LOSS = 0.03    # the overall look may not get worse by more than this
BEARDS, COLOURS = 2, 2  # donors / colours tried


def near_colours(rgb, without=''):
    """The named hair colours closest to a colour of the photo."""
    wanted = hairmatch.lab(np.asarray([rgb], np.float64))[0]
    names = [n for n in hairmatch.HAIR_COLOURS if n != without]
    distance = {n: float(np.linalg.norm(hairmatch.lab(np.asarray([hairmatch.HAIR_COLOURS[n]], np.float64))[0] - wanted))
                for n in names}
    return sorted(names, key=distance.get)[:COLOURS]


def changes(measures, features, current, beard_donors=()):
    """[(group, {setting: value})] worth trying.  current: the settings of the build (names as in photo2face.build);
    beard_donors: head folders whose beard is of the kind in the photo, best first."""
    parts, out = face_score.parts(measures), []
    issue = face_score.beard_issue(measures or {})
    if issue == 'issue_beard_missing' or (parts.get('beard', 100) < TRY_BELOW
                                          and measures['beard_photo'] > measures['beard_face']):
        if current.get('donor_beard') != 'yes' and not current.get('beard_from'):
            out.append(('beard', {'donor_beard': 'yes'}))
        out += [('beard', {'donor_beard': 'auto', 'beard_from': folder, 'beard_part': None})
                for folder in [f for f in beard_donors if f != current.get('beard_from')][:BEARDS]]
    elif parts.get('beard', 100) < TRY_BELOW and (current.get('donor_beard') != 'no' or current.get('beard_from')):
        out.append(('beard', {'donor_beard': 'no', 'beard_from': None, 'beard_part': None}))
    if parts.get('hair', 100) < TRY_BELOW and current.get('hair_dir') not in (None, 'bald'):
        if current.get('colour') or not current.get('recolour', True):
            out.append(('hair', {'recolour': True, 'colour': None}))            # back to the photo's colour
        if features.get('colour') is not None:
            out += [('hair', {'recolour': True, 'colour': name})
                    for name in near_colours(features['colour'], current.get('colour') or '')]
    if min(parts.get('skin', 100), parts.get('shading', 100)) < TRY_BELOW:
        out.append(('light', {'geometry_light': not current.get('geometry_light', False)}))
    return out


def better(before, after):
    """Points gained by `after` over `before` (both {'measures', 'likeness'}), or 0 when it is not clearly better."""
    old, new = face_score.score(before.get('measures')), face_score.score(after.get('measures'))
    if old is None or new is None or new - old < MARGIN:
        return 0
    if set(face_score.parts(before['measures'])) != set(face_score.parts(after['measures'])):
        return 0                                         # something was not measured: the numbers do not compare
    if set(face_score.issues(after['measures'])) - set(face_score.issues(before['measures'])):
        return 0                                         # one thing better, another one now wrong
    a, b = before.get('likeness'), after.get('likeness')
    if a is not None and b is not None and a - b > LIKENESS_LOSS:
        return 0
    return new - old


def combined(before, results):
    """The best change of every group together, or None when fewer than two groups got better.
    results: [(group, change, {'measures', 'likeness'})]."""
    best = {}
    for group, change, result in results:
        gain = better(before, result)
        if gain and gain > best.get(group, (0, None))[0]:
            best[group] = (gain, change)
    if len(best) < 2:
        return None
    return {key: value for _, change in best.values() for key, value in change.items()}


def run(settings, build, features, beard_donors=(), log=lambda text: None):
    """Build the face as it is and the changes.  settings: current settings; build(list of settings) -> list of
    {'measures', 'likeness', ...} or None (failed).  Returns (the face as it is, or None when that failed, and
    [(change, result)] of what is better, best first)."""
    first = build([settings])[0]
    if first is None or face_score.score(first.get('measures')) is None:
        return None, []
    tries = changes(first['measures'], features, settings, beard_donors)
    log(f'{len(tries)} Änderungen werden ausprobiert')
    results = [(group, change, result) for (group, change), result
               in zip(tries, build([{**settings, **change} for _, change in tries]) if tries else []) if result]
    both = combined(first, results)
    if both:
        result = build([{**settings, **both}])[0]
        if result:
            results.append(('all', both, result))
    good = [(better(first, result), change, result) for _, change, result in results]
    good = sorted((g for g in good if g[0]), key=lambda g: -g[0])
    return first, [(change, result) for _, change, result in good]
