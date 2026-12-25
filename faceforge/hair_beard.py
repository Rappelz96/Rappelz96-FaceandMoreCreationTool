"""The beard of a second donor on top of the chosen hairstyle.

The beard cards of the second donor are fitted to the head like a hairstyle, everything else of that donor is left
out, and they are appended to the hair model in use (only records of known kinds are copied).  Their textures get
their own names, so hair and beard can come from two donors."""
import os
import shutil

from pesfmt.face import FaceFpk

from .hair import (FACE_MODEL, HAIR_MODEL, HairError, beard_triangles, ear_points, texture_stems, transplant_hair,
                   trim_beard)
from .hair_eyes import _string, append_meshes

PREFIX = 'beard_'


MINIMUM = 40     # fewer triangles are a few stray strands, not a beard


def beard_size(donor_dir, ref_uv):
    """Triangles of the donor's hair model that belong to a beard (0 without one or when it cannot be read)."""
    try:
        fpk = FaceFpk.read(os.path.join(donor_dir, '#Win', 'face.fpk'))
        model, face = fpk.model(HAIR_MODEL), fpk.model(FACE_MODEL)
        left, right, skin = ear_points(face, model, ref_uv)
        return sum(int(beard_triangles(mesh, skin, left, right, refine=True).sum())
                   for i, mesh in enumerate(model.meshes) if 'hair' in model.material_of(i)['name'].lower())
    except Exception:                                                  # noqa: BLE001 (donor unreadable: no beard)
        return 0


def add_beard(head, donor_dir, ref_uv, work):
    """Put the donor's beard on the head (in place); the beard of the hairstyle goes.  `work`: an empty folder that
    must stay until the face is written.  Returns the new texture stems."""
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
    picked = []
    for i, mesh in enumerate(donor.meshes):
        if 'hair' not in donor.material_of(i)['name'].lower():
            continue
        beard = beard_triangles(mesh, skin, left, right, refine=True)
        if beard.any():
            index = mesh.indices.reshape(-1, 3).copy()
            index[~beard] = index[~beard][:, :1]
            mesh.indices = index.reshape(-1).astype(mesh.indices.dtype)
            picked.append(i)
    if not picked:
        head.refresh()
        raise HairError('%s has no beard' % os.path.basename(donor_dir))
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
