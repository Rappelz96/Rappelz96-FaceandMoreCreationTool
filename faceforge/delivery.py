"""Export native PES face folders to arbitrary destinations."""
import os
import re
import shutil
import tempfile
import uuid
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def target_path(destination, player_id, name='', layout='C', group=''):
    """Folder the face of `player_id` is written to, and the export root (destination plus team folder)."""
    destination = Path(destination)
    if group:
        if group in ('.', '..') or re.search(r'[\\/:*?"<>|]', group):
            raise ValueError('Invalid group folder')
        destination = destination / group
    if not str(player_id).isdigit():
        raise ValueError('Invalid player ID')
    relative = Path('Asset/model/character/face/real') / player_id
    if layout == 'C':
        relative = Path(player_id)
    elif layout == 'B':
        safe = re.sub(r'[^\w-]+', '_', name or 'Player').strip('_') or 'Player'
        relative = Path(f'{safe}_{player_id}') / relative
    elif layout == 'D':
        relative = Path(player_id) / relative
    return destination / relative, destination


def export_player(source, destination, player_id, name='', layout='C', replace=False, group=''):
    """Copy <source>/<id> to destination in the chosen layout; group is an optional
    sub-folder (one per team) between destination and the layout."""
    source = Path(source)
    target, destination = target_path(destination, player_id, name, layout, group)
    player = source / player_id
    if not (player / '#Win/face.fpk').is_file():
        raise FileNotFoundError(player / '#Win/face.fpk')
    if os.path.normcase(str(target.resolve())) == os.path.normcase(str(player.resolve())):
        return target
    # Keep exports outside the source tree, including aliases and nested folders.
    if player.resolve() in target.resolve().parents:
        raise ValueError('Export destination is inside the player folder')
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not replace:
        raise FileExistsError(target)
    staging = Path(tempfile.mkdtemp(prefix='.faceforge-', dir=target.parent))
    backup = target.with_name(target.name + '.backup-' + uuid.uuid4().hex)
    try:
        shutil.copytree(player, staging / player_id)
        if target.exists():
            target.rename(backup)
        try:
            (staging / player_id).rename(target)
        except OSError:
            if backup.exists():
                backup.rename(target)
            raise
    finally:
        shutil.rmtree(staging)
    mini = source / 'minifaces' / f'player_{player_id}.dds'
    if mini.is_file():
        folder = destination / 'Minifaces/common/render/symbol/player'
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy2(mini, folder / f'{player_id}.dds')
    return target


def export_zip(rows, destination, layout='A'):
    destination = Path(destination)
    with tempfile.TemporaryDirectory(prefix='faceforge-export-') as scratch:
        for row in rows:
            export_player(row['out'], scratch, row['id'], row.get('name', ''), layout, group=row.get('group', ''))
        with tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.zip', delete=False) as handle:
            temporary = Path(handle.name)
        try:
            with ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as archive:
                root = Path(scratch)
                for path in sorted(root.rglob('*')):
                    if path.is_file():
                        archive.write(path, path.relative_to(root).as_posix())
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    return destination
