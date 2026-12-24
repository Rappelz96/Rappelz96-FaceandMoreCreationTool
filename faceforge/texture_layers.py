"""Non-destructive PNG layers (tattoos, scars, freckles) on top of a face texture.

The layers are composited onto the texture's RGB only; the texture's own alpha channel is kept exactly as it is,
because what that channel means (mask, specular, ...) differs per texture and is not interpreted here.
The result is written through Texture Studio's import into a copy of the face, never into the original."""
import json
import os
import tempfile
import dataclasses
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from . import texture_studio

BLENDS = ('normal', 'multiply')
DATA = Path(__file__).resolve().parent.parent / 'Data'        # updates leave this folder alone
MEMORY = DATA / 'layer-memory.json'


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
    flip: bool = False      # mirrored left-right before rotating


FONTS = ('georgiab.ttf', 'timesbd.ttf', 'arialbd.ttf', 'DejaVuSerif-Bold.ttf', 'DejaVuSans-Bold.ttf')


def text_png(text, folder, colour=(25, 25, 30), height=160):
    """A script tattoo: the text as a transparent PNG (cached by content) and its path; None for empty text."""
    import hashlib
    from PIL import ImageDraw, ImageFont
    text = ' '.join(str(text).split())[:40]
    if not text:
        return None
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (hashlib.sha256(repr((text, tuple(colour), height)).encode('utf-8')).hexdigest()[:16] + '.png')
    if target.is_file():
        return str(target)
    font = None
    for name in FONTS:
        try:
            font = ImageFont.truetype(name, height)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default(height)
    left, top, right, bottom = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), text, font=font)
    image = Image.new('RGBA', (right - left + 16, bottom - top + 16), (0, 0, 0, 0))
    ImageDraw.Draw(image).text((8 - left, 8 - top), text, font=font, fill=tuple(colour) + (255,))
    image.save(target)
    return str(target)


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
    if layer.flip:
        moved = moved.transpose(Image.FLIP_LEFT_RIGHT)
    if layer.rotation % 360:
        moved = moved.rotate(layer.rotation, expand=True, resample=Image.BICUBIC)
    return moved, (int(round(layer.x * width - moved.width / 2)), int(round(layer.y * height - moved.height / 2)))


GRID_CHOICES = (4, 8, 16)


def guide_lines(size, divisions=8):
    """Preview-only helper lines for a texture of `size`: (vertical x positions, horizontal y positions) in pixels.
    The centre line (x = width / 2) is always included; it is the usual mirror axis of a face texture."""
    width, height = size
    divisions = max(1, int(divisions))
    xs = sorted({round(width * i / divisions) for i in range(divisions + 1)} | {round(width / 2)})
    ys = sorted({round(height * i / divisions) for i in range(divisions + 1)})
    return xs, ys


def snap(value, divisions=8, enabled=True, tolerance=0.012):
    """Pull a 0..1 position onto the nearest grid line when it is within `tolerance`; otherwise unchanged."""
    if not enabled:
        return value
    nearest = round(value * divisions) / divisions
    return nearest if abs(value - nearest) <= tolerance else value


def outline(layer_image, layer, size):
    """The four corners (pixels in texture space, clockwise from top-left) of the placed layer, including scale and
    rotation, independent of how transparent the PNG is."""
    import math
    width, height = size
    factor = layer.scale * width / 1024.0
    half_w, half_h = layer_image.width * factor / 2, layer_image.height * factor / 2
    angle = math.radians(layer.rotation)
    cos, sin = math.cos(angle), math.sin(angle)
    cx, cy = layer.x * width, layer.y * height
    # texture y points down; the rotation is counter-clockwise on screen (same as PIL's rotate)
    return [(cx + dx * cos + dy * sin, cy - dx * sin + dy * cos)
            for dx, dy in ((-half_w, -half_h), (half_w, -half_h), (half_w, half_h), (-half_w, half_h))]


def mirrored(layer):
    """A copy of the layer on the opposite side of the centre axis (x -> 1 - x, rotation reversed, image flipped)."""
    from dataclasses import replace
    return replace(layer, flip=not layer.flip, x=1.0 - layer.x, rotation=(-layer.rotation) % 360 if layer.rotation % 360 else 0.0)


def render(base, layers, images, alpha_follows=False):
    """Composite the enabled layers onto `base` (RGBA PIL image). `images` maps layer path -> RGBA PIL image.
    alpha_follows: the texture's own transparency is raised where a layer is drawn (for textures whose alpha is
    zero under the skin); off by default, so the alpha channel stays as it was."""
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
        if alpha_follows:
            alpha[y0:y1, x0:x1] = np.maximum(alpha[y0:y1, x0:x1], weight[..., 0] * 255.0)
    out = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def save_layers(layers, path):
    Path(path).write_text(json.dumps([asdict(l) for l in layers], indent=1), encoding='utf-8')


def load_layers(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return [Layer(**{k: v for k, v in item.items() if k in Layer.__dataclass_fields__}) for item in data]


def _memory_key(face_dir, stem):
    return os.path.normcase(str(Path(face_dir).resolve())) + '|' + stem


def _read_memory(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def recall_layers(face_dir, stem, path=None):
    """The layers remembered for this texture of this face folder, or None when nothing is remembered."""
    items = _read_memory(path or MEMORY).get(_memory_key(face_dir, stem))
    if not isinstance(items, list):
        return None
    fields = Layer.__dataclass_fields__
    return [Layer(**{k: v for k, v in item.items() if k in fields})
            for item in items if isinstance(item, dict) and 'path' in item]


def remember_layers(face_dir, stem, layers, path=None):
    """Keep the layers outside the face folder; an empty list is remembered too, so removed layers stay removed."""
    path = Path(path or MEMORY)
    data = _read_memory(path)
    data[_memory_key(face_dir, stem)] = [asdict(layer) for layer in layers]
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix('.tmp')
    scratch.write_text(json.dumps(data, indent=1), encoding='utf-8')
    os.replace(scratch, path)


def apply_to_copy(face_dir, stem, layers, destination, alpha_follows=False, confirm=None):
    """Composite the layers onto texture `stem` and write the result into a copy of the face at `destination`."""
    from pesfmt.ftex import Ftex
    source = texture_studio.texture_dir(face_dir) / (stem + '.ftex')
    base = Ftex.read(source).image().convert('RGBA')
    images = {l.path: load_png(l.path) for l in layers}
    problems = validate(layers, base.size, images)
    if problems:
        raise ValueError('; '.join(problems))
    result = render(base, layers, images, alpha_follows)
    with tempfile.TemporaryDirectory(prefix='faceforge-layers-') as scratch:
        png = Path(scratch) / 'composite.png'
        result.save(png)
        return texture_studio.import_png(face_dir, stem, png, destination, confirm)


class History:
    """Undo/redo for a layer list: snapshots of the whole list (layers are small), newest last."""

    LIMIT = 100

    def __init__(self, layers=()):
        self.states = [self._copy(layers)]
        self.index = 0

    @staticmethod
    def _copy(layers):
        return [dataclasses.replace(l) for l in layers]

    def record(self, layers):
        """Store the current layers as a new step; returns False when nothing changed since the last step."""
        snapshot = self._copy(layers)
        if snapshot == self.states[self.index]:
            return False
        del self.states[self.index + 1:]
        self.states.append(snapshot)
        if len(self.states) > self.LIMIT:
            del self.states[0]
        self.index = len(self.states) - 1
        return True

    def can_undo(self):
        return self.index > 0

    def can_redo(self):
        return self.index < len(self.states) - 1

    def undo(self):
        if self.can_undo():
            self.index -= 1
        return self._copy(self.states[self.index])

    def redo(self):
        if self.can_redo():
            self.index += 1
        return self._copy(self.states[self.index])


def move(layers, index, direction):
    """Move layer `index` up (-1, towards the bottom of the stack) or down; returns its new index."""
    target = index + direction
    if 0 <= index < len(layers) and 0 <= target < len(layers):
        layers[index], layers[target] = layers[target], layers[index]
        return target
    return index


def validate(layers, size, images):
    """Problems that would make an export useless; an empty list means the layers can be applied."""
    problems = []
    if not any(l.enabled and l.opacity > 0 for l in layers):
        problems.append('no visible layer')
    for l in layers:
        if l.blend not in BLENDS:
            problems.append(f'{Path(l.path).name}: unknown blend mode')
        if not l.enabled or l.opacity <= 0:
            continue
        if l.path not in images:
            problems.append(f'{Path(l.path).name}: image missing')
            continue
        moved, (left, top) = place(images[l.path], l, size)
        if left >= size[0] or top >= size[1] or left + moved.width <= 0 or top + moved.height <= 0:
            problems.append(f'{Path(l.path).name}: lies completely outside the texture')
        elif not np.asarray(moved)[..., 3].any():
            problems.append(f'{Path(l.path).name}: fully transparent')
    return problems
