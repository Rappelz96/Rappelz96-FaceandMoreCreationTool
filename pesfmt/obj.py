"""Wavefront OBJ export (for viewing) and position import."""
import os

import numpy as np


def _fmt(a):
    return ' '.join('%.9g' % x for x in a)


def export_obj(fmdl, path, meshes=None, with_mtl=True):
    """Write the model's meshes (all, or the given indices) to an OBJ file.
    Vertices keep the model's order, so the file can be edited and read
    back with read_obj_positions(). V is flipped (OBJ counts from below)."""
    meshes = range(len(fmdl.meshes)) if meshes is None else list(meshes)
    names = fmdl.mesh_names()
    base = os.path.splitext(path)[0]
    lines = ['# written by FaceForge pesfmt']
    mtl = []
    if with_mtl:
        lines.append('mtllib %s.mtl' % os.path.basename(base))
    vo = 1
    for i in meshes:
        m = fmdl.meshes[i]
        mat = fmdl.material_of(i)
        lines.append('o %s' % names[i])
        p = m.positions()
        lines.extend('v ' + _fmt(v) for v in p)
        has_uv = 'uv0' in m.vertices
        has_n = 'normal' in m.vertices
        if has_uv:
            uv = m.uvs(0)
            lines.extend('vt %.9g %.9g' % (u, 1.0 - v) for u, v in uv)
        if has_n:
            lines.extend('vn ' + _fmt(n) for n in m.normals())
        if with_mtl:
            mname = '%s_%d' % (mat['name'], i)
            lines.append('usemtl ' + mname)
            mtl.append('newmtl ' + mname)
            base_tex = next((t for k, t in mat['textures'].items() if k.startswith('Base_Tex')), None)
            if base_tex:
                mtl.append('map_Kd ' + os.path.basename(base_tex))
        for a, b, c in m.triangles.astype(np.int64) + vo:
            if has_uv and has_n:
                lines.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (a, a, a, b, b, b, c, c, c))
            elif has_uv:
                lines.append('f %d/%d %d/%d %d/%d' % (a, a, b, b, c, c))
            else:
                lines.append('f %d %d %d' % (a, b, c))
        vo += m.vertex_count
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    if with_mtl:
        with open(base + '.mtl', 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(mtl) + '\n')


def read_obj(path):
    """(positions (n,3), triangles (k,3) zero-based) of an OBJ file."""
    v, f = [], []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            if line.startswith('v '):
                v.append([float(x) for x in line.split()[1:4]])
            elif line.startswith('f '):
                f.append([int(x.split('/')[0]) - 1 for x in line.split()[1:4]])
    return np.array(v, np.float64).reshape(-1, 3), np.array(f, np.int64).reshape(-1, 3)


def read_obj_positions(path):
    return read_obj(path)[0]
