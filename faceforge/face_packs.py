"""Discover and selectively index native face folders without copying game assets."""
from collections import Counter
from pathlib import Path
import hashlib
import os

from . import asset_catalog as catalog
from .editor import write_json

DEFAULTS = dict(detect=True, startup=True, editor=True, auto_import=False, confirm=True,
                mode='manual', skip=True, duplicates=True, notify=True)


def discover(roots, cancelled=lambda: False):
    found = {}
    for root in dict.fromkeys(Path(p).resolve() for p in roots if p):
        for parent, directories, _ in os.walk(root, followlinks=False):
            if cancelled():
                return None
            folder = Path(parent)
            if (folder.name.isdecimal() and (folder.parent == root or folder.parent.name.casefold() == 'real')
                    or '#win' in [name.casefold() for name in directories]):
                if (folder / '#Win/face.fpk').is_file() or folder.name.isdecimal():
                    found.setdefault(catalog.asset_key(folder), folder)
                directories[:] = []
            else:
                directories[:] = [name for name in directories if name.casefold() not in
                                   {'sourceimages', '#windx11', 'runtime', 'cache', '.git'}
                                   and not (folder / name).is_symlink()
                                   and not getattr(folder / name, 'is_junction', lambda: False)()]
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
            if not (folder / '#Win/face.fpk').is_file():
                status = 'error'
            rows[key] = dict(previous, path=str(folder), pack=str(folder.parent), files=files,
                             status=status, digest=digest, imported=previous.get('imported'))
        except OSError as error:
            rows[key] = dict(previous, path=str(folder), pack=str(folder.parent), status='error', error=str(error))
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
        row['duplicate'] = bool(duplicates and row.get('digest') and counts[row['digest']] > 1)
    return rows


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
