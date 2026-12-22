"""Procedural eyeballs for the 3D views.

The face models carry no eyeball meshes (the game draws the eyes from its own models), so the preview showed empty eye
sockets.  This module builds two eyeballs for the preview only: the front cap of a sphere at each eye bone, with a
generated sclera / iris / pupil texture and a small catchlight on the cornea.  Nothing here is written to a face."""
import numpy as np

from .head import Part

STEM = '__eyeball__'
RADIUS = 0.0112            # m: about the radius of a real eyeball
DEPTH = 0.0065             # m: the eyeball centre lies this far behind the lid edge
RAISE = 0.0065             # m: the bone sits a little below the middle of the eye opening
SINK = 0.0040              # m: the eyeball sits this far behind the eye bone, so the lids close over it
CAP = np.radians(105.0)    # how far round the sphere the cap reaches from the front pole
IRIS = (112, 78, 48)       # default iris colour (brown)
_texture_cache = {}


def sphere_cap(centre, radius=RADIUS, rings=22, segments=44):
    """(pos, nrm, uv, faces) of the front cap (+Z) of a sphere; uv is the front view, so the iris sits in the middle."""
    theta = np.linspace(0.0, CAP, rings + 1)
    phi = np.linspace(0.0, 2 * np.pi, segments, endpoint=False)
    t, p = np.meshgrid(theta, phi, indexing='ij')
    direction = np.stack([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)], -1).reshape(-1, 3)
    pos = np.asarray(centre, np.float64) + radius * direction
    uv = np.stack([0.5 + direction[:, 0] * 0.5, 0.5 - direction[:, 1] * 0.5], -1)
    faces = []
    for r in range(rings):
        for s in range(segments):
            a, b = r * segments + s, r * segments + (s + 1) % segments
            c, d = (r + 1) * segments + s, (r + 1) * segments + (s + 1) % segments
            faces += [(a, c, b), (b, c, d)]
    return pos, direction.copy(), uv, np.asarray(faces, np.int64)


def texture(iris=IRIS, size=256):
    """float32 (size, size, 4) front view of an eye: sclera with fine veins, iris with fibres, limbal ring, pupil."""
    key = (tuple(iris), size)
    if key in _texture_cache:
        return _texture_cache[key]
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    dx, dy = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1            # -1..1, the sphere's front view
    r = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    sclera = np.array([236, 232, 226], np.float32)
    img = np.empty((size, size, 3), np.float32)
    img[:] = sclera
    img *= (1.0 - 0.22 * np.clip((r - 0.62) / 0.38, 0, 1) ** 1.5)[..., None]          # darker towards the rim
    veins = rng.random((size, size)).astype(np.float32)
    img[..., 1:] -= (np.clip(veins - 0.985, 0, 1) * 900)[..., None] * np.array([0.5, 0.7], np.float32) * (r > 0.6)[..., None]
    iris_r, pupil_r = 0.52, 0.2         # iris diameter 11.7 mm on a 22.4 mm eyeball
    inside = r < iris_r
    fibres = 0.82 + 0.18 * np.sin(angle * 38 + rng.random() * 6) * np.sin(angle * 17 + 1.3)
    fibres = fibres.astype(np.float32)
    t = np.clip((r - pupil_r) / (iris_r - pupil_r), 0, 1)                                 # 0 at the pupil, 1 at the limbus
    base = np.array(iris, np.float32)
    ring = np.array([0.55, 0.50, 0.46], np.float32)
    collar = base * 1.35 + 14                                                              # brighter collar round the pupil
    colour = collar * (1 - t[..., None]) + base * t[..., None]
    colour *= fibres[..., None]
    colour *= (1 - (np.clip((t - 0.78) / 0.22, 0, 1) ** 1.2)[..., None] * (1 - ring))      # dark limbal ring
    img[inside] = colour[inside]
    img[r < pupil_r] = (10, 8, 8)
    edge = np.clip((iris_r - r) / 0.012, 0, 1)[..., None]                                  # soft iris edge
    img = np.where(((r >= iris_r - 0.012) & (r < iris_r + 0.012))[..., None], colour * edge + img * (1 - edge), img)
    img *= (1 - 0.45 * np.clip((-dy - 0.1) / 0.6, 0, 1) ** 1.3)[..., None]                    # shadow of the upper lid
    glint = np.exp(-(((dx + 0.17) / 0.07) ** 2 + ((dy + 0.2) / 0.05) ** 2))                # catchlight, upper left
    img = img + (255 - img) * np.clip(glint, 0, 1)[..., None] * 0.95
    out = np.dstack([img, np.full((size, size), 255, np.float32)]).clip(0, 255).astype(np.float32)
    _texture_cache[key] = out
    return out


def lid_centres(head):
    """Centre of the eye opening of each eye, from the eyeline meshes (the lid edge): {'right': (x, y, z), 'left': ...}.
    z is the middle depth of the lid edge.  Eyes whose lines are missing or collapsed are left out."""
    lines = [p.pos for p in head.parts if 'eyeline' in p.material.lower() and len(p.pos)]
    if not lines:
        return {}
    points = np.concatenate(lines)
    out = {}
    for side, sign in (('right', -1), ('left', 1)):
        q = points[(points[:, 0] * sign > 0.012) & (points[:, 0] * sign < 0.050)]
        if len(q) < 8 or np.ptp(q[:, 0]) < 0.012 or np.ptp(q[:, 1]) < 0.002:
            continue
        out[side] = ((q[:, 0].max() + q[:, 0].min()) / 2, (q[:, 1].max() + q[:, 1].min()) / 2, float(np.median(q[:, 2])))
    return out


def parts(scene, iris=IRIS):
    """Two eyeball Parts, placed behind the middle of each eye opening (the eye bones are often unusable); the eye
    bone position is only the fallback.  [] when nothing usable is found."""
    from .eye_views import eye_bone_world
    lids = lid_centres(scene.head)
    try:
        bones = eye_bone_world(scene)
    except Exception:  # noqa: BLE001 (a face without eye bones just gets no eyeballs)
        bones = {}
    result = []
    for side in ('right', 'left'):
        if side in lids:
            x, y, z = lids[side]
            centre = np.array([x, y, z - DEPTH])
        else:
            return []            # no usable eyelid lines: better no eyeballs than ones in the wrong place
        if not np.isfinite(centre).all():
            return []
        pos, nrm, uv, faces = sphere_cap(centre)
        result.append(Part('eyeball', 0, 'eyeball_' + side, 'eyeball', STEM, pos, nrm, uv, faces, False))
    return result
