"""Discover and selectively index native face folders without copying game assets."""
from collections import Counter
from pathlib import Path
import hashlib
import os

from . import asset_catalog as catalog
from .editor import write_json

DEFAULTS = dict(detect=True, startup=True, editor=True, auto_import=False, confirm=True,
                mode='manual', skip=True, duplicates=True, notify=True,
                active_limit=0, active_packs=None, scan_minutes=5)


def bounded_integer(value, default, minimum, maximum):
    try:
        return max(minimum, min(maximum, int(value)))
    except (TypeError, ValueError):
        return default


def available_roots(configured, rows):
    """Resolve configured library containers to known native face-pack roots."""
    configured = list(dict.fromkeys(Path(path).resolve() for path in configured if path))
    known = list(dict.fromkeys(row.get('pack') for row in rows.values() if row.get('available', True)))
    packs = [Path(pack).resolve() for pack in known if pack and Path(pack).is_dir()]
    result = []
    for root in configured:
        matches = [pack for pack in packs if pack.is_relative_to(root)]
        result.extend(matches or [root])
    return list(dict.fromkeys(str(path) for path in result))


def active_roots(configured, settings, rows):
    """Limit donor use independently from discovery and imported-cache retention."""
    available = available_roots(configured, rows)
    selected = settings.get('active_packs')
    if isinstance(selected, list):
        allowed = {os.path.normcase(path): path for path in available}
        available = list(dict.fromkeys(allowed[key] for value in selected if isinstance(value, str)
                                       if (key := os.path.normcase(str(Path(value).resolve()))) in allowed))
    limit = bounded_integer(settings.get('active_limit'), 0, 0, 9999)
    return available[:limit] if limit else available


def active_record(record, roots):
    return os.path.normcase(os.path.abspath(os.path.dirname(record['path']))) in roots


def save_inventory(path, rows):
    """Persist detection metadata without marking a face imported or copying assets."""
    previous = catalog.read_dict(path)
    changed = False
    for key in previous.keys() - rows.keys():
        if previous[key].get('available', True):
            previous[key]['available'] = False
            changed = True
    for key, row in rows.items():
        current = previous.get(key, {})
        latest = dict(row, available=True)
        if current.get('imported') is not None:
            latest['imported'] = current['imported']
            if latest.get('status') != 'error':
                latest['status'] = 'imported' if latest.get('files') == current['imported'] else 'updated'
        if current != latest:
            previous[key] = latest
            changed = True
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, previous)


def library_roots(folder, depth=3):
    """Folders inside (or equal to) `folder` that directly hold face folders: a downloaded hairstyle library
    keeps them a few levels down.  Only looks; nothing is copied or changed."""
    top = Path(folder).resolve()
    found = []
    for parent, directories, _ in os.walk(top, followlinks=False):
        here = Path(parent)
        faces = {name for name in directories if (here / name / '#Win' / 'face.fpk').is_file()}
        if faces:
            found.append(str(here))
        level = len(here.relative_to(top).parts)
        directories[:] = [] if level >= depth else [name for name in directories if name not in faces]
    return found


def discover(roots, cancelled=lambda: False):
    found = {}
    for root in dict.fromkeys(Path(p).resolve() for p in roots if p):
        for parent, directories, _ in os.walk(root, followlinks=False):
            if cancelled():
                return None
            folder = Path(parent)
            if (folder.name.isdecimal() and (folder.parent == root or folder.parent.name.casefold() == 'real')
                    or '#win' in [name.casefold() for name in directories]):
                if folder.name.isdecimal() or (folder / '#Win/face.fpk').is_file():
                    found.setdefault(catalog.asset_key(folder), folder)
                directories[:] = []
            else:
                directories[:] = sorted(name for name in directories if name.casefold() not in
                                   {'sourceimages', '#windx11', 'runtime', 'cache', '.git'}
                                   and not (folder / name).is_symlink()
                                   and not getattr(folder / name, 'is_junction', lambda: False)())
    return found


def fingerprint(folder, files, cancelled=lambda: False):
    digest = hashlib.sha256()
    for name, size, _ in files:
        digest.update(f'{name.replace(chr(92), chr(47))}\0{size}\0'.encode())
        with (folder / name).open('rb') as stream:
            while block := stream.read(1024 * 1024):
                if cancelled():
                    return None
                digest.update(block)
    return digest.hexdigest()


def inventory(roots, cache, duplicates=True, progress=lambda *_: None, cancelled=lambda: False, indexed=None):
    folders = discover(roots, cancelled)
    if folders is None:
        return None
    old = catalog.read_dict(cache)
    indexed = indexed or {}
    rows = {}
    for i, (key, folder) in enumerate(folders.items(), 1):
        if cancelled():
            return None
        previous = old.get(key, {})
        try:
            files = catalog.signature(folder)
            if key not in old and key in indexed and not indexed[key].get('issues'):
                previous = dict(previous, imported=indexed[key].get('files'))
            digest = previous.get('digest') if files == previous.get('files') else None
            status = 'new' if previous.get('imported') is None else ('imported' if files == previous.get('imported') else 'updated')
            face = os.path.normcase('#Win/face.fpk')
            if not any(os.path.normcase(name) == face for name, _, _ in files):
                status = 'error'
            rows[key] = dict(previous, path=str(folder), pack=str(folder.parent), files=files,
                             status=status, digest=digest, imported=previous.get('imported'), available=True)
        except OSError as error:
            rows[key] = dict(previous, path=str(folder), pack=str(folder.parent), status='error', error=str(error), available=True)
        progress(i, len(folders))
    if duplicates:
        shapes = {}
        for row in rows.values():
            if row.get('files') and row['status'] != 'error':
                shape = tuple((name, size) for name, size, _ in row['files'])
                shapes.setdefault(shape, []).append(row)
        candidates = [row for group in shapes.values() if len(group) > 1 for row in group]
        for i, row in enumerate(candidates, 1):
            if cancelled():
                return None
            if not row.get('digest'):
                try:
                    row['digest'] = fingerprint(Path(row['path']), row['files'], cancelled)
                    if row['digest'] is None:
                        return None
                except OSError as error:
                    row.update(status='error', error=str(error))
            progress(i, len(candidates))
    counts = Counter(row.get('digest') for row in rows.values() if row.get('digest') and row['status'] != 'error')
    for row in rows.values():
        # None: no hashing now, but keep what earlier checks found out
        row['duplicate'] = bool(duplicates is not False and row.get('digest') and counts[row['digest']] > 1)
    return rows



def duplicate_packs(rows):
    """Match complete packs only when every relative face has a known content digest."""
    grouped = {}
    for row in rows.values():
        grouped.setdefault(row['pack'], []).append(row)
    fingerprints = {}
    for pack, group in grouped.items():
        if not all(row.get('digest') and row['status'] != 'error' for row in group):
            continue
        key = tuple(sorted((Path(row['path']).name.casefold(), row['digest']) for row in group))
        fingerprints.setdefault(key, []).append(pack)
    return {pack for group in fingerprints.values() if len(group) > 1 for pack in group}

def select(rows, mode, keys=(), packs=()):
    keys, packs = set(keys), {Path(pack).resolve() for pack in packs}
    return [key for key, row in rows.items() if row['status'] != 'error' and
            (mode == 'all' or mode == 'new' and row['status'] in ('new', 'updated', 'excluded') or
             mode == 'manual' and (key in keys or Path(row['pack']).resolve() in packs))]


def import_selected(rows, chosen, cache, asset_cache, progress=lambda *_: None, cancelled=lambda: False, workers=1):
    chosen = set(chosen)
    folders = [Path(row['path']) for key, row in rows.items() if key in chosen]
    roots = list(dict.fromkeys(Path(row['pack']) for row in rows.values()))
    result = catalog.scan(roots, asset_cache, progress=progress, cancelled=cancelled, selected=folders, merge=True, workers=workers)
    if result is None:
        return None
    records, unavailable = result
    saved = catalog.read_dict(cache)
    for key, record in records.items():
        if key in rows:
            record['duplicate'] = bool(record.get('duplicate') or rows[key].get('duplicate'))
    write_json(asset_cache / 'index.json', records)
    for key, row in rows.items():
        row = dict(row)
        if key in chosen and key in records:
            row['imported'] = row['files'] if not records[key].get('issues') else None
            row['status'] = 'imported' if row['imported'] is not None else 'error'
        elif row['status'] == 'new':
            row['status'] = 'excluded'
        saved[key] = row
    cache.parent.mkdir(parents=True, exist_ok=True)
    write_json(cache, saved)
    return records, unavailable
