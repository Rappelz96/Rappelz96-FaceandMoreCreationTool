"""Face landmarks with MediaPipe Face Landmarker (Apache-2.0).
The model file models/face_landmarker.task comes from Google's MediaPipe
model storage (also Apache-2.0)."""
import os

import numpy as np

from . import photo_points

MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models', 'face_landmarker.task')

# landmark index groups of the MediaPipe face mesh (topology constants)
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400,
             377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
LIPS_INNER = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]
LEFT_EYE = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
RIGHT_EYE = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
IRIS = list(range(468, 478))

_landmarker = None
_loose = None


def _get():
    global _landmarker
    if _landmarker is None:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions
        if not os.path.exists(MODEL):
            raise FileNotFoundError('MediaPipe model missing: ' + MODEL)
        opts = FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL), num_faces=1)
        _landmarker = (mp, FaceLandmarker.create_from_options(opts))
    return _landmarker


def detect(rgb):
    """rgb: uint8 (H, W, 3).  Returns (478, 3) float: x, y in pixels and z in
    pixel units (MediaPipe's relative depth times the image width, smaller =
    nearer the camera), or None when no face is found."""
    mp, lm = _get()
    rgb = np.ascontiguousarray(rgb[..., :3], np.uint8)
    res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.face_landmarks:
        return None
    h, w = rgb.shape[:2]
    points = np.array([[p.x * w, p.y * h, p.z * w] for p in res.face_landmarks[0]], np.float64)
    return photo_points.apply(points, w, h)        # eyes and mouth corrected by hand, if registered


def _get_loose():
    """A second landmarker that accepts weaker face detections (side views)."""
    global _loose
    if _loose is None:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions
        from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions
        opts = FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL), num_faces=1,
                                     min_face_detection_confidence=0.15, min_face_presence_confidence=0.15)
        _loose = (mp, FaceLandmarker.create_from_options(opts))
    return _loose


def _run(get, rgb):
    mp, lm = get()
    rgb = np.ascontiguousarray(rgb[..., :3], np.uint8)
    res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.face_landmarks:
        return None
    h, w = rgb.shape[:2]
    return np.array([[p.x * w, p.y * h, p.z * w] for p in res.face_landmarks[0]], np.float64)


def detect_any(rgb):
    """Like detect, but also finds faces seen from the side or small in the
    picture: if the whole picture fails, the head (face and hair from the
    segmenter) is cut out with some margin and tried at a few sizes, also with
    the looser detector.  Landmarks are in the original picture's pixels."""
    rgb = np.ascontiguousarray(np.asarray(rgb)[..., :3], np.uint8)
    L = detect(rgb)
    if L is not None:
        return L
    from PIL import Image
    from .hairmatch import _segment, HAIR_CLASS, FACE_CLASS
    seg = _segment(rgb)
    ys, xs = np.nonzero((seg == FACE_CLASS) | (seg == HAIR_CLASS))
    if len(ys) < 200:
        return None
    # the biggest head: rows/cols around the median of the face pixels
    fy, fx = np.nonzero(seg == FACE_CLASS)
    cy, cx = (np.median(fy), np.median(fx)) if len(fy) else (np.median(ys), np.median(xs))
    near = (np.abs(ys - cy) < 0.5 * rgb.shape[0]) & (np.abs(xs - cx) < 0.5 * rgb.shape[1])
    y0, y1, x0, x1 = ys[near].min(), ys[near].max(), xs[near].min(), xs[near].max()
    size = max(y1 - y0, x1 - x0)
    h, w = rgb.shape[:2]
    for get in (_get, _get_loose):
        for pad in (0.3, 0.6, 1.0):
            a0, a1 = int(max(0, y0 - pad * size)), int(min(h, y1 + pad * size))
            b0, b1 = int(max(0, x0 - pad * size)), int(min(w, x1 + pad * size))
            crop = rgb[a0:a1, b0:b1]
            for px in (256, 384, 512):
                k = px / max(crop.shape[:2])
                small = np.asarray(Image.fromarray(crop).resize((max(1, int(crop.shape[1] * k)),
                                                                 max(1, int(crop.shape[0] * k))), Image.LANCZOS))
                L = _run(get, small)
                if L is not None:
                    L = L / k
                    L[:, 0] += b0
                    L[:, 1] += a0
                    return L
    return None


def yaw_degrees(L):
    """Head turn from MediaPipe's depth of the two face sides: 0 = front,
    negative = turned to the picture's left."""
    return float(np.degrees(np.arctan2(L[454, 2] - L[234, 2], L[454, 0] - L[234, 0])))
