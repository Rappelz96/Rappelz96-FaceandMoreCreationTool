"""Gallery pictures of a hairstyle: the donor's hair on a plain, clay coloured head.

Only the picture is made this way - nothing is written to a face.  Hair painted on the scalp (short sides, buzz
cuts) stays, else those styles would look bald; the donor's beard cards are left out."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from PIL import Image

from . import asset_catalog as catalog
from . import hair, hairmatch, raster
from .head import Head
from .reshape import _yaw

CLAY = np.array((214, 199, 183), np.float32)
LUMA = np.array((0.299, 0.587, 0.114), np.float32)


def reference(face_dir):
    """UVs of the skin landmarks (all PES heads share them): from the matching index, else measured on the face."""
    return catalog.read_dict(Path(hairmatch.INDEX)).get('ref_uv') or hairmatch.reference_uvs(str(face_dir))


def clay_texture(texture, positions, uv, faces, landmarks):
    """The skin texture in clay colour; the dark paint of hair on the scalp stays."""
    height, width = texture.shape[:2]
    where = np.full((height, width, 3), np.nan)
    tri_id, bary, _ = raster.rasterize(uv[faces] * (width, height), width, height)
    on = tri_id >= 0
    where[on] = (positions[faces[tri_id[on]]] * bary[on][:, :, None]).sum(1)
    top, chin = landmarks['top'], landmarks['chin']
    size = top[1] - chin[1]
    front = min(landmarks['left'][2], landmarks['right'][2])
    x, y, z = where[..., 0], where[..., 1], where[..., 2]
    with np.errstate(invalid='ignore'):
        scalp = on & ((y > top[1] - 0.1 * size) | (z < front - 0.01))
        face = on & (z > front) & (y < top[1] - 0.25 * size) & (y > chin[1] + 0.15 * size) \
            & (np.abs(x - (landmarks['left'][0] + landmarks['right'][0]) / 2) < 0.3 * size)
    rgb = texture[..., :3]
    light = rgb @ LUMA
    skin = float(np.median(light[face])) if face.any() else float(np.median(light))
    skin = max(skin, 1.0)
    out = texture.copy()
    out[..., :3] = CLAY * np.clip(light / skin, 0.75, 1.08)[..., None]
    paint = np.where(scalp, np.clip((0.92 * skin - light) / (0.45 * skin), 0, 1), 0)[..., None]
    out[..., :3] = out[..., :3] * (1 - paint) + rgb * paint
    return out


def neutral_head(folder, ref_uv):
    """The donor as a Head in memory: no beard cards, everything that is not hair in clay colour."""
    head = Head(str(folder))
    model, face = head.face.model(hair.HAIR_MODEL), head.face.model(hair.FACE_MODEL)
    eyes = hair.drop_eye_parts(model)
    if hair.trim_beard(model, face, ref_uv, connected=True) or eyes:
        head.face.fpk.set(hair.HAIR_MODEL, model.to_bytes())
        head.face._models[hair.HAIR_MODEL] = model
        head.refresh()
    skin = [p for p in head.parts if p.material == hair.SKIN]
    positions = np.concatenate([p.pos for p in skin]).astype(np.float64)
    uvs = np.concatenate([p.uv for p in skin]).astype(np.float64)
    landmarks = {k: positions[np.argmin(((uvs - np.array(v)) ** 2).sum(1))] for k, v in ref_uv.items()}
    hairy = {p.texture for p in head.parts if 'hair' in p.material.lower()}
    for stem in {p.texture for p in head.parts} - hairy:
        texture = head.texture(stem) if stem else None
        if texture is None:
            continue
        parts = [p for p in skin if p.texture == stem]
        if parts:
            offsets = np.cumsum([0] + [len(p.pos) for p in parts[:-1]])
            head._tex[stem] = clay_texture(texture, np.concatenate([p.pos for p in parts]),
                                           np.concatenate([p.uv for p in parts]),
                                           np.concatenate([p.faces + o for p, o in zip(parts, offsets)]), landmarks)
        else:
            plain = texture.copy()
            plain[..., :3] = CLAY
            head._tex[stem] = plain
    return head


def thumbnail(record, size, cache, ref_uv, back=False, cache_mb=256):
    """The cached gallery picture of a donor (front three-quarter or back view), or None."""
    cache = Path(cache)
    key = json.dumps([record['key'], record['files'], 'clay-v1', size, bool(back)])
    target = cache / (hashlib.sha256(key.encode()).hexdigest() + '.png')
    try:
        with Image.open(target) as image:
            return image.copy()
    except OSError:
        pass
    try:
        head = neutral_head(record['path'], ref_uv)
        image = Image.fromarray(head.render(size, rotation=_yaw(180 if back else 18), hair_layers=4,
                                            rasterizer=raster.rasterize_view)['image'])
        cache.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache, suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
        try:
            image.save(temporary, format='PNG')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        catalog.prune_previews(cache, cache_mb)
        return image
    except Exception as error:  # noqa: BLE001 (an unusual donor falls back to the plain model preview)
        catalog.LOG.debug('Unable to draw %s: %s', record['path'], error)
        return None
