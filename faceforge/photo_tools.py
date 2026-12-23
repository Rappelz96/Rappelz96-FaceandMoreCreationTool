"""Manual photo tools: turn, mirror, straighten, crop, brightness, contrast, sharpness.  No window code."""
import os
from dataclasses import dataclass

from PIL import Image, ImageEnhance, ImageOps


@dataclass(frozen=True)
class Edit:
    quarters: int = 0               # quarter turns clockwise
    mirror: bool = False
    angle: float = 0.0              # fine straightening, degrees clockwise
    crop: tuple = None              # (left, top, right, bottom) as shares of the turned picture
    brightness: float = 1.0
    contrast: float = 1.0
    sharpness: float = 1.0


def load(path):
    from .photocheck import open_source_image
    with open_source_image(path) as image:
        image = ImageOps.exif_transpose(image)
        return image.convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB')


def shape(image, edit):
    """Turn, mirror and straighten (everything before the crop)."""
    for _ in range(edit.quarters % 4):
        image = image.transpose(Image.Transpose.ROTATE_270)
    if edit.mirror:
        image = ImageOps.mirror(image)
    if edit.angle:
        fill = (0, 0, 0, 0) if image.mode == 'RGBA' else (128, 128, 128)
        image = image.rotate(-edit.angle, Image.Resampling.BICUBIC, expand=True, fillcolor=fill)
    return image


def apply(image, edit):
    image = shape(image, edit)
    if edit.crop:
        w, h = image.size
        left, top, right, bottom = edit.crop
        box = (round(left * w), round(top * h), round(right * w), round(bottom * h))
        if box[2] - box[0] >= 16 and box[3] - box[1] >= 16:
            image = image.crop(box)
    alpha = image.getchannel('A') if image.mode == 'RGBA' else None
    colour = image.convert('RGB')
    for kind, value in ((ImageEnhance.Brightness, edit.brightness), (ImageEnhance.Contrast, edit.contrast),
                        (ImageEnhance.Sharpness, edit.sharpness)):
        if value != 1.0:
            colour = kind(colour).enhance(value)
    if alpha is not None:
        colour.putalpha(alpha)
    return colour


def destination(out, source):
    """A new file name in <out>/_optimized; originals and earlier copies are never overwritten."""
    folder = os.path.join(out, '_optimized')
    os.makedirs(folder, exist_ok=True)
    stem = os.path.splitext(os.path.basename(source))[0]
    number = 1
    while True:
        path = os.path.join(folder, f'{stem}_edit{number if number > 1 else ""}.png')
        if not os.path.exists(path):
            return path
        number += 1
