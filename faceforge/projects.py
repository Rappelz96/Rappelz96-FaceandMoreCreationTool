"""Versioned FaceForge projects with content-addressed snapshots."""
from functools import wraps
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import stat
from tempfile import NamedTemporaryFile, TemporaryDirectory
import uuid
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image

from .editor import write_json

FORMAT = 1
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.dds', '.jng'}
HEX = re.compile(r'[0-9a-f]{64}\Z')
LIMIT = 16 * 1024**3
MANIFEST_LIMIT = 16 * 1024**2
MAX_ENTRIES = 50000
SETTINGS = 'project.json'


def now():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def safe_path(value):
    """Use one portable path spelling, including on case-insensitive systems."""
    if not isinstance(value, str) or not value or len(value) > 1024:
        raise ValueError('invalid project path')
    path = PurePosixPath(value)
    if path.as_posix() != value or path.is_absolute() or any(
        item in ('..', '.') or item.endswith((' ', '.')) or PureWindowsPath(item).is_reserved()
        or any(ord(char) < 32 or char in '\\:*?"<>|' for char in item)
        for item in path.parts
    ) or not path.parts:
        raise ValueError('invalid project path: ' + value)
    return path


def local_path(root, relative):
    root = Path(root)
    target = root.joinpath(*safe_path(relative).parts)
    if not target.resolve().is_relative_to(root.resolve()) or any(
        entry.is_symlink() or getattr(entry, 'is_junction', lambda: False)()
        for entry in (target, *target.parents) if entry != root and root in entry.parents
    ):
        raise ValueError('unsafe project path: ' + relative)
    return target


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{32}', value):
        raise ValueError('invalid project identifier')
    return value


def validate(data):
    if not isinstance(data, dict) or type(data.get('format')) is not int or data['format'] != FORMAT:
        raise ValueError('unsupported project format')
    identifier(data.get('id'))
    for key in ('created', 'modified'):
        stamp = data.get(key)
        if not isinstance(stamp, str) or datetime.fromisoformat(stamp).utcoffset() is None:
            raise ValueError('invalid project date')
    for key, limit in (('name', 120), ('description', 4000), ('player', 120), ('category', 120)):
        if not isinstance(data.get(key), str) or len(data[key]) > limit:
            raise ValueError('invalid project field: ' + key)
    if not data['name'].strip():
        raise ValueError('empty project name')
    if not isinstance(data.get('player_id'), str) or (data['player_id'] and not re.fullmatch(r'[0-9]{1,12}', data['player_id'])):
        raise ValueError('invalid player ID')
    if type(data.get('favorite')) is not bool or type(data.get('completed')) is not bool:
        raise ValueError('invalid project status')
    if not isinstance(data.get('state'), dict) or not isinstance(data.get('files'), dict):
        raise ValueError('invalid project state')
    files = data['files']
    if len(files) > MAX_ENTRIES:
        raise ValueError('too many files')
    seen = set()
    for path, digest in files.items():
        relative = safe_path(path)
        key = relative.as_posix().casefold()
        if key in seen or not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError('invalid file entry: ' + path)
        seen.add(key)
    if any(str(parent).casefold() in seen for path in files for parent in PurePosixPath(path).parents):
        raise ValueError('file and folder collide')
    state = data['state']
    for key in ('photo', 'source_photo'):
        if state.get(key) and safe_path(state[key]).parts[0] != 'photos':
            raise ValueError('invalid photo reference')
    sides = state.get('sides', [])
    if not isinstance(sides, list):
        raise ValueError('invalid side photos')
    for path in sides:
        if safe_path(path).parts[0] != 'photos':
            raise ValueError('invalid side photo reference')
    assets = state.get('assets', {})
    if not isinstance(assets, dict) or set(assets) - {'base', 'hair'}:
        raise ValueError('invalid asset manifest')
    for path in assets.values():
        if safe_path(path).parts[0] != 'assets':
            raise ValueError('invalid asset reference')
    options = state.get('options', {})
    if not isinstance(options, dict) or any(type(value) not in (str, bool, int)
                                            for value in options.values()):
        raise ValueError('invalid project options')
    for key in ('base', 'hair'):
        value = options.get(key, '')
        if not isinstance(value, str):
            raise ValueError('invalid donor reference')
        if value.startswith('assets/') and safe_path(value).parts[0] != 'assets':
            raise ValueError('invalid donor reference')
    external = state.get('external', [])
    if not isinstance(external, list) or any(role not in ('base', 'hair') for role in external):
        raise ValueError('invalid dependency list')
    draft = state.get('draft')
    if draft is not None:
        validate_draft(draft)
    if state.get('face_id') and not re.fullmatch(r'[0-9]{1,12}', str(state['face_id'])):
        raise ValueError('invalid face reference')
    return data


def validate_draft(draft):
    from math import isfinite
    from .editor import CONTROLS

    if not isinstance(draft, dict) or not isinstance(draft.get('values'), dict):
        raise ValueError('invalid editor draft')
    allowed = {key for key, _, _ in CONTROLS}
    for key, value in draft['values'].items():
        if key not in allowed or type(value) not in (int, float) or not isfinite(value):
            raise ValueError('invalid draft parameter')
    view = draft.get('viewport', {})
    if not isinstance(view, dict):
        raise ValueError('invalid viewport')
    zoom = view.get('zoom')
    pan = view.get('pan', [0, 0])
    divider = view.get('divider', .5)
    if (zoom is not None and (type(zoom) not in (int, float) or not .05 <= zoom <= 8)
            or not isinstance(pan, (list, tuple)) or len(pan) != 2
            or any(type(value) not in (int, float) or not isfinite(value) for value in pan)
            or type(divider) not in (int, float) or not 0 <= divider <= 1
            or view.get('mode', 'off') not in ('off', 'side', 'split')):
        raise ValueError('invalid viewport')

    def brushes(groups):
        return (isinstance(groups, (list, tuple)) and len(groups) == 2
                and all(isinstance(group, (list, tuple)) and all(isinstance(stroke, dict) for stroke in group)
                        for group in groups))

    if not brushes(draft.get('retouch', ((), ()))):
        raise ValueError('invalid retouch draft')
    brush_states = draft.get('history_brushes', ())
    if (not isinstance(brush_states, (list, tuple)) or len(brush_states) > 128
            or not all(brushes(groups) for groups in brush_states)):
        raise ValueError('invalid history brush states')

    def history_brushes(value):
        return 0 <= value < len(brush_states) if type(value) is int else brushes(value)

    for key in ('undo', 'redo'):
        history = draft.get(key, [])
        if (not isinstance(history, (tuple, list)) or len(history) > 64
                or any(not isinstance(item, (list, tuple)) or len(item) != 2
                       or not isinstance(item[0], (list, tuple)) or len(item[0]) != len(CONTROLS)
                       or any(type(value) not in (int, float) or not isfinite(value) for value in item[0])
                       or not history_brushes(item[1]) for item in history)):
            raise ValueError('invalid editor history')
    build = draft.get('build', ())
    if not isinstance(build, (list, tuple)) or any(not isinstance(value, (str, bool)) for value in build):
        raise ValueError('invalid build draft')
    if draft.get('build_codes') and (len(build) not in (9, 10, 11, 12) or build[6] not in ('auto', 'photo', 'donor')):
        raise ValueError('invalid build codes')



def load_json(path):
    with path.open('rb') as stream:
        data = stream.read(MANIFEST_LIMIT + 1)
    if len(data) > MANIFEST_LIMIT:
        raise ValueError('project metadata is too large')
    return json.loads(data)


def hash_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def files_under(root):
    root = Path(root)
    for folder, dirs, names in os.walk(root, followlinks=False):
        for name in sorted(dirs + names):
            child = Path(folder, name)
            relative = child.relative_to(root).as_posix()
            local_path(root, relative)
            if child.is_file():
                yield relative, child
            elif not child.is_dir():
                raise ValueError('unsupported file: ' + relative)


def serialized(method):
    @wraps(method)
    def locked(project, *args, **kwargs):
        acquired = project.acquire()
        try:
            return method(project, *args, **kwargs)
        finally:
            if acquired:
                project.release()
    return locked


def upgrade_manifest(raw):
    """Upgrade the legacy preliminary manifest without guessing future formats."""
    if not isinstance(raw, dict) or type(raw.get('format')) is not int or raw['format'] != 0:
        return validate(raw)
    upgraded = dict(raw)
    upgraded.update(format=FORMAT, favorite=raw.get('favorite', False),
                    completed=raw.get('completed', False))
    for key in ('description', 'player', 'player_id', 'category'):
        upgraded.setdefault(key, '')
    return validate(upgraded)


class Project:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.workspace = self.path / 'work'
        self._fingerprints = {}
        self._lease = None

    def acquire(self):
        if self._lease is not None:
            return False
        locks = self.path.parent / '.locks'
        locks.mkdir(exist_ok=True)
        handle = local_path(locks, self.path.name + '.lock').open('a+b')
        try:
            handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            handle.close()
            raise OSError('project is open in another FaceForge session') from error
        self._lease = handle
        return True

    def release(self):
        if self._lease is not None:
            self._lease.close()
            self._lease = None

    @serialized
    def migrate(self):
        path = local_path(self.path, SETTINGS)
        data = load_json(path)
        upgraded = upgrade_manifest(data)
        if data.get('format') != FORMAT:
            backup = self.path / '.pre-migration-v0.json'
            if not backup.exists():
                write_json(backup, data)
            self.checkpoint('backup', 'before migration', upgraded)
            write_json(path, upgraded)
        return upgraded

    @classmethod
    def create(cls, folder, *, name, description='', player='', player_id='', category='', state=None):
        folder = Path(folder).resolve()
        project_id = uuid.uuid4().hex
        project = cls(folder / project_id)
        stamp = now()
        data = validate(dict(format=FORMAT, id=project_id, name=name.strip(), description=description,
                             player=player, player_id=player_id, category=category, created=stamp,
                             modified=stamp, favorite=False, completed=False, state=state or {}, files={}))
        project.path.mkdir()
        (project.path / 'objects').mkdir()
        project.workspace.mkdir()
        write_json(project.path / SETTINGS, data)
        return project

    def read(self):
        return upgrade_manifest(load_json(local_path(self.path, SETTINGS)))

    def object_path(self, digest):
        if not isinstance(digest, str) or not HEX.fullmatch(digest):
            raise ValueError('invalid object hash')
        return local_path(self.path, f'objects/{digest}')

    def put(self, source, relative):
        entry = source.stat()
        fingerprint = (entry.st_size, entry.st_mtime_ns, entry.st_ctime_ns, entry.st_ino)
        old = self._fingerprints.get(relative)
        if old and old[0] == fingerprint and self.object_path(old[1]).is_file():
            return old[1]
        objects = self.path / 'objects'
        with NamedTemporaryFile(dir=objects, delete=False) as handle:
            temporary = Path(handle.name)
        try:
            shutil.copyfile(source, temporary)
            last = source.stat()
            if (last.st_size, last.st_mtime_ns, last.st_ctime_ns, last.st_ino) != fingerprint:
                raise OSError('project file changed while saving: ' + relative)
            digest = hash_file(temporary)
            target = self.object_path(digest)
            if not target.exists():
                os.replace(temporary, target)
            self._fingerprints[relative] = (fingerprint, digest)
            return digest
        finally:
            temporary.unlink(missing_ok=True)

    @serialized
    def save(self, state, *, metadata=None):
        before = self.read()
        files = {path: self.put(file, path) for path, file in files_under(self.workspace)
                 if include_work_file(path)}
        # Normalize tuples to JSON arrays before comparing with the saved manifest.
        state = json.loads(json.dumps(state, allow_nan=False))
        new = dict(before, files=files, state=state)
        if metadata:
            new.update({key: value for key, value in metadata.items()
                        if key in ('name', 'description', 'player', 'player_id', 'category', 'favorite', 'completed')})
        if before == new:
            return False
        new['modified'] = now()
        validate(new)
        if len(json.dumps(new, ensure_ascii=False, indent=2).encode('utf-8')) > MANIFEST_LIMIT:
            raise ValueError('project metadata is too large')
        write_json(self.path / SETTINGS, new)
        return True

    @serialized
    def edit(self, **fields):
        before = self.read()
        changed = dict(before, **{key: value for key, value in fields.items()
                                  if key in ('name', 'description', 'player', 'player_id', 'category', 'favorite', 'completed')})
        if changed != before:
            changed['modified'] = now()
            validate(changed)
            self.checkpoint('backup', 'metadata', before)
            write_json(self.path / SETTINGS, changed)

    @serialized
    def checkpoint(self, kind, name, data=None):
        if kind not in ('version', 'backup') or not isinstance(name, str) or len(name) > 120 or not name.strip():
            raise ValueError('invalid checkpoint')
        key = uuid.uuid4().hex
        folder = local_path(self.path, kind)
        folder.mkdir(exist_ok=True)
        record = dict(id=key, name=name, date=now(), manifest=data if data is not None else self.read())
        write_json(folder / (key + '.json'), record)
        return record

    def checkpoints(self, kind):
        if kind not in ('version', 'backup'):
            raise ValueError('invalid checkpoint kind')
        folder = local_path(self.path, kind)
        records = []
        for path in folder.glob('*.json'):
            try:
                records.append(self.read_checkpoint(kind, path.stem))
            except (OSError, ValueError, KeyError) as error:
                records.append(dict(id=path.stem, date='', name=path.name, error=str(error)))
        return sorted(records, key=lambda record: record['date'], reverse=True)

    def read_checkpoint(self, kind, key):
        if kind not in ('version', 'backup'):
            raise ValueError('invalid checkpoint kind')
        record = load_json(local_path(self.path, f'{kind}/{identifier(key)}.json'))
        if (not isinstance(record, dict) or record.get('id') != key
                or not isinstance(record.get('name'), str) or not isinstance(record.get('date'), str)
                or datetime.fromisoformat(record['date']).utcoffset() is None):
            raise ValueError('invalid checkpoint')
        record['manifest'] = upgrade_manifest(record.get('manifest'))
        return record

    def integrity(self, data=None):
        try:
            data = self.read() if data is None else validate(data)
        except (OSError, ValueError, KeyError) as error:
            return 'ERROR', [str(error)]
        errors, warnings = [], []
        for digest in set(data['files'].values()):
            try:
                if hash_file(self.object_path(digest)) != digest:
                    errors.append('SHA-256: ' + digest)
            except OSError:
                errors.append('SHA-256: ' + digest)
        state, files = data['state'], data['files']
        for path in [state.get('photo'), state.get('source_photo'), *state.get('sides', [])]:
            if path and path not in files:
                errors.append(path)
            elif path:
                try:
                    with Image.open(self.object_path(files[path])) as image:
                        image.verify()
                except (OSError, ValueError, Image.DecompressionBombError):
                    errors.append(path)
        pid = state.get('face_id')
        if pid:
            model = f'output/{pid}/#Win/face.fpk'
            info = f'output/{pid}_info.json'
            if state.get('built'):
                for path in (model, info):
                    if path not in files:
                        errors.append(path)
                if info in files:
                    try:
                        if not isinstance(load_json(self.object_path(files[info])), dict):
                            errors.append(info)
                    except (OSError, ValueError):
                        errors.append(info)
            if state.get('built') and f'output/_original/{pid}/face.fpk' not in files:
                warnings.append(f'output/_original/{pid}/face.fpk')
        for path in state.get('assets', {}).values():
            if path + '/#Win/face.fpk' not in files:
                warnings.append(path)
        warnings.extend(str(role) for role in state.get('external', []) if role in ('base', 'hair'))
        return ('ERROR', errors + warnings) if errors else ('WARNING', warnings) if warnings else ('OK', [])

    @serialized
    def materialize(self, data=None):
        data = self.read() if data is None else validate(data)
        status, issues = self.integrity(data)
        if status == 'ERROR':
            raise ValueError('\n'.join(issues))
        with TemporaryDirectory(prefix='.open-', dir=self.path) as staging:
            temporary = Path(staging)
            target = temporary / 'next'
            target.mkdir()
            for path, digest in data['files'].items():
                file = local_path(target, path)
                file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.object_path(digest), file)
            previous = temporary / 'previous'
            if self.workspace.exists():
                self.workspace.rename(previous)
            try:
                target.rename(self.workspace)
            except OSError:
                if previous.exists():
                    previous.rename(self.workspace)
                raise
        self._fingerprints.clear()
        return data

    @serialized
    def restore(self, kind, key):
        data = self.read_checkpoint(kind, key)['manifest']
        current = self.read()
        status, issues = self.integrity(data)
        if status == 'ERROR':
            raise ValueError('\n'.join(issues))
        self.checkpoint('backup', 'before restore', current)
        restored = dict(data, modified=now(), id=current['id'], created=current['created'])
        self.materialize(restored)
        try:
            write_json(self.path / SETTINGS, restored)
        except OSError:
            self.materialize(current)
            raise
        return restored

    @serialized
    def repair(self):
        """Recover missing/corrupt objects from matching working copies only."""
        repaired = []
        for relative, digest in self.read()['files'].items():
            live = local_path(self.workspace, relative)
            target = self.object_path(digest)
            if live.is_file() and (not target.is_file() or hash_file(target) != digest) and hash_file(live) == digest:
                with NamedTemporaryFile(dir=target.parent, delete=False) as handle:
                    temporary = Path(handle.name)
                try:
                    shutil.copyfile(live, temporary)
                    if hash_file(temporary) == digest:
                        os.replace(temporary, target)
                        repaired.append(relative)
                finally:
                    temporary.unlink(missing_ok=True)
        return repaired

    @serialized
    def prune(self, days):
        deadline = datetime.now(timezone.utc) - timedelta(days=days)
        referenced = set(self.read()['files'].values())
        for kind in ('backup', 'version'):
            for record in self.checkpoints(kind):
                if 'error' in record:
                    # An unreadable manifest could still refer to objects.
                    return
                if kind == 'backup' and datetime.fromisoformat(record['date']) < deadline:
                    local_path(self.path, 'backup/' + record['id'] + '.json').unlink(missing_ok=True)
                else:
                    referenced.update(record['manifest']['files'].values())
        for file in local_path(self.path, 'objects').iterdir():
            if HEX.fullmatch(file.name) and file.name not in referenced:
                file.unlink(missing_ok=True)

    @serialized
    def export(self, target):
        manifest = self.read()
        checkpoints = []
        for kind in ('version', 'backup'):
            for record in self.checkpoints(kind):
                if 'error' in record:
                    raise ValueError(record['error'])
                checkpoints.append((kind, record))
        digests = {digest for data in [manifest, *(record['manifest'] for _, record in checkpoints)]
                   for digest in data['files'].values()}
        target = Path(target)
        if target.resolve().is_relative_to(self.path):
            raise ValueError('archive destination is inside the project')
        with NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            temporary = Path(handle.name)
        try:
            with ZipFile(temporary, 'w', compression=ZIP_DEFLATED, compresslevel=3) as archive:
                archive.writestr(SETTINGS, json.dumps(manifest, ensure_ascii=False, allow_nan=False))
                for kind, record in checkpoints:
                    archive.writestr(f"{kind}/{record['id']}.json", json.dumps(record, ensure_ascii=False))
                for digest in sorted(digests):
                    source = self.object_path(digest)
                    if hash_file(source) != digest:
                        raise ValueError('SHA-256: ' + digest)
                    archive.write(source, 'objects/' + digest)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    @classmethod
    def import_archive(cls, folder, archive_path):
        folder = Path(folder).resolve()
        with TemporaryDirectory(prefix='.import-', dir=folder) as scratch:
            project = cls(Path(scratch) / uuid.uuid4().hex)
            project.path.mkdir()
            with ZipFile(archive_path) as archive:
                entries = archive.infolist()
                keys = set()
                if len(entries) > MAX_ENTRIES or sum(entry.file_size for entry in entries) > LIMIT:
                    raise ValueError('project archive exceeds limits')
                for entry in entries:
                    name = entry.filename
                    safe_path(name)
                    if (name.casefold() in keys or entry.is_dir() or stat.S_ISLNK(entry.external_attr >> 16)
                            or not (name == SETTINGS or re.fullmatch(r'objects/[0-9a-f]{64}', name)
                                    or re.fullmatch(r'(version|backup)/[0-9a-f]{32}\.json', name))):
                        raise ValueError('invalid archive entry: ' + name)
                    keys.add(name.casefold())
                    if name.endswith('.json') and entry.file_size > MANIFEST_LIMIT:
                        raise ValueError('project metadata is too large')
                    destination = local_path(project.path, name)
                    destination.parent.mkdir(exist_ok=True)
                    with archive.open(entry) as source, destination.open('xb') as target:
                        shutil.copyfileobj(source, target, 1024 * 1024)
            current = project.migrate()
            # Every imported copy has its own identity, even in a different project root.
            imported_id = uuid.uuid4().hex
            for kind in ('version', 'backup'):
                for record in project.checkpoints(kind):
                    if 'error' in record:
                        raise ValueError(record['error'])
                    status, issues = project.integrity(record['manifest'])
                    if status == 'ERROR':
                        raise ValueError('\n'.join(issues))
                    if imported_id != current['id']:
                        record['manifest']['id'] = imported_id
                        write_json(project.path / kind / (record['id'] + '.json'), record)
            project.materialize(current)
            (project.path / 'objects').mkdir(exist_ok=True)
            current['id'] = imported_id
            write_json(project.path / SETTINGS, current)
            destination = folder / imported_id
            if destination.exists():
                raise FileExistsError(destination)
            project.path.rename(destination)
        return cls(destination)

    def duplicate(self, folder, name):
        with TemporaryDirectory(prefix='faceforge-copy-') as scratch:
            archive = Path(scratch) / 'project.ffproject'
            self.export(archive)
            project = self.import_archive(folder, archive)
        data = project.read()
        data.update(name=name.strip(), created=now(), modified=now())
        write_json(project.path / SETTINGS, validate(data))
        return project

    @serialized
    def trash(self):
        folder = self.path.parent / '.trash'
        folder.mkdir(exist_ok=True)
        target = folder / (self.path.name + '-' + uuid.uuid4().hex)
        return self.path.rename(target)


def include_work_file(path):
    parts = PurePosixPath(path).parts
    return (parts[0] in ('photos', 'assets', 'output')
            and not any(part.startswith('.') for part in parts)
            and not (parts[0] == 'output' and len(parts) > 1 and parts[1] in ('logs', '_retouch')))


def compare(first, second):
    a, b = first['files'], second['files']
    return sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys()), sorted(
        path for path in a.keys() & b.keys() if a[path] != b[path])
