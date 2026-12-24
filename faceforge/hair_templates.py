"""Hairstyle templates that come with the program.

A template holds numbers only: the id of the face it was made with, a hair colour and a shape description of the hair.
No model, texture, picture or name.  Who has that face folder gets exactly this hairstyle; anyone else gets the most
similar one of their own folders, or none when nothing is similar enough."""
import json
import os
from pathlib import Path

import numpy as np

from pesfmt import FaceFpk

from . import hairmatch, parallel

FILE = Path(__file__).with_name('hair_templates.json')
VERSION = 1
SKIN = 'fox_skin_mat'
BINS = 40                  # 8 directions around the head times 5 heights
LIMIT = 3.5                # largest distance still offered as "similar"


def shape(folder, ref_uv):
    """Shape of the hair of a face folder: per direction how far it reaches and how much is there, how far down it
    hangs and how much it stands off at the back.  None without usable hair."""
    face = FaceFpk.read(os.path.join(str(folder), '#Win', 'face.fpk'))
    hair_model, face_model = face.model('hair_high.fmdl'), face.model('face_high.fmdl')
    skin = [m for model in (face_model, hair_model) for i, m in enumerate(model.meshes)
            if model.material_of(i)['name'] == SKIN]
    skin_pos = np.concatenate([m.positions() for m in skin]).astype(np.float64)
    skin_uv = np.concatenate([m.uvs(0) for m in skin])
    P = {k: skin_pos[np.argmin(((skin_uv - np.asarray(v)) ** 2).sum(1))] for k, v in ref_uv.items()}
    unit = P['top'][1] - P['chin'][1]
    if unit <= 0.05:
        return None
    centre = np.array([(P['left'][0] + P['right'][0]) / 2, P['top'][1] - 0.3 * unit, (P['left'][2] + P['right'][2]) / 2])
    points, areas, hair_points = [], [], []
    for i, mesh in enumerate(hair_model.meshes):
        name = hair_model.material_of(i)['name'].lower()
        if 'skin' in name or 'shell' in name:
            continue
        corners = mesh.positions().astype(np.float64)[mesh.triangles.astype(np.int64)]
        if not len(corners):
            continue
        points.append(corners.mean(1))
        areas.append(np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2)
        hair_points.append(mesh.positions().astype(np.float64))
    if not points:
        return None
    absolute = np.concatenate(points)
    local, area = (absolute - centre) / unit, np.concatenate(areas) / unit ** 2
    keep = ~((local[:, 2] > 0.1) & (local[:, 1] < -0.15))           # beard cards do not count
    local, area, absolute = local[keep], area[keep], absolute[keep]
    if len(local) < 10:
        return None
    radius = np.linalg.norm(local, axis=1)
    around = ((np.arctan2(local[:, 0], local[:, 2]) + np.pi) / (2 * np.pi) * 8).astype(int) % 8
    height = np.digitize(np.arcsin(np.clip(local[:, 1] / (radius + 1e-9), -1, 1)), [-0.7, -0.2, 0.3, 0.9])
    reach, amount = np.zeros(BINS), np.zeros(BINS)
    for k in range(BINS):
        inside = around * 5 + height == k
        if area[inside].sum() > 0.002:
            reach[k] = np.percentile(radius[inside], 90)
            amount[k] = np.sqrt(area[inside].sum())
    # length: only hair that hangs free counts, stubble and neck cards lie on the skin
    from .hair import _nearest
    low_part = local[:, 1] < -0.3
    hanging = 0.0
    if low_part.any():
        _, gap = _nearest(absolute[low_part], skin_pos)
        free = gap > 0.05 * unit
        if area[low_part][free].sum() > 0.02:
            hanging = float(np.percentile(local[low_part][free, 1], 3))
    tail = float(hairmatch._tail(hair_model, np.concatenate(hair_points), skin_pos, P, unit))
    return [round(float(v), 4) for v in np.r_[reach, amount, hanging, tail]]


def distance(a, b):
    """How unlike two shapes are (0 = same)."""
    a, b = np.asarray(a), np.asarray(b)
    return float(np.abs(a[:BINS] - b[:BINS]).mean() / 0.06 + np.abs(a[BINS:2 * BINS] - b[BINS:2 * BINS]).mean() / 0.08
                 + abs(a[-2] - b[-2]) / 0.25 + abs(a[-1] - b[-1]) / 0.15)


def load(path=FILE):
    """The shipped templates; a damaged or missing file reads as empty."""
    try:
        data = json.loads(Path(path).read_text('utf-8'))
        if data['version'] != VERSION:
            return []
        return [item for item in data['templates'] if len(item['shape']) == 2 * BINS + 2 and str(item['donor'])]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _measure(job):
    """[time stamp, shape] of one face folder; [0, None] for what cannot be read."""
    path, ref_uv = job
    try:
        return [os.stat(os.path.join(path, '#Win', 'face.fpk')).st_mtime_ns, shape(path, ref_uv)]
    except Exception:  # noqa: BLE001 (skip what cannot be read)
        return [0, None]


def find(template, records, ref_uv, cache, progress=None):
    """(record, exact) for a template: the face it was made with, else the most similar hairstyle of `records`;
    (None, False) when nothing is within LIMIT.  Shapes are remembered in the file `cache`."""
    for record in records:
        if record['id'] == template['donor']:
            try:
                own = shape(record['path'], ref_uv)
            except Exception:  # noqa: BLE001 (an unreadable folder is not the wanted face)
                continue
            # the same number can be another face in another pack
            if own is not None and distance(own, template['shape']) <= LIMIT:
                return record, True
    cache = Path(cache)
    try:
        known = json.loads(cache.read_text('utf-8'))
        known = known['heads'] if known.get('version') == VERSION else {}
    except (OSError, ValueError, KeyError, AttributeError):
        known = {}
    best, lowest, new = None, LIMIT, 0
    missing = [record['path'] for record in records if record['path'] not in known]
    number = parallel.processes(len(missing))
    if number:                                      # many at once: several processes
        entries = parallel.run(_measure, [(path, ref_uv) for path in missing], number,
                               progress=lambda done, total: progress and progress(done, total))
        for path, entry in zip(missing, entries):
            if entry is not None:
                known[path] = entry
                new += 1
    for number, record in enumerate(records, 1):
        try:
            stamp = os.stat(os.path.join(record['path'], '#Win', 'face.fpk')).st_mtime_ns
            entry = known.get(record['path'])
            if entry is None or entry[0] != stamp:
                entry = known[record['path']] = [stamp, shape(record['path'], ref_uv)]
                new += 1
        except Exception:  # noqa: BLE001 (skip what cannot be read)
            entry = known[record['path']] = [0, None]
        if entry[1] is not None:
            d = distance(entry[1], template['shape'])
            if d <= lowest:
                best, lowest = record, d
        if progress and number % 25 == 0:
            progress(number, len(records))
    if new:
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            temp = cache.with_name(cache.name + '.tmp')
            temp.write_text(json.dumps({'version': VERSION, 'heads': known}), 'utf-8')
            os.replace(temp, cache)
        except OSError:
            pass                                    # measured again next time
    return best, False
