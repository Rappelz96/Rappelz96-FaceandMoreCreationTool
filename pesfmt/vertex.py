"""Vertex element usages and data types of PES 2021 FMDL files."""
import numpy as np

# usage id -> column name
USAGE_NAMES = {
    0: 'position',
    1: 'bone_weights0',
    2: 'normal',
    3: 'color',
    7: 'bone_indices0',
    8: 'uv0',
    9: 'uv1',
    10: 'uv2',
    11: 'uv3',
    12: 'bone_weights1',
    13: 'bone_indices1',
    14: 'tangent',
}
USAGE_IDS = {v: k for k, v in USAGE_NAMES.items()}

# data type id -> (numpy dtype, components)
#   1  3 x float32        positions
#   6  4 x float16        normals, tangents (w = handedness)
#   7  2 x float16        texture coordinates
#   8  4 x uint8 (unorm)  colours, bone weights (255 = 1.0)
#   9  4 x uint8          bone indices (into the mesh's bone group)
DTYPES = {
    1: (np.dtype('<f4'), 3),
    6: (np.dtype('<f2'), 4),
    7: (np.dtype('<f2'), 2),
    8: (np.dtype('u1'), 4),
    9: (np.dtype('u1'), 4),
}


def _spec(dtype_id):
    try:
        return DTYPES[dtype_id]
    except KeyError:
        raise ValueError('unknown vertex data type %d' % dtype_id) from None


def element_size(dtype_id):
    dt, n = _spec(dtype_id)
    return dt.itemsize * n


def decode_column(raw, offset, dtype_id):
    """raw: uint8 array (vertices, stride) -> array (vertices, components)."""
    dt, n = _spec(dtype_id)
    size = dt.itemsize * n
    return np.ascontiguousarray(raw[:, offset:offset + size]).view(dt).reshape(len(raw), n).copy()


def encode_column(raw, offset, dtype_id, values):
    dt, n = _spec(dtype_id)
    size = dt.itemsize * n
    v = np.ascontiguousarray(np.asarray(values).astype(dt, copy=False))
    if v.shape != (len(raw), n):
        raise ValueError(f'column shape {v.shape} != {(len(raw), n)}')
    raw[:, offset:offset + size] = v.view(np.uint8).reshape(len(raw), size)
