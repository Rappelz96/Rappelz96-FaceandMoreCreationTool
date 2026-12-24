"""Texture Studio logic: list a face's textures, show channels, export to PNG, import from PNG into a copy.

Nothing here knows what a channel *means*: srm/trm are shown as raw R/G/B/A.  Import writes only into a
new copy of the face folder and only with the same size (Ftex.to_bytes_with keeps format, mips, chunking)."""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from pesfmt.ftex import DXT1, Ftex

CHANNELS = ('rgba', 'rgb', 'r', 'g', 'b', 'a')
_INDEX = {'r': 0, 'g': 1, 'b': 2, 'a': 3}


def texture_dir(face_dir):
    return Path(face_dir) / 'sourceimages' / '#windx11'


def list_textures(face_dir):
    """[(stem, path)] of the face's own .ftex files, sorted by name."""
    folder = texture_dir(face_dir)
    return [(p.stem, p) for p in sorted(folder.glob('*.ftex'))] if folder.is_dir() else []


def describe(path):
    t = Ftex.read(path)
    return {'width': t.width, 'height': t.height, 'format': t.format, 'mips': t.mip_count}


def uv_stem(head, stem):
    """The texture whose meshes show the UV layout of `stem`: itself, or for a normal/specular/roughness map the
    colour texture of the same name."""
    used = {part.texture for part in head.parts}
    base = stem[:-4] if stem.endswith(('_nrm', '_srm', '_trm')) else None
    names = (stem,) if base is None else (stem, base + '_bsm_alp', base + '_bsm', base)
    return next((name for name in names if name in used), stem)


def uv_outside(head, stem):
    """(triangles reaching outside the 0..1 square, all triangles) of the meshes using the texture."""
    out = total = 0
    for part in head.parts:
        if part.texture == stem:
            uv = np.asarray(part.uv)[part.faces]
            out += int(((uv < -0.002) | (uv > 1.002)).any((1, 2)).sum())
            total += len(part.faces)
    return out, total


def channel_image(image, channel='rgba'):
    """PIL image showing one channel: 'rgba' on a checkerboard, 'rgb' without alpha, or a single channel as grey."""
    if channel not in CHANNELS:
        raise ValueError(channel)
    rgba = image.convert('RGBA')
    if channel == 'rgb':
        return rgba.convert('RGB')
    if channel in _INDEX:
        return rgba.getchannel(_INDEX[channel]).convert('RGB')
    w, h = rgba.size
    yy, xx = np.mgrid[0:h, 0:w]
    board = np.where(((xx // 16 + yy // 16) % 2)[..., None] == 0, 200, 150).astype(np.uint8).repeat(3, axis=2)
    base = Image.fromarray(board, 'RGB').convert('RGBA')
    return Image.alpha_composite(base, rgba).convert('RGB')


def compare_image(before, after, split):
    """Left part (0..1 of the width) from `before`, the rest from `after`; both must be the same size."""
    if before.size != after.size:
        raise ValueError('size mismatch')
    out = after.copy()
    x = int(round(out.width * min(max(split, 0.0), 1.0)))
    if x:
        out.paste(before.crop((0, 0, x, out.height)), (0, 0))
    return out


def export_png(ftex_path, png_path):
    """Write the full-size RGBA image of a texture as PNG (never overwrites)."""
    png_path = Path(png_path)
    with png_path.open('xb') as handle:
        Ftex.read(ftex_path).image().convert('RGBA').save(handle, 'PNG')
    return png_path


def change_summary(name, texture, data):
    """What writing `data` over `texture` would do; 'share' is the percentage of 4x4 blocks that change."""
    new = Ftex(data)                                  # must parse again before anything is written
    size = 8 if texture.format == DXT1 else 16
    a, b = (np.frombuffer(t.levels[0], np.uint8).reshape(-1, size) for t in (texture, new))
    return {'name': name, 'texture': texture, 'old_size': len(texture.raw), 'new_size': len(data),
            'share': float((a != b).any(1).mean() * 100)}


def import_png(face_dir, stem, png_path, destination, confirm=None):
    """Copy the face folder to the new/empty `destination` and replace texture `stem` there by the PNG.
    Returns the written .ftex.  Raises ValueError when the size differs, FileExistsError when the
    destination is in use or inside the source.  `confirm` gets the change_summary before anything is written;
    when it returns False nothing is written and the result is None."""
    face_dir, destination = Path(face_dir), Path(destination)
    source = texture_dir(face_dir) / (stem + '.ftex')
    if not source.is_file():
        raise FileNotFoundError(source)
    here, there = face_dir.resolve(), destination.resolve()
    if there == here or here in there.parents or (destination.exists() and any(destination.iterdir())):
        raise FileExistsError(str(destination))
    texture = Ftex.read(source)
    with Image.open(png_path) as png:
        image = png.convert('RGBA')
    if image.size != (texture.width, texture.height):
        raise ValueError(f'size {image.size[0]}x{image.size[1]} != {texture.width}x{texture.height}')
    data = texture.to_bytes_with(image)
    summary = change_summary(source.name, texture, data)
    if confirm is not None and not confirm(summary):
        return None
    shutil.copytree(face_dir, destination, dirs_exist_ok=True)
    target = texture_dir(destination) / (stem + '.ftex')
    target.write_bytes(data)
    if target.read_bytes() != data:
        raise OSError(f'{target}: verification failed')
    return target
