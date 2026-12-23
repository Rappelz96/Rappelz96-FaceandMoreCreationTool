"""Read-only view of a face's hair model: scalp, hair cards and beard cards as separate parts.

The hair model keeps hair and beard as connected cards inside the same meshes.  The beard cards are
told apart with the detection that already hides a donor's beard (hair.beard_triangles), which needs the
ear positions: those come from MediaPipe landmarks of the face itself (hairmatch.reference_uvs, about
a second, cached per folder; another face folder next to it is used when this head cannot be measured).  Without them the hair meshes are shown whole as "hair".
Nothing here changes a model or a file."""
import logging
from pathlib import Path

import numpy as np

from . import local_cache
from .hair import HAIR_MODEL, FACE_MODEL, SKIN, ear_points, beard_triangles
from .head import Part

LOG = logging.getLogger(__name__)
KINDS = ('scalp', 'hair', 'beard')
_REFERENCE = {}


def _stamp(folder):
    """Changes when the model or a texture of the face changes; None when there is no face here."""
    folder = Path(folder)
    try:
        files = [folder / '#Win' / 'face.fpk', *sorted(folder.glob('*.ftex'))]
        stats = [(f.name, f.stat()) for f in files]
    except OSError:
        return None
    return '|'.join(f'{name}:{s.st_size}:{s.st_mtime_ns}' for name, s in stats)


def _measure(folder):
    try:
        from .hairmatch import reference_uvs
        stamp = _stamp(folder)
        known = local_cache.load('ear-reference').get(str(folder))
        if stamp and isinstance(known, list) and known[0] == stamp:     # measured before: no landmark run
            return known[1]
        found = reference_uvs(folder)
        if stamp:
            local_cache.store('ear-reference', str(folder), [stamp, found])
        return found
    except Exception as error:                          # no models, no face found, damaged texture ...
        LOG.info('hair parts: no landmarks from %s: %s', folder, error)
        return None


def reference_uv(head, neighbours=3):
    """UVs of the ear landmarks, measured on this head.  All PES heads share the skin's UV layout, so when
    this head cannot be measured (e.g. a damaged texture) up to `neighbours` other face folders next to
    it are tried.  None when nothing works."""
    key = str(head.dir)
    if key not in _REFERENCE:
        found = _measure(head.dir)
        if found is None and neighbours:
            parent = Path(head.dir).parent
            others = [d for d in sorted(parent.iterdir())
                      if d.is_dir() and d != Path(head.dir) and (d / '#Win' / 'face.fpk').is_file()] \
                if parent.is_dir() else []
            for other in others[:neighbours]:
                found = _measure(other)
                if found is not None:
                    break
        _REFERENCE[key] = found
    return _REFERENCE[key]


def live(faces):
    """Triangles that are not collapsed to a line or a point."""
    return (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])


def split(head, ref_uv=None):
    """Parts of the hair model grouped by kind.  Returns a list of Part (mesh = -1, name = kind, .source = mesh index, .mask = triangles)."""
    face = head.face
    if HAIR_MODEL not in face.model_names():
        return []
    hair_model = face.model(HAIR_MODEL)
    ears = None
    if ref_uv is not None and FACE_MODEL in face.model_names():
        try:
            ears = ear_points(face.model(FACE_MODEL), hair_model, ref_uv)
        except (ValueError, KeyError, IndexError):
            ears = None
    # without ear reference points the face model's own vertices serve as the skin (so the one-click fit still works)
    skin_parts = [p.pos for p in head.parts if p.model == FACE_MODEL and p.material == SKIN and len(p.pos)]
    fallback_skin = np.concatenate(skin_parts).astype(float) if skin_parts else None
    groups = {kind: [] for kind in KINDS}
    for part in head.parts:
        if part.model != HAIR_MODEL:
            continue
        if part.material == SKIN:
            groups['scalp'].append((part, live(part.faces)))
        elif 'hair' in part.material.lower():
            keep = live(part.faces)
            if ears is None:
                groups['hair'].append((part, keep))
                continue
            beard = beard_triangles(face.model(HAIR_MODEL).meshes[part.mesh], ears[2], ears[0], ears[1], refine=True)
            groups['hair'].append((part, keep & ~beard))
            groups['beard'].append((part, keep & beard))
    result = []
    for kind in KINDS:
        for part, mask in groups[kind]:
            if mask.any():
                group = Part(part.model, -1, kind, part.material, part.texture, part.pos, part.nrm,
                             part.uv, part.faces[mask], part.alpha_test)
                group.source = part.mesh          # mesh of the hair model this group is cut from
                group.skin = ears[2] if ears is not None else fallback_skin    # skin points, for the distance to the skin
                group.mask = mask                 # its triangles within that mesh (same order as mesh.triangles)
                result.append(group)
    return result


def summary(parts):
    """{kind: triangle count} of a split() result."""
    count = {kind: 0 for kind in KINDS}
    for part in parts:
        count[part.name] += len(part.faces)
    return count
