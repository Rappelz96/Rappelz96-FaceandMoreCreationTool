import struct
import unittest
from pathlib import Path

from pesfmt import FaceDiff, FaceDiffError, Fpk, FpkFile


def sample_diff():
    data = bytearray(960)
    data[:4] = b'FACE'
    struct.pack_into('<I', data, 4, 5)
    struct.pack_into('<3f', data, 0x08, 0.94, 0.94, 0.94)
    struct.pack_into('<3f', data, 0x14, 1.5, 0.5, 0.25)
    struct.pack_into('<3f', data, 0x20, 1.5, -0.5, -0.25)
    struct.pack_into('<3f', data, 0x150, 0.003, -0.005, 0.004)
    struct.pack_into('<3f', data, 0x160, 0.002, -0.004, -0.003)
    return bytes(data)


def assert_vector_almost_equal(test, actual, expected):
    test.assertEqual(len(actual), len(expected))
    for got, want in zip(actual, expected):
        test.assertAlmostEqual(got, want, places=6)


class FaceDiffTests(unittest.TestCase):
    def test_eye_editor_and_workspace_sources_compile(self):
        root = Path(__file__).resolve().parents[1]
        for relative in ('faceforge/eye_editor.py', 'faceforge/workspace.py', 'FaceForge.pyw'):
            path = root / relative
            compile(path.read_text(encoding='utf-8'), str(path), 'exec')

    def test_reads_known_eye_values(self):
        diff = FaceDiff(sample_diff())
        assert_vector_almost_equal(self, diff.eye_scale, (0.94, 0.94, 0.94))
        assert_vector_almost_equal(self, diff.right_eye_rotation, (1.5, 0.5, 0.25))
        assert_vector_almost_equal(self, diff.left_eye_rotation, (1.5, -0.5, -0.25))
        assert_vector_almost_equal(self, diff.right_eye_position, (0.003, -0.005, 0.004))
        assert_vector_almost_equal(self, diff.left_eye_position, (0.002, -0.004, -0.003))

    def test_writes_eye_fields_and_preserves_every_other_byte(self):
        original = sample_diff()
        diff = FaceDiff(original)
        diff.eye_scale = (1.1, 1.05, 0.98)
        diff.set_eye_rotation_xy('right', 2.0, -1.0)
        diff.set_eye_rotation_xy('left', -2.0, 1.0)
        diff.right_eye_position = (0.01, 0.02, -0.01)
        diff.left_eye_position = (-0.01, -0.02, 0.01)
        changed = diff.to_bytes()

        allowed = (
            (0x08, 0x14), (0x14, 0x1C), (0x20, 0x28),
            (0x150, 0x15C), (0x160, 0x16C),
        )
        for index, (before, after) in enumerate(zip(original, changed)):
            if not any(start <= index < end for start, end in allowed):
                self.assertEqual(after, before, f'unexpected change at byte 0x{index:X}')
        self.assertAlmostEqual(FaceDiff(changed).right_eye_rotation[2], 0.25)
        self.assertAlmostEqual(FaceDiff(changed).left_eye_rotation[2], -0.25)

    def test_rejects_bad_signature_version_and_truncated_data(self):
        for data in (b'NOPE' + sample_diff()[4:], sample_diff()[:100]):
            with self.assertRaises(FaceDiffError):
                FaceDiff(data)
        wrong_version = bytearray(sample_diff())
        struct.pack_into('<I', wrong_version, 4, 6)
        with self.assertRaises(FaceDiffError):
            FaceDiff(wrong_version)

    def test_rejects_non_finite_values(self):
        diff = FaceDiff(sample_diff())
        with self.assertRaises(FaceDiffError):
            diff.eye_scale = (1.0, float('nan'), 1.0)

    def test_fpk_roundtrip_changes_only_face_diff_payload(self):
        original = sample_diff()
        archive = Fpk(
            files=[FpkFile('face_diff.bin', original),
                   FpkFile('face_high.fmdl', b'unchanged model data')],
            references=['sourceimages/#windx11/face_bsm.ftex'])
        parsed = Fpk.from_bytes(archive.to_bytes())
        diff = FaceDiff(parsed.get('face_diff.bin'))
        diff.eye_scale = (1.02, 1.02, 1.02)
        parsed.set('face_diff.bin', diff.to_bytes())

        result = Fpk.from_bytes(parsed.to_bytes())
        self.assertEqual(result.get('face_high.fmdl'), b'unchanged model data')
        self.assertEqual(result.references, archive.references)
        assert_vector_almost_equal(self, FaceDiff(result.get('face_diff.bin')).eye_scale,
                                   (1.02, 1.02, 1.02))


if __name__ == '__main__':
    unittest.main()
