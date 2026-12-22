"""Typed commands of the 3D touch-up tab.

Every command has keywords per language (lang key tp_cmd_<name>, variants
separated by '|').  A variant matches when all its words occur in the typed
text, so "please take the hair off" finds "hair off".  No free language
understanding: what does not match is reported as unknown."""
import re

COMMANDS = ('hair_off', 'hair_on', 'goatee', 'goatee_off', 'fix', 'lighter', 'darker',
            'nose_smaller', 'nose_bigger', 'chin_smaller', 'chin_bigger', 'ears_smaller', 'undo', 'reset',
            'warmer', 'cooler', 'ears_bigger', 'mouth_wider', 'mouth_narrower', 'eyes_closer', 'eyes_apart',
            'match_skin', 'auto_fit', 'compare', 'hair_swap')
# commands that open a window or run a one-click function of the 3D workspace (method of the workspace)
ACTIONS = {'match_skin': 'open_skin_match', 'auto_fit': 'auto_fit', 'compare': 'open_photo_compare',
           'hair_swap': 'open_hair_swap'}
# command -> (slider, step)
STEPS = {'lighter': ('skin_bright', 8), 'darker': ('skin_bright', -8),
         'nose_smaller': ('nose_width_mm', -1), 'nose_bigger': ('nose_width_mm', 1),
         'chin_smaller': ('chin', -3), 'chin_bigger': ('chin', 3), 'ears_smaller': ('ears', -2),
         'warmer': ('skin_warm', 2), 'cooler': ('skin_warm', -2), 'ears_bigger': ('ears', 2),
         'mouth_wider': ('mouth_width_mm', 1), 'mouth_narrower': ('mouth_width_mm', -1),
         'eyes_closer': ('eye_spacing_mm', -1), 'eyes_apart': ('eye_spacing_mm', 1)}


def words(text):
    return re.sub(r'[^\w]+', ' ', text.casefold()).split()


def match(text, translate):
    """Name of the command meant by text, or None."""
    typed = ' ' + ' '.join(words(text))
    best = (0, None)
    for name in COMMANDS:
        for phrase in translate('tp_cmd_' + name).split('|'):
            wanted = words(phrase)
            # every word at the start of a typed word (endings may differ)
            if wanted and all(' ' + word in typed for word in wanted):
                score = sum(map(len, wanted)) + len(wanted)
                if score > best[0]:
                    best = (score, name)
    return best[1]


def goatee(ref_uv, size, colour=(45, 33, 25)):
    """Retouch dabs (tools/retouch.py) for a goatee between lower lip and chin.
    ref_uv: hairmatch.reference_uvs of the face, size: skin texture width."""
    mouth, chin = ref_uv['mouth'][1], ref_uv['chin'][1]
    height = chin - mouth
    dabs = []
    for row, half in ((0.55, 0.018), (0.70, 0.034), (0.85, 0.042), (1.00, 0.036), (1.12, 0.024)):
        for k in range(-3, 4):
            dabs.append(dict(mode='hair', u=round(ref_uv['chin'][0] + half * k / 3, 5),
                             v=round(mouth + height * row, 5), r=round(size * 0.010, 2),
                             colour=list(colour), strength=0.18, goatee=True))
    return dabs
