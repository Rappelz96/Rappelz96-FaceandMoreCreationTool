"""Checks before an export: nothing is written, nothing is changed.

Findings are (level, code, params); level 'error' stops the export, 'warning' asks the user first.
Face contents (archive, models, textures) are checked by setupcheck.inspect_face_folder, the target
folder is computed by delivery.target_path, so this module adds no second implementation of either."""
import os
from pathlib import Path

from .delivery import target_path
from .setupcheck import inspect_face_folder

ERROR, WARNING = 'error', 'warning'


def _writable_parent(path):
    """Nearest existing parent of path accepts new files (checked without creating anything)."""
    path = Path(path)
    while not path.exists():
        if path.parent == path:
            return False
        path = path.parent
    return path.is_dir() and os.access(path, os.W_OK)


def check_export(rows, destination, layout='C', replace=False, as_zip=False, roots=(), inspect=inspect_face_folder):
    """rows: dicts with id, out, optional name/group. destination: folder, or the zip file when as_zip.
    Returns (findings, targets) where targets lists the folder each face will be written to."""
    findings, targets, seen = [], [], set()
    roots = tuple(roots)
    for row in rows:
        pid = str(row.get('id', ''))
        if pid in seen:
            findings.append((ERROR, 'duplicate', {'id': pid}))
            continue
        seen.add(pid)
        try:
            target, _root = target_path(destination if not as_zip else '.', pid, row.get('name', ''),
                                        'A' if as_zip else layout, row.get('group', ''))
        except ValueError:
            findings.append((ERROR, 'invalid_id', {'id': pid}))
            continue
        face = Path(row['out']) / pid
        result = inspect(str(face), roots + (str(row['out']),))
        for issue in result['issues']:
            findings.append((ERROR, 'face_issue', {'id': pid, 'detail': issue}))
        if as_zip:
            continue
        targets.append(str(target))
        try:
            inside = face.resolve() in target.resolve().parents
        except OSError:
            inside = False
        if inside:
            findings.append((ERROR, 'inside', {'id': pid}))
        elif target.exists():
            findings.append((WARNING if replace else ERROR, 'replace' if replace else 'exists',
                             {'id': pid, 'path': str(target)}))
    probe = Path(destination).parent if as_zip else Path(destination)
    if not _writable_parent(probe):
        findings.append((ERROR, 'no_write', {'path': str(probe)}))
    return findings, targets
