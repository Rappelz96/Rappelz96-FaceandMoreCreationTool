"""The squad overview: every finished face with its score against the photo and a traffic light.  Read-only, no
window code.  The numbers come from the last build (face_score); nothing is measured here."""
import json
import os

from . import face_score

GOOD, FAIR, BAD, UNKNOWN = 'good', 'fair', 'bad', 'unknown'
LEVELS = (BAD, FAIR, GOOD, UNKNOWN)             # order of the list: what needs work first
GOOD_FROM, BAD_BELOW = 75, 50


def front_view(image):
    """The built face from the front out of <id>_vorschau.png (base head, face, face turned, photo; each view is as
    wide as the strip is high).  Any other picture is returned as it is."""
    if image.width > image.height * 2:
        return image.crop((image.height, 0, image.height * 2, image.height))
    return image


def level(total, found):
    """Traffic light: green only without a reported difference."""
    if total is None:
        return UNKNOWN
    if total < BAD_BELOW:
        return BAD
    return GOOD if total >= GOOD_FROM and not found else FAIR


def entry(row, team=''):
    try:
        with open(os.path.join(row['out'], row['id'] + '_info.json'), encoding='utf-8') as stream:
            measures = json.load(stream).get('measures')
        total, found = face_score.score(measures), face_score.issues(measures)
    except (OSError, ValueError, TypeError, AttributeError):          # imported face, or notes that cannot be read
        total, found = None, []
    return {'row': row, 'team': team, 'score': total, 'issues': found, 'level': level(total, found)}


def overview(rows, team_of=lambda pid: ''):
    """All faces, those that need work first."""
    found = [entry(row, team_of(row['id']) or '') for row in rows]
    return sorted(found, key=lambda e: (LEVELS.index(e['level']), e['score'] or 0,
                                        (e['row'].get('name') or '').casefold(), e['row']['id']))


def teams(entries):
    """[(team, number of faces)] by name; faces without a team ('') last."""
    count = {}
    for e in entries:
        count[e['team']] = count.get(e['team'], 0) + 1
    return sorted(count.items(), key=lambda item: (not item[0], item[0].casefold()))


def pick(entries, team=None, levels=LEVELS):
    """The entries of one team (None: all) with one of the levels."""
    return [e for e in entries if (team is None or e['team'] == team) and e['level'] in levels]


def average(entries):
    """Mean score of the measured faces, or None."""
    values = [e['score'] for e in entries if e['score'] is not None]
    return round(sum(values) / len(values)) if values else None
