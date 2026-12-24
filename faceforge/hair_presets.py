"""Saved hairstyle looks of the Hair/Beard Studio: donor face id, hair colour and the beard choice under a name.

The file lives in the program's `presets` folder (kept by the updater).  A damaged or missing file reads as empty;
writing goes through a temporary file so an interrupted save cannot destroy the presets."""
import json
import os
from pathlib import Path

from . import hairmatch

FILE = 'hair_studio.json'
MAX_NAME = 40


class PresetError(ValueError):
    pass


def default_path():
    return Path(hairmatch.ROOT) / 'presets' / FILE


def parse_hex(text):
    """'#rrggbb' or 'rrggbb' -> (r, g, b), otherwise None."""
    s = (text or '').strip().lstrip('#')
    if len(s) != 6:
        return None
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return None


def to_hex(rgb):
    return '#%02x%02x%02x' % tuple(int(v) for v in rgb)


def clean_colour(colour):
    """None (keep the donor's colour), a name of HAIR_COLOURS, or three 0..255 numbers -> the stored form."""
    if colour is None or colour == '':
        return None
    if isinstance(colour, str):
        if colour in hairmatch.HAIR_COLOURS:
            return colour
        rgb = parse_hex(colour)
        if rgb is not None:
            return list(rgb)
        raise PresetError('colour')
    try:
        rgb = [int(v) for v in colour]
    except (TypeError, ValueError) as error:
        raise PresetError('colour') from error
    if len(rgb) != 3 or any(v < 0 or v > 255 for v in rgb):
        raise PresetError('colour')
    return rgb


def load(path=None):
    """{name: {'donor': str, 'colour': None | name | [r, g, b], 'beard': bool}}; entries that do not fit are left out."""
    path = Path(path or default_path())
    try:
        raw = json.loads(path.read_text('utf-8'))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    out = {}
    for name, item in raw.items():
        try:
            out[str(name)] = _entry(item['donor'], item.get('colour'), item.get('beard', False),
                                    item.get('beard_colour'), item.get('adjust'), item.get('move'),
                                    item.get('mirror', False), item.get('no_band', False), item.get('beard_part'))
        except (KeyError, TypeError, PresetError, AttributeError):
            continue
    return out


def _entry(donor, colour, beard, beard_colour=None, adjust=None, move=None, mirror=False, no_band=False,
           beard_part=None):
    """The stored form; the studio's extra choices are only written when they are used."""
    from .hair_studio import clean_adjust, clean_move
    entry = {'donor': str(donor), 'colour': clean_colour(colour), 'beard': bool(beard)}
    if clean_colour(beard_colour) is not None:
        entry['beard_colour'] = clean_colour(beard_colour)
    if clean_adjust(adjust) is not None:
        entry['adjust'] = clean_adjust(adjust)
    if clean_move(move) is not None:
        entry['move'] = clean_move(move)
    if mirror:
        entry['mirror'] = True
    if no_band:
        entry['no_band'] = True
    if beard_part in ('moustache', 'chin'):
        entry['beard_part'] = beard_part
    return entry


def _write(items, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', 'utf-8')
    os.replace(temp, path)


def save(name, donor, colour=None, beard=False, path=None, beard_colour=None, adjust=None, move=None,
         mirror=False, no_band=False, beard_part=None):
    """Store (or replace) a preset.  Returns the cleaned name."""
    name = clean_name(name)
    if not name:
        raise PresetError('name')
    if not str(donor or '').strip():
        raise PresetError('donor')
    path = Path(path or default_path())
    items = load(path)
    items[name] = _entry(donor, colour, beard, beard_colour, adjust, move, mirror, no_band, beard_part)
    _write(items, path)
    return name


def delete(name, path=None):
    path = Path(path or default_path())
    items = load(path)
    if items.pop(name, None) is not None:
        _write(items, path)
        return True
    return False


def clean_name(name):
    return ' '.join(str(name or '').split())[:MAX_NAME]


def copy(name, new_name, path=None, move=False):
    """Duplicate (or with move=True rename) a preset.  An existing other preset is never overwritten."""
    path = Path(path or default_path())
    items = load(path)
    new_name = clean_name(new_name)
    if name not in items or not new_name or new_name in items:
        raise PresetError('name')
    items[new_name] = items.pop(name) if move else dict(items[name])
    _write(items, path)
    return new_name


def export_file(target, names=None, path=None):
    items = load(path)
    chosen = {n: v for n, v in items.items() if names is None or n in names}
    _write(chosen, Path(target))
    return len(chosen)


def import_file(source, path=None):
    """Add the presets of a file; a name that is taken gets a number.  Returns how many were added."""
    path = Path(path or default_path())
    items, added = load(path), 0
    for name, entry in load(source).items():
        if items.get(name) == entry:
            continue
        free, number = name, 2
        while free in items:
            free, number = f'{clean_name(name)[:MAX_NAME - 4]} {number}', number + 1
        items[free] = entry
        added += 1
    if added:
        _write(items, path)
    return added
