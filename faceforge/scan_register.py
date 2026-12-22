"""Register a head-skin template (the face mesh of a PES face) onto a 3D scan with MeshMonk (Apache-2.0, optional).

Steps: rough start (landmark pairs if given, else the front slab of the scan), rigid MeshMonk, non-rigid pyramid MeshMonk.
Assumption without landmark pairs: the scan looks along +z with y up, like PES heads."""
import numpy as np

from .phototex import umeyama


class RegistrationError(RuntimeError):
    pass


def available():
    try:
        import meshmonk  # noqa: F401
        return True
    except ImportError:
        return False


def front_crop(scan_vertices, radius=0.16, depth=0.14):
    """Scan points around the face: the slab within `depth` of the most forward point and inside `radius` of its axis."""
    front = scan_vertices[:, 2].max()
    keep = scan_vertices[:, 2] > front - depth
    centre = scan_vertices[keep].mean(0)
    keep &= np.linalg.norm(scan_vertices[:, :2] - centre[:2], axis=1) < radius
    return keep


def initial_alignment(template, scan_vertices, pairs=None):
    """(scale, R, t) moving template onto the scan roughly.  pairs: (template points, scan points), at least 3."""
    if pairs is not None and len(pairs[0]) >= 3:
        return umeyama(np.asarray(pairs[0], np.float64), np.asarray(pairs[1], np.float64))
    keep = front_crop(scan_vertices)
    target = scan_vertices[keep]
    shift = target.mean(0) - template.mean(0)
    return 1.0, np.eye(3), shift


def mean_distance(a, b, sample=800, seed=0):
    """Mean distance from points a to the nearest of points b (brute force on a sample)."""
    rng = np.random.default_rng(seed)
    a = a[rng.choice(len(a), min(sample, len(a)), replace=False)]
    out = []
    for s in range(0, len(a), 200):
        out.append(np.linalg.norm(a[s:s + 200, None, :] - b[None, :, :], axis=2).min(1))
    return float(np.concatenate(out).mean())


def register(template_vertices, template_faces, scan_vertices, scan_faces=None, pairs=None, log=None):
    """Template vertices moved onto the scan (same order, same count).  Raises RegistrationError."""
    if not available():
        raise RegistrationError('meshmonk is not installed (pip install "meshmonk[io]")')
    import meshmonk
    template = np.asarray(template_vertices, np.float64)
    scale, R, t = initial_alignment(template, scan_vertices, pairs)
    start = scale * template @ R.T + t
    keep = front_crop(scan_vertices) if pairs is None else np.linalg.norm(scan_vertices - start.mean(0), axis=1) < 0.2
    import trimesh
    UNIT = 1000.0                                    # MeshMonk's defaults are made for millimetres
    if scan_faces is None or len(scan_faces) == 0:
        raise RegistrationError('the scan needs triangles (a surface), not only points')

    def surface(mask):
        """trimesh (in mm) of the scan part selected by mask, plus its points in metres."""
        if int(mask.sum()) < 200:
            raise RegistrationError('too few scan points around the face')
        remap = -np.ones(len(scan_vertices), np.int64)
        remap[mask] = np.arange(int(mask.sum()))
        tri = remap[np.asarray(scan_faces)]
        tri = tri[(tri >= 0).all(axis=1)]
        if len(tri) < 100:
            raise RegistrationError('too few scan triangles around the face')
        points = np.ascontiguousarray(scan_vertices[mask], np.float64)
        return trimesh.Trimesh(points * UNIT, tri, process=False), points

    def box(points, margin=0.02):
        low, high = points.min(0) - margin, points.max(0) + margin
        return ((scan_vertices >= low) & (scan_vertices <= high)).all(axis=1)

    target_mesh, target = surface(keep)
    report = {'start_distance_mm': mean_distance(start, target) * 1000}
    try:
        rigid = meshmonk.rigid_register(floating=trimesh.Trimesh(start * UNIT, np.asarray(template_faces), process=False),
                                        target=target_mesh)
        moved = np.asarray(rigid.aligned_vertices, np.float64) / UNIT
        # the second stage only sees the scan around the face (the template covers the face skin only)
        target_mesh, target = surface(box(moved))
        report['rigid_distance_mm'] = mean_distance(moved, target) * 1000
        result = meshmonk.pyramid_register(floating=trimesh.Trimesh(moved * UNIT, np.asarray(template_faces), process=False),
                                           target=target_mesh)
        final_scan = np.asarray(result.aligned_vertices, np.float64) / UNIT
    except Exception as error:                       # native library: report instead of crashing the program
        raise RegistrationError(str(error)) from error
    if np.isfinite(final_scan).all() and final_scan.shape == template.shape:
        report['final_distance_mm'] = mean_distance(final_scan, target) * 1000
    final = final_scan
    if not np.isfinite(final).all() or final.shape != template.shape:
        raise RegistrationError('the registration returned invalid vertices')
    # the result lives in the scan's frame: bring it back into the template's (head) frame with the similarity
    # that carried the template there (template -> rigid result)
    s, Rm, tm = umeyama(template, moved)
    final = (final - tm) @ Rm / s
    report['scan_scale'] = float(s)
    report['pose'] = (float(s), Rm, tm)             # template frame -> scan frame
    return final, report
