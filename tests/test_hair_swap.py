import tempfile
import unittest
from pathlib import Path

import numpy as np

from faceforge import hair_swap

ROOT = Path(__file__).resolve().parent.parent.parent


class DestinationTests(unittest.TestCase):
    def test_destination_must_be_new_and_outside_the_face(self):
        with tempfile.TemporaryDirectory() as folder:
            face = Path(folder) / 'face'
            face.mkdir()
            with self.assertRaises(hair_swap.HairSwapError):
                hair_swap.check_destination(face, face)
            with self.assertRaises(hair_swap.HairSwapError):
                hair_swap.check_destination(face, face / 'copy')
            busy = Path(folder) / 'busy'
            busy.mkdir()
            (busy / 'x').write_text('1')
            with self.assertRaises(hair_swap.HairSwapError):
                hair_swap.check_destination(face, busy)
            hair_swap.check_destination(face, Path(folder) / 'new')
            hair_swap.check_destination(face, Path(folder) / 'empty-is-fine')

    def test_missing_face_or_donor_is_reported_and_nothing_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'out'
            with self.assertRaises(hair_swap.HairSwapError):
                hair_swap.swap_hair(Path(folder) / 'nope', Path(folder) / 'nada', target)
            self.assertFalse(target.exists())

    def test_target_colour(self):
        self.assertIsNone(hair_swap.target_colour(None))
        self.assertEqual(tuple(hair_swap.target_colour('schwarz')), (20, 18, 17))
        self.assertEqual(tuple(hair_swap.target_colour((1, 2, 3))), (1, 2, 3))


class RealFaceTests(unittest.TestCase):
    def faces(self):
        face = next(iter(ROOT.glob('Spieltest-0.66/2-*/125831')), None)
        donor = next(iter(sorted(ROOT.glob('Backup-FC-Hansa-Rostock-vor-Hautton-Fix/*/#Win/face.fpk'))), None)
        models = ROOT / 'FaceForge' / 'models' / 'face_landmarker.task'
        if face is None or donor is None or not models.is_file():
            self.skipTest('no real faces / models available')
        from faceforge import hairmatch, landmarks
        landmarks.MODEL = str(models)
        return face, donor.parent.parent, hairmatch

    def test_swap_writes_a_readable_copy_and_changes_only_the_hair(self):
        face, donor, hairmatch = self.faces()
        from pesfmt import FaceFpk
        from pesfmt.ftex import Ftex
        with tempfile.TemporaryDirectory() as folder:
            before = {p.name: p.read_bytes() for p in (face / '#Win').iterdir()}
            out = hair_swap.swap_hair(face, donor, Path(folder) / face.name, ref_uv=hairmatch.reference_uvs(str(face)))
            fpk = FaceFpk.read(str(out / '#Win' / 'face.fpk'))
            self.assertIn('hair_high.fmdl', fpk.model_names())
            self.assertIn('face_high.fmdl', fpk.model_names())
            own = np.asarray(Ftex.read(face / 'sourceimages' / '#windx11' / 'face_bsm_alp.ftex').image().convert('RGB'), np.int16)
            new = np.asarray(Ftex.read(out / 'sourceimages' / '#windx11' / 'face_bsm_alp.ftex').image().convert('RGB'), np.int16)
            self.assertEqual(own.shape, new.shape)
            h, w = own.shape[:2]
            centre = (slice(h // 2 - h // 10, h // 2 + h // 10), slice(w // 2 - w // 10, w // 2 + w // 10))
            self.assertLess(float(np.abs(own[centre] - new[centre]).mean()), 6.0)   # the face area stays
            self.assertEqual(before, {p.name: p.read_bytes() for p in (face / '#Win').iterdir()})   # original untouched
            self.assertFalse((Path(folder) / (face.name + '.partial')).exists())


if __name__ == '__main__':
    unittest.main()
