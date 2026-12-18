"""Parameter history and portable profiles for the FaceForge editor."""
import json
import math
import os
import tempfile
from pathlib import Path

COLOUR_CONTROLS = (
    ('skin_bright', -40, 40), ('skin_contrast', -50, 80),
    ('skin_sat', -100, 100), ('skin_warm', -10, 10),
    ('skin_hue', -180, 180), ('skin_sharp', -100, 100),
    ('hair_bright', -50, 80), ('hair_warm', -10, 10), ('hair_sat', -60, 80),
)
SHAPE_CONTROLS = (
    ('head_round', -50, 50), ('forehead_mm', -12, 12), ('cheeks', -10, 10),
    ('cheek_depth_mm', -12, 12), ('jaw_mm', -15, 15), ('chin_width_mm', -10, 10),
    ('chin', -15, 15), ('chin_height_mm', -8, 8), ('nose', -8, 8),
    ('nose_width_mm', -5, 5), ('nose_projection_mm', -8, 8),
    ('nose_length_mm', -5, 5), ('eye_spacing_mm', -8, 8), ('eye_height_mm', -5, 5),
    ('eye_tilt_mm', -5, 5), ('brow_height_mm', -5, 5), ('mouth_width_mm', -6, 6),
    ('mouth_height_mm', -5, 5), ('lip_projection_mm', -4, 4), ('ears', -8, 10),
)
CONTROLS = COLOUR_CONTROLS + SHAPE_CONTROLS


class History:
    """Bounded undo/redo stacks for immutable editing states."""
    def __init__(self, initial, limit=64):
        self.current = initial
        self.limit = limit
        self.past = []
        self.future = []

    def record(self, value):
        if value == self.current:
            return
        self.past.append(self.current)
        del self.past[:-self.limit]
        self.current = value
        self.future.clear()

    def undo(self):
        if self.past:
            self.future.append(self.current)
            self.current = self.past.pop()
        return self.current

    def redo(self):
        if self.future:
            self.past.append(self.current)
            self.current = self.future.pop()
        return self.current


def write_json(path, data):
    """Replace a complete JSON document, leaving the previous one on error."""
    path = Path(path)
    stream = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         suffix='.tmp', delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)



class ProfileStore:
    """Versioned parameters shared by every face in this installation."""
    def __init__(self, path):
        self.path = Path(path)

    @staticmethod
    def name(value):
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > 80:
            raise ValueError('profile name')
        return value.strip()

    @staticmethod
    def values(values):
        if not isinstance(values, dict) or set(values) - {key for key, _, _ in CONTROLS}:
            raise ValueError('profile parameters')
        result = {}
        for key, low, high in CONTROLS:
            value = values.get(key, 0)
            if type(value) not in (int, float) or not low <= value <= high or not math.isfinite(value):
                raise ValueError(key)
            result[key] = round(value)
        return result

    def read(self):
        try:
            with self.path.open(encoding='utf-8') as stream:
                data = json.load(stream)
        except FileNotFoundError:
            return {}
        if (not isinstance(data, dict) or type(data.get('version')) is not int
                or data['version'] != 1 or not isinstance(data.get('profiles'), dict)):
            raise ValueError('profile format')
        profiles = data['profiles']
        if any(self.name(name) != name for name in profiles):
            raise ValueError('profile name')
        return {name: self.values(values) for name, values in profiles.items()}

    def change(self, name, *, values=None, old=None):
        profiles = self.read()
        if name is not None:
            name = self.name(name)
            if name in profiles and name != old:
                raise ValueError('duplicate profile')
        previous = profiles.pop(old) if old is not None else None
        if name is not None:
            profiles[name] = self.values(values if values is not None else previous)
        write_json(self.path, {'version': 1, 'profiles': profiles})
        return profiles
