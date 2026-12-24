"""Import a face pack the user downloaded as a ZIP: only face folders are unpacked, into a new folder of their own.

A face folder is one that holds #Win/face.fpk. Nothing existing is overwritten, entries that would leave the target
folder are refused, and only the file types of a face are written."""
import shutil
import zipfile
from pathlib import Path, PurePosixPath

TYPES = {'.fpk', '.fpkd', '.ftex', '.ftexs', '.bin', '.xml', '.dds'}
MAX_BYTES = 8 * 1024 ** 3                    # unpacked size of one import
MAX_FILES = 200000


class PackZipError(ValueError):
    """args[0] is one of: unreadable, empty, unsafe, large, space."""


def _parts(name):
    path = PurePosixPath(name.replace('\\', '/'))
    parts = path.parts
    if path.is_absolute() or any(p == '..' or ':' in p or p.rstrip('. ') != p for p in parts):
        raise PackZipError('unsafe', name)
    return parts


def plan(archive):
    """{face folder name: [(ZipInfo, path inside the face folder), ...]} of an open ZipFile."""
    files = [(info, _parts(info.filename)) for info in archive.infolist() if not info.is_dir()]
    roots = sorted({parts[:-2] for _, parts in files
                    if len(parts) >= 3 and parts[-2].casefold() == '#win' and parts[-1].casefold() == 'face.fpk'})
    faces, taken = {}, set()
    for root in roots:
        name = root[-1]
        number = 2
        while name.casefold() in taken:
            name, number = f'{root[-1]}_{number}', number + 1
        taken.add(name.casefold())
        faces[name] = [(info, parts[len(root):]) for info, parts in files
                       if parts[:len(root)] == root and PurePosixPath(parts[-1]).suffix.lower() in TYPES]
    return faces


def free_folder(destination, name):
    """destination/name, or name_2, name_3 ...: the first that does not exist yet."""
    folder, number = Path(destination) / name, 2
    while folder.exists():
        folder, number = Path(destination) / f'{name}_{number}', number + 1
    return folder


def import_pack(source, destination, progress=lambda done, total: None):
    """Unpack the faces of `source` into a new folder below `destination`; returns (folder, number of faces)."""
    source, destination = Path(source), Path(destination)
    try:
        with zipfile.ZipFile(source) as archive:
            faces = plan(archive)
            if not faces:
                raise PackZipError('empty')
            entries = [(name, info, inner) for name, items in faces.items() for info, inner in items]
            size = sum(info.file_size for _, info, _ in entries)
            if size > MAX_BYTES or len(entries) > MAX_FILES:
                raise PackZipError('large')
            destination.mkdir(parents=True, exist_ok=True)
            if size + 100 * 1024 ** 2 > shutil.disk_usage(destination).free:
                raise PackZipError('space')
            target = free_folder(destination, source.stem.strip(' .') or 'pack')
            work = free_folder(destination, target.name + '.partial')
            try:
                for done, (name, info, inner) in enumerate(entries, 1):
                    path = work.joinpath(name, *inner)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info) as stream, open(path, 'xb') as out:
                        shutil.copyfileobj(stream, out, 1024 * 1024)
                    progress(done, len(entries))
                work.rename(target)
            finally:
                shutil.rmtree(work, ignore_errors=True)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError) as error:   # damaged or protected ZIP
        raise PackZipError('unreadable', str(error)) from error
    return target, len(faces)
