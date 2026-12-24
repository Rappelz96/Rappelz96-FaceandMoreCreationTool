"""Edit the shape of a face in Blender without an add-on and take it back.

The face and hair meshes are written as OBJ, a small script makes Blender load them, and every save in Blender writes the
vertex positions back (positions.json).  Only positions are taken: vertices must not be added or removed.  The original
face is never changed; the result is a copy."""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

from pesfmt import FaceFpk, export_obj
from pesfmt.ftex import Ftex

from .reshape import _rotation_between, _vertex_normals

MODELS = {'face': 'face_high.fmdl', 'hair': 'hair_high.fmdl'}
RESULT, SCRIPT, START = 'positions.json', 'open_in_blender.py', 'edit.blend'
MOVED = 1e-5                                   # m: below this a vertex counts as untouched

BLENDER_SCRIPT = '''import json, os, sys
import bpy
from bpy.app.handlers import persistent

FOLDER = sys.argv[sys.argv.index('--') + 1]


@persistent
def send_back(*_):
    data = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not obj.name.startswith('ff_'):
            continue
        obj.update_from_editmode()
        points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
        data[obj.name] = [[p.x, p.z, -p.y] for p in points]        # Blender is Z up, the game is Y up
    target = os.path.join(FOLDER, 'positions.json')
    with open(target + '.tmp', 'w', encoding='utf-8') as out:
        json.dump(data, out)
    os.replace(target + '.tmp', target)


for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for name in ('face', 'hair'):
    bpy.ops.wm.obj_import(filepath=os.path.join(FOLDER, name + '.obj'))
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'
bpy.app.handlers.save_post.append(send_back)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FOLDER, 'edit.blend'))
'''


class BridgeError(ValueError):
    """args[0] is one of: unchanged, count, unreadable."""


def _new_folder(parent, name):
    folder, number = Path(parent) / name, 2
    while folder.exists():
        folder, number = Path(parent) / f'{name}_{number}', number + 1
    folder.mkdir(parents=True)
    return folder


def prepare(face_dir, work_root):
    """A new work folder with the OBJ files, their textures and the Blender script."""
    face_dir = Path(face_dir)
    face = FaceFpk.read(str(face_dir / '#Win' / 'face.fpk'))
    work = _new_folder(work_root, f'{face_dir.name}_{time.strftime("%Y%m%d-%H%M%S")}')
    for short, name in MODELS.items():
        export_obj(face.model(name), str(work / (short + '.obj')))
        lines = (work / (short + '.obj')).read_text('utf-8').split('\n')
        number = 0
        for i, line in enumerate(lines):
            if line.startswith('o '):
                lines[i], number = f'o ff_{short}_{number}', number + 1
        (work / (short + '.obj')).write_text('\n'.join(lines), 'utf-8', newline='\n')
        material = work / (short + '.mtl')
        entries = material.read_text('utf-8').split('\n')
        for i, line in enumerate(entries):
            if line.startswith('map_Kd '):
                stem = os.path.splitext(line[7:])[0]
                source = face_dir / 'sourceimages' / '#windx11' / (stem + '.ftex')
                if source.is_file() and not (work / (stem + '.png')).exists():
                    Ftex.read(source).image().save(work / (stem + '.png'))
                entries[i] = f'map_Kd {stem}.png'
        material.write_text('\n'.join(entries), 'utf-8', newline='\n')
    (work / SCRIPT).write_text(BLENDER_SCRIPT, 'utf-8')
    (work / 'info.json').write_text(json.dumps({'source': str(face_dir)}), 'utf-8')
    return work


def command(blender, work):
    return [str(blender), '--python', str(Path(work) / SCRIPT), '--', str(work)]


def open_in_blender(blender, work, popen=subprocess.Popen):
    if not blender or not os.path.isfile(blender):
        raise FileNotFoundError(blender)
    return popen(command(blender, work), cwd=os.path.dirname(blender), close_fds=True)


def changed_at(work):
    """Time of the last save in Blender, or None."""
    try:
        return (Path(work) / RESULT).stat().st_mtime_ns
    except OSError:
        return None


def weld(old, new):
    """Points that lay on each other (texture seams) stay together: a partner left behind follows the moved one."""
    old, new = np.concatenate(old), np.concatenate(new)
    _, group = np.unique(np.round(old, 6), axis=0, return_inverse=True)
    group = group.ravel()
    step = new - old
    moved = np.linalg.norm(step, axis=1) > MOVED
    total, count = np.zeros((group.max() + 1, 3)), np.zeros(group.max() + 1)
    np.add.at(total, group[moved], step[moved])
    np.add.at(count, group[moved], 1)
    follow = ~moved & (count[group] > 0)
    new[follow] = old[follow] + total[group[follow]] / count[group[follow], None]
    return new


def take_back(work, destination_root=None):
    """A copy of the face with the shapes as last saved in Blender; returns (folder, moved vertices).
    Without destination_root nothing is written and the folder is None: only to see whether something moved."""
    work = Path(work)
    try:
        source = Path(json.loads((work / 'info.json').read_text('utf-8'))['source'])
        data = json.loads((work / RESULT).read_text('utf-8'))
        face = FaceFpk.read(str(source / '#Win' / 'face.fpk'))
    except (OSError, ValueError, KeyError) as error:
        raise BridgeError('unreadable', str(error)) from error
    total, meshes = 0, []
    for short, name in MODELS.items():
        model = face.model(name)
        for index, mesh in enumerate(model.meshes):
            points = data.get(f'ff_{short}_{index}')
            old = mesh.positions().astype(np.float64)
            new = np.asarray(points if points is not None else [], np.float64)
            if new.shape != old.shape or not np.isfinite(new).all():
                raise BridgeError('count', f'{short} {index}')
            meshes.append((mesh, old, new))
    welded = weld([old for _, old, _ in meshes], [new for _, _, new in meshes])
    start = 0
    for mesh, old, _ in meshes:
        new, start = welded[start:start + len(old)], start + len(old)
        moved = np.linalg.norm(new - old, axis=1) > MOVED
        if not moved.any():
            continue
        total += int(moved.sum())
        new[~moved] = old[~moved]
        triangles = mesh.triangles.astype(np.int64)
        turn = _rotation_between(_vertex_normals(old, triangles), _vertex_normals(new, triangles))
        for key in ('normal', 'tangent'):
            if key in mesh.vertices:
                values = mesh.vertices[key].astype(np.float64)
                xyz = np.einsum('nij,nj->ni', turn, values[:, :3])
                values[:, :3] = xyz / (np.linalg.norm(xyz, axis=1, keepdims=True) + 1e-12)
                mesh.vertices[key] = values.astype(mesh.vertices[key].dtype)
        mesh.set_positions(new)
    if not total:
        raise BridgeError('unchanged')
    if destination_root is None:
        return None, total
    parent = _new_folder(destination_root, f'{source.name}_{time.strftime("%Y%m%d-%H%M%S")}')
    target = parent / source.name
    shutil.copytree(source, target)
    face.write(str(target / '#Win' / 'face.fpk'))
    FaceFpk.read(str(target / '#Win' / 'face.fpk'))           # must read back
    return target, total


def show_result(parent, translate, before, after, cache, open_3d):
    """Before and after side by side, with a button to the 3D view."""
    import tkinter as tk
    from tkinter import ttk

    from PIL import ImageTk

    from .asset_catalog import donor_thumbnail
    window = tk.Toplevel(parent)
    window.title(translate('bb_edit'))
    window.transient(parent)
    window.pictures = []
    for column, (key, folder) in enumerate((('bb_before', before), ('bb_after', after))):
        ttk.Label(window, text=translate(key)).grid(row=0, column=column, pady=(8, 2))
        image = donor_thumbnail(Path(folder), 420, Path(cache))
        if image is not None:
            window.pictures.append(ImageTk.PhotoImage(image.convert('RGB'), master=window))
            ttk.Label(window, image=window.pictures[-1]).grid(row=1, column=column, padx=6)
    ttk.Label(window, text=translate('bb_done', p=str(after)), wraplength=840).grid(row=2, column=0, columnspan=2, padx=8, pady=6)
    ttk.Button(window, text=translate('ui_open_3d'), command=open_3d).grid(row=3, column=0, columnspan=2, pady=(0, 8))
    return window
