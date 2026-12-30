"""One quality report over the finished faces: files, textures, miniface, comparison with the photo, assignments
and export.  The report only reads; repair_eyes() is the one change and runs on request.  No window code.

Every check already exists elsewhere (quality.analyze_face, miniface_check, measures, export_check); this module
calls them and puts their results into one list.  A face whose files did not change is not read again."""
import json
import os
import shutil
import tempfile
import time
from collections import Counter

import numpy as np

from pesfmt.face_diff import FaceDiff
from pesfmt.fpk import Fpk

from . import export_check, eye_model, face_score, local_cache, miniface_check, quality
from .head import Head
from .miniface_studio import miniface_path

ERROR, WARNING, INFO = 'error', 'warning', 'info'
ORDER = {ERROR: 0, WARNING: 1, INFO: 2}
CACHE, VERSION = 'quality_center', 3          # raise VERSION when a face check changes
HINTS = ('hair_unsure', 'head_shape', 'skin_patchy', 'mouth_open')      # build hints worth a second look
EYES_APART = 0.0015      # m of lid movement the eyeballs did not follow before it is reported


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


def mesh_problems(head):
    """Names of the meshes with unusable numbers or triangles that point outside the mesh."""
    bad = []
    for part in head.parts:
        faces = np.asarray(part.faces)
        if (not np.isfinite(part.pos).all() or (part.uv is not None and not np.isfinite(part.uv).all())
                or (faces.size and (faces.min() < 0 or faces.max() >= len(part.pos)))):
            bad.append(f'{part.model}: {part.name}')
    return bad


def eye_state(head, folder, base):
    """('apart', mm, data), ('ok', 0, None) or ('unknown', 0, None).  'apart': the eyelids were reshaped and the
    eyeballs still have the donor's values (faces built before 0.101.1); data is the corrected face_diff.bin."""
    try:
        now = bytes(Fpk.from_bytes(_read(os.path.join(folder, '#Win', 'face.fpk'))).get('face_diff.bin'))
        donor = bytes(Fpk.from_bytes(_read(os.path.join(base, '#Win', 'face.fpk'))).get('face_diff.bin'))
        shift = eye_model.lid_shift(eye_model.lid_points(Head(base)), eye_model.lid_points(head))
    except (OSError, KeyError, ValueError):
        return 'unknown', 0, None
    if not shift:
        return 'unknown', 0, None
    largest = max(abs(dx) for dx in shift.values())
    if now != donor or largest < EYES_APART:          # already moved (build or eye editor), or nothing to move
        return 'ok', 0, None
    data = eye_model.follow_lids(now, shift)
    return ('ok', 0, None) if data == now else ('apart', largest * 1000, data)


def _read(path):
    with open(path, 'rb') as stream:
        return stream.read()


def _replace(path, data):
    handle, temporary = tempfile.mkstemp(suffix='.tmp', dir=os.path.dirname(path))
    try:
        with os.fdopen(handle, 'wb') as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def repair_eyes(row):
    """Move the eyeballs after the lids.  Returns (face.fpk, backup) or None when there is nothing safe to do.
    The backup goes where the eye editor puts its backups."""
    folder = os.path.join(row['out'], row['id'])
    with open(_info_path(row), encoding='utf-8') as stream:
        base = json.load(stream).get('base') or ''
    state, _, data = eye_state(Head(folder), folder, base)
    if state != 'apart':
        return None
    path = os.path.join(folder, '#Win', 'face.fpk')
    archive = Fpk.from_bytes(_read(path))
    archive.set('face_diff.bin', data)
    payload = archive.to_bytes()
    FaceDiff(Fpk.from_bytes(payload).get('face_diff.bin'))          # must read back before anything is replaced
    backups = os.path.join(folder, 'FaceForge-backups')
    os.makedirs(backups, exist_ok=True)
    backup = os.path.join(backups, f"face.fpk.{time.strftime('%Y%m%d-%H%M%S')}.bak")
    number = 1
    while os.path.exists(backup):
        backup = os.path.join(backups, f"face.fpk.{time.strftime('%Y%m%d-%H%M%S')}.{number}.bak")
        number += 1
    shutil.copy2(path, backup)
    _replace(path, payload)
    return path, backup


def undo(path, backup):
    _replace(path, _read(backup))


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
    folder = os.path.join(row['out'], row['id'])
    try:
        head = Head(folder)
    except Exception:          # noqa: BLE001 (a face that cannot be opened is already reported above)
        head = None
    if head is not None:
        result += [[ERROR, 'qc_mesh', {'detail': name}, 'rebuild'] for name in mesh_problems(head)]
    try:
        with open(_info_path(row), encoding='utf-8') as stream:
            info = json.load(stream)
        base = info.get('base') or ''
        compared = face_score.issues(info.get('measures'))
        total = face_score.score(info.get('measures'))
        hints = (info.get('check') or {}).get('hints') or []
    except (OSError, ValueError, TypeError, AttributeError):
        return result                          # imported faces have no build data: nothing to compare
    # the beard limits are new and not yet proven on many photos: a note, not a warning
    result += [[INFO if key.startswith('issue_beard') else WARNING, key, {}, 'look'] for key in compared]
    if total is not None:
        result.append([INFO, 'qc_score', {'n': total}, 'look'])
    result += [[INFO, 'hint_' + code, {}, 'look'] for code in hints if code in HINTS]
    if head is not None and base:
        state, millimetres, _ = eye_state(head, folder, base)
        if state == 'apart':
            result.append([WARNING, 'qc_eyes', {'mm': f'{millimetres:.1f}'}, 'eyes'])
        elif state == 'unknown':
            result.append([INFO, 'qc_eyes_unknown', {}, 'look'])
    return result


def check_context(rows, teams=None, export=None):
    """Findings that depend on the other faces or on the settings: {(out, id): [finding, ...]}.
    teams: {id: team} when exports are sorted by team, else None.  export: (folder, layout, group of an id)."""
    result = {(row['out'], row['id']): [] for row in rows}

    def add(row, *finding):
        result[(row['out'], row['id'])].append(list(finding))

    missing, same = miniface_check.check(rows)
    for row in missing:
        add(row, INFO, 'mc_missing', {}, 'mini')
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
    # the scores close the list, the worst face first
    result.sort(key=lambda item: (ORDER[item[1]], item[2] == 'qc_score', item[3]['n'] if item[2] == 'qc_score' else 0))
    return result, len(checked)
