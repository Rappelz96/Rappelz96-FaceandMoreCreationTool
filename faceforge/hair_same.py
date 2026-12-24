"""Identical hairstyles under several face folders are shown once.

Identical means the same hair model (points, triangles, texture coordinates) and the same hair textures; similar is not
enough.  Nothing is removed or changed: the others stay in the library and are named with the one shown."""
import hashlib
import os
from pathlib import Path

from pesfmt import FaceFpk

from .hair import drop_eye_parts

_OTHER = ('face_', 'eye', 'mouth', 'skin')          # textures of the person, not of the hairstyle


def hair_key(folder, roots=()):
    """Fingerprint of the hair model and its textures; '' when there is none or it cannot be read."""
    folder = Path(folder)
    try:
        model = FaceFpk.read(str(folder / '#Win' / 'face.fpk')).model('hair_high.fmdl')
        drop_eye_parts(model)
        digest = hashlib.sha1()
        for mesh in model.meshes:
            digest.update(mesh.positions().tobytes())
            digest.update(mesh.indices.tobytes())
            if 'uv0' in mesh.vertices:
                digest.update(mesh.vertices['uv0'].tobytes())
        for path in sorted(set(model.texture_paths())):
            parts = path.replace('\\', '/').split('/')
            name = os.path.splitext(parts[-1])[0].lower() + '.ftex'
            if name.startswith(_OTHER) or 'sourceimages' not in [p.lower() for p in parts]:
                continue
            owner = parts[[p.lower() for p in parts].index('sourceimages') - 1]
            digest.update(name.encode())
            digest.update(_texture(folder, roots, owner, name, path))
        return digest.hexdigest()
    except Exception:                                    # noqa: BLE001 (broken face: never grouped)
        return ''


def _texture(folder, roots, owner, name, path):
    """What stands behind a texture reference of the hair model."""
    own = folder / 'sourceimages' / '#windx11' / name
    if owner != folder.name:
        other = next((f for f in (Path(root) / owner / 'sourceimages' / '#windx11' / name for root in roots)
                      if f.is_file()), None)
        if other:
            return other.read_bytes()
    if own.is_file():
        return own.read_bytes()
    # own texture missing: never alike.  Anything else (common game textures) is the same wherever it is named
    return (f'{folder}|{path}' if owner == folder.name else path).encode()


def collapse(records, preferences=None, keep=()):
    """(records to show, {key of a shown record: [ids of the identical ones]}), in the given order.
    Shown is the one in `keep` (key or id), else a favourite, else one with an own category, else the first."""
    preferences = preferences or {}
    groups = {}
    for record in records:
        groups.setdefault(record.get('hair_key') or record['key'], []).append(record)

    def rank(record):
        own = preferences.get(record['key'], {})
        return (record['key'] not in keep and record['id'] not in keep, not own.get('favorite'), 'category' not in own)

    shown, same = [], {}
    for members in groups.values():
        first = min(members, key=rank)
        shown.append(first)
        if len(members) > 1:
            same[first['key']] = [member['id'] for member in members if member is not first]
    position = {record['key']: i for i, record in enumerate(records)}
    return sorted(shown, key=lambda record: position[record['key']]), same
