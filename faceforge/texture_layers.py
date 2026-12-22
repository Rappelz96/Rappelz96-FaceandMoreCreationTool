"""Non-destructive PNG layers (tattoos, scars, freckles) on top of a face texture.

The layers are composited onto the texture's RGB only; the texture's own alpha channel is kept exactly as it is,
because what that channel means (mask, specular, ...) differs per texture and is not interpreted here.
The result is written through Texture Studio's import into a copy of the face, never into the original."""
import json
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from . import texture_studio

BLENDS = ('normal', 'multiply')


@dataclass
class Layer:
    path: str
    x: float = 0.5          # centre as a fraction of the texture width / height
    y: float = 0.5
    scale: float = 1.0      # 1.0 = the PNG's own pixel size relative to a 1024 px wide texture
    rotation: float = 0.0   # degrees, counter-clockwise
    opacity: float = 1.0
    blend: str = 'normal'
    enabled: bool = True


def load_png(path):
    with Image.open(path) as image:
        return image.convert('RGBA')


def place(layer_image, layer, size):
    """The layer scaled/rotated for a texture of `size` and its top-left paste position."""
    width, height = size
    factor = layer.scale * width / 1024.0
    w = max(1, int(round(layer_image.width * factor)))
    h = max(1, int(round(layer_image.height * factor)))
    moved = layer_image.resize((w, h), Image.LANCZOS)
    if layer.rotation % 360:
        moved = moved.rotate(layer.rotation, expand=True, resample=Image.BICUBIC)
    return moved, (int(round(layer.x * width - moved.width / 2)), int(round(layer.y * height - moved.height / 2)))


def render(base, layers, images):
    """Composite the enabled layers onto `base` (RGBA PIL image). `images` maps layer path -> RGBA PIL image."""
    if any(l.blend not in BLENDS for l in layers):
        raise ValueError('unknown blend mode')
    result = np.asarray(base.convert('RGBA'), dtype=np.float32).copy()
    alpha = result[..., 3].copy()
    rgb = result[..., :3]
    for layer in layers:
        if not layer.enabled or layer.opacity <= 0:
            continue
        moved, (left, top) = place(images[layer.path], layer, base.size)
        piece = np.asarray(moved, dtype=np.float32)
        x0, y0 = max(left, 0), max(top, 0)
        x1, y1 = min(left + moved.width, base.width), min(top + moved.height, base.height)
        if x1 <= x0 or y1 <= y0:
            continue
        part = piece[y0 - top:y1 - top, x0 - left:x1 - left]
        weight = (part[..., 3:4] / 255.0) * min(max(layer.opacity, 0.0), 1.0)
        source = part[..., :3]
        target = rgb[y0:y1, x0:x1]
        if layer.blend == 'multiply':
            source = target * source / 255.0
        rgb[y0:y1, x0:x1] = target * (1 - weight) + source * weight
    out = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def save_layers(layers, path):
    Path(path).write_text(json.dumps([asdict(l) for l in layers], indent=1), encoding='utf-8')


def load_layers(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return [Layer(**{k: v for k, v in item.items() if k in Layer.__dataclass_fields__}) for item in data]


def apply_to_copy(face_dir, stem, layers, destination):
    """Composite the layers onto texture `stem` and write the result into a copy of the face at `destination`."""
    from pesfmt.ftex import Ftex
    source = texture_studio.texture_dir(face_dir) / (stem + '.ftex')
    base = Ftex.read(source).image().convert('RGBA')
    images = {l.path: load_png(l.path) for l in layers}
    result = render(base, layers, images)
    with tempfile.TemporaryDirectory(prefix='faceforge-layers-') as scratch:
        png = Path(scratch) / 'composite.png'
        result.save(png)
        return texture_studio.import_png(face_dir, stem, png, destination)
