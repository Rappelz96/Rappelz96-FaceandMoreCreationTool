"""Read and update the supported PES face_diff.bin eye parameters.

The FACE v5 block stores eye scale and rotations near the header and eye bone
positions in the later bone-position table. Unknown bytes are intentionally
kept verbatim so an edit cannot disturb unrelated face settings.
"""
import math
import struct


class FaceDiffError(ValueError):
    """Invalid or unsupported face_diff.bin data."""


class FaceDiff:
    MAGIC = b'FACE'
    VERSION = 5
    MIN_SIZE = 0x170

    EYE_SCALE_OFFSET = 0x08
    RIGHT_EYE_ROTATION_OFFSET = 0x14
    LEFT_EYE_ROTATION_OFFSET = 0x20
    RIGHT_EYE_POSITION_OFFSET = 0x150
    LEFT_EYE_POSITION_OFFSET = 0x160

    def __init__(self, data):
        raw = bytes(data)
        if len(raw) < self.MIN_SIZE:
            raise FaceDiffError(f'face_diff.bin is too short ({len(raw)} bytes)')
        if raw[:4] != self.MAGIC:
            raise FaceDiffError('face_diff.bin has an unknown signature')
        version, = struct.unpack_from('<I', raw, 4)
        if version != self.VERSION:
            raise FaceDiffError(f'unsupported face_diff.bin version {version}')
        self._data = bytearray(raw)

    @staticmethod
    def _values(values, count, label):
        try:
            result = tuple(float(value) for value in values)
        except (TypeError, ValueError, OverflowError) as error:
            raise FaceDiffError(f'{label} must contain {count} numbers') from error
        if len(result) != count or not all(math.isfinite(value) for value in result):
            raise FaceDiffError(f'{label} must contain {count} finite numbers')
        return result

    def _get3(self, offset):
        values = struct.unpack_from('<3f', self._data, offset)
        if not all(math.isfinite(value) for value in values):
            raise FaceDiffError('face_diff.bin contains a non-finite eye value')
        return tuple(float(value) for value in values)

    def _set3(self, offset, values, label):
        values = self._values(values, 3, label)
        struct.pack_into('<3f', self._data, offset, *values)

    @property
    def eye_scale(self):
        """Scale of the game's shared eyeball model on its X, Y and Z axes."""
        return self._get3(self.EYE_SCALE_OFFSET)

    @eye_scale.setter
    def eye_scale(self, values):
        self._set3(self.EYE_SCALE_OFFSET, values, 'eye scale')

    @property
    def right_eye_rotation(self):
        """Right-eye rotation in degrees (the third, spin value is preserved)."""
        return self._get3(self.RIGHT_EYE_ROTATION_OFFSET)

    @property
    def left_eye_rotation(self):
        """Left-eye rotation in degrees (the third, spin value is preserved)."""
        return self._get3(self.LEFT_EYE_ROTATION_OFFSET)

    def set_eye_rotation_xy(self, side, vertical, horizontal):
        if side not in ('right', 'left'):
            raise FaceDiffError('eye side must be right or left')
        offset = (self.RIGHT_EYE_ROTATION_OFFSET if side == 'right'
                  else self.LEFT_EYE_ROTATION_OFFSET)
        values = self._values((vertical, horizontal), 2, f'{side} eye rotation')
        struct.pack_into('<2f', self._data, offset, *values)

    @property
    def right_eye_position(self):
        """Right-eye bone position in native game coordinates."""
        return self._get3(self.RIGHT_EYE_POSITION_OFFSET)

    @right_eye_position.setter
    def right_eye_position(self, values):
        self._set3(self.RIGHT_EYE_POSITION_OFFSET, values, 'right eye position')

    @property
    def left_eye_position(self):
        """Left-eye bone position in native game coordinates."""
        return self._get3(self.LEFT_EYE_POSITION_OFFSET)

    @left_eye_position.setter
    def left_eye_position(self, values):
        self._set3(self.LEFT_EYE_POSITION_OFFSET, values, 'left eye position')

    def to_bytes(self):
        return bytes(self._data)
