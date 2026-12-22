"""List which hair donors carry a beard of their own, and how much of the hair model it is (read-only).

Prepares a 'beard from donor B, hair from donor A' build: that needs donors whose beard is a separate set of triangles
(and ideally its own texture).  Usage:  python tools/beard_donors.py <faces root> [max donors] [out.json]"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pesfmt.face import FaceFpk                                               # noqa: E402
from faceforge import hair                                                    # noqa: E402
from faceforge.hairmatch import reference_uvs                                 # noqa: E402


def scan(donor_dir, ref_uv):
    fpk = FaceFpk.read(os.path.join(donor_dir, '#Win', 'face.fpk'))
    if hair.HAIR_MODEL not in fpk.model_names():
        return None
    dh, df = fpk.model(hair.HAIR_MODEL), fpk.model(hair.FACE_MODEL)
    left, right, s_pos = hair.ear_points(df, dh, ref_uv)
    total = beard = 0
    for i, mesh in enumerate(dh.meshes):
        if 'hair' not in dh.material_of(i)['name'].lower():
            continue
        found = hair.beard_triangles(mesh, s_pos, left, right)
        total += len(found)
        beard += int(found.sum())
    stems = sorted(s for s in hair.texture_stems(dh) if not s.startswith('face_'))
    return {'triangles': total, 'beard_triangles': beard, 'textures': stems,
            'beard_texture': any('barba' in s or 'beard' in s for s in stems)}


def main():
    root = sys.argv[1]
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
    out = sys.argv[3] if len(sys.argv) > 3 else None
    result = {}
    ref_uv = None
    for name in sorted(os.listdir(root))[:limit]:
        folder = os.path.join(root, name)
        try:
            ref_uv = ref_uv or reference_uvs(folder)
            info = scan(folder, ref_uv)
        except Exception as error:                                            # noqa: BLE001 (report and go on)
            info = {'error': str(error)[:80]}
        if info:
            result[name] = info
    with_beard = {k: v for k, v in result.items() if v.get('beard_triangles', 0) >= 40}
    print(f'{len(result)} donors read, {len(with_beard)} with a beard of their own, '
          f'{sum(1 for v in with_beard.values() if v["beard_texture"])} of them with a separate beard texture')
    if out:
        with open(out, 'w', encoding='utf-8') as handle:
            json.dump(result, handle, indent=1)


if __name__ == '__main__':
    main()
