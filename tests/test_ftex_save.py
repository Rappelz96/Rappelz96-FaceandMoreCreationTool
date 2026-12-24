import struct
import unittest

import numpy as np
from PIL import Image

from pesfmt.ftex import BC7, DXT1, DXT5, Ftex, _scaled, encode_blocks


def make(picture, fmt, mips=3):
    """A small texture file in memory: every level in one plain chunk."""
    levels = []
    for i in range(mips):
        w, h = picture.width >> i, picture.height >> i
        levels.append(encode_blocks(picture if i == 0 else _scaled(picture, w, h), fmt))
    head = bytearray(64)
    head[:4] = b'FTEX'
    struct.pack_into('<HHHHB', head, 8, fmt, picture.width, picture.height, 1, mips)
    table, body = bytearray(), bytearray()
    for i, data in enumerate(levels):
        offset = 64 + 16 * mips + len(body)
        table += struct.pack('<IIIBBH', offset, len(data), 8 + len(data), i, 0, 1)
        body += struct.pack('<HHI', len(data), len(data) & 0xFFFF, 8 | 0x80000000) + data
    return Ftex(bytes(head + table + body))


def noise():
    rng = np.random.default_rng(1)
    pixels = rng.integers(0, 256, (64, 128, 4), np.uint8)
    pixels[..., 3] = 255
    return Image.fromarray(pixels, 'RGBA')


class LosslessSave(unittest.TestCase):
    def test_saving_without_a_change_returns_the_same_file(self):
        for fmt in (DXT1, DXT5, BC7):
            texture = make(noise(), fmt)
            self.assertEqual(texture.to_bytes_with(texture.image()), texture.raw, fmt)

    def test_only_the_changed_blocks_are_encoded_again(self):
        for fmt in (DXT1, DXT5, BC7):
            texture = make(noise(), fmt)
            picture = texture.image()
            picture.paste((255, 0, 0, 255), (8, 4, 20, 12))          # blocks 2..4 of rows 1 and 2
            saved = Ftex(texture.to_bytes_with(picture))
            size = 8 if fmt == DXT1 else 16
            old, new = (np.frombuffer(t.levels[0], np.uint8).reshape(-1, size) for t in (texture, saved))
            changed = set(np.flatnonzero((old != new).any(1)).tolist())
            self.assertTrue(changed, fmt)
            self.assertLessEqual(changed, {row * 32 + column for row in (1, 2) for column in (2, 3, 4)}, fmt)
            self.assertGreater(np.asarray(saved.image())[8, 12, 0], 200, fmt)


if __name__ == '__main__':
    unittest.main()
