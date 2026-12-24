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


PHOTO_SIDE, DONOR_SIDE = 0.12, 0.08      # only clearly one-sided hair is turned around


def hair_side(rgb):
    """Where the hair above the brows lies in a front picture: -1 all on the picture's left, +1 all on its right;
    None without a face or with next to no hair there."""
    from . import hairmatch
    from .landmarks import detect
    marks = detect(rgb)
    if marks is None:
        return None
    seg = hairmatch._segment(rgb)
    height, width = seg.shape
    top, ex, ey, unit = hairmatch._frame(marks)
    yy, xx = np.mgrid[0:height, 0:width]
    rel = np.stack([xx + 0.5 - top[0], yy + 0.5 - top[1]], -1)
    across, up = (rel @ ex) / unit, (rel @ ey) / unit
    lm = hairmatch.LM
    u = ((marks[:, :2] - top) @ ex) / unit
    v = ((marks[:, :2] - top) @ ey) / unit
    hair = (seg == hairmatch.HAIR_CLASS) & (up > min(v[lm['brow_r']], v[lm['brow_l']]))
    right = int((hair & (across > (u[lm['left']] + u[lm['right']]) / 2)).sum())
    total = int(hair.sum())
    return (2 * right - total) / total if total > 200 else None


def wants_mirror(photo_side, donor_side):
    return (photo_side is not None and donor_side is not None and abs(photo_side) >= PHOTO_SIDE
            and abs(donor_side) >= DONOR_SIDE and photo_side * donor_side < 0)


def matching_donor(photo, donor_dir, work):
    """The donor turned around (written below `work`) when the photo wears the hair to the other side,
    otherwise `donor_dir` unchanged.  Never fails a build."""
    from .model_viewer import Camera, Scene
    try:
        picture = np.asarray(Scene(donor_dir).render(Camera(yaw=0), 768, 'textured').convert('RGB'))
        if wants_mirror(hair_side(np.asarray(photo)[..., :3]), hair_side(picture)):
            return str(mirrored_donor(donor_dir, work))
    except Exception:  # noqa: BLE001 (the hair stays as it is then)
        pass
    return donor_dir
