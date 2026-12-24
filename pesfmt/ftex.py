"""FTEX textures (Fox Engine): read, decode to an image, write a new image
in the layout of an existing file.

    0x00  'FTEX' ...
    0x08  u16 format (2 DXT1, 4 DXT5, 11 BC7), u16 width, u16 height,
          u16 depth, u8 mip count
    0x40  per mip 16 bytes: u32 offset, u32 data size, u32 stored size,
          u8 mip index, u8 unknown, u16 chunk count
    at each mip offset: per chunk u16 stored size, u16 size (0 = 65536),
          u32 offset (from the mip start); the top bit of the offset
          (0x80000000) marks a chunk stored without compression, otherwise
          a chunk is zlib-compressed when its stored size differs from its size
"""
import os
from concurrent.futures import ThreadPoolExecutor
import io
import struct
import zlib

import numpy as np
from PIL import Image

DXT1, DXT5, BC7 = 2, 4, 11
RAW_FLAG = 0x80000000        # chunk offset bit: stored without compression


class Ftex:
    def __init__(self, data):
        d = bytes(data)
        if d[:4] != b'FTEX':
            raise ValueError('not an ftex file')
        self.head = d[:64]
        self.raw = bytes(d)
        self.format, self.width, self.height, self.depth, self.mip_count = struct.unpack_from('<HHHHB', d, 8)
        self.table = [list(struct.unpack_from('<IIIBBH', d, 64 + i * 16)) for i in range(self.mip_count)]
        self.levels, self.chunk_sizes = [], []
        for off, dsize, csize, mi, x, nch in self.table:
            parts, sizes = [], []
            for c in range(nch):
                cs, s, co = struct.unpack_from('<HHI', d, off + c * 8)
                s = s or 65536
                plain = bool(co & RAW_FLAG) or cs == s
                co &= ~RAW_FLAG
                raw = d[off + co:off + co + cs]
                if len(raw) != cs:
                    raise ValueError('mip %d chunk %d runs past the end of the file' % (mi, c))
                part = raw if plain else zlib.decompress(raw)
                if len(part) != s:
                    raise ValueError('mip %d chunk %d: %d bytes, expected %d' % (mi, c, len(part), s))
                parts.append(part)
                sizes.append(s)
            self.levels.append(b''.join(parts))
            if len(self.levels[-1]) != dsize:
                raise ValueError('mip %d: %d bytes, table says %d' % (mi, len(self.levels[-1]), dsize))
            self.chunk_sizes.append(sizes)

    @classmethod
    def read(cls, path):
        with open(path, 'rb') as f:
            return cls(f.read())

    def image(self, mip=0):
        """PIL RGBA image of a mip level."""
        w, h = max(1, self.width >> mip), max(1, self.height >> mip)
        return decode_blocks(self.levels[mip], w, h, self.format)

    def to_bytes_with(self, img):
        """A new file with the same format, size, mips and chunking, holding img.

        Block compression loses a little every time it is redone, so only the 4x4 blocks whose pixels differ from
        this texture are encoded again; all others keep their bytes. Without any change the file is returned as is."""
        if img.size != (self.width, self.height):
            raise ValueError(f'image size {img.size} != {(self.width, self.height)}')
        out = bytearray(self.head) + bytearray(16 * self.mip_count)
        table = [list(x) for x in self.table]
        blobs = []
        rgba, old = img.convert('RGBA'), self.image()
        levels = []
        for i in range(self.mip_count):
            w, h = max(1, self.width >> i), max(1, self.height >> i)
            # a smaller level changes where the same scaling of the old and the new picture differ (the file's own
            # smaller levels may have been scaled by another tool, so they are no measure for that)
            before = old if i == 0 else _scaled(old, w, h)
            levels.append(_patched(self.levels[i], before, rgba if i == 0 else _scaled(rgba, w, h), self.format, i))
        if levels == self.levels:
            return self.raw
        parts = []                                     # per level: its chunks, cut as the file had them
        for i, data in enumerate(levels):
            p, cut = 0, []
            for size in self.chunk_sizes[i]:
                cut.append(data[p:p + size]); p += size
            parts.append(cut)
        # compression is most of the work and releases the interpreter lock: several chunks at once
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            packed = iter(list(pool.map(lambda part: zlib.compress(part, 9), [c for cut in parts for c in cut])))
        for i, cut in enumerate(parts):
            tab, dat, pos = bytearray(), bytearray(), 8 * len(cut)
            for part in cut:
                z = next(packed)
                plain = len(z) >= len(part) and len(part) <= 0xFFFF
                store = part if plain else z
                tab += struct.pack('<HHI', len(store), len(part) & 0xFFFF, pos | (RAW_FLAG if plain else 0))
                dat += store; pos += len(store)
            blobs.append(bytes(tab + dat))
        for i in sorted(range(self.mip_count), key=lambda i: self.table[i][0]):
            table[i][0] = len(out); table[i][2] = len(blobs[i]); out += blobs[i]
        for i, row in enumerate(table):
            struct.pack_into('<IIIBBH', out, 64 + i * 16, *row)
        return bytes(out)

    def write_with(self, img, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes_with(img))


def _scaled(rgba, w, h):
    # colour and alpha separately: PIL premultiplies RGBA when resizing, which would blacken colour under alpha 0
    out = rgba.convert('RGB').resize((w, h), Image.LANCZOS).convert('RGBA')
    out.putalpha(rgba.getchannel('A').resize((w, h), Image.LANCZOS))
    return out


def _patched(data, before, after, fmt, mip):
    """`data` (the compressed blocks of one level) with the blocks encoded again where `after` differs from `before`."""
    pixels = _blocks(after)
    changed = np.flatnonzero((pixels != _blocks(before)).any((1, 2)))
    size = 8 if fmt == DXT1 else 16
    if len(data) != len(pixels) * size:
        raise ValueError('mip %d: %d bytes, expected %d' % (mip, len(pixels) * size, len(data)))
    if not len(changed):
        return data
    # the changed blocks side by side as one small picture, 64 to a row
    columns = min(64, len(changed))
    rows = (len(changed) + columns - 1) // columns
    sheet = np.zeros((rows * columns, 16, 4), np.uint8)
    sheet[:len(changed)] = pixels[changed]
    sheet = sheet.reshape(rows, columns, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(rows * 4, columns * 4, 4)
    encoded = np.frombuffer(encode_blocks(Image.fromarray(sheet, 'RGBA'), fmt), np.uint8).reshape(-1, size)
    out = np.frombuffer(data, np.uint8).reshape(-1, size).copy()
    out[changed] = encoded[:len(changed)]
    return out.tobytes()


# ---------------------------------------------------------------- codecs
def _dds_header(data, w, h, fmt):
    hdr = bytearray(128); hdr[0:4] = b'DDS '
    struct.pack_into('<IIIIIII', hdr, 4, 124, 0x1007 | 0x80000, h, w, len(data), 0, 1)
    struct.pack_into('<I', hdr, 76, 32)
    struct.pack_into('<I', hdr, 80, 4)
    struct.pack_into('<I', hdr, 108, 0x1000)
    if fmt == BC7:
        hdr[84:88] = b'DX10'
        hdr += struct.pack('<IIIII', 98, 3, 0, 1, 0)
    else:
        hdr[84:88] = b'DXT1' if fmt == DXT1 else b'DXT5'
    return bytes(hdr) + data


def decode_blocks(data, w, h, fmt):
    pw, ph = max(4, (w + 3) // 4 * 4), max(4, (h + 3) // 4 * 4)
    im = Image.open(io.BytesIO(_dds_header(data, pw, ph, fmt)))
    im.load()
    return im.convert('RGBA').crop((0, 0, w, h))


def _blocks(img):
    a = np.asarray(img.convert('RGBA'), dtype=np.float32)
    h, w = a.shape[:2]
    pw, ph = max(4, (w + 3) // 4 * 4), max(4, (h + 3) // 4 * 4)
    if (pw, ph) != (w, h):
        b = np.zeros((ph, pw, 4), np.float32); b[:h, :w] = a; a = b
    return a.reshape(ph // 4, 4, pw // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)


_BC7_WEIGHTS = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64], np.float32)


def encode_bc7(img):
    """BC7 mode 6 (one subset, RGBA endpoints with p-bits, 4-bit indices)."""
    px = _blocks(img)
    n = px.shape[0]
    lo, hi = px.min(1), px.max(1)
    ins = (hi - lo) / 32.0
    lo, hi = np.clip(lo + ins, 0, 255), np.clip(hi - ins, 0, 255)
    best_e, res = None, None
    for p0 in (0, 1):
        for p1 in (0, 1):
            q0 = np.clip(np.round((lo - p0) / 2), 0, 127).astype(np.int64)
            q1 = np.clip(np.round((hi - p1) / 2), 0, 127).astype(np.int64)
            e0, e1 = (q0 * 2 + p0).astype(np.float32), (q1 * 2 + p1).astype(np.float32)
            dv = e1 - e0
            dd = (dv * dv).sum(1, keepdims=True); dd[dd == 0] = 1
            t = ((px - e0[:, None]) * dv[:, None]).sum(2) / dd
            idx = np.clip(np.round(t * 15), 0, 15).astype(np.int64)
            wv = _BC7_WEIGHTS[idx][..., None]
            rec = np.floor((e0[:, None] * (64 - wv) + e1[:, None] * wv + 32) / 64)
            err = ((rec - px) ** 2).sum((1, 2))
            cand = [q0, q1, np.full(n, p0), np.full(n, p1), idx]
            if best_e is None:
                best_e, res = err, cand
            else:
                m = err < best_e
                best_e = np.where(m, err, best_e)
                res = [np.where(m[:, None], v, r) if v.ndim == 2 else np.where(m, v, r) for v, r in zip(cand, res)]
    q0, q1, p0, p1, idx = res
    sw = idx[:, 0] >= 8                       # anchor index must have MSB 0
    q0, q1 = np.where(sw[:, None], q1, q0), np.where(sw[:, None], q0, q1)
    p0, p1 = np.where(sw, p1, p0), np.where(sw, p0, p1)
    idx = np.where(sw[:, None], 15 - idx, idx)
    # assemble the 128-bit blocks as two 64-bit halves with numpy
    fields = [(np.full(n, 1 << 6, np.uint64), 7)]
    for c in range(4):
        fields += [(q0[:, c], 7), (q1[:, c], 7)]
    fields += [(p0, 1), (p1, 1), (idx[:, 0], 3)] + [(idx[:, k], 4) for k in range(1, 16)]
    lo64 = np.zeros(n, np.uint64); hi64 = np.zeros(n, np.uint64)
    pos = 0
    for i, (v, bits) in enumerate(fields):
        v = v.astype(np.uint64)
        if i == 0:
            lo64 |= v; pos = 7; continue
        if pos + bits <= 64:
            lo64 |= v << np.uint64(pos)
        elif pos >= 64:
            hi64 |= v << np.uint64(pos - 64)
        else:
            lo_bits = 64 - pos
            lo64 |= (v & np.uint64((1 << lo_bits) - 1)) << np.uint64(pos)
            hi64 |= v >> np.uint64(lo_bits)
        pos += bits
    return np.stack([lo64, hi64], 1).astype('<u8').tobytes()


def encode_dxt(img, fmt):
    a = img.convert('RGBA')
    w, h = a.size
    pw, ph = max(4, (w + 3) // 4 * 4), max(4, (h + 3) // 4 * 4)
    if (pw, ph) != (w, h):
        c = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); c.paste(a, (0, 0)); a = c
    b = io.BytesIO()
    a.save(b, 'DDS', pixel_format='DXT5' if fmt == DXT5 else 'DXT1')
    return b.getvalue()[128:]


def encode_blocks(img, fmt):
    if fmt == BC7:
        return encode_bc7(img)
    if fmt in (DXT1, DXT5):
        return encode_dxt(img, fmt)
    raise ValueError('unsupported ftex format %d' % fmt)
