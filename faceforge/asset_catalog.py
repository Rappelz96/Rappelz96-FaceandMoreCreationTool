"""Read-only inventory of configured PES face libraries."""
import hashlib
import json
import logging
import os
from collections import Counter
from pathlib import Path

from PIL import Image

from .editor import write_json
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
    files = []
    directories = (folder / '#Win', folder / 'sourceimages/#windx11')
    for directory in directories:
        if directory.is_dir():
            for path in sorted(directory.iterdir()):
                if path.is_file():
                    stat = path.stat()
                    files.append([str(path.relative_to(folder)), stat.st_size, stat.st_mtime_ns])
    return files


def scan(roots, cache, rebuild=False, progress=lambda *_: None, cancelled=lambda: False):
    roots = list(dict.fromkeys(Path(root).resolve() for root in roots if root))
    folders, unavailable = {}, []
    for root in roots:
        try:
            for folder in root.iterdir():
                if folder.is_dir() and (folder.name.isdecimal() or (folder / '#Win/face.fpk').is_file()):
                    folders.setdefault(asset_key(folder), folder)
        except OSError:
            unavailable.append(str(root))
    # A texture can be shared across configured roots. Revalidate any entry
    # referencing a different player ID even when its own folder is unchanged.
    cache_file = cache / 'index.json'
    previous = {} if rebuild else read_dict(cache_file)
    entries = {}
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
    for i, (key, folder) in enumerate(folders.items(), 1):
        if cancelled():
            return None
        try:
            files = signature(folder)
            old = previous.get(key) or {}
            if (files == old.get('files') and not old.get('external') and not old.get('issues')
                    and (old.get('compatible') or not ref_uv or 'hair_high.fmdl' not in old.get('models', []))):
                record = old.copy()
            else:
                record = inspect(folder, roots, files, ref_uv)
        except (OSError, ValueError) as error:
            record = {'issues': [str(error)], 'files': [], 'models': [], 'types': [], 'colour': None}
        entries[key] = dict(record, key=key, path=str(folder), id=folder.name,
                            duplicate=counts[folder.name.casefold()] > 1)
        if i % 20 == 0:
            progress(i, len(folders))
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
    external = False
    try:
        face = FaceFpk.read(folder / '#Win/face.fpk')
        models = face.model_names()
        external = bool(face.face_ids() - {folder.name})
        if 'hair_high.fmdl' not in models and 'face_high.fmdl' in models:
            types = ['bald']
        else:
            features = donor_features(str(folder), ref_uv) if ref_uv else None
            if features:
                index = {'heads': {str(folder): {'features': features}}}
                types = list(catalog(index))
                if features.get('beard', 0) > 0.02:
                    types.append('beard')
                rgb = features.get('colour')
                if rgb is not None:
                    colour = tuple(round(float(value)) for value in rgb)
    except Exception as error:
        LOG.debug('Unable to classify %s: %s', folder, error)
    return dict(models=models, types=types, colour=colour, external=external, compatible=bool(types),
                issues=result['issues'], files=files)


def matches(record, query, mode, category, colour, state):
    preference = state.get(record['key'], {})
    if query.casefold() not in (record['id'] + ' ' + record['path'] + ' ' +
                               preference.get('category', '')).casefold():
        return False
    if mode == 'hair' and 'hair_high.fmdl' not in record['models'] and 'bald' not in record['types']:
        return False
    return ((not category or category in record['types'] or category == preference.get('category'))
            and (not colour or colour == hair_colour(record['colour'])))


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


def preview(record, mode, size, cache):
    name = 'hair_high.fmdl' if mode == 'hair' and 'hair_high.fmdl' in record['models'] else 'face_high.fmdl'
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
        temporary = target.with_suffix('.tmp')
        image.save(temporary, format='PNG')
        temporary.replace(target)
        return image
    except Exception as error:
        LOG.debug('Unable to preview %s: %s', record['path'], error)
        return None
