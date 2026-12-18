"""Triangle rasterizer in numpy: which triangle covers each pixel, with
barycentric weights and an optional depth test."""
import numpy as np


def rasterize(tri, width, height, depth=None, min_depth=None):
    """tri: (T, 3, 2) pixel coordinates (x right, y down, pixel centres at +0.5).
    depth: (T, 3) values, smaller = nearer, or None (later triangles win).
    min_depth: (H, W) only surfaces farther than this are kept (depth peeling).
    Returns tri_id (H, W) int32 (-1 = empty), bary (H, W, 3) float32, zbuf (H, W)."""
    tri = np.asarray(tri, np.float64)
    tri_id = np.full((height, width), -1, np.int32)
    bary = np.zeros((height, width, 3), np.float32)
    zbuf = np.full((height, width), np.inf, np.float64)
    x0 = np.clip(np.floor(tri[:, :, 0].min(1)).astype(int), 0, width)
    x1 = np.clip(np.ceil(tri[:, :, 0].max(1)).astype(int) + 1, 0, width)
    y0 = np.clip(np.floor(tri[:, :, 1].min(1)).astype(int), 0, height)
    y1 = np.clip(np.ceil(tri[:, :, 1].max(1)).astype(int) + 1, 0, height)
    for t in np.nonzero((x1 > x0) & (y1 > y0))[0]:
        (ax, ay), (bx, by), (cx, cy) = tri[t]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        xs = np.arange(x0[t], x1[t]) + 0.5
        ys = np.arange(y0[t], y1[t]) + 0.5
        X, Y = np.meshgrid(xs, ys)
        l0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
        l1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
        l2 = 1.0 - l0 - l1
        eps = -1e-6
        inside = (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
        if not inside.any():
            continue
        sl = (slice(y0[t], y1[t]), slice(x0[t], x1[t]))
        if depth is not None:
            z = l0 * depth[t, 0] + l1 * depth[t, 1] + l2 * depth[t, 2]
            inside &= z < zbuf[sl]
            if min_depth is not None:
                inside &= z > min_depth[sl] + 1e-5
            zbuf[sl] = np.where(inside, z, zbuf[sl])
        tri_id[sl] = np.where(inside, t, tri_id[sl])
        b = np.stack([l0, l1, l2], -1).astype(np.float32)
        bary[sl] = np.where(inside[..., None], b, bary[sl])
    return tri_id, bary, zbuf


def interpolate(values, faces, tri_id, bary):
    """Per-pixel interpolation of per-vertex values (V, C) -> (H, W, C);
    empty pixels get 0."""
    values = np.asarray(values)
    f = faces[np.maximum(tri_id, 0)]                # (H, W, 3)
    out = (values[f] * bary[..., None]).sum(-2)
    out[tri_id < 0] = 0
    return out


def sample(image, xy):
    """Bilinear lookup of image (H, W, C) float at pixel coords xy (..., 2)."""
    h, w = image.shape[:2]
    x = np.clip(xy[..., 0] - 0.5, 0, w - 1.001)
    y = np.clip(xy[..., 1] - 0.5, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    a = image[y0, x0]; b = image[y0, x0 + 1]
    c = image[y0 + 1, x0]; d = image[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
