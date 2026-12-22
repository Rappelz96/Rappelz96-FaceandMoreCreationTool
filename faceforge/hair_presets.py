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
            out[str(name)] = {'donor': str(item['donor']), 'colour': clean_colour(item.get('colour')),
                              'beard': bool(item.get('beard', False))}
        except (KeyError, TypeError, PresetError, AttributeError):
            continue
    return out


def _write(items, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(items, indent=2, ensure_ascii=False) + '\n', 'utf-8')
    os.replace(temp, path)


def save(name, donor, colour=None, beard=False, path=None):
    """Store (or replace) a preset.  Returns the cleaned name."""
    name = ' '.join(str(name or '').split())[:MAX_NAME]
    if not name:
        raise PresetError('name')
    if not str(donor or '').strip():
        raise PresetError('donor')
    path = Path(path or default_path())
    items = load(path)
    items[name] = {'donor': str(donor), 'colour': clean_colour(colour), 'beard': bool(beard)}
    _write(items, path)
    return name


def delete(name, path=None):
    path = Path(path or default_path())
    items = load(path)
    if items.pop(name, None) is not None:
        _write(items, path)
        return True
    return False
