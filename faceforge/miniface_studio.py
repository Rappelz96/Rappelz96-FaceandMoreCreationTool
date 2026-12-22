"""Miniface Studio logic: read the stored miniface, re-frame a photo, save with a backup.

The miniface keeps the format FaceForge already writes (256x256 DXT5 DDS in <out>/minifaces/player_<id>.dds);
no other size or format is produced."""
import os
import shutil
import time
from pathlib import Path

from PIL import Image

from .exports import MINI_SIZE, dds_bytes, miniface

ZOOM = (0.7, 1.6)
SHIFT = (-0.3, 0.3)


def miniface_path(faces_root, pid):
    return Path(faces_root) / 'minifaces' / f'player_{pid}.dds'


def read_miniface(path):
    """RGBA PIL image of a stored miniface (None when there is none)."""
    path = Path(path)
    if not path.is_file():
        return None
    with Image.open(path) as image:
        return image.convert('RGBA')


def clamp(zoom, dx, dy):
    return (min(max(zoom, ZOOM[0]), ZOOM[1]), min(max(dx, SHIFT[0]), SHIFT[1]), min(max(dy, SHIFT[0]), SHIFT[1]))


def frame(photo, landmarks, alpha, zoom=1.0, dx=0.0, dy=0.0):
    zoom, dx, dy = clamp(zoom, dx, dy)
    return miniface(photo, landmarks, MINI_SIZE, alpha=alpha, zoom=zoom, dx=dx, dy=dy)


def save(image, path):
    """Write the image as miniface DDS.  An existing file is first copied to `<name>.dds.backup-<time>`.
    Returns (path, backup or None)."""
    if image.size != (MINI_SIZE, MINI_SIZE):
        raise ValueError(f'miniface must be {MINI_SIZE}x{MINI_SIZE}, got {image.size}')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dds_bytes(image)
    backup = None
    if path.exists():
        backup = path.with_name(f'{path.name}.backup-{time.strftime("%Y%m%d-%H%M%S")}')
        shutil.copy2(path, backup)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(data)
    os.replace(temporary, path)
    if read_miniface(path) is None:
        raise OSError(f'{path}: verification failed')
    return path, backup


def on_checkerboard(image, cell=16):
    from .texture_studio import channel_image
    return channel_image(image, 'rgba')
