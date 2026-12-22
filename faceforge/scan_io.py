"""Load a 3D head scan (OBJ, or PLY/others through trimesh when it is installed) and check it.

Read-only.  The scan is brought to metres (PES heads are about 0.2-0.3 m tall); what it finds wrong is reported,
nothing is repaired silently."""
import os
from dataclasses import dataclass, field

import numpy as np


class ScanError(ValueError):
    pass


@dataclass
class Scan:
    vertices: np.ndarray                      # (n, 3) metres
    faces: np.ndarray                         # (m, 3) int
    unit_scale: float = 1.0                   # factor applied to the file's numbers
    problems: list = field(default_factory=list)


def _read_obj(path):
    vertices, faces = [], []
    with open(path, 'r', encoding='utf-8', errors='replace') as stream:
        for line in stream:
            if line.startswith('v '):
                parts = line.split()
                vertices.append([float(x) for x in parts[1:4]])
            elif line.startswith('f '):
                idx = []
                for token in line.split()[1:]:
                    i = int(token.split('/')[0])
                    idx.append(i - 1 if i > 0 else len(vertices) + i)
                for k in range(1, len(idx) - 1):                  # polygons become triangle fans
                    faces.append([idx[0], idx[k], idx[k + 1]])
    return np.array(vertices, np.float64), np.array(faces, np.int64).reshape(-1, 3)


def _read_other(path):
    try:
        import trimesh
    except ImportError as error:
        raise ScanError('Only OBJ can be read without the optional package "trimesh".') from error
    mesh = trimesh.load(path, force='mesh', process=False)
    return np.asarray(mesh.vertices, np.float64), np.asarray(mesh.faces, np.int64)


def metres(vertices):
    """(scale, note): numbers above 3 for the longest extent are taken as millimetres, above 0.3 as centimetres... 
    a head with neck is 0.2-0.35 m, 200-350 mm."""
    extent = float(np.ptp(vertices, axis=0).max())
    if extent > 3.0:
        return 0.001, 'mm'
    if 0.0 < extent < 0.03:
        return 1.0, 'too small'
    return 1.0, 'm'


def load_scan(path):
    path = str(path)
    if not os.path.isfile(path):
        raise ScanError(f'file not found: {path}')
    ext = os.path.splitext(path)[1].lower()
    vertices, faces = _read_obj(path) if ext == '.obj' else _read_other(path)
    if len(vertices) < 100:
        raise ScanError('the scan has fewer than 100 points')
    problems = []
    if not np.isfinite(vertices).all():
        raise ScanError('the scan contains invalid (NaN/infinite) coordinates')
    if len(faces) == 0:
        problems.append('no triangles: only the points are used')
    elif faces.min() < 0 or faces.max() >= len(vertices):
        raise ScanError('triangle indices point outside the point list')
    scale, unit = metres(vertices)
    if unit == 'too small':
        problems.append('the scan is smaller than 3 cm: check its unit')
    vertices = vertices * scale
    if len(faces):
        a, b, c = (vertices[faces[:, k]] for k in range(3))
        degenerate = float((np.linalg.norm(np.cross(b - a, c - a), axis=1) < 1e-12).mean())
        if degenerate > 0.05:
            problems.append(f'{degenerate * 100:.0f} % of the triangles are degenerate')
    height = float(np.ptp(vertices[:, 1]))
    if not 0.12 <= height <= 0.6:
        problems.append(f'height {height * 100:.0f} cm (y axis) is unusual for a head: orientation or unit?')
    return Scan(vertices, faces, scale, problems)
