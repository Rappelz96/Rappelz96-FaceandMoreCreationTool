"""A mirrored copy of a hair donor: the parting, the fringe and the shaved side change sides.

The copy is made before the hair is fitted, so the fit to the face works as for any donor. Face and hair geometry are
mirrored in X; the skin texture is flipped with its UVs (its layout is the same left and right). The donor is not changed."""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from pesfmt import FaceFpk
from pesfmt.ftex import Ftex

SKIN_TEXTURE = 'face_bsm_alp'
MODELS = ('face_high.fmdl', 'hair_high.fmdl')


def mirror_mesh(mesh, skin_uv):
    """Mirror one mesh in place; skin_uv: its texture is the face texture, which gets flipped too."""
    position = mesh.positions().astype(np.float64)
    position[:, 0] *= -1
    mesh.set_positions(position)
    for key in ('normal', 'tangent'):
        if key in mesh.vertices:
            values = mesh.vertices[key].copy()
            values[:, 0] *= -1
            if key == 'tangent' and values.shape[1] > 3:
                values[:, 3] *= -1
            mesh.vertices[key] = values
    mesh.indices = np.asarray(mesh.indices).reshape(-1, 3)[:, [0, 2, 1]].reshape(-1).copy()   # keep the front sides out
    if skin_uv:
        uv = mesh.uvs(0).astype(np.float64)
        uv[:, 0] = 1.0 - uv[:, 0]
        mesh.set_uvs(uv)


def mirrored_donor(donor_dir, work):
    """Write the mirrored donor below `work` (a scratch folder) and return its folder."""
    donor_dir = Path(donor_dir)
    target = Path(work) / donor_dir.name
    shutil.copytree(donor_dir, target)
    face = FaceFpk.read(str(target / '#Win' / 'face.fpk'))
    paths = face.texture_paths()
    for name in MODELS:
        model = face.model(name)
        for i, mesh in enumerate(model.meshes):
            material = model.material_of(i)
            skin = material['name'] == 'fox_skin_mat' or name == 'face_high.fmdl' and 'skin' in material['name']
            mirror_mesh(mesh, skin)
    face.write(str(target / '#Win' / 'face.fpk'))
    texture = target / 'sourceimages' / '#windx11' / (SKIN_TEXTURE + '.ftex')
    if texture.is_file():
        source = Ftex.read(texture)
        source.write_with(source.image().transpose(Image.Transpose.FLIP_LEFT_RIGHT), str(texture))
    return target
