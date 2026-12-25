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
        X, Y = xs[None, :], ys[:, None]         # broadcast: no grid per triangle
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
            np.copyto(zbuf[sl], z, where=inside)
        np.copyto(tri_id[sl], t, casting='unsafe', where=inside)
        target = bary[sl]
        for corner, weight in enumerate((l0, l1, l2)):
            np.copyto(target[..., corner], weight, casting='same_kind', where=inside)
    return tri_id, bary, zbuf


def interpolate(values, faces, tri_id, bary):
    """Per-pixel interpolation of per-vertex values (V, C) -> (H, W, C);
    empty pixels get 0."""
    values = np.asarray(values)
    from . import gpu_raster
    drawn = gpu_raster.interpolate(values, faces, tri_id, bary)       # the graphics card, when there is one
    if drawn is not None:
        return drawn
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

def rasterize_view(tri, width, height, depth=None, min_depth=None):
    """Bounded vectorized rasterizer for depth-tested interactive previews.

    The legacy implementation remains the default for photo mapping. Small
    projected triangles are batched by bounding-box size; large triangles
    fall back to the existing implementation.
    """
    if depth is None:
        return rasterize(tri, width, height, depth, min_depth)
    from . import gpu_raster
    drawn = gpu_raster.rasterize(tri, width, height, depth, min_depth)     # the graphics card, when there is one
    if drawn is not None:
        return drawn
    tri = np.asarray(tri, np.float64)
    depth = np.asarray(depth, np.float64)
    lo = np.clip(np.floor(tri.min(1)).astype(int), 0, (width, height))
    hi = np.clip(np.ceil(tri.max(1)).astype(int) + 1, 0, (width, height))
    extent = hi - lo
    valid = np.flatnonzero((extent > 0).all(1))
    ids = np.full(width * height, -1, np.int32)
    bary = np.zeros((width * height, 3), np.float32)
    zbuf = np.full(width * height, np.inf)
    previous = None if min_depth is None else min_depth.ravel()

    def commit(pixel, t, z, weights):
        # Pixel, nearest depth, earliest triangle (same tie policy as rasterize).
        order = np.lexsort((t, z, pixel))
        pixel, t, z, weights = pixel[order], t[order], z[order], weights[order]
        first = np.r_[True, pixel[1:] != pixel[:-1]]
        pixel, t, z, weights = pixel[first], t[first], z[first], weights[first]
        keep = (z < zbuf[pixel]) | ((z == zbuf[pixel]) & (t < ids[pixel]))
        pixel = pixel[keep]
        ids[pixel], zbuf[pixel], bary[pixel] = t[keep], z[keep], weights[keep]

    small = valid[(extent[valid] <= 32).all(1)]
    large = valid[(extent[valid] > 32).any(1)]
    if len(large):
        large_ids, large_bary, large_z = rasterize(tri[large], width, height, depth[large], min_depth)
        pixel = np.flatnonzero(large_ids.ravel() >= 0)
        if len(pixel):
            ids[pixel] = large[large_ids.ravel()[pixel]]
            bary[pixel] = large_bary.reshape(-1, 3)[pixel]
            zbuf[pixel] = large_z.ravel()[pixel]
    if len(small):
        buckets = np.ceil(np.log2(extent[small])).astype(int)
        for bx, by in np.unique(buckets, axis=0):
            group = small[(buckets == (bx, by)).all(1)]
            bw, bh = 2 ** bx, 2 ** by
            ox, oy = np.meshgrid(np.arange(bw), np.arange(bh))
            ox, oy = ox.ravel(), oy.ravel()
            batch = max(1, 262144 // len(ox))
            for start in range(0, len(group), batch):
                t = group[start:start + batch]
                x = lo[t, 0, None] + ox
                y = lo[t, 1, None] + oy
                ax, ay = tri[t, 0].T[:, :, None]
                bx2, by2 = tri[t, 1].T[:, :, None]
                cx, cy = tri[t, 2].T[:, :, None]
                den = (by2-cy)*(ax-cx) + (cx-bx2)*(ay-cy)
                safe = np.where(abs(den) < 1e-12, 1, den)
                l0 = ((by2-cy)*(x+.5-cx)+(cx-bx2)*(y+.5-cy))/safe
                l1 = ((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/safe
                l2 = 1-l0-l1
                valid_pixels = ((x < hi[t, 0, None]) & (y < hi[t, 1, None]) &
                                (abs(den) >= 1e-12) & (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6))
                row, col = np.nonzero(valid_pixels)
                if not len(row):
                    continue
                pixel = y[row, col]*width+x[row, col]
                weights = np.stack((l0[row,col],l1[row,col],l2[row,col]),axis=1)
                triangle = t[row]
                z = (weights[:,0]*depth[triangle,0] + weights[:,1]*depth[triangle,1]
                     + weights[:,2]*depth[triangle,2])
                if previous is not None:
                    keep = z > previous[pixel] + 1e-5
                    pixel, triangle, z, weights = pixel[keep], triangle[keep], z[keep], weights[keep]
                if len(pixel):
                    commit(pixel, triangle, z, weights)
    return ids.reshape(height, width), bary.reshape(height, width, 3), zbuf.reshape(height, width)


# ------------------------------------------------------------------ masks
# The same results as Pillow's MinFilter / MaxFilter / MedianFilter (edge pixels repeated), many times quicker.
def _filtered(image, size, step):
    import cv2
    from PIL import Image
    return Image.fromarray(step(cv2, np.asarray(image), size))


def min_filter(image, size):
    """uint8 grey image (PIL) -> PIL image: the smallest value in a size x size window."""
    return _filtered(image, size, lambda cv2, a, n: cv2.erode(a, np.ones((n, n), np.uint8), borderType=cv2.BORDER_REPLICATE))


def max_filter(image, size):
    return _filtered(image, size, lambda cv2, a, n: cv2.dilate(a, np.ones((n, n), np.uint8), borderType=cv2.BORDER_REPLICATE))


def median_filter(image, size):
    return _filtered(image, size, lambda cv2, a, n: cv2.medianBlur(a, n))


def connected_part(mask, point):
    """Boolean: the pixels of a uint8 mask that are joined (up, down, left, right) with the set pixel `point` (x, y)."""
    import cv2
    _, labels = cv2.connectedComponents((np.asarray(mask) > 0).astype(np.uint8), connectivity=4)
    return labels == labels[point[1], point[0]]
