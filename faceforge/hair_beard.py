"""The beard of a second donor on top of the chosen hairstyle.

The beard cards of the second donor are fitted to the head like a hairstyle, everything else of that donor is left
out, and they are appended to the hair model in use (only records of known kinds are copied).  Their textures get
their own names, so hair and beard can come from two donors."""
import json
import os
import shutil

import numpy as np

from pesfmt.face import FaceFpk

from .hair import (BEARD_PHOTO_MAX, FACE_MODEL, HAIR_MODEL, MOUSTACHE_HALF, HairError, beard_triangles, ear_points,
                   model_skin_uvs, mouth_point, skin_pairing, texture_stems, transplant_hair, trim_beard)
from .hair_eyes import _string, append_meshes

PREFIX = 'beard_'


MINIMUM = 40     # fewer triangles are a few stray strands, not a beard


def moustache_area(centres, mouth):
    """Which triangle centres lie on the upper lip (the same area as hair.trim_beard)."""
    return (np.abs(centres[:, 0] - mouth[0]) < MOUSTACHE_HALF) & (centres[:, 1] > mouth[1])


def beard_areas(donor_dir, ref_uv):
    """[moustache, chin, cheeks]: beard triangles of the donor's hair model per area."""
    fpk = FaceFpk.read(os.path.join(donor_dir, '#Win', 'face.fpk'))
    areas = [0, 0, 0]
    if HAIR_MODEL not in fpk.model_names():
        return areas
    model, face = fpk.model(HAIR_MODEL), fpk.model(FACE_MODEL)
    left, right, skin = ear_points(face, model, ref_uv)
    mouth = mouth_point(face, model, ref_uv)
    for i, mesh in enumerate(model.meshes):
        if 'hair' not in model.material_of(i)['name'].lower():
            continue
        beard = beard_triangles(mesh, skin, left, right, refine=True)
        if beard.any():
            c = mesh.positions().astype(np.float64)[mesh.triangles.astype(np.int64)].mean(1)[beard]
            middle, above = np.abs(c[:, 0] - mouth[0]) < MOUSTACHE_HALF, c[:, 1] > mouth[1]
            areas[0] += int((middle & above).sum())
            areas[1] += int((middle & ~above).sum())
            areas[2] += int((~middle & ~above).sum())
    return areas


def skin_layout(head_dir):
    """Skin UVs of a head, to test donors against."""
    fpk = FaceFpk.read(os.path.join(head_dir, '#Win', 'face.fpk'))
    return np.concatenate([model_skin_uvs(fpk.model(m)) for m in (FACE_MODEL, HAIR_MODEL)])


def fits(donor_dir, layout):
    """Can this donor be put on a head with that skin layout?  Heads of another layout cannot."""
    try:
        fpk = FaceFpk.read(os.path.join(donor_dir, '#Win', 'face.fpk'))
        return skin_pairing(model_skin_uvs(fpk.model(FACE_MODEL)), model_skin_uvs(fpk.model(HAIR_MODEL)),
                            layout) is not None
    except Exception:                                                  # noqa: BLE001 (unreadable: does not fit)
        return False


def beard_size(donor_dir, ref_uv):
    """Beard triangles of the donor (0 without a beard or when it cannot be read)."""
    try:
        return sum(beard_areas(donor_dir, ref_uv))
    except Exception:                                                  # noqa: BLE001 (donor unreadable: no beard)
        return 0


KINDS = {'moustache': lambda m, c, s: m >= MINIMUM and s < MINIMUM,          # with or without a chin beard
         'chin': lambda m, c, s: c >= MINIMUM and m < MINIMUM and s < MINIMUM,
         'full': lambda m, c, s: s >= MINIMUM and c >= MINIMUM}
INDEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'beard_scan.json')


def load_index(path=INDEX):
    """{head folder: areas, or a text when it cannot be read}."""
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_index(data, path=INDEX):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as handle:
        json.dump(data, handle)
    os.replace(path + '.tmp', path)


def head_folders(roots):
    """Every head folder below the face folders."""
    for root in roots:
        for folder, dirs, _ in os.walk(root):
            if any(d.lower() == '#win' for d in dirs):
                dirs[:] = []
                if os.path.isfile(os.path.join(folder, '#Win', 'face.fpk')):
                    yield os.path.abspath(folder)


def update_index(roots, ref_uv, path=INDEX, progress=lambda *_: None, cancelled=lambda: False):
    """Read the heads that are not in the index yet (saved every 250, so an interrupted search goes on later)."""
    data = load_index(path)
    known = {os.path.normcase(f) for f in data}
    todo = [f for f in head_folders(roots) if os.path.normcase(f) not in known]
    for number, folder in enumerate(todo, 1):
        if cancelled():
            break
        try:
            data[folder] = beard_areas(folder, ref_uv)
        except Exception as error:                                     # noqa: BLE001 (remembered, not read again)
            data[folder] = str(error)[:80]
        if number % 250 == 0:
            save_index(data, path)
            progress(number, len(todo))
    if todo:
        save_index(data, path)
    return data


def select(data, kind, roots):
    """[(player ID, folders)] with that kind of beard inside the face folders, once per ID, usual sizes first
    (the very large ones are often long hair that hangs down)."""
    inside = tuple(os.path.normcase(os.path.abspath(r)).rstrip(os.sep) + os.sep for r in roots)
    found = {}
    for folder, areas in data.items():
        if isinstance(areas, list) and KINDS[kind](*areas) and os.path.normcase(folder).startswith(inside):
            found.setdefault(os.path.basename(folder), (sum(areas), []))[1].append(folder)
    sizes = sorted(size for size, _ in found.values())
    usual = sizes[len(sizes) // 2] if sizes else 0
    return [(pid, folders) for pid, (_, folders) in sorted(found.items(), key=lambda i: (abs(i[1][0] - usual), i[0]))]


PART_SHARE = 0.5     # a moustache or chin counts as bearded when at least this share of its area is dark or hair


def photo_beard(features):
    """(kind, wants) of the beard in the photo, from hairmatch.photo_features; (None, {}) without a beard.
    wants: which of moustache and chin the donor should have."""
    if features.get('full_beard'):
        return 'full', {'moustache': True, 'chin': True}
    if features.get('beard', 0.0) < BEARD_PHOTO_MAX:       # the same limit the build uses
        return None, {}
    lip, chin = features.get('stache', 0.0), features.get('tuft', 0.0)
    if lip >= PART_SHARE or lip > chin:
        return 'moustache', {'moustache': True, 'chin': chin >= PART_SHARE}
    return 'chin', {'moustache': False, 'chin': True}


def select_for_photo(data, features, roots):
    """(kind, donors as in `select`) for the photo's beard; donors with the same parts come first."""
    kind, wants = photo_beard(features)
    if kind is None:
        return None, []

    def differs(item):
        areas = data[item[1][0]]
        return sum((areas[i] >= MINIMUM) != wants[part] for i, part in enumerate(('moustache', 'chin')))
    return kind, sorted(select(data, kind, roots), key=differs)          # stable: keeps the order inside a group


def add_beard(head, donor_dir, ref_uv, work, part=None):
    """Put the donor's beard on the head (in place); the beard of the hairstyle goes.  `work`: an empty folder that
    must stay until the face is written.  part: only the donor's 'moustache' or only its 'chin' (with cheeks).  Returns the new texture stems."""
    model = head.face.model(HAIR_MODEL)
    data, folders = head.face.fpk.get(HAIR_MODEL), dict(head.texture_dirs)
    try:
        transplant_hair(head, donor_dir, ref_uv=ref_uv)
        donor = head.face.model(HAIR_MODEL)
    finally:
        head.face._models[HAIR_MODEL] = model
        head.face.fpk.set(HAIR_MODEL, data)
        head.texture_dirs = folders
        head._tex.clear()
    face = head.face.model(FACE_MODEL)
    left, right, skin = ear_points(face, donor, ref_uv)
    mouth = mouth_point(face, donor, ref_uv) if part else None
    picked = []
    for i, mesh in enumerate(donor.meshes):
        if 'hair' not in donor.material_of(i)['name'].lower():
            continue
        beard = beard_triangles(mesh, skin, left, right, refine=True)
        if part and beard.any():
            lip = moustache_area(mesh.positions().astype(np.float64)[mesh.triangles.astype(np.int64)].mean(1), mouth)
            beard &= lip if part == 'moustache' else ~lip
        if beard.any():
            index = mesh.indices.reshape(-1, 3).copy()
            index[~beard] = index[~beard][:, :1]
            mesh.indices = index.reshape(-1).astype(mesh.indices.dtype)
            picked.append(i)
    if not picked:
        head.refresh()
        raise HairError('%s has no %s' % (os.path.basename(donor_dir),
                                         {'moustache': 'moustache', 'chin': 'chin beard'}.get(part, 'beard')))
    stems = sorted(s for s in texture_stems(donor) if not s.startswith('face_'))
    textures = os.path.join(work, 'sourceimages', '#windx11')
    os.makedirs(textures, exist_ok=True)
    for texture in donor.textures:
        name, ending = os.path.splitext(donor.strings[texture.name])
        if name in stems:
            shutil.copy2(os.path.join(donor_dir, 'sourceimages', '#windx11', name + '.ftex'),
                         os.path.join(textures, PREFIX + name + '.ftex'))
            texture.name = _string(donor, PREFIX + name + ending)
    trim_beard(model, face, ref_uv, connected=True)
    append_meshes(donor, model, picked)
    model.update_bounds()
    head.face.fpk.set(HAIR_MODEL, model.to_bytes())
    added = [PREFIX + s for s in stems if os.path.exists(os.path.join(textures, PREFIX + s + '.ftex'))]
    head.texture_dirs.update({s: work for s in added})
    head.refresh()
    return added
