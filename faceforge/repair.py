"""Conservative repairs for missing local FTEX references."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

from pesfmt.ftex import Ftex
from .setupcheck import inspect_face_folder


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def candidates(folder, roots, issue):
    folder = Path(folder).resolve()
    prefix = 'missing texture ' + folder.name + '/'
    if not issue.startswith(prefix):
        return []
    name = issue[len(prefix):]
    if Path(name).name != name or '/' in name or '\\' in name or not name.lower().endswith('.ftex'):
        return []
    if issue not in inspect_face_folder(folder, roots)['issues']:
        return []
    expected = digest(folder / '#Win/face.fpk')
    matches = []
    for root in roots:
        source = Path(root).resolve() / folder.name
        if source.resolve() == folder or not (source / '#Win/face.fpk').is_file():
            continue
        texture = source / 'sourceimages/#windx11' / name
        if texture.is_file() and digest(source / '#Win/face.fpk') == expected:
            try:
                Ftex.read(texture).image()
            except Exception:
                continue
            matches.append(texture)
    if len({digest(path) for path in matches}) != 1:
        return []
    return matches


def restore_missing(folder, roots, issue, source, log):
    """Only create a missing referenced file from a verified identical FPK donor."""
    folder = Path(folder).resolve()
    source = Path(source).resolve()
    if source not in {path.resolve() for path in candidates(folder, roots, issue)}:
        raise ValueError('The selected source no longer matches the original FPK.')
    directory = folder / 'sourceimages/#windx11'
    target = directory / source.name
    if target.exists() or not target.resolve().is_relative_to(folder) or any(
            path.is_symlink() or getattr(path, 'is_junction', lambda: False)() for path in (directory, directory.parent)):
        raise ValueError('The destination already exists or is outside the face folder.')
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest(source):
        raise ValueError('Source changed during repair.')
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    event = {'date': datetime.now(timezone.utc).isoformat(), 'source': str(source), 'target': str(target),
             'sha256': hashlib.sha256(content).hexdigest()}
    with log.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(event, result='planned')) + '\n')
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        try:
            os.link(temporary, target)  # Atomic, fails if the destination now exists.
        except OSError:
            stream.write(json.dumps(dict(event, result='failed')) + '\n')
            raise
        finally:
            temporary.unlink(missing_ok=True)
        stream.write(json.dumps(dict(event, result='restored')) + '\n')
    return target
