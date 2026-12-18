"""Install a local FaceForge update archive and back up overwritten files."""
import argparse
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
from zipfile import ZipFile

ROOT_FILES = {'faceforge.pyw', 'readme.md', 'changelog.md', 'requirements.txt',
              'start_faceforge.bat', 'update.bat', 'drittanbieter-lizenzen.txt'}
CODE_DIRS = {'faceforge', 'pesfmt', 'tools', 'lang', 'assets', 'docs', 'models'}


def install(root, archive):
    root = root.resolve()
    with tempfile.TemporaryDirectory(prefix='faceforge-update-') as scratch:
        staging = Path(scratch)
        paths = {}
        with ZipFile(archive) as source:
            for entry in source.infolist():
                path = PurePosixPath(entry.filename)
                if (path.is_absolute() or any(
                        part in ('.', '..') or ':' in part or '\\' in part
                        or part.endswith((' ', '.')) or Path(part).is_reserved()
                        for part in path.parts)
                        or stat.S_ISLNK(entry.external_attr >> 16)):
                    raise ValueError(f'Invalid update path: {entry.filename}')
                if entry.is_dir():
                    continue
                key = str(path).lower()
                if not (key in ROOT_FILES or len(path.parts) > 1 and path.parts[0].lower() in CODE_DIRS):
                    raise ValueError(f'Unexpected update file: {path}')
                if key in paths:
                    raise ValueError(f'Duplicate update file: {path}')
                paths[key] = path
                target = staging.joinpath(*path.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with source.open(entry) as reader, target.open('wb') as writer:
                    shutil.copyfileobj(reader, writer)
        if 'faceforge.pyw' not in paths:
            raise ValueError('The ZIP does not contain FaceForge.pyw at its root.')
        backup = Path(tempfile.mkdtemp(prefix='update-backup-', dir=root))
        applied = []
        try:
            for path in paths.values():
                target = root.joinpath(*path.parts)
                if not target.resolve().is_relative_to(root) or target.is_symlink():
                    raise ValueError(f'Invalid installation path: {target}')
                target.parent.mkdir(parents=True, exist_ok=True)
                saved = backup.joinpath(*path.parts)
                existed = target.exists()
                if existed:
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, saved)
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
                    tmp = Path(temp.name)
                try:
                    shutil.copy2(staging.joinpath(*path.parts), tmp)
                    os.replace(tmp, target)
                finally:
                    tmp.unlink(missing_ok=True)
                applied.append((target, saved if existed else None))
        except Exception:
            for target, saved in reversed(applied):
                if saved is not None:
                    os.replace(saved, target)
                else:
                    target.unlink()
            raise
    print(f'Update installed. Backup: {backup}')


def main():
    parser = argparse.ArgumentParser(description='Close FaceForge before running this update.')
    parser.add_argument('archive', nargs='?', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    downloads = root / 'Downloads'
    downloads.mkdir(exist_ok=True)
    candidates = sorted(downloads.glob('Rappelz96-*-Update.zip'))
    if args.archive is None and len(candidates) != 1:
        parser.error('Put exactly one Rappelz96-*-Update.zip in Downloads.')
    archive = (args.archive or candidates[0]).resolve(strict=True)
    install(root, archive)
    if archive.parent == downloads.resolve():
        archive.unlink()
    print('Done / Fertig.')


if __name__ == '__main__':
    main()
