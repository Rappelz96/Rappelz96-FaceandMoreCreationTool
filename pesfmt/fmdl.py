"""FMDL models (Fox Engine model format, version 2.03 as used by PES 2021).

File layout
-----------
    0x00  'FMDL'
    0x04  f32  version (2.03)
    0x08  u64  offset of the block tables (64)
    0x10  u64  bit mask of the section-0 block ids present
    0x18  u64  bit mask of the section-1 block ids present
    0x20  u32  section-0 block count, u32 section-1 block count
    0x28  u32  section-0 offset, u32 length, u32 section-1 offset, u32 length
    0x38  8 bytes zero
    0x40  section-0 table: per block  u16 id, u16 entry count, u32 offset (in section 0)
          section-1 table: per block  u32 id, u32 offset, u32 length (in section 1)
          padding to 16, then section 0, padding to 16, then section 1

Section 0 holds fixed-size tables; each block starts on a 16-byte boundary.
Section 1 holds the bulk data: 0 material parameter values (vec4 floats),
1 (empty), 2 vertex and index buffers, 3 the string pool.

All block layouts below were worked out from the files themselves; fields
whose purpose is not known are kept as 'unknown*' so that nothing is lost.
"""
import struct
from dataclasses import dataclass, field, fields

import numpy as np

from .vertex import (USAGE_NAMES, USAGE_IDS, DTYPES, decode_column,
                     encode_column)


def _align(n, a=16):
    return (n + a - 1) // a * a


class FmdlError(ValueError):
    pass


# --------------------------------------------------------------------------
# Section-0 records.  Each class has FMT (struct format) and maps its fields
# in declaration order onto the unpacked values; tuple fields take several.
# --------------------------------------------------------------------------
class _Record:
    FMT = None          # struct.Struct
    TUPLES = {}         # field name -> number of values

    @classmethod
    def unpack(cls, buf, off):
        vals = list(cls.FMT.unpack_from(buf, off))
        kw = {}
        for f in fields(cls):
            n = cls.TUPLES.get(f.name)
            if n:
                kw[f.name] = tuple(vals[:n]); del vals[:n]
            else:
                kw[f.name] = vals.pop(0)
        return cls(**kw)

    def pack(self):
        vals = []
        for f in fields(self):
            v = getattr(self, f.name)
            if f.name in self.TUPLES:
                vals.extend(v)
            else:
                vals.append(v)
        return self.FMT.pack(*vals)


@dataclass
class Bone(_Record):                                       # block 0
    FMT = struct.Struct('<HhHH8s4f4f')
    TUPLES = {'local_position': 4, 'world_position': 4}
    name: int                 # string index
    parent: int               # bone index, -1 = none
    bbox: int                 # bounding box index
    flags: int
    unknown: bytes
    local_position: tuple
    world_position: tuple


@dataclass
class MeshGroup(_Record):                                  # block 1
    FMT = struct.Struct('<HHhh')
    name: int
    invisible: int
    parent: int               # mesh group index, -1 = root
    unknown: int


@dataclass
class MeshGroupEntry(_Record):                             # block 2
    FMT = struct.Struct('<IHHHH20s')
    unknown0: int
    mesh_group: int
    mesh_count: int
    first_mesh: int
    bbox: int
    unknown1: bytes


@dataclass
class MeshRecord(_Record):                                 # block 3
    FMT = struct.Struct('<BBHHHHHIIIQ16s')
    alpha: int
    shadow: int
    unknown0: int
    material_instance: int
    bone_group: int
    format: int               # index into the vertex layouts (block 9)
    vertex_count: int
    unknown1: int
    first_index: int          # in the index buffer, counted in indices
    index_count: int
    first_lod_range: int      # index into block 17
    unknown2: bytes


@dataclass
class MaterialInstance(_Record):                           # block 4
    FMT = struct.Struct('<HHHBBHHI')
    name: int
    unknown0: int
    material: int             # index into block 8
    texture_count: int
    parameter_count: int
    first_texture: int        # index into block 7
    first_parameter: int      # index into block 7
    unknown1: int


@dataclass
class BoneGroup(_Record):                                  # block 5
    FMT = struct.Struct('<HH32H')
    TUPLES = {'bones': 32}
    unknown: int
    count: int
    bones: tuple              # 32 slots, first `count` used

    def used(self):
        return self.bones[:self.count]


@dataclass
class Texture(_Record):                                    # block 6
    FMT = struct.Struct('<HH')
    name: int                 # file name string
    path: int                 # folder string


@dataclass
class MaterialParameter(_Record):                          # block 7
    FMT = struct.Struct('<HH')
    name: int
    ref: int                  # texture index, or vec4 index into parameter values


@dataclass
class Material(_Record):                                   # block 8
    FMT = struct.Struct('<HH')
    name: int
    technique: int


@dataclass
class VertexLayout(_Record):                               # block 9
    FMT = struct.Struct('<BBBBHH')
    stream_count: int
    element_count: int
    unknown: int
    uv_count: int
    first_stream: int         # index into block 10
    first_element: int        # index into block 11


@dataclass
class VertexStream(_Record):                               # block 10
    FMT = struct.Struct('<BBBBI')
    buffer: int               # index into block 14
    element_count: int
    stride: int
    kind: int                 # 0 position, 1 normal/tangent, 2 colour, 3 skin/uv
    offset: int               # byte offset of this mesh's data in the buffer


@dataclass
class VertexElement(_Record):                              # block 11
    FMT = struct.Struct('<BBH')
    usage: int
    dtype: int
    offset: int               # byte offset inside one vertex


@dataclass
class StringHeader(_Record):                               # block 12
    FMT = struct.Struct('<HHI')
    section1_block: int
    length: int
    offset: int


@dataclass
class BoundingBox(_Record):                                # block 13
    FMT = struct.Struct('<4f4f')
    TUPLES = {'max': 4, 'min': 4}
    max: tuple
    min: tuple


@dataclass
class BufferHeader(_Record):                               # block 14
    FMT = struct.Struct('<IIII')
    is_index: int             # 0 vertex buffer, 1 index buffer
    length: int
    offset: int               # in section-1 block 2
    unknown: int


@dataclass
class LodInfo(_Record):                                    # block 16
    FMT = struct.Struct('<I3f')
    TUPLES = {'values': 3}
    lod_count: int
    values: tuple


@dataclass
class LodRange(_Record):                                   # block 17
    FMT = struct.Struct('<II')
    first_index: int          # relative to the mesh's first index
    index_count: int


RECORDS = {0: Bone, 1: MeshGroup, 2: MeshGroupEntry, 3: MeshRecord,
           4: MaterialInstance, 5: BoneGroup, 6: Texture, 7: MaterialParameter,
           8: Material, 9: VertexLayout, 10: VertexStream, 11: VertexElement,
           12: StringHeader, 13: BoundingBox, 14: BufferHeader, 16: LodInfo,
           17: LodRange}
ATTR = {0: 'bones', 1: 'mesh_groups', 2: 'mesh_group_entries', 3: 'mesh_records',
        4: 'material_instances', 5: 'bone_groups', 6: 'textures',
        7: 'material_parameters', 8: 'materials', 9: 'vertex_layouts',
        10: 'vertex_streams', 11: 'vertex_elements', 12: 'string_headers',
        13: 'bounding_boxes', 14: 'buffer_headers', 16: 'lod_infos',
        17: 'lod_ranges'}


@dataclass
class RawBlock:
    """A section-0 block whose layout is not decoded (ids 18 and 20)."""
    count: int
    data: bytes


# --------------------------------------------------------------------------
class Mesh:
    """Decoded geometry of one mesh: vertex columns and its index list.

    vertices: dict usage name -> numpy array in the stored type
              ('position' float32 (n,3), 'normal' float16 (n,4), 'uv0'
              float16 (n,2), 'bone_weights0' uint8 (n,4), ...)
    indices:  uint16 array, three per triangle, local to this mesh
    """

    def __init__(self, record, vertices, indices):
        self.record = record
        self.vertices = vertices
        self.indices = indices

    @property
    def vertex_count(self):
        return len(self.vertices['position'])

    @property
    def triangles(self):
        return self.indices.reshape(-1, 3)

    def positions(self):
        return self.vertices['position'].astype(np.float32)

    def set_positions(self, pos):
        pos = np.asarray(pos, dtype=np.float64)
        if pos.shape != self.vertices['position'].shape:
            raise FmdlError(f'positions shape {pos.shape} != {self.vertices["position"].shape}')
        self.vertices['position'] = pos.astype(self.vertices['position'].dtype)

    def uvs(self, channel=0):
        return self.vertices['uv%d' % channel].astype(np.float32)

    def set_uvs(self, uv, channel=0):
        key = 'uv%d' % channel
        uv = np.asarray(uv, dtype=np.float64)
        if uv.shape != self.vertices[key].shape:
            raise FmdlError(f'uv shape {uv.shape} != {self.vertices[key].shape}')
        self.vertices[key] = uv.astype(self.vertices[key].dtype)

    def normals(self):
        return self.vertices['normal'][:, :3].astype(np.float32)

    def __repr__(self):
        return f'Mesh({self.vertex_count} vertices, {len(self.indices) // 3} triangles)'


# --------------------------------------------------------------------------
class Fmdl:
    def __init__(self):
        self.version = b''
        self.table_offset = 64
        self.header_pad = b'\0' * 8
        self.blocks0 = []           # section-0 ids in file order
        self.blocks1 = []           # section-1 ids in file order
        self.raw0 = {}              # id -> RawBlock for undecoded blocks
        self.raw1 = {}              # section-1 id -> bytes for undecoded blocks
        self.strings = []
        self.string_pool_extra = b''
        self.parameter_values = np.zeros((0, 4), np.float32)
        self.meshes = []
        self.tail = b''             # bytes after section 1 (seen in a few files)
        for a in ATTR.values():
            setattr(self, a, [])

    # ======================================================== reading
    @classmethod
    def from_bytes(cls, b):
        b = bytes(b)
        if b[:4] != b'FMDL':
            raise FmdlError('not an fmdl file (magic %r)' % b[:4])
        m = cls()
        m.version = b[4:8]
        m.table_offset, flags0, flags1 = struct.unpack_from('<QQQ', b, 8)
        c0, c1, s0o, s0l, s1o, s1l = struct.unpack_from('<6I', b, 32)
        m.header_pad = b[56:64]
        p = m.table_offset
        t0 = []
        for _ in range(c0):
            t0.append(struct.unpack_from('<HHI', b, p)); p += 8
        t1 = []
        for _ in range(c1):
            t1.append(struct.unpack_from('<III', b, p)); p += 12
        m.blocks0 = [t[0] for t in t0]
        m.blocks1 = [t[0] for t in t1]
        if flags0 != sum(1 << i for i in m.blocks0) or flags1 != sum(1 << i for i in m.blocks1):
            raise FmdlError('block flags do not match block tables')

        # ---- section 0
        starts = sorted({o for _, _, o in t0})
        lay0 = []
        for bid, count, off in t0:
            end = next((o for o in starts if o > off), s0l)
            if bid in RECORDS:
                R = RECORDS[bid]
                setattr(m, ATTR[bid], [R.unpack(b, s0o + off + i * R.FMT.size) for i in range(count)])
                lay0.append((bid, off, count * R.FMT.size))
            else:
                m.raw0[bid] = RawBlock(count, b[s0o + off:s0o + end])
                lay0.append((bid, off, end - off))

        # ---- section 1
        s1 = {bid: b[s1o + off:s1o + off + ln] for bid, off, ln in t1}
        m.tail = b[s1o + s1l:]
        for bid, data in s1.items():
            if bid == 0:
                m.parameter_values = np.frombuffer(data, '<f4').reshape(-1, 4).copy()
            elif bid not in (2, 3):
                m.raw1[bid] = data
        pool = s1.get(3, b'')
        for h in m.string_headers:
            if h.section1_block != 3:
                raise FmdlError('string in section-1 block %d' % h.section1_block)
            m.strings.append(pool[h.offset:h.offset + h.length].decode('utf-8', 'surrogateescape'))
        # bytes after the last referenced string, e.g. a tool marker such as
        # 'X-FMDL-Extensions: vertex-loop-preservation\n'; kept when the
        # string pool has to be rebuilt
        used = max((h.offset + h.length + 1 for h in m.string_headers), default=0)
        m.string_pool_extra = pool[used:]
        m._decode_geometry(s1.get(2, b''))

        # The original layout.  As long as sizes do not change, the writer
        # puts everything back where it was (some tools leave unaligned blocks,
        # unused bytes or padding that a fresh layout would not reproduce).
        m._orig = dict(
            src=b, tables_end=p, s0o=s0o, s0l=s0l, s1o=s1o, s1l=s1l,
            lay0=lay0, lay1=[(bid, off, ln) for bid, off, ln in t1],
            strings=list(m.strings), string_headers=[h.pack() for h in m.string_headers], pool=pool,
            geometry=s1.get(2, b''), geometry_key=m._geometry_key())
        return m

    @classmethod
    def read(cls, path):
        with open(path, 'rb') as f:
            return cls.from_bytes(f.read())

    def _mesh_streams(self, rec):
        """[(VertexStream, [VertexElement, ...]), ...] for one mesh record."""
        lay = self.vertex_layouts[rec.format]
        out = []
        e = lay.first_element
        for s in self.vertex_streams[lay.first_stream:lay.first_stream + lay.stream_count]:
            out.append((s, self.vertex_elements[e:e + s.element_count]))
            e += s.element_count
        if e != lay.first_element + lay.element_count:
            raise FmdlError('vertex layout element count mismatch')
        return out

    def _index_buffer(self):
        ib = [i for i, h in enumerate(self.buffer_headers) if h.is_index]
        if len(ib) != 1:
            raise FmdlError('expected exactly one index buffer, found %d' % len(ib))
        return ib[0]

    def _geometry_key(self):
        """Everything the placement of vertex and index data depends on."""
        return (tuple((m.vertex_count, len(m.indices)) for m in self.meshes),
                tuple(r.pack() for r in self.mesh_records),
                tuple(r.pack() for r in self.vertex_layouts),
                tuple(r.pack() for r in self.vertex_streams),
                tuple(r.pack() for r in self.vertex_elements),
                tuple(r.pack() for r in self.buffer_headers))

    def _decode_geometry(self, data):
        if not self.mesh_records:
            return
        ib = self.buffer_headers[self._index_buffer()]
        all_idx = np.frombuffer(data, '<u2', ib.length // 2, ib.offset)
        for rec in self.mesh_records:
            n = rec.vertex_count
            cols = {}
            region = {}
            for s, elems in self._mesh_streams(rec):
                key = s.buffer
                if key in region and region[key] != (s.offset, s.stride):
                    raise FmdlError('streams of one mesh disagree on buffer layout')
                region[key] = (s.offset, s.stride)
                bh = self.buffer_headers[s.buffer]
                raw = np.frombuffer(data, np.uint8, n * s.stride, bh.offset + s.offset).reshape(n, s.stride)
                for el in elems:
                    name = USAGE_NAMES.get(el.usage, 'usage%d' % el.usage)
                    if name in cols:
                        raise FmdlError('usage %s twice in one mesh' % name)
                    cols[name] = decode_column(raw, el.offset, el.dtype)
            if 'position' not in cols:
                raise FmdlError('mesh without positions')
            idx = all_idx[rec.first_index:rec.first_index + rec.index_count].copy()
            self.meshes.append(Mesh(rec, cols, idx))

    # ======================================================== writing
    def _check_meshes(self):
        if len(self.meshes) != len(self.mesh_records):
            raise FmdlError('meshes and mesh records are out of step')
        for rec, mesh in zip(self.mesh_records, self.meshes):
            if mesh.record is not rec:
                raise FmdlError('meshes and mesh records are out of step')
            n = mesh.vertex_count
            for c in mesh.vertices.values():
                if len(c) != n:
                    raise FmdlError('vertex columns of different length')
            if len(mesh.indices) % 3:
                raise FmdlError('index count is not a multiple of 3')
            if len(mesh.indices) and int(np.max(mesh.indices)) >= n:
                raise FmdlError('index out of range')

    def _patch_geometry(self):
        """Write the vertex columns and indices into a copy of the original
        buffers (same counts, same layout)."""
        data = bytearray(self._orig['geometry'])
        ib = self.buffer_headers[self._index_buffer()]
        for rec, mesh in zip(self.mesh_records, self.meshes):
            n = rec.vertex_count
            for s, elems in self._mesh_streams(rec):
                start = self.buffer_headers[s.buffer].offset + s.offset
                raw = np.frombuffer(data, np.uint8, n * s.stride, start).reshape(n, s.stride).copy()
                for el in elems:
                    encode_column(raw, el.offset, el.dtype, mesh.vertices[USAGE_NAMES.get(el.usage, 'usage%d' % el.usage)])
                data[start:start + n * s.stride] = raw.tobytes()
            a = ib.offset + 2 * rec.first_index
            data[a:a + 2 * rec.index_count] = np.asarray(mesh.indices, '<u2').tobytes()
        return bytes(data)

    def _layout_geometry(self):
        """Lay out the vertex and index buffers afresh from self.meshes and
        update stream offsets, buffer headers and the meshes' index ranges."""
        ibi = self._index_buffer()
        bufs = {i: bytearray() for i in range(len(self.buffer_headers))}
        first_index = 0
        for rec, mesh in zip(self.mesh_records, self.meshes):
            n = mesh.vertex_count
            rec.vertex_count = n
            per_buffer = {}
            for s, elems in self._mesh_streams(rec):
                per_buffer.setdefault(s.buffer, [s.stride, []])[1].append((s, elems))
            for bi, (stride, groups) in per_buffer.items():
                out = bufs[bi]
                out.extend(b'\0' * (_align(len(out)) - len(out)))
                off = len(out)
                raw = np.zeros((n, stride), np.uint8)
                for s, elems in groups:
                    s.offset = off
                    for el in elems:
                        name = USAGE_NAMES.get(el.usage, 'usage%d' % el.usage)
                        encode_column(raw, el.offset, el.dtype, mesh.vertices[name])
                out.extend(raw.tobytes())
            rec.first_index = first_index
            rec.index_count = len(mesh.indices)
            bufs[ibi].extend(np.asarray(mesh.indices, '<u2').tobytes())
            first_index += len(mesh.indices)
        data = bytearray()
        for i, h in enumerate(self.buffer_headers):
            data.extend(b'\0' * (_align(len(data)) - len(data)))
            if not h.is_index:
                bufs[i].extend(b'\0' * (_align(len(bufs[i])) - len(bufs[i])))
            h.offset = len(data)
            h.length = len(bufs[i])
            data.extend(bufs[i])
        return bytes(data)

    def _encode_geometry(self, keep):
        self._check_meshes()
        o = getattr(self, '_orig', None)
        if keep and o and self._geometry_key() == o['geometry_key']:
            return self._patch_geometry()
        return self._layout_geometry()

    def _encode_strings(self, keep):
        o = getattr(self, '_orig', None)
        if keep and o and self.strings == o['strings'] and \
                [h.pack() for h in self.string_headers] == o['string_headers']:
            return o['pool']
        pool = bytearray()
        self.string_headers = []
        for s in self.strings:
            e = s.encode('utf-8', 'surrogateescape')
            if len(e) > 0xFFFF:
                raise FmdlError('string too long')
            self.string_headers.append(StringHeader(3, len(e), len(pool)))
            pool.extend(e + b'\0')
        return bytes(pool) + self.string_pool_extra

    @staticmethod
    def _place(chunks, orig, orig_end, src, align, out):
        """Append chunks [(key, bytes)] to `out` (a section).  Where the
        original section had the same data before a chunk, the original gap
        bytes are copied; otherwise a 16-aligned chunk stays aligned and an
        unaligned one keeps its gap length.  Returns {key: offset}."""
        prev_end = 0
        cur_matches = True
        offsets = {}
        items = list(chunks) + [(None, b'')]
        for key, data in items:
            if orig is not None and key in orig or (key is None and orig is not None):
                o_off = orig[key][0] if key is not None else orig_end
                gap = max(0, o_off - prev_end)
                if cur_matches and len(out) == prev_end:
                    out.extend(src[prev_end:prev_end + gap])
                elif gap == 0:
                    out.extend(b'\0' * (_align(len(out), align) - len(out)))
                elif o_off % 16 == 0 and gap < 16:
                    out.extend(b'\0' * (_align(len(out)) - len(out)))
                else:
                    out.extend(b'\0' * gap)
                if key is not None:
                    prev_end = o_off + orig[key][1]
            else:
                cur_matches = False
                out.extend(b'\0' * (_align(len(out), align) - len(out)))
            if key is not None:
                offsets[key] = len(out)
                out.extend(data)
        return offsets

    def to_bytes(self, keep_layout=True):
        """The model as bytes.  keep_layout: reuse the original placement of
        blocks and buffers wherever the sizes still fit (gives a
        byte-identical file for an unchanged model).  With keep_layout=False
        everything is laid out afresh (16-byte aligned blocks)."""
        o = getattr(self, '_orig', None) if keep_layout else None
        s1data = {}
        if 2 in self.blocks1:
            s1data[2] = self._encode_geometry(keep_layout)
        if 3 in self.blocks1:
            s1data[3] = self._encode_strings(keep_layout)
        if 0 in self.blocks1:
            s1data[0] = np.asarray(self.parameter_values, '<f4').tobytes()
        for bid, data in self.raw1.items():
            s1data[bid] = data

        # section 0
        chunks0 = []
        counts = {}
        for bid in self.blocks0:
            if bid in RECORDS:
                recs = getattr(self, ATTR[bid])
                chunks0.append((bid, b''.join(r.pack() for r in recs)))
                counts[bid] = len(recs)
            else:
                chunks0.append((bid, self.raw0[bid].data))
                counts[bid] = self.raw0[bid].count
        sec0 = bytearray()
        if o:
            src0 = o['src'][o['s0o']:o['s0o'] + o['s0l']]
            off0 = self._place(chunks0, {k: (a, n) for k, a, n in o['lay0']}, o['s0l'], src0, 16, sec0)
        else:
            off0 = self._place(chunks0, None, 0, b'', 16, sec0)
            sec0.extend(b'\0' * (_align(len(sec0)) - len(sec0)))
        t0 = [(bid, counts[bid], off0[bid]) for bid in self.blocks0]

        # section 1
        chunks1 = [(bid, s1data[bid]) for bid in self.blocks1]
        sec1 = bytearray()
        if o:
            src1 = o['src'][o['s1o']:o['s1o'] + o['s1l']]
            off1 = self._place(chunks1, {k: (a, n) for k, a, n in o['lay1']}, o['s1l'], src1, 1, sec1)
        else:
            off1 = self._place(chunks1, None, 0, b'', 1, sec1)
        t1 = [(bid, off1[bid], len(s1data[bid])) for bid in self.blocks1]

        tables = b''.join(struct.pack('<HHI', *t) for t in t0) + \
                 b''.join(struct.pack('<III', *t) for t in t1)
        tables_end = self.table_offset + len(tables)
        out = bytearray(tables_end)
        out[0:4] = b'FMDL'
        out[4:8] = self.version
        out[56:64] = self.header_pad
        out[self.table_offset:tables_end] = tables
        # gaps tables -> section 0 -> section 1 as in the original when possible
        if o and tables_end == o['tables_end']:
            out.extend(o['src'][tables_end:o['s0o']])
        else:
            out.extend(b'\0' * (_align(len(out)) - len(out)))
        s0o = len(out)
        out.extend(sec0)
        if o and s0o == o['s0o'] and len(sec0) == o['s0l']:
            out.extend(o['src'][o['s0o'] + o['s0l']:o['s1o']])
        else:
            out.extend(b'\0' * (_align(len(out)) - len(out)))
        s1o = len(out)
        out.extend(sec1)
        out.extend(self.tail)
        struct.pack_into('<QQQ', out, 8, self.table_offset,
                         sum(1 << i for i in self.blocks0), sum(1 << i for i in self.blocks1))
        struct.pack_into('<6I', out, 32, len(t0), len(t1), s0o, len(sec0), s1o, len(sec1))
        return bytes(out)

    def write(self, path, keep_layout=True):
        with open(path, 'wb') as f:
            f.write(self.to_bytes(keep_layout))

    # ======================================================== convenience
    def string(self, i):
        return self.strings[i]

    def mesh_names(self):
        """A readable name per mesh: '<mesh group>_<n>'."""
        def group_name(g):
            while g >= 0:                      # nearest named group upwards
                n = self.strings[self.mesh_groups[g].name]
                if n:
                    return n
                g = self.mesh_groups[g].parent
            return 'mesh'
        owner = {}
        for e in self.mesh_group_entries:
            for k in range(e.first_mesh, e.first_mesh + e.mesh_count):
                owner[k] = group_name(e.mesh_group)
        return ['%s_%d' % (owner.get(i, 'mesh'), i) for i in range(len(self.meshes))]

    def material_of(self, mesh_index):
        """{'name', 'technique', 'textures': {role: path}, 'parameters': {name: vec4}}"""
        mi = self.material_instances[self.mesh_records[mesh_index].material_instance]
        mat = self.materials[mi.material]
        S = self.strings
        tex = {}
        for p in self.material_parameters[mi.first_texture:mi.first_texture + mi.texture_count]:
            t = self.textures[p.ref]
            tex[S[p.name]] = S[t.path] + S[t.name]
        par = {}
        for p in self.material_parameters[mi.first_parameter:mi.first_parameter + mi.parameter_count]:
            par[S[p.name]] = tuple(float(x) for x in self.parameter_values[p.ref])
        return dict(name=S[mi.name], material=S[mat.name], technique=S[mat.technique],
                    textures=tex, parameters=par)

    def texture_paths(self):
        return [self.strings[t.path] + self.strings[t.name] for t in self.textures]

    def bone_names(self):
        return [self.strings[b.name] for b in self.bones]

    # ---- whole-model vertex access (all meshes stacked in mesh order)
    def vertex_offsets(self):
        o = [0]
        for m in self.meshes:
            o.append(o[-1] + m.vertex_count)
        return o

    def all_positions(self):
        return np.concatenate([m.positions() for m in self.meshes]) if self.meshes else np.zeros((0, 3), np.float32)

    def set_all_positions(self, pos, update_bounds=True):
        pos = np.asarray(pos)
        o = self.vertex_offsets()
        if pos.shape != (o[-1], 3):
            raise FmdlError(f'expected ({o[-1]}, 3) positions, got {pos.shape}')
        for i, m in enumerate(self.meshes):
            m.set_positions(pos[o[i]:o[i + 1]])
        if update_bounds:
            self.update_bounds()

    # ---- bounding boxes
    def _mesh_group_boxes(self):
        """Box per mesh group: its own meshes plus its child groups."""
        box = {}
        for e in self.mesh_group_entries:
            for k in range(e.first_mesh, e.first_mesh + e.mesh_count):
                p = self.meshes[k].vertices['position']
                lo, hi = p.min(0), p.max(0)
                g = e.mesh_group
                while g >= 0:
                    if g in box:
                        box[g] = (np.minimum(box[g][0], lo), np.maximum(box[g][1], hi))
                    else:
                        box[g] = (lo, hi)
                    g = self.mesh_groups[g].parent
        return box

    def _bone_boxes(self):
        """Box per bone over the vertices it moves (weight > 0)."""
        box = {}
        for m in self.meshes:
            v = m.vertices
            if 'bone_indices0' not in v:
                continue
            bones = self.bone_groups[m.record.bone_group].used()
            pos = v['position']
            for slot in ('0', '1'):
                if 'bone_indices' + slot not in v:
                    continue
                idx, w = v['bone_indices' + slot], v['bone_weights' + slot]
                for k in range(4):
                    sel = w[:, k] > 0
                    for local in np.unique(idx[sel, k]):
                        p = pos[sel & (idx[:, k] == local)]
                        bi = bones[local]
                        lo, hi = p.min(0), p.max(0)
                        if bi in box:
                            box[bi] = (np.minimum(box[bi][0], lo), np.maximum(box[bi][1], hi))
                        else:
                            box[bi] = (lo, hi)
        return box

    def computed_bounds(self):
        """{bbox index: (min xyz, max xyz)} as the vertices are now."""
        out = {}
        for g, (lo, hi) in self._mesh_group_boxes().items():
            for e in self.mesh_group_entries:
                if e.mesh_group == g:
                    out[e.bbox] = (lo, hi)
        for bi, (lo, hi) in self._bone_boxes().items():
            out[self.bones[bi].bbox] = (lo, hi)
        return out

    def update_bounds(self):
        """Recompute the mesh-group and bone bounding boxes after moving vertices."""
        for k, (lo, hi) in self.computed_bounds().items():
            bb = self.bounding_boxes[k]
            bb.max = (float(hi[0]), float(hi[1]), float(hi[2]), bb.max[3])
            bb.min = (float(lo[0]), float(lo[1]), float(lo[2]), bb.min[3])

    def summary(self):
        lines = ['FMDL %.2f: %d bones, %d meshes, %d materials, %d textures' % (
            struct.unpack('<f', self.version)[0], len(self.bones), len(self.meshes),
            len(self.material_instances), len(self.textures))]
        for name, m in zip(self.mesh_names(), self.meshes):
            mat = self.material_of(self.meshes.index(m))
            lines.append('  %-22s %6d vertices %6d triangles  %-20s %s' % (
                name, m.vertex_count, len(m.indices) // 3, mat['name'], ','.join(m.vertices)))
        return '\n'.join(lines)
