"""Adapt FaceForge's existing input photos and build folders to project storage."""
import hashlib
import json
import os
from pathlib import Path
import shutil

from .editor import write_json
from .projects import IMAGE_EXTENSIONS, files_under, include_work_file, local_path

BUILD_OPTIONS = ('base', 'hair', 'recolour', 'reshape', 'use_flame', 'geometry_light', 'skin_even', 'skin_smooth', 'eye_rings', 'skin_fit', 'brow_soften', 'best_of',
                 'scalp_mode', 'hair_colour', 'beard_colour', 'donor_beard', 'render_result', 'render_hair', 'own_hair',
                 'hair_previews', 'miniface')


def copy_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copyfile(source, destination)


def collect_tree(source, destination, allow=lambda _: True):
    for relative, file in files_under(source):
        if allow(relative):
            copy_file(file, local_path(destination, relative))


def copy_photo(project, file):
    if not file:
        return ''
    source = Path(file).resolve(strict=True)
    if source.suffix.lower() not in IMAGE_EXTENSIONS:
        raise ValueError('unsupported image: ' + source.name)
    if source.is_relative_to(project.workspace / 'photos'):
        return source.relative_to(project.workspace).as_posix()
    identity = hashlib.sha256(os.fsencode(str(source))).hexdigest()[:16]
    relative = f'photos/{identity}{source.suffix.lower()}'
    copy_file(source, local_path(project.workspace, relative))
    return relative


def adopt(project, row, options):
    """Import a selected row, including a previous build if one exists."""
    pid = str(row.get('id', ''))
    state = dict(photo=copy_photo(project, row.get('photo')),
                 source_photo=copy_photo(project, row.get('source_photo') or row.get('photo')),
                 sides=[copy_photo(project, photo) for photo in row.get('sides', [])],
                 face_id=pid, options={key: options[key] for key in BUILD_OPTIONS if key in options})
    output = project.workspace / 'output'
    output.mkdir(exist_ok=True)
    source = Path(row.get('out') or options['out'])
    if pid and (source / f'{pid}_info.json').is_file():
        for directory in (pid, f'_original/{pid}'):
            collect_tree(source / directory, output / directory,
                         lambda p: include_work_file(f'output/{directory}/{p}'))
        for filename in (f'{pid}_info.json', f'{pid}_vorschau.png', f'{pid}_haar_vorschlaege.png',
                         f'minifaces/player_{pid}.dds'):
            if (source / filename).is_file():
                copy_file(source / filename, output / filename)
    return sync(project, state)


def sync(project, state):
    """Record working references and copy only donor assets that the face uses."""
    state = dict(state)
    pid = str(state.get('face_id', ''))
    output = project.workspace / 'output'
    info_path = output / f'{pid}_info.json'
    state['built'] = bool(pid and (output / pid / '#Win' / 'face.fpk').is_file() and info_path.is_file())
    options = dict(state.get('options', {}))
    assets = dict(state.get('assets', {}))
    external = set(state.get('external', ()))
    info = {}
    if state['built']:
        with info_path.open(encoding='utf-8') as stream:
            info = json.load(stream)
    for role in ('base', 'hair'):
        value = info.get(role) or options.get(role)
        if not value or not isinstance(value, str):
            continue
        source = Path(value)
        if source.is_absolute() and source.is_dir():
            source = source.resolve()
            if source.is_relative_to(project.workspace / 'assets'):
                relative = source.relative_to(project.workspace).as_posix()
            else:
                token = hashlib.sha256(os.fsencode(str(source))).hexdigest()[:16]
                relative = f'assets/{token}/{source.name}'
                destination = local_path(project.workspace, relative)
                for child in ('#Win', 'sourceimages'):
                    collect_tree(source / child, destination / child)
            assets[role] = relative
            options[role] = relative
            external.discard(role)
        elif source.is_absolute():
            external.add(role)
            if role in assets:
                options[role] = assets[role]
            else:
                options.pop(role, None)
    if state['built']:
        for key in BUILD_OPTIONS:
            if key not in ('base', 'hair') and key in info:
                options[key] = info[key]
        if info.get('hair_mode') in ('bald', 'undercut', 'buzz') and 'hair' not in assets:
            options['hair'] = info['hair_mode']
    state.update(options=options, assets=assets, external=sorted(external))
    return state


def rebase_info(project, state, isolate=False):
    """Relink the application's metadata to the copied inputs and donors."""
    if not state.get('built'):
        return
    pid = str(state['face_id'])
    path = project.workspace / 'output' / f'{pid}_info.json'
    with path.open(encoding='utf-8') as stream:
        info = json.load(stream)
    new = dict(info)
    for key in ('base', 'hair'):
        relative = state.get('assets', {}).get(key)
        if relative:
            new[key] = str(local_path(project.workspace, relative))
        elif isolate:
            new[key] = ''
    if state.get('photo'):
        new['photo'] = str(local_path(project.workspace, state['photo']))
    new['sides'] = [str(local_path(project.workspace, path)) for path in state.get('sides', [])]
    for key in ('base_dirs', 'suggestion_dirs'):
        new[key] = [path for path in info.get(key, []) if isinstance(path, str)
                    and (not isolate or Path(path).resolve().is_relative_to(project.workspace / 'assets'))
                    and Path(path).is_dir()]
    if new != info:
        write_json(path, new)


def thumbnail(project, data):
    from PIL import Image, ImageOps

    state = data['state']
    png = f"output/{state.get('face_id', '')}_vorschau.png"
    files = data['files']
    key = png if png in files else state.get('photo')
    if key not in files:
        return None
    with Image.open(project.object_path(files[key])) as image:
        if key == png and image.width >= 1024:
            image = image.crop((512, 0, 1024, min(image.height, 512)))
        image = ImageOps.exif_transpose(image)
        image.thumbnail((220, 180))
        return image.convert('RGB')
