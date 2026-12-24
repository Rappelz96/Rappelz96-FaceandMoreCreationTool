"""Edit the shape of a face in Blender without an add-on and take it back.

The face and hair meshes are written as OBJ, a small script makes Blender load them, and every save in Blender writes the
vertex positions back (positions.json), together with what each object looked like when it was loaded and looks now.
Only positions are taken: a changed structure (vertices, faces, order, objects) is refused, other changes are named.
The original face is never changed; the result is a copy."""
import hashlib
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

BLENDER_SCRIPT = '''import hashlib, json, os, sys
import bpy
from bpy.app.handlers import persistent

FOLDER = sys.argv[sys.argv.index('--') + 1]


def digest(value):
    return hashlib.sha1(repr(value).encode()).hexdigest()


def state(obj):
    mesh = obj.data
    return {'faces': digest([tuple(face.vertices) for face in mesh.polygons]),
            'uv': digest([(round(d.uv.x, 5), round(d.uv.y, 5)) for layer in mesh.uv_layers for d in layer.data]),
            'materials': [slot.material.name if slot.material else '' for slot in obj.material_slots],
            'modifiers': [modifier.type for modifier in obj.modifiers],
            'shapekeys': len(mesh.shape_keys.key_blocks) if mesh.shape_keys else 0}


BASE = {}


@persistent
def send_back(*_):
    data, now, extra = {}, {}, []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        if obj.name not in BASE:
            extra.append(obj.name)
            continue
        obj.update_from_editmode()
        points = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
        data[obj.name] = [[p.x, p.z, -p.y] for p in points]        # Blender is Z up, the game is Y up
        now[obj.name] = state(obj)
    data['_base'], data['_now'], data['_extra'] = BASE, now, extra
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
BASE.update({obj.name: state(obj) for obj in bpy.data.objects if obj.type == 'MESH'})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(FOLDER, 'edit.blend'))
bpy.app.handlers.save_post.append(send_back)          # only the saves of the user report back
'''


class BridgeError(ValueError):
    """args[0] is one of: unchanged, unreadable, source, blocked."""


def _new_folder(parent, name):
    folder, number = Path(parent) / name, 2
    while folder.exists():
        folder, number = Path(parent) / f'{name}_{number}', number + 1
    folder.mkdir(parents=True)
    return folder


def _digest(face_dir):
    return hashlib.sha256((Path(face_dir) / '#Win' / 'face.fpk').read_bytes()).hexdigest()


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
    (work / 'info.json').write_text(json.dumps({'source': str(face_dir), 'sha256': _digest(face_dir)}), 'utf-8')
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


# code -> level: 'error' and 'unsupported' refuse the take-over, 'warning' is named and left behind
LEVELS = {'missing': 'error', 'count': 'unsupported', 'topology': 'unsupported', 'uv': 'warning',
          'materials': 'warning', 'modifiers': 'warning', 'shapekeys': 'warning', 'extra': 'warning'}


def compare(names, base, now, points, counts, extra=()):
    """[(code, [object names])] of what differs from the loaded state, the refusing findings first."""
    found = {}
    for name in names:
        if name not in now or name not in base:
            found.setdefault('missing', []).append(name)
            continue
        if len(points.get(name, ())) != counts[name]:
            found.setdefault('count', []).append(name)
        elif now[name]['faces'] != base[name]['faces']:
            found.setdefault('topology', []).append(name)
        for code in ('uv', 'materials', 'modifiers', 'shapekeys'):
            if now[name][code] != base[name][code] and not (code == 'uv' and name in found.get('count', ())):
                found.setdefault(code, []).append(name)
    if extra:
        found['extra'] = list(extra)
    return [(code, found[code]) for code in LEVELS if code in found]


class Check:
    """What the last save in Blender would change: findings, moved vertices, the changed models."""

    def __init__(self, source, sha256, face, findings, moved, models):
        self.source, self.sha256, self.face = source, sha256, face
        self.findings, self.moved, self.models = findings, moved, models

    @property
    def blocked(self):
        return any(LEVELS[code] != 'warning' for code, _ in self.findings)


def inspect(work):
    """Read the last save and check it against the face it came from; nothing is written."""
    work = Path(work)
    try:
        info = json.loads((work / 'info.json').read_text('utf-8'))
        source, sha256 = Path(info['source']), info['sha256']
        data = json.loads((work / RESULT).read_text('utf-8'))
        base, now, extra = data['_base'], data['_now'], data['_extra']
        if _digest(source) != sha256:
            raise BridgeError('source')
        face = FaceFpk.read(str(source / '#Win' / 'face.fpk'))
        meshes = [(f'ff_{short}_{index}', name, mesh) for short, name in MODELS.items()
                  for index, mesh in enumerate(face.model(name).meshes)]
        findings = compare([key for key, _, _ in meshes], base, now, data,
                           {key: len(mesh.positions()) for key, _, mesh in meshes}, extra)
        check = Check(source, sha256, face, findings, 0, [])
        if check.blocked:
            return check
        old = [mesh.positions().astype(np.float64) for _, _, mesh in meshes]
        new = [np.asarray(data[key], np.float64) for key, _, _ in meshes]
    except BridgeError:
        raise
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise BridgeError('unreadable', str(error)) from error
    if any(a.shape != b.shape or not np.isfinite(b).all() for a, b in zip(old, new)):
        raise BridgeError('unreadable', 'positions')
    welded, start = weld(old, new), 0
    for (_, model_name, mesh), before in zip(meshes, old):
        after, start = welded[start:start + len(before)], start + len(before)
        moved = np.linalg.norm(after - before, axis=1) > MOVED
        if not moved.any():
            continue
        check.moved += int(moved.sum())
        if model_name not in check.models:
            check.models.append(model_name)
        after[~moved] = before[~moved]
        triangles = mesh.triangles.astype(np.int64)
        turn = _rotation_between(_vertex_normals(before, triangles), _vertex_normals(after, triangles))
        for key in ('normal', 'tangent'):
            if key in mesh.vertices:
                values = mesh.vertices[key].astype(np.float64)
                xyz = np.einsum('nij,nj->ni', turn, values[:, :3])
                values[:, :3] = xyz / (np.linalg.norm(xyz, axis=1, keepdims=True) + 1e-12)
                mesh.vertices[key] = values.astype(mesh.vertices[key].dtype)
        mesh.set_positions(after)
    for model_name in check.models:
        face.model(model_name).update_bounds()          # the game culls by these boxes
    return check


def publish(check, destination_root):
    """Write the checked shapes into a copy of the face; returns its folder."""
    if check.blocked:
        raise BridgeError('blocked')
    if not check.moved:
        raise BridgeError('unchanged')
    if _digest(check.source) != check.sha256:            # rebuilt while the question was open
        raise BridgeError('source')
    parent = _new_folder(destination_root, f'{check.source.name}_{time.strftime("%Y%m%d-%H%M%S")}')
    target = parent / check.source.name
    shutil.copytree(check.source, target)
    check.face.write(str(target / '#Win' / 'face.fpk'))
    FaceFpk.read(str(target / '#Win' / 'face.fpk'))       # must read back
    return target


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
