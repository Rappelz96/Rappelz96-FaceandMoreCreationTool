"""A small software renderer for quick pictures of a model (no OpenGL)."""
import numpy as np
from PIL import Image, ImageDraw


def render(fmdl, size=512, meshes=None, yaw_deg=0.0, light=(0.3, 0.4, 1.0), include_alpha=False):
    """Flat-shaded front view (looking along -Z, Y up) as a PIL image."""
    meshes = range(len(fmdl.meshes)) if meshes is None else meshes
    tris = []
    for i in meshes:
        m = fmdl.meshes[i]
        if m.record.alpha and not include_alpha:          # skip transparent overlays (eyelashes, occlusion)
            continue
        p = m.positions().astype(np.float64)
        tris.append(p[m.triangles.astype(np.int64)])
    t = np.concatenate(tris)
    a = np.radians(yaw_deg)
    rot = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    t = t @ rot.T
    lo = t.reshape(-1, 3).min(0)
    hi = t.reshape(-1, 3).max(0)
    scale = 0.9 * size / max(hi[0] - lo[0], hi[1] - lo[1])
    c = (lo + hi) / 2
    n = np.cross(t[:, 2] - t[:, 0], t[:, 1] - t[:, 0])     # PES winds clockwise
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.asarray(light, float); L /= np.linalg.norm(L)
    shade = np.clip(n @ L, 0, 1)
    order = np.argsort(t[:, :, 2].mean(1))         # far to near
    img = Image.new('RGB', (size, size), (40, 40, 48))
    d = ImageDraw.Draw(img)
    for k in order:
        if n[k, 2] <= 0:                            # back face
            continue
        xy = [(size / 2 + (x - c[0]) * scale, size / 2 - (y - c[1]) * scale) for x, y, _ in t[k]]
        g = int(60 + 180 * shade[k])
        d.polygon(xy, fill=(g, int(g * 0.9), int(g * 0.82)))
    return img
