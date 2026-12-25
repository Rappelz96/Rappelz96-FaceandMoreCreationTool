"""One quality report over the finished faces: files, textures, miniface, comparison with the photo, assignments
and export.  Reads only.  No window code.

Every check already exists elsewhere (quality.analyze_face, miniface_check, measures, export_check); this module
calls them and puts their results into one list.  A face whose files did not change is not read again."""
import json
import os
from collections import Counter

from . import export_check, local_cache, measures, miniface_check, quality
from .miniface_studio import miniface_path

ERROR, WARNING = 'error', 'warning'
CACHE, VERSION = 'quality_center', 1          # raise VERSION when a face check changes
HINTS = ('hair_unsure', 'head_shape')         # build hints that are worth a second look


def _info_path(row):
    return os.path.join(row['out'], row['id'] + '_info.json')


def signature(row, roots=()):
    """Changes whenever one of the files of this face changes."""
    found = []
    for folder, _, names in os.walk(os.path.join(row['out'], row['id'])):
        found += [os.path.join(folder, name) for name in names]
    stamps = []
    for path in sorted(found) + [_info_path(row), str(miniface_path(row['out'], row['id']))]:
        try:
            stat = os.stat(path)
        except OSError:
            continue
        stamps.append([path, stat.st_size, stat.st_mtime_ns])
    return [VERSION, list(roots), stamps]


def check_files(row, roots=(), analyze=quality.analyze_face):
    """Findings [level, code, params, fix] that depend only on the files of one face."""
    result = []
    entries, _ = analyze(os.path.join(row['out'], row['id']), tuple(roots) + (row['out'],))
    for entry in entries:
        if entry['status'] not in ('ERROR', 'WARNING'):
            continue
        level = ERROR if entry['status'] == 'ERROR' else WARNING
        name = os.path.basename(entry['file'])
        if entry['check'] == 'native':
            result.append([level, 'qc_files', {'detail': entry['detail']}, 'rebuild'])
        elif entry['check'] == 'texture':
            result.append([level, 'qc_texture', {'detail': f"{name}: {entry['detail']}"}, 'rebuild'])
        elif entry['check'] == 'miniface':
            result.append([level, 'qc_mini_broken', {'detail': entry['detail']}, 'mini'])
    try:
        with open(_info_path(row), encoding='utf-8') as stream:
            info = json.load(stream)
        compared = measures.issues(info.get('measures'))
        hints = (info.get('check') or {}).get('hints') or []
    except (OSError, ValueError, TypeError, AttributeError):
        return result                          # imported faces have no build data: nothing to compare
    result += [[WARNING, key, {}, 'look'] for key in compared]
    result += [[WARNING, 'hint_' + code, {}, 'look'] for code in hints if code in HINTS]
    return result


def check_context(rows, teams=None, export=None):
    """Findings that depend on the other faces or on the settings: {(out, id): [finding, ...]}.
    teams: {id: team} when exports are sorted by team, else None.  export: (folder, layout, group of an id)."""
    result = {(row['out'], row['id']): [] for row in rows}

    def add(row, *finding):
        result[(row['out'], row['id'])].append(list(finding))

    missing, same = miniface_check.check(rows)
    for row in missing:
        add(row, WARNING, 'mc_missing', {}, 'mini')
    for group in same:
        for row in group:
            add(row, WARNING, 'mc_same', {}, 'mini')
    names = Counter((row.get('name') or '').strip().casefold() for row in rows)
    for row in rows:
        name = (row.get('name') or '').strip()
        if name and names[name.casefold()] > 1:
            add(row, WARNING, 'qc_samename', {}, 'look')
        if teams is not None and row['id'] not in teams:
            add(row, WARNING, 'qc_noteam', {}, 'team')
    if export and export[0]:
        folder, layout, group = export
        wanted = [dict(row, group=group(row['id'])) for row in rows]
        # the face contents are already checked above, so export_check only looks at the target here
        found, _ = export_check.check_export(wanted, folder, layout, replace=True,
                                             inspect=lambda *_: {'issues': []})
        for level, code, params in found:
            if code == 'replace':              # the automatic export replaces faces on purpose
                continue
            about = [row for row in rows if row['id'] == params['id']] if 'id' in params else rows[:1]
            for row in about:
                add(row, level, 'ec_' + code, params, 'export')
    return result


def run(rows, roots=(), teams=None, export=None, progress=lambda *_: None, cancelled=lambda: False,
        analyze=quality.analyze_face):
    """One face after the other.  Returns (findings as (row, level, code, params, fix) with errors first,
    number of faces checked)."""
    cached = local_cache.load(CACHE).get('faces') or {}
    fresh, per_face, checked = {}, [], []
    for number, row in enumerate(rows, 1):
        if cancelled():
            break
        key = os.path.normcase(os.path.join(row['out'], row['id']))
        stamp = signature(row, roots)
        known = cached.get(key)
        found = known[1] if known and known[0] == stamp else check_files(row, roots, analyze)
        fresh[key] = [stamp, found]
        per_face.append(found)
        checked.append(row)
        progress(number, len(rows))
    local_cache.store(CACHE, 'faces', {**cached, **fresh})
    context = check_context(checked, teams, export) if checked else {}
    result = [(row, *finding) for row, found in zip(checked, per_face)
              for finding in found + context[(row['out'], row['id'])]]
    result.sort(key=lambda item: item[1] != ERROR)
    return result, len(checked)
