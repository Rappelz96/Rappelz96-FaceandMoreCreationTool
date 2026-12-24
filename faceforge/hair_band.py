"""Headbands in a hair model: a solid strip that runs around the head.  Found in memory and left out of a copy;
the donor's files are not changed."""
import os
import shutil
from pathlib import Path

import numpy as np

from pesfmt import FaceFpk
from pesfmt.ftex import Ftex

_SAMPLES = np.array([(1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)])


def _pieces(mesh):
    """Label per triangle: connected pieces, vertices at the same place counting as one."""
    positions, triangles = mesh.positions(), mesh.triangles.astype(np.int64)
    parent = np.arange(len(positions))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, point in enumerate(map(tuple, np.round(positions, 4))):
        parent[find(i)] = find(seen.setdefault(point, i))
    for a, b, c in triangles:
        parent[find(a)] = find(b)
        parent[find(b)] = find(c)
    return np.array([find(t[0]) for t in triangles])


def band_triangles(mesh, alpha):
    """Mask of the triangles that belong to a headband.  `alpha` is the alpha channel of the mesh's texture."""
    positions, uv, triangles = mesh.positions(), mesh.uvs(0), mesh.triangles.astype(np.int64)
    band = np.zeros(len(triangles), bool)
    if not len(triangles):
        return band
    labels = _pieces(mesh)
    height, width = alpha.shape
    solid = []
    for label in np.unique(labels):
        mine = labels == label
        points = np.concatenate([np.tensordot(uv[triangles[mine]], w, axes=([1], [0])) for w in _SAMPLES]) % 1.0
        opaque = alpha[(points[:, 1] * height).astype(int), (points[:, 0] * width).astype(int)] > 200
        if opaque.mean() < 0.8:                                         # hair is see-through, a band is not
            continue
        solid.append(mine)
        used = np.unique(triangles[mine])
        wide, tall, deep = positions[used].max(0) - positions[used].min(0)
        if mine.sum() >= 40 and wide >= 0.12 and deep >= 0.12 and tall <= 0.15:    # as wide and deep as a head, but flat
            band |= mine
    if band.any():                              # further parts of the same band: cut from the same texture strip
        corners = uv[triangles[band]].reshape(-1, 2)
        low, high = corners.min(0) - 0.005, corners.max(0) + 0.005
        for mine in solid:
            corners = uv[triangles[mine]].reshape(-1, 2)
            if (corners >= low).all() and (corners <= high).all():
                band |= mine
    return band


def remove_bands(model, folder):
    """Take the headbands out of a hair model (in memory).  Returns the number of triangles removed."""
    removed = 0
    for index, mesh in enumerate(model.meshes):
        material = model.material_of(index)
        name = material['name'].lower()
        if 'skin' in name or 'shell' in name:
            continue
        base = next((path for key, path in material['textures'].items() if 'Base' in key), '')
        texture = os.path.join(str(folder), 'sourceimages', '#windx11',
                               os.path.splitext(base.replace('\\', '/').rsplit('/', 1)[-1])[0] + '.ftex')
        if not os.path.isfile(texture):
            continue
        band = band_triangles(mesh, np.asarray(Ftex.read(texture).image().convert('RGBA'))[..., 3])
        if band.any():
            mesh.indices = mesh.indices.reshape(-1, 3)[~band].reshape(-1).astype(mesh.indices.dtype)
            removed += int(band.sum())
    return removed


def without_band(donor_dir, work):
    """A copy of the donor (below the scratch folder `work`) without its headband; `donor_dir` itself when it wears
    none or cannot be read.  Never fails a build."""
    try:
        face = FaceFpk.read(os.path.join(str(donor_dir), '#Win', 'face.fpk'))
        model = face.model('hair_high.fmdl')
        if not remove_bands(model, donor_dir):
            return str(donor_dir)
        target = Path(work) / Path(donor_dir).name
        shutil.copytree(donor_dir, target)
        face.write(str(target / '#Win' / 'face.fpk'))
        return str(target)
    except Exception:  # noqa: BLE001 (the hair stays as it is then)
        return str(donor_dir)
