"""Compare a face photo with the 3D head: both cut to the same square, the render fitted onto the photo
by eyes, nose, mouth and chin, plus the proportions that differ.  Only looks; no file is changed.

MediaPipe landmarks are searched in the photo and in the front render of the head; the render is warped by a
similarity transform (shift, turn, scale; no shear) so that the two faces lie on each other as well as they can.
"""
import os

import numpy as np
from PIL import Image, ImageOps

from . import landmarks

ANCHORS = (33, 263, 133, 362, 1, 152, 61, 291)          # eye corners, nose tip, chin, mouth corners
# name key -> (first, second) landmark; the size is shown relative to the brow-to-chin height
METRICS = (('width', (234, 454)), ('eyes', (133, 362)), ('nose', (129, 358)), ('mouth', (61, 291)), ('jaw', (172, 397)),
           ('cheek', (116, 345)), ('forehead', (54, 284)), ('chin', (176, 400)),
           ('chin_h', (17, 152)), ('forehead_h', (10, 9)),
           ('bridge', (122, 351)), ('third_mid', (168, 2)), ('third_low', (2, 152)),   # nose bone, face thirds
           ('half_r', (1, 234)), ('half_l', (1, 454)))                                  # symmetry: nose to each cheek edge
STRUCTURE = ('cheek', 'forehead', 'chin', 'chin_h', 'forehead_h', 'bridge')     # the bone structure: cheekbones, forehead, chin
HEIGHT = (9, 152)
MAX_PHOTO = 1024
BACKGROUND = (128, 128, 128)


class CompareError(RuntimeError):
    pass


def load_photo(path):
    """The photo as RGB, turned upright by its EXIF tag and shrunk to at most MAX_PHOTO px."""
    try:
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert('RGB')
    except (OSError, ValueError) as error:
        raise CompareError(str(error)) from error
    if max(image.size) > MAX_PHOTO:
        k = MAX_PHOTO / max(image.size)
        image = image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.LANCZOS)
    return image


def render_front(face_dir, size=768):
    """Textured front view of the head (hair included) as RGB, on a grey background."""
    from .head import Head
    from .raster import rasterize_view
    head = Head(str(face_dir))
    return Image.fromarray(head.render(size, hair_layers=4, rasterizer=rasterize_view)['image']).convert('RGB')


def crop_square(image, L, margin=0.45):
    """Square crop round the face oval (margin = share of the face size added on every side).
    Returns (cropped image, landmarks in the crop, crop box)."""
    xs, ys = L[:, 0], L[:, 1]
    size = max(xs.max() - xs.min(), ys.max() - ys.min()) * (1 + 2 * margin)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    box = (int(round(cx - size / 2)), int(round(cy - size / 2)), int(round(cx + size / 2)), int(round(cy + size / 2)))
    out = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), BACKGROUND)   # grey where the crop leaves the picture
    out.paste(image, (-box[0], -box[1]))
    shifted = L.copy()
    shifted[:, 0] -= box[0]
    shifted[:, 1] -= box[1]
    return out, shifted, box


def fit_matrix(src, dst):
    """2x3 similarity matrix taking the render landmarks src onto the photo landmarks dst (anchor points only)."""
    import cv2
    a = np.asarray([src[i, :2] for i in ANCHORS], np.float32)
    b = np.asarray([dst[i, :2] for i in ANCHORS], np.float32)
    matrix, _ = cv2.estimateAffinePartial2D(a, b, method=cv2.LMEDS)
    if matrix is None:
        raise CompareError('fit')
    return matrix


def warp_render(render, matrix, size):
    """The render warped by matrix into a size x size picture; returns (RGB array, mask 0..1 where the head is)."""
    import cv2
    rgb = np.asarray(render, np.uint8)
    solid = (np.abs(rgb.astype(np.int16) - np.array(BACKGROUND)).max(-1) > 2).astype(np.uint8) * 255
    warped = cv2.warpAffine(rgb, matrix, (size, size), flags=cv2.INTER_LINEAR, borderValue=BACKGROUND)
    mask = cv2.warpAffine(solid, matrix, (size, size), flags=cv2.INTER_LINEAR, borderValue=0)
    mask = cv2.GaussianBlur(mask, (0, 0), 1.2).astype(np.float32) / 255.0
    return warped, mask


def blend(photo, warped, mask, mix):
    """mix 0 = only the photo, 1 = only the head render (over the photo), in between a cross-fade."""
    p = np.asarray(photo, np.float32)
    w = np.asarray(warped, np.float32)
    k = (float(np.clip(mix, 0, 1)) * mask)[..., None]
    return Image.fromarray(np.clip(p * (1 - k) + w * k, 0, 255).astype(np.uint8))


def proportions(L):
    """{metric: width relative to the brow-to-chin height} for one landmark set."""
    height = float(np.hypot(*(L[HEIGHT[0], :2] - L[HEIGHT[1], :2])))
    return {name: float(np.hypot(*(L[a, :2] - L[b, :2]))) / height for name, (a, b) in METRICS}


def photo_of(face_dir):
    """The photo a face was made from (the 'photo' entry of <id>_info.json next to the face folder), or None."""
    import json
    from pathlib import Path
    face_dir = Path(face_dir)
    try:
        info = json.loads((face_dir.parent / (face_dir.name + '_info.json')).read_text(encoding='utf-8'))
        path = Path(str(info.get('photo') or ''))
    except (OSError, ValueError):
        return None
    return path if path.is_file() else None


def photo_skin(photo_path):
    """Skin colour (RGB) measured in a photo, or None."""
    from . import hairmatch
    try:
        skin = hairmatch.photo_features(np.asarray(load_photo(photo_path)))['skin']
    except Exception:  # noqa: BLE001 (no face, unreadable photo, missing model)
        return None
    return None if skin is None else tuple(float(c) for c in skin)


def differences(L_photo, L_render):
    """{metric: percent the 3D head is wider (+) or narrower (-) than the photo, relative to the face height}."""
    p, r = proportions(L_photo), proportions(L_render)
    return {name: 100.0 * (r[name] / p[name] - 1.0) for name in p}


GOOD, WEAK = 5.0, 9.0     # fit value (percent of the face height): up to GOOD fits well, above WEAK does not fit
SKIN_WEIGHT = 0.25        # a candidate head's skin-tone distance counts this much next to the shape misfit


def measure(L_photo, L_render):
    """How well a head lies on the photo after the similarity fit, both landmark sets in the same picture.
    -> (diff, fit): diff as in differences(); fit = root mean square of the proportion differences and the
    distances of the anchor points that remain after fitting (percent of the face height)."""
    matrix = fit_matrix(L_render, L_photo)
    fitted = _transform(L_render, matrix)
    height = float(np.hypot(*(L_photo[HEIGHT[0], :2] - L_photo[HEIGHT[1], :2]))) or 1.0
    left = [100.0 * float(np.hypot(*(fitted[i, :2] - L_photo[i, :2]))) / height for i in ANCHORS]
    diff = differences(L_photo, fitted)
    values = list(diff.values()) + left
    return diff, float(np.sqrt(np.mean(np.square(values))))


def structure_fit(diff):
    """Root mean square of the bone-structure differences alone (cheekbones, forehead, chin), percent; shown apart
    from the skin tone so that a head can be right in one and wrong in the other."""
    return float(np.sqrt(np.mean([diff[name] ** 2 for name in STRUCTURE])))


def verdict(fit):
    """'good', 'medium' or 'weak' for a fit value."""
    return 'good' if fit <= GOOD else 'medium' if fit <= WEAK else 'weak'


def compare(face_dir, photo_path, size=512):
    """-> dict(photo=PIL, warped=array, mask=array, yaw=photo head turn in degrees, diff={metric: percent},
    fit=fit value, see measure())."""
    photo = load_photo(photo_path)
    L_photo = landmarks.detect_any(np.asarray(photo))
    if L_photo is None:
        raise CompareError('photo')
    render = render_front(face_dir)
    L_render = landmarks.detect(np.asarray(render))
    if L_render is None:
        raise CompareError('render')
    cut, L_cut, _box = crop_square(photo, L_photo)
    scale = size / cut.width
    cut = cut.resize((size, size), Image.LANCZOS)
    L_cut = L_cut * scale
    warped, mask = warp_render(render, fit_matrix(L_render, L_cut), size)
    diff, fit = measure(L_cut, L_render)
    return dict(photo=cut, warped=warped, mask=mask, yaw=landmarks.yaw_degrees(L_photo), diff=diff, fit=fit,
                structure=structure_fit(diff))


def rank_heads(photo_path, candidates, progress=None):
    """Which of the candidate heads lies best on the photo?  candidates: [(skin-tone distance, folder)].
    -> [(score, folder, fit, diff)] best first; score = fit + SKIN_WEIGHT * skin distance.  Heads that cannot be
    rendered or measured are left out.  Only looks; nothing is written."""
    photo = load_photo(photo_path)
    L_photo = landmarks.detect_any(np.asarray(photo))
    if L_photo is None:
        raise CompareError('photo')
    out = []
    for i, (skin_distance, folder) in enumerate(candidates, 1):
        try:
            L_render = landmarks.detect(np.asarray(render_front(folder, 384)))
            if L_render is None:
                continue
            diff, fit = measure(L_photo, L_render)
        except Exception:  # noqa: BLE001 (one unreadable head must not stop the search)
            continue
        out.append((fit + SKIN_WEIGHT * float(skin_distance), str(folder), fit, diff))
        if progress:
            progress(i, len(candidates))
    return sorted(out, key=lambda row: row[0])


def skin_distance(photo_skin, folder):
    """Skin-tone distance of a face folder's skin texture to the photo's skin colour, in the unit of
    hairmatch.suggest_base (hue and saturation count more than brightness)."""
    from pesfmt.ftex import Ftex
    from . import hairmatch
    tex = np.asarray(Ftex.read(os.path.join(folder, 'sourceimages', '#windx11', 'face_bsm_alp.ftex')).image().convert('RGBA'))
    colour = hairmatch.texture_skin_colour(tex, hairmatch.reference_uvs(str(folder)))
    diff = hairmatch.lab(np.asarray(colour, np.float64)) - hairmatch.lab(np.asarray(photo_skin, np.float64))
    return float(np.sqrt((0.5 * diff[0]) ** 2 + diff[1] ** 2 + diff[2] ** 2))


def candidate_heads(photo_path, n=12, exclude=(), folder=None):
    """Base heads for the photo by skin tone, from the hair index: [(skin distance, folder)].
    Without a usable index the face folders next to `folder` are measured by the skin texture itself and the n
    closest in tone are taken (a head of another skin tone would show grey patches once recoloured)."""
    import json
    from pathlib import Path
    from . import hairmatch
    index = {}
    try:
        with open(hairmatch.INDEX, encoding='utf-8') as handle:
            index = json.load(handle)
    except (OSError, ValueError):
        pass
    found, features = [], None
    if index.get('heads') or folder is not None:
        features = hairmatch.photo_features(np.asarray(load_photo(photo_path)))
    if index.get('heads'):
        found = hairmatch.suggest_base(features, index, n=n, exclude=exclude) if features else []
    if not found and folder is not None:
        skip = {os.path.normcase(os.path.abspath(e)) for e in exclude}
        siblings = [d for d in sorted(Path(folder).iterdir())
                    if (d / '#Win' / 'face.fpk').is_file() and os.path.normcase(os.path.abspath(d)) not in skip]
        skin = features.get('skin') if features else None
        if skin is None:
            found = [(0.0, str(d)) for d in siblings[:n]]
        else:
            measured = []
            for d in siblings:
                try:
                    measured.append((skin_distance(skin, d), str(d)))
                except Exception:  # noqa: BLE001 (a folder without a readable skin texture is no base head)
                    continue
            found = sorted(measured)[:n]
    if not found:
        raise CompareError('index')
    return found


CHANGE_STEP = 12          # a pixel counts as changed when one colour channel differs by more than this


def compare_change(before_dir, after_dir, size=512):
    """Two faces (the same player before and after a change) rendered from the same front view.
    -> dict(before=PIL, after=PIL, mask=array of ones, changed=share of the head area that differs visibly, 0..1).
    No fitting is done: the same camera shows exactly what the change did, shape included."""
    before = render_front(before_dir, size)
    after = render_front(after_dir, size)
    a = np.asarray(before, np.int16)
    b = np.asarray(after, np.int16)
    grey = np.array(BACKGROUND, np.int16)
    solid = (np.abs(a - grey).max(-1) > 2) | (np.abs(b - grey).max(-1) > 2)
    differs = (np.abs(a - b).max(-1) > CHANGE_STEP) & solid
    changed = float(differs.sum()) / max(1, int(solid.sum()))
    return dict(kind='change', before=before, after=after, mask=np.ones(a.shape[:2], np.float32), changed=changed)


def _transform(L, matrix):
    out = L.copy()
    out[:, :2] = L[:, :2] @ matrix[:, :2].T + matrix[:, 2]
    return out
