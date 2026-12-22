"""Hairstyle similarity with DINOv2-small (Apache-2.0, ONNX int8): a photo's hair region against rendered donor heads.

The model file is not part of the program; it is looked for in cache/models, models/ and the FACEFORGE_DINO path.
Everything runs on the CPU through onnxruntime.  Colour is dropped before embedding (grey), because the hair colour
is handled separately by the recolouring; shape and texture decide here."""
import os

import numpy as np
from PIL import Image

NAME = 'dinov2_small_q.onnx'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
BROW = (105, 334)
SIDES = (234, 454)
_session = None


def model_path():
    for folder in (os.environ.get('FACEFORGE_DINO', ''), os.path.join(ROOT, 'cache', 'models'),
                   os.path.join(ROOT, 'models')):
        path = os.path.join(folder, NAME) if folder and os.path.isdir(folder) else folder
        if path and os.path.isfile(path):
            return path
    return None


def available():
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return model_path() is not None


def _get():
    global _session
    if _session is None:
        import onnxruntime as ort
        _session = ort.InferenceSession(model_path(), providers=['CPUExecutionProvider'])
    return _session


def hair_crop(rgb, landmarks, size=224):
    """The hair zone of a front view: from well above the brows to just below them, a little wider than the face."""
    L = np.asarray(landmarks)[:, :2]
    width = float(np.linalg.norm(L[SIDES[0]] - L[SIDES[1]]))
    cx = float((L[SIDES[0], 0] + L[SIDES[1], 0]) / 2)
    brow = float(L[list(BROW), 1].mean())
    box = (cx - 0.75 * width, brow - 1.45 * width, cx + 0.75 * width, brow + 0.05 * width)
    image = Image.fromarray(np.asarray(rgb, np.uint8)).convert('L').convert('RGB')
    return image.crop(tuple(int(round(v)) for v in box)).resize((size, size), Image.BICUBIC)


def embed(image):
    """Unit vector (768): CLS token and mean patch token of the grey image."""
    x = (np.asarray(image.convert('RGB').resize((224, 224)), np.float32) / 255.0 - MEAN) / STD
    out = _get().run(None, {'pixel_values': x.transpose(2, 0, 1)[None]})[0][0]
    v = np.concatenate([out[0], out[1:].mean(0)]).astype(np.float64)
    return v / (np.linalg.norm(v) + 1e-12)


def rank(photo_vector, vectors):
    """Cosine similarities (higher = more alike) of vectors (n, d) to the photo's vector."""
    return np.asarray(vectors) @ np.asarray(photo_vector)


INDEX = os.path.join(ROOT, 'cache', 'hair_embeddings.npz')


def build_index(folders, path=INDEX, progress=lambda *_: None, cancelled=lambda: False, render=None, detect=None):
    """Embed the hair zone of every donor head (rendered from the front) and save paths + vectors (resumable:
    heads already in the file are skipped).  render(folder) -> RGB array, detect(rgb) -> landmarks are injectable."""
    if render is None:
        from .head import Head
        from .raster import rasterize_view

        def render(folder):
            return Head(folder).render(384, hair_layers=4, rasterizer=rasterize_view)['image']
    if detect is None:
        from . import landmarks
        detect = lambda rgb: landmarks.detect(np.ascontiguousarray(rgb))      # noqa: E731
    known = load_index(path) or {}
    todo = [f for f in folders if f not in known]
    for number, folder in enumerate(todo, 1):
        if cancelled():
            break
        try:
            image = render(folder)
            marks = detect(image)
            known[folder] = embed(hair_crop(image, marks)).astype(np.float32) if marks is not None else None
        except Exception:
            known[folder] = None
        progress(number, len(todo))
        if number % 500 == 0:
            save_index(known, path)
    save_index(known, path)
    return known


def save_index(known, path=INDEX):
    keys = [k for k, v in known.items() if v is not None]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, keys=np.array(keys), vectors=np.stack([known[k] for k in keys]) if keys else np.zeros((0, 768), np.float32),
                        failed=np.array([k for k, v in known.items() if v is None]))


def load_index(path=INDEX):
    if not os.path.isfile(path):
        return None
    with np.load(path, allow_pickle=False) as data:
        known = {str(k): v for k, v in zip(data['keys'], data['vectors'])}
        known.update({str(k): None for k in data['failed']})
    return known


def rerank(candidates, photo_vector, known, weight=1.0):
    """candidates: [(distance, folder, features)].  Subtract weight * similarity from each distance (heads without a
    vector keep their distance), return the list sorted again."""
    out = []
    for distance, folder, features in candidates:
        vector = known.get(folder)
        similarity = float(np.dot(photo_vector, vector)) if vector is not None else 0.0
        out.append((distance - weight * similarity, folder, features))
    out.sort(key=lambda t: t[0])
    return out
