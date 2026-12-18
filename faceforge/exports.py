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


def miniface(photo, L, size=MINI_SIZE):
    """RGBA miniface (PIL) from an RGB uint8 photo and its landmarks L."""
    from .hairmatch import _segment
    photo = np.ascontiguousarray(np.asarray(photo)[..., :3], np.uint8)
    ph, pw = photo.shape[:2]
    lab = _segment(photo)
    if lab.shape != (ph, pw):
        lab = np.asarray(Image.fromarray(lab.astype(np.uint8)).resize((pw, ph), Image.NEAREST))
    alpha = (lab > 0).astype(np.uint8) * 255
    fh = float(np.linalg.norm(L[10, :2] - L[152, :2]))
    cx = float(L[1, 0])
    top = float(L[10, 1]) - 0.75 * fh            # room for the hair
    side = 2.4 * fh                              # head and shoulders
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


def write_miniface(photo, L, out_root, pid):
    d = os.path.join(out_root, 'minifaces')
    os.makedirs(d, exist_ok=True)
    im = miniface(photo, L)
    path = os.path.join(d, 'player_%s.dds' % pid)
    with open(path, 'wb') as f:
        f.write(_dds_header(encode_dxt(im, DXT5), im.width, im.height, DXT5))
    return path
