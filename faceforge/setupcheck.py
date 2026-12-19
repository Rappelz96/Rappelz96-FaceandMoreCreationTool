"""Checks for the setup assistant: find face folders, count heads, test files."""
import os
import re
import shutil
import datetime

SKIP = {'sourceimages', '#win', '#windx11', 'runtime', '.git', '__pycache__', 'common', 'sound', 'stadium'}


def count_faces(root):
    """Number of heads <root>/<id>/#Win/face.fpk."""
    n = 0
    try:
        for e in os.scandir(root):
            if e.is_dir() and os.path.exists(os.path.join(e.path, '#Win', 'face.fpk')):
                n += 1
    except OSError:
        return 0
    return n


def find_face_roots(path, max_depth=7, limit=20):
    """Face folders (…/face/real with heads) at or below path."""
    path = os.path.normpath(path)
    if count_faces(path):
        return [path]
    found = []
    base = path.rstrip(os.sep).count(os.sep)
    for r, dirs, _ in os.walk(path):
        depth = r.count(os.sep) - base
        low = r.lower().replace('/', '\\')
        if low.endswith('\\face\\real'):
            if count_faces(r):
                found.append(r)
            dirs[:] = []
            continue
        if depth >= max_depth or len(found) >= limit:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d.lower() not in SKIP]
    return found


def find_head(roots, hid):
    for r in roots:
        d = os.path.join(r, str(hid).strip())
        if os.path.exists(os.path.join(d, '#Win', 'face.fpk')):
            return d
    return None


def writable(path):
    try:
        os.makedirs(path, exist_ok=True)
        t = os.path.join(path, '.schreibtest')
        open(t, 'w').close()
        os.remove(t)
        return True
    except OSError:
        return False


def inspect_face_folder(face_dir, roots=()):
    """Check a PES face folder's archive, models and referenced local FTEX files."""
    from pesfmt import FaceFpk
    from pesfmt.ftex import Ftex

    face_dir = os.path.abspath(face_dir)
    pid = os.path.basename(face_dir)
    issues = []
    fpk_path = os.path.join(face_dir, '#Win', 'face.fpk')
    if not os.path.isfile(fpk_path):
        return {'id': pid, 'path': face_dir, 'issues': ['missing #Win/face.fpk']}
    try:
        face = FaceFpk.read(fpk_path)
        names = face.model_names()
        if not any(n.lower() == 'face_high.fmdl' for n in names):
            issues.append('missing face_high.fmdl')
        if not names:
            issues.append('no FMDL models in face.fpk')
        checked = set()
        for name in names:
            model = face.model(name)
            for texture_path in model.texture_paths():
                normalized = texture_path.replace('\\', '/')
                if not normalized.lower().endswith('.ftex') or '/sourceimages/' not in normalized.lower():
                    continue
                match = re.search(r'/face/real/([^/]+)/sourceimages/', normalized, re.I)
                texture_id = match.group(1) if match else pid
                if texture_id in ('.', '..') or any(char in texture_id for char in '\\:*?'):
                    issues.append(f'invalid texture reference {normalized}')
                    continue
                stem = os.path.basename(normalized)
                key = (texture_id, stem.lower())
                if key in checked:
                    continue
                checked.add(key)
                candidates = []
                if texture_id == pid:
                    candidates.append(os.path.join(face_dir, 'sourceimages', '#windx11', stem))
                else:
                    for root in roots:
                        candidates.append(os.path.join(root, texture_id, 'sourceimages', '#windx11', stem))
                texture_file = next((p for p in candidates if os.path.isfile(p)), None)
                if not texture_file:
                    issues.append(f'missing texture {texture_id}/{stem}')
                    continue
                try:
                    Ftex.read(texture_file)
                except Exception as ex:
                    issues.append(f'broken texture {texture_id}/{stem}: {ex}')
    except Exception as ex:
        issues.append(f'invalid face.fpk or model: {ex}')
    return {'id': pid, 'path': face_dir, 'issues': issues}


def scan_face_folders(roots, on_progress=None):
    """Inspect numeric player folders from configured face/real roots."""
    folders = []
    for root in dict.fromkeys(os.path.abspath(os.path.normpath(r)) for r in roots if r):
        try:
            folders.extend(os.path.join(root, e.name) for e in os.scandir(root)
                           if e.is_dir() and e.name.isdigit())
        except OSError:
            continue
    folders = list(dict.fromkeys(folders))
    results = []
    for i, folder in enumerate(folders, 1):
        results.append(inspect_face_folder(folder, roots))
        if on_progress:
            on_progress(i, len(folders))
    return results


def quarantine_incomplete(results):
    """Move incomplete player folders to a dated sibling backup; never delete."""
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    moved, errors = [], []
    backups = set()
    for result in results:
        if not result.get('issues') or not os.path.isdir(result['path']):
            continue
        root = os.path.dirname(result['path'])
        backup = os.path.join(os.path.dirname(root), f'FaceForge-Incomplete-Backup_{stamp}')
        os.makedirs(backup, exist_ok=True)
        backups.add(backup)
        dest = os.path.join(backup, os.path.basename(result['path']))
        suffix = 1
        while os.path.exists(dest):
            suffix += 1
            dest = os.path.join(backup, f"{os.path.basename(result['path'])}_{suffix}")
        try:
            shutil.move(result['path'], dest)
            moved.append(dest)
        except OSError as ex:
            errors.append(f"{result['id']}: {ex}")
    return moved, errors, sorted(backups)
