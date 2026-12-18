"""FPK archives (Fox Engine package, "foxfpk").

Layout as found in PES 2021 face.fpk files:

    0x00  'foxfpk\\0' + platform 'win' (10 bytes)
    0x0A  u32  total file size
    0x0E  18 bytes zero
    0x20  u32  unknown (always 2)
    0x24  u32  file count
    0x28  u32  reference count
    0x2C  u32  zero
    0x30  file entries, 48 bytes each:
              u64 data offset, u64 data size, u64 name offset, u64 name length,
              16 bytes MD5 of the name
          reference entries, 32 bytes each:
              u64 name offset, u64 name length, 16 bytes MD5 of the name
          names, zero terminated (files first, then references)
          zero padding to 16
          file data, each start aligned to 16, end of file padded to 16
"""
import hashlib
import struct

MAGIC = b'foxfpk\x00'
_HEAD = 0x30
_FILE_ENTRY = 48
_REF_ENTRY = 32


def _align(n, a=16):
    return (n + a - 1) // a * a


class FpkError(ValueError):
    pass


class FpkFile:
    """One file inside a package: a name ('face_high.fmdl') and its bytes."""

    def __init__(self, name, data):
        self.name = name
        self.data = bytes(data)

    def __repr__(self):
        return f'FpkFile({self.name!r}, {len(self.data)} bytes)'


class Fpk:
    def __init__(self, files=None, references=None, platform=b'win', unknown=2):
        self.files = list(files or [])
        self.references = list(references or [])   # plain path strings
        self.platform = platform
        self.unknown = unknown

    # ---------------------------------------------------------------- reading
    @classmethod
    def from_bytes(cls, d):
        d = bytes(d)
        if d[:7] != MAGIC:
            raise FpkError('not an fpk file (magic %r)' % d[:7])
        platform = d[7:10]
        size, = struct.unpack_from('<I', d, 10)
        if size != len(d):
            raise FpkError(f'size field {size} != file size {len(d)}')
        unknown, nfiles, nrefs, zero = struct.unpack_from('<IIII', d, 0x20)
        files = []
        p = _HEAD
        for _ in range(nfiles):
            off, ln, so, sl = struct.unpack_from('<QQQQ', d, p)
            md5 = d[p + 32:p + 48]
            name = d[so:so + sl].decode('utf-8')
            if hashlib.md5(name.encode('utf-8')).digest() != md5:
                raise FpkError(f'name hash mismatch for {name!r}')
            files.append(FpkFile(name, d[off:off + ln]))
            p += _FILE_ENTRY
        refs = []
        for _ in range(nrefs):
            so, sl = struct.unpack_from('<QQ', d, p)
            refs.append(d[so:so + sl].decode('utf-8'))
            p += _REF_ENTRY
        fpk = cls(files, refs, platform, unknown)
        if zero:
            raise FpkError('unexpected value at 0x2C: %d' % zero)
        return fpk

    @classmethod
    def read(cls, path):
        with open(path, 'rb') as f:
            return cls.from_bytes(f.read())

    # ---------------------------------------------------------------- writing
    def to_bytes(self):
        names = [f.name.encode('utf-8') for f in self.files]
        refs = [r.encode('utf-8') for r in self.references]
        p = _HEAD + _FILE_ENTRY * len(names) + _REF_ENTRY * len(refs)
        name_off = []
        for n in names + refs:
            name_off.append(p)
            p += len(n) + 1
        p = _align(p)
        data_off = []
        for f in self.files:
            data_off.append(p)
            p = _align(p + len(f.data))
        total = p

        out = bytearray(total)
        out[0:7] = MAGIC
        out[7:10] = self.platform
        struct.pack_into('<I', out, 10, total)
        struct.pack_into('<IIII', out, 0x20, self.unknown, len(names), len(refs), 0)
        q = _HEAD
        for i, f in enumerate(self.files):
            struct.pack_into('<QQQQ', out, q, data_off[i], len(f.data), name_off[i], len(names[i]))
            out[q + 32:q + 48] = hashlib.md5(names[i]).digest()
            q += _FILE_ENTRY
        for j, r in enumerate(refs):
            struct.pack_into('<QQ', out, q, name_off[len(names) + j], len(r))
            out[q + 16:q + 32] = hashlib.md5(r).digest()
            q += _REF_ENTRY
        for n, o in zip(names + refs, name_off):
            out[o:o + len(n)] = n
        for f, o in zip(self.files, data_off):
            out[o:o + len(f.data)] = f.data
        return bytes(out)

    def write(self, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes())

    # ---------------------------------------------------------------- access
    def names(self):
        return [f.name for f in self.files]

    def get(self, name):
        for f in self.files:
            if f.name == name:
                return f.data
        raise KeyError(name)

    def set(self, name, data):
        """Replace a file's bytes, or append the file if it is not there."""
        for f in self.files:
            if f.name == name:
                f.data = bytes(data)
                return
        self.files.append(FpkFile(name, data))

    def remove(self, name):
        self.files = [f for f in self.files if f.name != name]

    def __contains__(self, name):
        return any(f.name == name for f in self.files)

    def __repr__(self):
        return f'Fpk({self.files!r})'
