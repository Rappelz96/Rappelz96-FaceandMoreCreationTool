"""Apply a registered face shape (from scan_register) to a PES face: a smooth displacement field over the whole head
(eyes, lips, ears and bones follow), written only into a new copy of the face folder."""
import os
import shutil

import numpy as np

from . import shape_model
from .phototex import rbf_fit, rbf_eval
from .reshape import apply_field

MAX_MOVE = 0.06            # m: no point of the face moves further than this (a wrong registration is refused)
SAMPLES = 700


class ScanApplyError(ValueError):
    pass


def shape_field(head, registered, lam=0.0005, anchors=200, seed=0):
    """Field (points -> offsets) that moves the face part to `registered` (same vertex order) and leaves the rest
    (neck, back and top of the head) where it is."""
    part = shape_model.face_part(head)
    if part is None:
        raise ScanApplyError('the face has no skin mesh')
    registered = np.asarray(registered, np.float64)
    if registered.shape != part.pos.shape:
        raise ScanApplyError('registered shape does not match the face mesh')
    move = registered - part.pos
    worst = float(np.linalg.norm(move, axis=1).max())
    if worst > MAX_MOVE:
        raise ScanApplyError(f'the scan would move the face by {worst * 1000:.0f} mm (limit {MAX_MOVE * 1000:.0f} mm): '
                             'wrong alignment?')
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(part.pos), min(SAMPLES, len(part.pos)), replace=False)
    skin = np.concatenate([p.pos for p in head.parts if p.material == 'fox_skin_mat'])
    far = skin[np.linalg.norm(skin[:, None, :] - part.pos[pick][None, :, :], axis=2).min(1) > 0.04]
    if len(far):
        far = far[rng.choice(len(far), min(anchors, len(far)), replace=False)]
    X = np.concatenate([part.pos[pick], far])
    Y = np.concatenate([move[pick], np.zeros_like(far)])
    model = rbf_fit(X, Y, lam)
    return lambda pts: rbf_eval(model, np.asarray(pts, np.float64))


def write_copy(base_dir, head, destination):
    """New face folder = copy of base_dir with the reshaped face.fpk; refuses an existing, non-empty destination."""
    base_dir, destination = os.path.abspath(base_dir), os.path.abspath(destination)
    if destination == base_dir or destination.startswith(base_dir + os.sep):
        raise ScanApplyError('the destination is the original face or inside it')
    if os.path.exists(destination) and os.listdir(destination):
        raise FileExistsError(destination)
    shutil.copytree(base_dir, destination, dirs_exist_ok=True)
    head.face.write(os.path.join(destination, '#Win', 'face.fpk'))
    return destination


def apply_scan(base_dir, registered, destination):
    """Registered face-part vertices -> new face folder.  Returns (destination, max move in mm)."""
    from .head import Head
    head = Head(str(base_dir))
    field = shape_field(head, registered)
    part = shape_model.face_part(head)
    worst = float(np.linalg.norm(np.asarray(registered) - part.pos, axis=1).max() * 1000)
    apply_field(head, field)
    return write_copy(base_dir, head, destination), worst
