"""Prepare a FaceForge player for editing with Blender's PES Face/Hair Modifier."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from pesfmt import FaceFpk

from .setupcheck import inspect_face_folder


_EDITABLE = ('face_high.fmdl', 'hair_high.fmdl', 'oral.fmdl', 'oral_high.fmdl', 'face_diff.bin')


def export_blender_zip(player, destination, instructions=''):
    """Write the native bundle and unpacked model files without changing the player."""
    player, destination = Path(player), Path(destination)
    if destination.suffix.lower() != '.zip':
        raise ValueError('Der Blender-Export braucht die Dateiendung .zip.')
    player_id = player.name
    win = player / '#Win'
    package = win / 'face.fpk'
    if not package.is_file():
        raise FileNotFoundError(package)
    report = inspect_face_folder(player)
    if report['issues']:
        raise ValueError('\n'.join(report['issues']))
    face = FaceFpk.read(package)
    names = {name.lower(): name for name in face.fpk.names()}
    textures = player / 'sourceimages' / '#windx11'
    readme = (
        f'FaceForge Blender workspace - {player_id}\n\n'
        'Extract this ZIP into its own folder. In Blender with PES Face/Hair Modifier installed, '
        f'open PES Tools > Extract Face.Fpk and select {player_id}/#Win/face.fpk. '
        'The original FTEX textures are in the matching sourceimages folder.\n\n'
        'The individual native models are also available under #Win/face_fpk. Keep the PES skeleton, '
        'material settings and texture paths when editing a hairstyle. Use the add-on to export the '
        'edited PES package.\n'
    )
    if instructions:
        readme = instructions + '\n\n' + readme
    with NamedTemporaryFile(dir=destination.parent, suffix='.zip', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with ZipFile(temporary, 'w', compression=ZIP_DEFLATED) as archive:
            archive.writestr('Blender-README.txt', readme)
            archive.write(package, f'{player_id}/#Win/face.fpk')
            extra = win / 'face.fpkd'
            if extra.is_file():
                archive.write(extra, f'{player_id}/#Win/face.fpkd')
            for name in _EDITABLE:
                if name in names:
                    archive.writestr(f'{player_id}/#Win/face_fpk/{name}', face.fpk.get(names[name]))
            if textures.is_dir():
                for texture in sorted(textures.iterdir()):
                    if texture.is_file() and texture.suffix.lower() == '.ftex':
                        archive.write(texture, f'{player_id}/sourceimages/#windx11/{texture.name}')
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def import_blender_copy(player, destination, roots=()):
    """Validate a native Blender add-on export and make a separate PES working copy."""
    from .delivery import export_player
    player, destination = Path(player), Path(destination)
    if not player.name.isdecimal():
        raise ValueError('PES ID')
    target = destination / player.name
    if target.exists() or player.resolve() in (destination.resolve(), *destination.resolve().parents):
        raise FileExistsError(target)
    report = inspect_face_folder(player, roots)
    if report['issues']:
        raise ValueError('\n'.join(report['issues']))
    # Export into a temporary sibling first; publication happens only after revalidation.
    from tempfile import TemporaryDirectory
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.faceforge-blender-', dir=destination) as folder:
        copied = export_player(player.parent, folder, player.name)
        report = inspect_face_folder(copied, roots)
        if report['issues']:
            raise ValueError('\n'.join(report['issues']))
        if target.exists():
            raise FileExistsError(target)
        copied.rename(target)
    return target
