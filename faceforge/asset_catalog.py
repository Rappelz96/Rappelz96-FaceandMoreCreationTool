"""Read-only inventory of configured PES face libraries."""
import hashlib
import json
import logging
import os
import struct
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image

from .editor import write_json
from . import parallel
from .hair import FACE_MODEL, HAIR_MODEL, drop_eye_parts, missing_textures, model_skin_uvs, skin_pairing
from .hairmatch import INDEX, catalog, donor_features, reference_uvs
from .setupcheck import inspect_face_folder
from pesfmt import FaceFpk
from pesfmt.preview import render

LOG = logging.getLogger(__name__)


def read_dict(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def asset_key(path):
    return hashlib.sha256(os.fsencode(os.path.normcase(str(path.resolve())))).hexdigest()


def signature(folder):
    """Name, size and time of a face's files, read with one directory listing per folder
    (on Windows the listing already holds size and time, so no file is opened)."""
    files = []
    for relative in ('#Win', os.path.join('sourceimages', '#windx11')):
        try:
            with os.scandir(os.path.join(folder, relative)) as entries:
                found = sorted((e for e in entries if e.is_file()), key=lambda e: os.path.normcase(e.name))
        except (FileNotFoundError, NotADirectoryError):
            continue
        for entry in found:
            stat = entry.stat()
            files.append([os.path.join(relative, entry.name), stat.st_size, stat.st_mtime_ns])
    return files


def dependencies(roots, ids):
    """State of the other players' folders a face takes textures from, so it is read again only when one changes."""
    return [[os.path.join(str(root), pid), signature(os.path.join(str(root), pid))] for pid in ids for root in roots]


SCHEMA = 8      # raise when inspect() records something new or classifies differently: the next scan reads every face again


def _layout(folder):
    """(face skin UVs, hair model skin UVs) of a face; None when it cannot be read or has no scalp."""
    try:
        face = FaceFpk.read(Path(folder) / '#Win/face.fpk')
        uvs = model_skin_uvs(face.model(FACE_MODEL)), model_skin_uvs(face.model(HAIR_MODEL))
    except (OSError, ValueError, KeyError, RuntimeError, struct.error):   # not a reference then
        return None
    return uvs if all(len(uv) > 100 for uv in uvs) else None


def standard_layout(folders, tries=7):
    """Skin UVs most heads of the library share: a hair donor must fit them to be swapped onto the others."""
    found = []
    for folder in folders:
        uvs = _layout(folder)
        if uvs:
            found.append(uvs)
        if len(found) == tries:
            break
    if len(found) < 3:
        return None                                   # too few heads to say which layout is the usual one
    ours = [np.concatenate(uvs) for uvs in found]
    return max(ours, key=lambda ref: sum(skin_pairing(face, hair, ref) is not None for face, hair in found))


def check_layout(record, folder, usual_layout):
    """Do not offer a hair the swap would refuse: no scalp, hair textures missing, or a skin that fits neither
    way onto the usual head (record['hair_fit'] False)."""
    if not record.get('compatible') or HAIR_MODEL not in record.get('models', []):
        return
    try:
        face = FaceFpk.read(Path(folder) / '#Win/face.fpk')
        hair_model = face.model(HAIR_MODEL)
        drop_eye_parts(hair_model)                      # in memory only, as the swap does
        if not model_skin_uvs(hair_model).size or missing_textures(str(folder), hair_model):
            record['compatible'] = False                # hair_why names which of the two it is
            return
        ours = usual_layout()
        if ours is None:
            return
        record['hair_fit'] = skin_pairing(model_skin_uvs(face.model(FACE_MODEL)), model_skin_uvs(hair_model), ours) is not None
    except (OSError, ValueError, KeyError, RuntimeError, struct.error):
        return                                         # the swap itself says what is wrong with it
    record['compatible'] = record['hair_fit']


_job = {}            # what a reading process needs for every folder, set once per process


def _start_reader(roots, ref_uv, ours):
    _job.update(roots=roots, ref_uv=ref_uv, ours=ours)


def _read_folder(folder):
    """One new folder, read in a process of its own.  None: the scan reads it itself (and notes what is wrong)."""
    try:
        roots = _job['roots']
        record = inspect(folder, roots, signature(folder), _job['ref_uv'])
        check_layout(record, folder, lambda: _job['ours'])
        if 'hair_key' not in record and 'hair_high.fmdl' in record.get('models', []):
            from .hair_same import hair_key
            record['hair_key'] = hair_key(folder, roots)
        return record
    except Exception:  # noqa: BLE001
        return None


def scan(roots, cache, rebuild=False, progress=lambda *_: None, cancelled=lambda: False, *, selected=None, merge=False, workers=1):
    roots = list(dict.fromkeys(Path(root).resolve() for root in roots if root))
    folders, unavailable = {}, []
    for root in roots if selected is None else ():
        try:
            for folder in root.iterdir():
                if folder.is_dir() and (folder.name.isdecimal() or (folder / '#Win/face.fpk').is_file()):
                    folders.setdefault(asset_key(folder), folder)
        except OSError:
            unavailable.append(str(root))
    if selected is not None:
        unavailable = [str(root) for root in roots if not root.is_dir()]
        folders = {asset_key(Path(folder)): Path(folder).resolve() for folder in selected}
    # A texture can be shared across configured roots. Revalidate any entry
    # referencing a different player ID even when its own folder is unchanged.
    cache_file = cache / 'index.json'
    previous = {} if rebuild else read_dict(cache_file)
    entries = previous.copy() if merge else {}
    ref_uv = read_dict(Path(INDEX)).get('ref_uv')
    if not ref_uv:
        for folder in folders.values():
            if cancelled():
                return None
            try:
                ref_uv = reference_uvs(str(folder))
                break
            except Exception:
                continue
    counts = Counter(folder.name.casefold() for folder in folders.values())
    known = [Path(record['path']) for record in previous.values() if record.get('hair_fit')]
    layout_lock, layout = Lock(), []

    def usual_layout():                                # worked out once, and only when a face has to be read
        with layout_lock:
            if not layout:
                layout.append(standard_layout(known + sorted(folders.values())))
            return layout[0]

    workers = max(1, min(int(workers), 8))
    # many folders never read before: several processes, the threads below only finish the rest
    fresh = {}
    new = [key for key in folders if (previous.get(key) or {}).get('schema') != SCHEMA]
    number = parallel.processes(len(new), workers) if workers > 1 else 0
    if number:
        records = parallel.run(_read_folder, [folders[key] for key in new], number, _start_reader,
                               (roots, ref_uv, usual_layout()), lambda done, _: progress(done, len(folders)), cancelled)
        if cancelled():
            return None
        fresh = {key: record for key, record in zip(new, records) if record is not None}

    def examine(item):
        key, folder = item
        try:
            if key in fresh:
                record = fresh[key]
                return key, dict(record, key=key, path=str(folder), id=folder.name,
                                 duplicate=counts[folder.name.casefold()] > 1, schema=SCHEMA)
            files = signature(folder)
            old = previous.get(key) or {}
            if (files == old.get('files') and old.get('schema') == SCHEMA
                    and (not old.get('external') or old.get('deps') == dependencies(roots, old.get('refs', ()))) and not old.get('issues')
                    and (old.get('compatible') or old.get('hair_checked') or not ref_uv or 'hair_high.fmdl' not in old.get('models', []))):
                record = old.copy()
            else:
                record = inspect(folder, roots, files, ref_uv)
                check_layout(record, folder, usual_layout)
            if 'hair_key' not in record and 'hair_high.fmdl' in record.get('models', []):
                from .hair_same import hair_key      # also for entries read by an older version
                record['hair_key'] = hair_key(folder, roots)
        except (OSError, ValueError) as error:
            record = {'issues': [str(error)], 'files': [], 'models': [], 'types': [], 'colour': None}
        return key, dict(record, key=key, path=str(folder), id=folder.name,
                         duplicate=counts[folder.name.casefold()] > 1, schema=SCHEMA)

    completed = 0
    items = iter(folders.items())
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while batch := list(islice(items, workers * 2)):
            if cancelled():
                return None
            for key, record in pool.map(examine, batch):
                if cancelled():
                    return None
                entries[key] = record
                completed += 1
                if completed % 20 == 0:
                    progress(max(completed, len(fresh)), len(folders))
    progress(len(folders), len(folders))
    cache.mkdir(parents=True, exist_ok=True)
    write_json(cache_file, entries)
    if rebuild:
        for png in cache.glob('*.png'):
            png.unlink(missing_ok=True)
    return entries, unavailable


def inspect(folder, roots, files, ref_uv):
    result = inspect_face_folder(str(folder), [str(root) for root in roots])
    models, types, colour = [], [], None
    beard_colour, hair_features, beard_only_textures = None, {}, []
    external, refs = False, []
    hair_checked = bool(ref_uv)    # a hair that cannot be classified stays so until the files change
    try:
        face = FaceFpk.read(folder / '#Win/face.fpk')
        models = face.model_names()
        refs = sorted(face.face_ids() - {folder.name})
        external = bool(refs)
        if 'hair_high.fmdl' not in models and 'face_high.fmdl' in models:
            types = ['bald']
        else:
            features = donor_features(str(folder), ref_uv) if ref_uv else None
            if features:
                index = {'heads': {str(folder): {'features': features}}}
                types = list(catalog(index))
                if features.get('beard', 0) > 0.02:
                    types.append('beard')
                beard_colour = features.get('beard_colour')
                beard_only_textures = features.get('beard_only_textures', [])
                hair_features = {key: features[key] for key in ('top', 'side', 'beard', 'tail', 'drop', 'low', 'off') if key in features}
                rgb = features.get('colour')
                if rgb is not None:
                    colour = tuple(round(float(value)) for value in rgb)
    except Exception as error:
        if isinstance(error, OSError):
            hair_checked = False   # a locked or unreadable file is tried again next time
        LOG.debug('Unable to classify %s: %s', folder, error)
    return dict(models=models, types=types, colour=colour, external=external, refs=refs, deps=dependencies(roots, refs), compatible=bool(types),
                hair_checked=hair_checked,
                issues=result['issues'], files=files, beard_colour=beard_colour, hair_features=hair_features, beard_only_textures=beard_only_textures)


def matches(record, query, mode, category, colour, state):
    from .hair_suggest import category_of
    preference = state.get(record['key'], {})
    if query.casefold() not in (record['id'] + ' ' + record['path'] + ' ' +
                               preference.get('category', '')).casefold():
        return False
    if mode == 'beard' and 'beard' not in record['types']:
        return False
    if mode in ('hair', 'beard') and 'hair_high.fmdl' not in record['models'] and 'bald' not in record['types']:
        return False
    return ((not category or category in record['types'] or category == category_of(record, state)[0])
            and (not colour or colour == hair_colour(record.get('beard_colour') if mode == 'beard' else record['colour'])))


def hair_colour(rgb):
    if not rgb:
        return None
    r, g, b = rgb
    if max(rgb) < 70:
        return 'dark'
    if min(rgb) > 130 and max(rgb) - min(rgb) < 32:
        return 'grey'
    if r > 125 and r > 1.35 * max(g, 1):
        return 'red'
    return 'light' if r > 150 and g > 110 else 'brown'


def colour_comparison(record, target, size=240, beard_only=False):
    """Render the donor with its original and proposed shared hair/beard colour."""
    from .head import Head
    from .hairmatch import recolour, recoloured_beard_textures
    head = Head(record['path'])
    current = record.get('colour') or record.get('beard_colour')
    if not current:
        raise ValueError('No detected donor colour')
    original = head.render(size, hair_layers=4)
    textures = {}
    for stem in {part.texture for part in head.parts if part.alpha_test and part.texture}:
        texture = head.texture(stem)
        if texture is not None:
            textures[stem] = recolour(texture, current, target)
    if beard_only:
        textures = recoloured_beard_textures(record['path'], record, target)
    if not textures:
        raise ValueError('No local hair texture available')
    proposed = head.render(size, frame=original['frame'], textures=textures, hair_layers=4)
    return Image.fromarray(original['image']), Image.fromarray(proposed['image'])


_last_prune = {}


def prune_previews(cache, limit_mb):
    """Bound the shared preview cache without visiting any user asset directory."""
    now = time.monotonic()
    if now - _last_prune.get(cache, -60) < 30:
        return
    _last_prune[cache] = now
    files = []
    for path in cache.glob("*.png"):
        try:
            info = path.stat()
            files.append((info.st_mtime_ns, info.st_size, path))
        except OSError:
            continue
    total = sum(size for _, size, _ in files)
    for _, size, path in sorted(files):
        if total <= max(32, int(limit_mb)) * 1024**2:
            break
        try:
            path.unlink()
            total -= size
        except OSError:
            pass


def preview(record, mode, size, cache, cache_mb=256):
    name = 'hair_high.fmdl' if mode in ('hair', 'beard') and 'hair_high.fmdl' in record['models'] else 'face_high.fmdl'
    if name not in record['models']:
        return None
    cache_key = hashlib.sha256(json.dumps([record['key'], record['files'], mode, size]).encode()).hexdigest()
    target = cache / (cache_key + '.png')
    try:
        with Image.open(target) as image:
            return image.copy()
    except OSError:
        pass
    try:
        face = FaceFpk.read(Path(record['path']) / '#Win/face.fpk')
        image = render(face.model(name), size=size, yaw_deg=18 if mode == 'hair' else 0, include_alpha=True)
        cache.mkdir(parents=True, exist_ok=True)
        from tempfile import NamedTemporaryFile
        with NamedTemporaryFile(dir=cache, suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
        try:
            image.save(temporary, format='PNG')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        prune_previews(cache, cache_mb)
        return image
    except Exception as error:
        LOG.debug('Unable to preview %s: %s', record['path'], error)
        return None


def donor_thumbnail(folder, size, cache, cache_mb=256):
    """Textured original donor render, cached by native asset signatures."""
    from tempfile import NamedTemporaryFile
    from .head import Head
    from .reshape import _yaw
    from .raster import rasterize_view
    folder, cache = Path(folder), Path(cache)
    try:
        key = hashlib.sha256(json.dumps([asset_key(folder), signature(folder), 'textured-donor-v1', size]).encode()).hexdigest()
        target = cache / (key + '.png')
        try:
            with Image.open(target) as cached:
                return cached.copy()
        except OSError:
            pass
        head = Head(str(folder))
        rendered = head.render(size, rotation=_yaw(20), hair_layers=4, rasterizer=rasterize_view)['image']
        image = Image.fromarray(rendered)
        cache.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache, suffix='.tmp', delete=False) as handle:
            temporary = Path(handle.name)
        try:
            image.save(temporary, format='PNG')
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        prune_previews(cache, cache_mb)
        return image
    except Exception as error:
        LOG.debug('Unable to preview donor %s: %s', folder, error)
        return None
