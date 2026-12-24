"""Step 4: hair (and beard) from a donor head.

The donor's hair_high.fmdl replaces the head's.  All PES heads share the
skin's UV layout, so every skin vertex of the donor (face and scalp) finds
its partner on our head through the UV map.  The donor's scalp takes our
scalp's positions exactly (the seam to the face stays closed); the hair
meshes follow a smooth displacement field built from donor -> our skin
positions, so they sit on our (reshaped) head as they sat on the donor's.
The bones of the hair model take our face model's positions.

Textures: the hair textures come from the donor folder; the skin texture's
alpha (hairline / stubble mask used by the hair) and its scalp colours come
from the donor's face_bsm_alp, the face itself from the photo (step 2).
"""
import os
import struct
import zlib

import numpy as np

from pesfmt import FaceFpk
from pesfmt.ftex import Ftex

from .raster import min_filter
from .phototex import rbf_fit, rbf_eval, smoothstep
from .reshape import _vertex_normals, _rotation_between

SKIN = 'fox_skin_mat'
HAIR_MODEL = 'hair_high.fmdl'
FACE_MODEL = 'face_high.fmdl'


class HairError(RuntimeError):
    pass


def _skin(model):
    """[(mesh index, mesh)] of the skin meshes of a model."""
    return [(i, m) for i, m in enumerate(model.meshes) if model.material_of(i)['name'] == SKIN]


def _available_memory_bytes():
    """Best-effort estimate of currently available physical memory."""
    if os.name == 'nt':
        import ctypes
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullAvailPhys)
    try:
        return int(os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE'))
    except (AttributeError, OSError, ValueError):
        return 512 * 1024 * 1024


def _nearest(a, b, chunk=2048):
    """Nearest row per point, using a dynamic or configured RAM working budget.

    FACEFORGE_MEMORY_LIMIT_GB is a maximum for this temporary operation, not a
    reservation. The actual budget is also capped to 25% of currently free RAM.
    """
    b = np.asarray(b)
    available = max(8 * 1024**2, int(_available_memory_bytes()))
    setting = os.environ.get('FACEFORGE_MEMORY_LIMIT_GB', 'dynamic').strip().lower()
    try:
        cap = min(16, max(0.25, float(setting))) * 1024**3
    except ValueError:
        cap = 4 * 1024**3
    if setting == 'dynamic':
        cap = 4 * 1024**3
    budget = int(max(8 * 1024**2, min(cap, int(available * 0.25))))
    # Pairwise subtraction uses 8 bytes per coordinate and the squared-distance
    # reduction another 8 bytes per pair; include both in the budget estimate.
    bytes_per_pair = 8 * (max(1, b.shape[1]) + 1)
    max_pairs = max(1, budget // bytes_per_pair)
    # Higher user-selected budgets may reduce repeated allocation on large meshes.
    if chunk == 2048 and setting != 'dynamic' and cap > 4 * 1024**3:
        chunk = min(8192, int(2048 * cap / (4 * 1024**3)))
    chunk = min(chunk, max(1, max_pairs // max(1, len(b))))
    idx = np.empty(len(a), np.int64)
    dist = np.empty(len(a))
    for i in range(0, len(a), chunk):
        d = ((a[i:i + chunk, None] - b[None]) ** 2).sum(-1)
        idx[i:i + chunk] = d.argmin(1)
        dist[i:i + chunk] = np.sqrt(d[np.arange(len(d)), idx[i:i + chunk]])
    return idx, dist


def _is_eye(material):
    """Eye ball or eye shadow: every texture of it is an eye texture."""
    stems = {t.replace('\\', '/').rsplit('/', 1)[-1].split('.')[0].lower() for t in material['textures'].values()}
    name = material['name'].lower()
    return name != SKIN and 'hair' not in name and bool(stems) and all(s == 'eye' or s.startswith('eye_') for s in stems)


def drop_eye_parts(model):
    """Some faces keep their eyes in the hair model.  Take them out of a donor's model (in memory only, its files
    stay as they are), so that only hair and scalp are taken over.  Returns how many meshes were removed."""
    eyes = [i for i in range(len(model.meshes)) if _is_eye(model.material_of(i))]
    for i in reversed(eyes):
        del model.meshes[i]
        del model.mesh_records[i]
        for group in model.mesh_group_entries:
            if group.first_mesh > i:
                group.first_mesh -= 1
            elif i < group.first_mesh + group.mesh_count:
                group.mesh_count -= 1
    return len(eyes)


def scalp_in_face(model, ref_uv):
    """True when the scalp of a hair model also covers nose, mouth or chin: its skin would blotch another face."""
    scalp = [mesh.uvs(0) for _, mesh in _skin(model)]
    if not scalp:
        return False
    uv = np.concatenate(scalp).astype(np.float64)
    return any(((uv - np.array(ref_uv[k])) ** 2).sum(1).min() < 0.02 ** 2 for k in ('nose', 'mouth', 'chin'))


def missing_textures(folder, model):
    """Textures the hair model takes from its face folder that are not there: such hair cannot be taken over."""
    return sorted(stem for stem in texture_stems(model) if not stem.startswith('face_')
                  and not os.path.isfile(os.path.join(folder, 'sourceimages', '#windx11', stem + '.ftex')))


def texture_stems(model):
    """Stems of the textures the model takes from its own face folder
    (shared game textures such as haircube_cbm are left out)."""
    out = set()
    for i in range(len(model.meshes)):
        for t in model.material_of(i)['textures'].values():
            if '/face/real/' in t.replace('\\', '/'):
                out.add(os.path.splitext(os.path.basename(t))[0])
    return out


BEARD_PHOTO_MAX = 0.20     # photo beard share below which a donor's beard mesh is taken out


def _beard_cards(pos, tri, seeds, upper_y):
    """Classify connected cards using their extent and lower-face triangles."""
    live = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])
    drop = np.zeros(len(tri), bool)
    if not (seeds & live).any():
        return drop

    parent = list(range(len(pos)))

    def root(vertex):
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    active = tri[live]
    for a, b, c in active.tolist():
        a = root(a)
        parent[root(b)] = a
        parent[root(c)] = a
    _, card = np.unique([root(a) for a in active[:, 0].tolist()], return_inverse=True)
    highest = np.full(card.max() + 1, -np.inf)
    np.maximum.at(highest, card, pos[active, 1].max(axis=1))
    count = np.bincount(card)
    lower_face = np.bincount(card, weights=seeds[live])
    is_beard = (highest < upper_y) & (2 * lower_face >= count)
    drop[live] = is_beard[card]
    return drop


def _beard_regions(tri, region, seeds, minimum=8):
    """Triangles of the lower-face region that are connected, inside that region, to at least `minimum`
    skin-near seed triangles.  Finds beards that hang together with sideburns or hair, which the
    whole-card test misses because such a card also reaches above the ears."""
    live = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])
    part = np.flatnonzero(region & live)
    found = np.zeros(len(tri), bool)
    if not (seeds[part]).any():
        return found
    parent = {}

    def root(vertex):
        parent.setdefault(vertex, vertex)
        while parent[vertex] != vertex:
            parent[vertex] = parent[parent[vertex]]
            vertex = parent[vertex]
        return vertex

    for a, b, c in tri[part].tolist():
        a = root(a)
        parent[root(b)] = a
        parent[root(c)] = a
    label = np.array([root(a) for a in tri[part, 0].tolist()])
    seeded = np.unique(label[seeds[part]], return_counts=True)
    good = set(seeded[0][seeded[1] >= minimum].tolist())
    found[part] = np.isin(label, list(good))
    return found


def ear_points(face_model, model, ref_uv):
    """Skin points under the two ear landmarks, and all skin points of the face and hair model."""
    skin = [m for mod in (face_model, model) for i, m in enumerate(mod.meshes)
            if mod.material_of(i)['name'] == SKIN]
    s_pos = np.concatenate([m.positions() for m in skin]).astype(np.float64)
    s_uv = np.concatenate([m.uvs(0) for m in skin]).astype(np.float64)
    left, right = (s_pos[np.argmin(((s_uv - ref_uv[k]) ** 2).sum(1))] for k in ('left', 'right'))
    return left, right, s_pos


def beard_triangles(mesh, s_pos, left, right, refine=False):
    """Boolean per triangle of a hair mesh: True where it belongs to a beard card
    (below the ears, in front of them, close to the skin of the lower face).
    refine=True also takes beard parts that are connected to sideburns or hair (used by the parts view)."""
    ear_y = (left[1] + right[1]) / 2
    front_z = min(left[2], right[2]) - 0.025
    tri = mesh.triangles.astype(np.int64)
    pos = mesh.positions().astype(np.float64)
    c = pos[tri].mean(1)
    candidates = (c[:, 1] < ear_y) & (c[:, 2] > front_z)
    seeds = np.zeros(len(tri), bool)
    if candidates.any():
        _, gap = _nearest(c[candidates], s_pos)
        seeds[candidates] = gap < 0.020
    found = _beard_cards(pos, tri, seeds, max(left[1], right[1]) + 0.010)
    if refine:
        found |= _beard_regions(tri, candidates, seeds)
    return found


MOUSTACHE_HALF = 0.040     # half width of the moustache area (model units)


def mouth_point(face_model, model, ref_uv):
    """Skin point under the mouth landmark."""
    skin = [m for mod in (face_model, model) for i, m in enumerate(mod.meshes) if mod.material_of(i)['name'] == SKIN]
    s_pos = np.concatenate([m.positions() for m in skin]).astype(np.float64)
    s_uv = np.concatenate([m.uvs(0) for m in skin]).astype(np.float64)
    return s_pos[np.argmin(((s_uv - ref_uv['mouth']) ** 2).sum(1))]


def trim_beard(model, face_model, ref_uv, connected=False, keep=None):
    """Hide connected beard cards while keeping hair that reaches the scalp.

    connected=True also hides beards that hang together with sideburns or hair (a full beard of one mesh with
    the hair); checked on 32 donor faces: it changes nothing for the 30 without such a beard.
    Collapse their triangles to one vertex to preserve the FMDL file layout.
    keep='moustache' hides only the beard outside the moustache area, keep='chin' only the moustache.
    Returns the number of newly hidden triangles.
    """
    left, right, s_pos = ear_points(face_model, model, ref_uv)
    hidden = 0
    for i, mesh in enumerate(model.meshes):
        if 'hair' not in model.material_of(i)['name'].lower():
            continue
        beard = beard_triangles(mesh, s_pos, left, right, refine=connected)
        if keep and beard.any():
            mouth = mouth_point(face_model, model, ref_uv)
            c = mesh.positions().astype(np.float64)[mesh.triangles.astype(np.int64)].mean(1)
            moustache = (c[:, 1] > mouth[1]) & (np.abs(c[:, 0] - mouth[0]) < MOUSTACHE_HALF)
            beard &= ~moustache if keep == 'moustache' else moustache
        if beard.any():
            idx = mesh.indices.reshape(-1, 3).copy()
            idx[beard] = idx[beard][:, :1]
            mesh.indices = idx.reshape(-1).astype(mesh.indices.dtype)
            hidden += int(beard.sum())
    return hidden


def shave_sides(head, ref_uv):
    """Undercut: hide the hair beside the head (outside the middle of the
    skull, below the crown) and low at the back; the top and a bun or
    ponytail stay.  Returns the number of triangles hidden."""
    m, fm = head.face.model(HAIR_MODEL), head.face.model(FACE_MODEL)
    skin = [x for mod in (fm, m) for i, x in enumerate(mod.meshes) if mod.material_of(i)['name'] == SKIN]
    s_pos = np.concatenate([x.positions() for x in skin]).astype(np.float64)
    s_uv = np.concatenate([x.uvs(0) for x in skin]).astype(np.float64)
    P = {k: s_pos[np.argmin(((s_uv - np.array(ref_uv[k])) ** 2).sum(1))]
         for k in ('top', 'chin', 'left', 'right')}
    Hh = P['top'][1] - P['chin'][1]
    mid, half = (P['left'][0] + P['right'][0]) / 2, abs(P['left'][0] - P['right'][0]) / 2
    front = min(P['left'][2], P['right'][2])
    hidden = 0
    for i, mesh in enumerate(m.meshes):
        if 'hair' not in m.material_of(i)['name'].lower():
            continue
        tri = mesh.triangles.astype(np.int64)
        c = mesh.positions().astype(np.float64)[tri].mean(1)
        side = (np.abs(c[:, 0] - mid) > 0.6 * half) & (c[:, 1] < P['top'][1] + 0.12 * Hh)
        nape = (c[:, 1] < P['top'][1] - 0.12 * Hh) & (c[:, 2] < front - 0.35 * Hh)
        cut = side | nape
        if cut.any():
            idx = mesh.indices.reshape(-1, 3).copy()
            idx[cut] = idx[cut][:, :1]
            mesh.indices = idx.reshape(-1).astype(mesh.indices.dtype)
            hidden += int(cut.sum())
    head.face._models[HAIR_MODEL] = m
    head.face.fpk.set(HAIR_MODEL, m.to_bytes())
    head.refresh()
    return hidden


def make_bald(head):
    """Glatze: hide every hair mesh of the head's hair model (empty
    triangles, the scalp stays).  Returns the number of triangles hidden."""
    m = head.face.model(HAIR_MODEL)
    hidden = 0
    for i, mesh in enumerate(m.meshes):
        if 'hair' in m.material_of(i)['name'].lower():
            idx = mesh.indices.reshape(-1, 3).copy()
            hidden += len(idx)
            idx[:] = idx[:, :1]
            mesh.indices = idx.reshape(-1).astype(mesh.indices.dtype)
    head.face._models[HAIR_MODEL] = m
    head.face.fpk.set(HAIR_MODEL, m.to_bytes())
    head.refresh()
    return hidden


def skin_uvs(face_dir):
    f = FaceFpk.read(os.path.join(face_dir, '#Win', 'face.fpk'))
    ms = [m for name in (FACE_MODEL, HAIR_MODEL) if name in f.model_names()
          for _, m in _skin(f.model(name))]
    return np.concatenate([m.uvs(0) for m in ms]).astype(np.float64)


def shares_uv_layout(face_dir, ref_dir, need=0.9):
    """Does the head's skin use the common PES UV layout (as ref_dir)?  Hair
    from other heads only fits on such heads."""
    a, b = skin_uvs(ref_dir), skin_uvs(face_dir)
    rng = np.random.default_rng(0)
    a = a[rng.choice(len(a), min(1500, len(a)), replace=False)]
    _, dist = _nearest(a, b)
    return float((dist < 0.004).mean()) >= need


# A hair shaped scalp stands this far out (m) AND hangs this wide below the ears (in half face widths); of 1126
# library heads only the ones that cover their ears meet both (normal long necklines stay below 1.05).
SHELL_EXCESS, SHELL_FLAP = 0.035, 1.1


def scalp_excess(of, oh, df, dh):
    """How far (m) the lower scalp of our hair model stands outside the donor's scalp, fitted to our head by the
    face models alone.  Some long haired heads have a scalp that is itself shaped like the hair: it hides ears
    and neck, and a short style laid on it shows a cap with a flap in the nape."""
    stack = lambda model, get: np.concatenate([get(m) for _, m in _skin(model)]).astype(np.float64)
    ours_uv, ours = stack(of, lambda m: m.uvs(0)), stack(of, lambda m: m.positions())
    donor_uv, donor = stack(df, lambda m: m.uvs(0)), stack(df, lambda m: m.positions())
    j, dist = _nearest(donor_uv, ours_uv)
    good = dist < 0.004
    if good.sum() < 100:
        return 0.0
    disp = ours[j] - donor
    shift = np.median(disp[good], 0)
    sel = np.nonzero(good)[0]
    sel = sel[np.random.default_rng(1).choice(len(sel), min(900, len(sel)), replace=False)]
    field = rbf_fit(donor[sel], disp[sel], 1e-4)
    scalp = stack(dh, lambda m: m.positions())
    near = 1.0 - smoothstep(0.012, 0.045, _nearest(scalp, donor[good])[1])
    fitted = scalp + shift + (rbf_eval(field, scalp) - shift) * near[:, None]
    k, _ = _nearest(stack(dh, lambda m: m.uvs(0)), stack(oh, lambda m: m.uvs(0)))
    centre = np.array((0.0, fitted[:, 1].mean(), fitted[:, 2].mean()))
    out = np.linalg.norm(stack(oh, lambda m: m.positions())[k] - centre, axis=1) - np.linalg.norm(fitted - centre, axis=1)
    low = fitted[:, 1] < np.percentile(fitted[:, 1], 45)
    return float(np.percentile(out[low], 90))


def scalp_flap(of, oh, ref_uv):
    """Widest point of our hair model's scalp below the ears, in half face widths."""
    left, right, _ = ear_points(of, oh, ref_uv)
    scalp = np.concatenate([m.positions() for _, m in _skin(oh)]).astype(np.float64)
    below = scalp[:, 1] < (left[1] + right[1]) / 2 - 0.025
    if not below.any():
        return 0.0
    return float(np.abs(scalp[below, 0] - (left[0] + right[0]) / 2).max() / (abs(left[0] - right[0]) / 2))


def _uv_share(uv, ours):
    """Share of the points that have a partner within a hair's breadth in our UV layout."""
    return float(_has_partner(uv, ours, 0.004).mean()) if len(uv) else 0.0


def _has_partner(points, others, reach):
    """True per 2D point that has a point of `others` closer than `reach`.  Only the neighbouring cells of a grid
    are compared, which answers the same as comparing every pair, far quicker."""
    points, others = np.asarray(points, np.float64), np.asarray(others, np.float64)
    found = np.zeros(len(points), bool)
    if not len(points) or not len(others):
        return found
    home, cells = np.floor(others / reach).astype(np.int64), np.floor(points / reach).astype(np.int64)
    keys = home[:, 0] * 1000003 + home[:, 1]
    order = np.argsort(keys, kind='stable')
    keys, others = keys[order], others[order]
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            wanted = (cells[:, 0] + dx) * 1000003 + cells[:, 1] + dy
            first = np.searchsorted(keys, wanted, 'left')
            count = np.where(found, 0, np.searchsorted(keys, wanted, 'right') - first)
            if not count.any():
                continue
            who = np.repeat(np.arange(len(points)), count)
            which = np.arange(count.sum()) + np.repeat(first - (np.cumsum(count) - count), count)
            gap = points[who] - others[which]
            found[who[(gap * gap).sum(1) < reach * reach]] = True
    return found


def skin_pairing(face_uv, hair_uv, ours):
    """Which donor skin can be paired with our head through the UV map: 'all'; 'hair' when only the face
    model is laid out differently and the hair model carries a proper scalp; None when neither works."""
    if _uv_share(np.concatenate([face_uv, hair_uv]), ours) >= 0.9:
        return 'all'
    if len(hair_uv) > 100 and _uv_share(hair_uv, ours) >= 0.9:      # a few stray vertices prove nothing
        return 'hair'
    return None


def model_skin_uvs(model):
    parts = [m.uvs(0) for _, m in _skin(model)]
    return np.concatenate(parts).astype(np.float64) if parts else np.zeros((0, 2))


def transplant_hair(head, donor_dir, debug=None, ref_uv=None, no_beard=False, connected_beard=False,
                    beard_part=None):
    """Put the donor's hair model on the head (in place).  Returns the set of
    texture stems that must come from the donor folder.  no_beard (with
    ref_uv): leave the donor's beard out; connected_beard: also the one that hangs together with the hair.
    beard_part 'moustache' or 'chin' (with ref_uv): of a kept beard take only that part."""
    donor = FaceFpk.read(os.path.join(donor_dir, '#Win', 'face.fpk'))
    if HAIR_MODEL not in donor.model_names():
        raise HairError('donor has no hair model')
    dh, df = donor.model(HAIR_MODEL), donor.model(FACE_MODEL)
    drop_eye_parts(dh)
    donor_tex = {s for s in texture_stems(dh) if not s.startswith('face_')}
    textures = os.path.join(donor_dir, 'sourceimages', '#windx11')
    # hair-only packs carry no skin texture: the face then keeps its own, so there is nothing to read
    skin = {'face_bsm_alp'} if os.path.exists(os.path.join(textures, 'face_bsm_alp.ftex')) else set()
    for stem in sorted(donor_tex | skin):
        try:
            Ftex.read(os.path.join(textures, stem + '.ftex')).image()
        except (OSError, ValueError, RuntimeError, IndexError, struct.error, zlib.error) as ex:
            raise HairError(f'{os.path.basename(donor_dir)}: {stem}.ftex: {ex}') from ex
    beard_hidden = trim_beard(dh, df, ref_uv, connected_beard) if no_beard and ref_uv is not None else 0
    if beard_part and not no_beard and ref_uv is not None:
        beard_hidden = trim_beard(dh, df, ref_uv, True, keep=beard_part)
    oh, of = head.face.model(HAIR_MODEL), head.face.model(FACE_MODEL)
    if not _skin(dh) or not _skin(oh):
        raise HairError('donor or head has no scalp in its hair model; pick another donor')
    other = [dh.material_of(i)['name'] for i in range(len(dh.meshes))
             if not (dh.material_of(i)['name'] == SKIN or 'hair' in dh.material_of(i)['name'].lower()
                     or 'head_shell' in dh.material_of(i)['name'].lower())]
    if other:
        raise HairError('donor hair model also holds %s (parts of its face); pick another donor' % other)

    # our skin: positions, normals, tangents, UVs
    ours = [m for _, m in _skin(of) + _skin(oh)]
    o_uv = np.concatenate([m.uvs(0) for m in ours]).astype(np.float64)
    o_pos = np.concatenate([m.positions() for m in ours]).astype(np.float64)
    o_nrm = np.concatenate([m.vertices['normal'] for m in ours])
    o_tan = np.concatenate([m.vertices['tangent'] for m in ours]) if all('tangent' in m.vertices for m in ours) else None

    # donor skin -> partner on our head through the UV map
    pairing = skin_pairing(model_skin_uvs(df), model_skin_uvs(dh), o_uv)
    d_meshes = [m for _, m in ([] if pairing == 'hair' else _skin(df)) + _skin(dh)]
    d_uv = np.concatenate([m.uvs(0) for m in d_meshes]).astype(np.float64)
    d_pos = np.concatenate([m.positions() for m in d_meshes]).astype(np.float64)
    idx, dist = _nearest(d_uv, o_uv)
    good = dist < 0.004
    if good.mean() < 0.9:
        raise HairError('donor skin does not share the UV layout (%.0f%% matched)' % (100 * good.mean()))
    disp = o_pos[idx] - d_pos
    # UV seams can pair far-apart points: drop pairs whose move differs much from the median
    dev = np.linalg.norm(disp - np.median(disp[good], 0), axis=1)
    good &= dev < np.percentile(dev[good], 98) + 0.005

    # smooth field donor -> ours from a spread-out subset
    rng = np.random.default_rng(1)
    sel = np.nonzero(good)[0]
    sel = sel[rng.choice(len(sel), min(900, len(sel)), replace=False)]
    model = rbf_fit(d_pos[sel], disp[sel], 1e-4)

    # a scalp shaped like long hair must not be taken over: keep only what meets our face, warp the rest
    shaped = ref_uv is not None and scalp_flap(of, oh, ref_uv) > SHELL_FLAP \
        and scalp_excess(of, oh, df, dh) > SHELL_EXCESS
    if shaped:
        face = [m for _, m in _skin(of)]
        o_uv = np.concatenate([m.uvs(0) for m in face]).astype(np.float64)
        o_pos = np.concatenate([m.positions() for m in face]).astype(np.float64)
        o_nrm = np.concatenate([m.vertices['normal'] for m in face])
        o_tan = np.concatenate([m.vertices['tangent'] for m in face]) if o_tan is not None else None
        idx, dist = _nearest(d_uv, o_uv)
        good = dist < 0.004
        disp = o_pos[idx] - d_pos
        sel = np.nonzero(good)[0]
        sel = sel[np.random.default_rng(1).choice(len(sel), min(900, len(sel)), replace=False)]
        model = rbf_fit(d_pos[sel], disp[sel], 1e-4)

    scalp_ref = d_pos[good]
    if len(scalp_ref) > 4096:
        rng = np.random.default_rng(42)
        scalp_ref = scalp_ref[rng.choice(len(scalp_ref), 4096, replace=False)]

    moved = []
    for i, mesh in enumerate(dh.meshes):
        old = mesh.positions().astype(np.float64)
        if dh.material_of(i)['name'] == SKIN and not shaped:
            # scalp: exactly our scalp (closed seam), with our normals
            j, dd = _nearest(mesh.uvs(0).astype(np.float64), o_uv)
            new = o_pos[j]
            mesh.vertices['normal'] = o_nrm[j].copy()
            if o_tan is not None and 'tangent' in mesh.vertices:
                mesh.vertices['tangent'] = o_tan[j].copy()
            mesh.set_positions(new)
            moved.append(np.linalg.norm(new - old, axis=1))
            continue
        # A thin-plate RBF is reliable near its scalp samples but extrapolates
        # outside them. Tall/long donor hair can extend well beyond that region,
        # where the affine tail creates spikes and detached-looking polygons.
        # Fade the local warp smoothly with distance from donor skin, retain the
        # bulk head translation, and cap the remaining deformation.
        raw = rbf_eval(model, old)
        _, scalp_dist = _nearest(old, scalp_ref)
        local_weight = 1.0 - smoothstep(0.012, 0.045, scalp_dist)
        move = np.median(disp[good], axis=0) + (raw - np.median(disp[good], axis=0)) * local_weight[:, None]
        delta = move - np.median(disp[good], axis=0)
        length = np.linalg.norm(delta, axis=1, keepdims=True)
        delta *= np.minimum(1.0, 0.025 / np.maximum(length, 1e-12))
        new = old + np.median(disp[good], axis=0) + delta
        if dh.material_of(i)['name'] == SKIN:          # shaped head: the scalp meets our face exactly
            j, dd = _nearest(mesh.uvs(0).astype(np.float64), o_uv)
            new[dd < 0.001] = o_pos[j][dd < 0.001]
            mesh.vertices['normal'][dd < 0.001] = o_nrm[j][dd < 0.001]
        tris = mesh.triangles.astype(np.int64)
        rot = _rotation_between(_vertex_normals(old, tris), _vertex_normals(new, tris))
        for key in ('normal', 'tangent'):
            if key in mesh.vertices:
                v = mesh.vertices[key].astype(np.float64)
                xyz = np.einsum('nij,nj->ni', rot, v[:, :3])
                v[:, :3] = xyz / (np.linalg.norm(xyz, axis=1, keepdims=True) + 1e-12)
                mesh.vertices[key] = v.astype(mesh.vertices[key].dtype)
        mesh.set_positions(new)
        moved.append(np.linalg.norm(new - old, axis=1))

    # bones: our face model's positions, by name
    ob = {of.strings[b.name]: b for b in of.bones}
    for b in dh.bones:
        o = ob.get(dh.strings[b.name])
        if o is not None:
            b.world_position, b.local_position = o.world_position, o.local_position
    from .hair_eyes import keep_eyes
    keep_eyes(oh, dh)                           # eyes the face keeps in its hair model stay with the face
    dh.update_bounds()

    head.face._models[HAIR_MODEL] = dh
    head.face.fpk.set(HAIR_MODEL, dh.to_bytes())
    head.texture_dirs.update({s: donor_dir for s in donor_tex})
    for s in donor_tex:
        head._tex.pop(s, None)
    head.refresh()
    if debug is not None:
        m = np.concatenate(moved)
        debug['hair_move_mm_mean'] = float(m.mean() * 1000)
        debug['hair_move_mm_max'] = float(m.max() * 1000)
        debug['skin_matched'] = float(good.mean())
        debug['beard_hidden'] = beard_hidden
        debug['shaped_scalp'] = shaped
    return donor_tex


def _keep_off_the_face(mask, base_dir, ref_uv):
    """Some donors carry nearly a whole head skin in their hair model: taking their colours there would
    repaint the face.  Then only the base head's own scalp area takes them."""
    from .raster import rasterize
    h, w = mask.shape
    covers = lambda m: all(m[min(h - 1, int(ref_uv[k][1] * h)), min(w - 1, int(ref_uv[k][0] * w))] > 0
                           for k in ('brow_r', 'brow_l', 'chin') if k in ref_uv)
    if not covers(mask):
        return mask
    base = FaceFpk.read(os.path.join(base_dir, '#Win', 'face.fpk'))
    scalp = np.zeros_like(mask)
    for _, mesh in _skin(base.model(HAIR_MODEL)) if HAIR_MODEL in base.model_names() else []:
        tid, _, _ = rasterize((mesh.uvs(0).astype(np.float64) * [w, h])[mesh.triangles.astype(np.int64)], w, h)
        scalp[tid >= 0] = 1.0
    if covers(scalp):                      # the base is such a head too: spare the area between its face points
        from PIL import Image, ImageDraw
        face = Image.new('L', (w, h), 0)
        ring = [(ref_uv[k][0] * w, ref_uv[k][1] * h) for k in ('brow_r', 'brow_l', 'left', 'chin', 'right')]
        ImageDraw.Draw(face).polygon(ring, fill=1)
        scalp[np.asarray(face) > 0] = 0.0
    return scalp


def donor_skin_texture(donor_dir, base_dir=None, hair_model=None, ref_uv=None, behind=None):
    """Skin texture base for the photo (float (H, W, 4)).

    Without base_dir: the donor's face_bsm_alp as it is.  With base_dir and
    the transplanted hair model: the base head's texture, with the donor's
    colours only on the scalp (the UV area of the hair model's skin, softly
    blended) and the donor's alpha (hairline / stubble mask).  The face area
    (eyes, lips) must stay the base head's: donors paint it differently."""
    from PIL import Image, ImageFilter
    from .raster import rasterize

    def load(d):
        return np.asarray(Ftex.read(os.path.join(d, 'sourceimages', '#windx11', 'face_bsm_alp.ftex')).image(),
                          np.float32)
    if base_dir is not None and not os.path.exists(os.path.join(donor_dir, 'sourceimages', '#windx11', 'face_bsm_alp.ftex')):
        return load(base_dir)                      # a hair-only donor: nothing to take over onto the skin
    donor = load(donor_dir)
    if base_dir is None or hair_model is None:
        return donor
    base = load(base_dir)
    h, w = base.shape[:2]
    if donor.shape[:2] != (h, w):
        donor = np.asarray(Image.fromarray(np.clip(donor, 0, 255).astype(np.uint8), 'RGBA').resize((w, h)),
                           np.float32)
    mask = np.zeros((h, w), np.float32)
    for _, mesh in _skin(hair_model):
        uv = mesh.uvs(0).astype(np.float64) * [w, h]
        tid, _, _ = rasterize(uv[mesh.triangles.astype(np.int64)], w, h)
        mask[tid >= 0] = 1.0
    if behind is not None and ref_uv is not None:
        # the face model of a head with a hair shaped scalp: its old long hair is painted on neck and temples too
        for _, mesh in _skin(behind):
            uv, pos = mesh.uvs(0).astype(np.float64), mesh.positions().astype(np.float64)
            ears = [pos[np.argmin(((uv - np.array(ref_uv[k])) ** 2).sum(1))] for k in ('left', 'right')]
            front, level = min(e[2] for e in ears), min(e[1] for e in ears)
            tri = mesh.triangles.astype(np.int64)
            centre = pos[tri].mean(1)                  # temples above ear level, else only well behind: not the beard
            tri = tri[np.where(centre[:, 1] > level, centre[:, 2] < front + 0.01, centre[:, 2] < front - 0.005)]
            tid, _, _ = rasterize((uv * [w, h])[tri], w, h)
            mask[tid >= 0] = 1.0
    if ref_uv is not None:
        mask = _keep_off_the_face(mask, base_dir, ref_uv)
    m = min_filter(Image.fromarray((mask * 255).astype(np.uint8)), max(3, w // 128) | 1)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(max(1, w // 256))), np.float32)[..., None] / 255.0
    scalp = donor[..., :3]
    if ref_uv is not None:
        # the donor's scalp in the base head's skin tone (painted stubble stays
        # as dark relative to the skin as it was): no light or pink cap
        from .hairmatch import texture_skin_colour
        cb, cd = texture_skin_colour(base, ref_uv), texture_skin_colour(donor, ref_uv)
        if cb is not None and cd is not None:
            tinted = np.clip(scalp * (np.asarray(cb) / np.maximum(np.asarray(cd), 1.0)), 0, 255)
            # hair painted on the scalp (alpha) keeps the donor's colour
            a = (donor[..., 3:4] / 255.0) ** 0.5
            scalp = tinted * (1 - a) + scalp * a
    out = base.copy()
    out[..., :3] = base[..., :3] * (1 - m) + scalp * m
    # alpha = stubble / hairline mask the hair shader draws.  Only the
    # donor's scalp and hairline: its beard would show as a grey shadow
    # (the photo brings the player's own beard)
    keep = mask.copy()
    if ref_uv is not None:
        brow = min(ref_uv['brow_r'][1], ref_uv['brow_l'][1])
        keep[:max(0, int((brow - 0.02) * h))] = 1.0
    k = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1, w // 128)))
    k = np.asarray(k, np.float32) / 255.0
    out[..., 3] = donor[..., 3] * k
    return out

