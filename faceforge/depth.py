"""Face relief from a single photo with Depth Anything V2 Small (Apache-2.0,
ONNX export from onnx-community/depth-anything-v2-small).

MediaPipe's landmark depth comes from a learned face mesh and is close to an
average face; it says little about how far this person's nose, brows or chin
stand out.  Depth Anything estimates relative depth (larger = nearer) for every
pixel.  The face is cut out with some margin, the model runs at about 518
pixels, and its values at the landmarks are brought to MediaPipe's depth
scale with a straight-line fit (it only gives depth up to scale and offset).
The result is mixed with MediaPipe's depth for the head shape.

Without the model file (models/depth_anything_v2_small.onnx) or onnxruntime
everything works as before.
"""
import hashlib
import os

import numpy as np
from PIL import Image

MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models',
                     'depth_anything_v2_small.onnx')
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
_session = None
_cache = {}


def available():
    if not os.path.exists(MODEL):
        return False
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return True


def _get():
    global _session
    if _session is None:
        from .performance import onnx_session
        _session = onnx_session(MODEL)
    return _session


def depth_map(rgb, size=518):
    """Relative depth (H, W) float32 for an RGB uint8 picture, larger = nearer."""
    h, w = rgb.shape[:2]
    k = size / max(h, w)
    nw, nh = max(14, int(round(w * k / 14)) * 14), max(14, int(round(h * k / 14)) * 14)
    x = np.asarray(Image.fromarray(rgb).resize((nw, nh), Image.BICUBIC), np.float32) / 255.0
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    session = _get()
    try:
        d = session.run(None, {'pixel_values': x})[0][0]
    except Exception:
        if not any(provider != 'CPUExecutionProvider' for provider in session.get_providers()):
            raise
        from .performance import onnx_session
        global _session
        _session = onnx_session(MODEL, {'mode': 'cpu'})
        d = _session.run(None, {'pixel_values': x})[0][0]
    return np.asarray(Image.fromarray(d.astype(np.float32)).resize((w, h), Image.BILINEAR), np.float32)


def landmark_depth(rgb, L):
    """Depth Anything's depth at the landmarks L (n, 3), in MediaPipe's units
    and sign (Q z = -L z: larger = nearer).  Returns (z (n,), fit quality r)
    or (None, 0) when the model is missing or the fit is poor."""
    if not available():
        return None, 0.0
    rgb = np.ascontiguousarray(np.asarray(rgb)[..., :3], np.uint8)
    key = hashlib.sha1(rgb[::7, ::7].tobytes()).hexdigest() + str(rgb.shape)
    if key not in _cache:
        x0, y0 = L[:, 0].min(), L[:, 1].min()
        x1, y1 = L[:, 0].max(), L[:, 1].max()
        m = 0.35 * max(x1 - x0, y1 - y0)
        h, w = rgb.shape[:2]
        a0, a1 = int(max(0, y0 - m)), int(min(h, y1 + m))
        b0, b1 = int(max(0, x0 - m)), int(min(w, x1 + m))
        _cache.clear()
        _cache[key] = (depth_map(rgb[a0:a1, b0:b1]), a0, b0)
    D, a0, b0 = _cache[key]
    xs = np.clip(L[:, 0] - b0, 0, D.shape[1] - 1).astype(int)
    ys = np.clip(L[:, 1] - a0, 0, D.shape[0] - 1).astype(int)
    d = D[ys, xs].astype(np.float64)
    q = -L[:, 2]
    # robust straight line q = a d + b
    use = np.ones(len(d), bool)
    for _ in range(3):
        A = np.stack([d[use], np.ones(use.sum())], 1)
        a, b = np.linalg.lstsq(A, q[use], rcond=None)[0]
        res = q - (a * d + b)
        s = np.median(np.abs(res[use])) * 1.4826 + 1e-9
        use = np.abs(res) < 3 * s
    r = float(np.corrcoef(d[use], q[use])[0, 1]) if use.sum() > 10 else 0.0
    if not (a > 0 and r > 0.6):
        return None, r
    return a * d + b, r
