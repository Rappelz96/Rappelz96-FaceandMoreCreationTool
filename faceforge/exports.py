"""Extra written with every face (switch in the window): a 2D miniface
(DDS, DXT5 with alpha).

Miniface: the person is cut out with MediaPipe's selfie_multiclass segmenter
(Apache-2.0, already used for the hair), head and shoulders are centred on a
square around the face landmarks, the edge of the cut-out is softened and the
picture is stored as <out>/minifaces/player_<id>.dds, 256x256 DXT5.

"""
import os

import numpy as np
from PIL import Image, ImageFilter

from pesfmt.ftex import DXT5, _dds_header, encode_dxt

MINI_SIZE = 256


def cutout(photo):
    """Alpha mask (uint8, photo size) of the person; the slow part, so callers can keep it."""
    from .hairmatch import _segment
    photo = np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8)
    ph, pw = photo.shape[:2]
    lab = _segment(photo)
    if lab.shape != (ph, pw):
        lab = np.asarray(Image.fromarray(lab.astype(np.uint8)).resize((pw, ph), Image.NEAREST))
    return (lab > 0).astype(np.uint8) * 255


def keep_person(alpha, point, gap=6):
    """Keep only the connected part of the mask that contains `point` (x, y); stray blobs are removed.
    Parts separated by at most `gap` pixels count as connected (hair strands, ears)."""
    from PIL import ImageDraw
    alpha = np.asarray(alpha)
    h, w = alpha.shape
    mask = Image.fromarray(((alpha > 0) * 255).astype(np.uint8))
    if gap:
        mask = mask.filter(ImageFilter.MaxFilter(2 * gap + 1))
    x, y = min(max(int(round(point[0])), 0), w - 1), min(max(int(round(point[1])), 0), h - 1)
    if mask.getpixel((x, y)) == 0:
        return alpha                              # the face point is not on the mask: change nothing
    ImageDraw.floodfill(mask, (x, y), 128)        # the connected part around the point
    return np.where(np.asarray(mask) == 128, alpha, 0).astype(np.uint8)


def clean_edges(photo, alpha, erode=1, band=4):
    """Remove the background halo at the cut-out edge: shrink the mask by `erode` pixels and give the remaining
    edge band (`band` pixels) the colour of the nearest inner pixels instead of the mixed edge colour."""
    photo = np.asarray(photo)[..., :3].astype(np.float32)
    mask = Image.fromarray(((np.asarray(alpha) > 0) * 255).astype(np.uint8))
    if erode:
        mask = mask.filter(ImageFilter.MinFilter(2 * erode + 1))
    inner = np.asarray(mask.filter(ImageFilter.MinFilter(2 * band + 1)), np.float32) / 255.0
    outer = np.asarray(mask) > 0
    radius = band * 1.5
    weight = np.asarray(Image.fromarray((inner * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255.0
    channels = [np.asarray(Image.fromarray(np.clip(photo[..., c] * inner, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), np.float32) for c in range(3)]
    fill = np.dstack([c / np.maximum(weight, 1e-3) for c in channels])
    edge = (outer & (inner < 0.5) & (weight > 0.25))[..., None]
    out = np.where(edge, np.clip(fill, 0, 255), photo).astype(np.uint8)
    return out, (np.asarray(mask) > 0).astype(np.uint8) * np.asarray(alpha)


def miniface(photo, L, size=MINI_SIZE, alpha=None, zoom=1.0, dx=0.0, dy=0.0):
    """RGBA miniface (PIL) from an RGB uint8 photo and its landmarks L.

    zoom > 1 shows less around the head, dx/dy move the frame (in shares of the frame size)."""
    photo = np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8)
    if alpha is None:
        alpha = cutout(photo)
    alpha = keep_person(alpha, L[1, :2])
    photo, alpha = clean_edges(photo, alpha)
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    side = 2.4 * fh / zoom                       # head and shoulders
    cx = float(L[1, 0]) + dx * side
    top = float(L[10, 1]) - 0.75 * fh / zoom + dy * side   # room for the hair
    box = (int(round(cx - side / 2)), int(round(top)), int(round(cx + side / 2)), int(round(top + side)))
    rgba = Image.fromarray(np.dstack([photo, alpha]), 'RGBA')
    # outside the photo stays transparent
    canvas = Image.new('RGBA', (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
    canvas.paste(rgba, (-box[0], -box[1]))
    im = canvas.resize((size, size), Image.LANCZOS)
    a = im.getchannel('A').filter(ImageFilter.GaussianBlur(0.8))
    a = Image.fromarray(np.where(np.asarray(a) < 12, 0, np.asarray(a)).astype(np.uint8))
    # no coloured fringe: fully transparent pixels get black colour
    arr = np.asarray(im).copy()
    arr[..., 3] = np.asarray(a)
    arr[arr[..., 3] == 0, :3] = 0
    return Image.fromarray(arr, 'RGBA')


def dds_bytes(im):
    return _dds_header(encode_dxt(im, DXT5), im.width, im.height, DXT5)


def write_miniface(photo, L, out_root, pid):
    d = os.path.join(out_root, 'minifaces')
    os.makedirs(d, exist_ok=True)
    im = miniface(photo, L)
    path = os.path.join(d, 'player_%s.dds' % pid)
    with open(path, 'wb') as f:
        f.write(dds_bytes(im))
    return path
