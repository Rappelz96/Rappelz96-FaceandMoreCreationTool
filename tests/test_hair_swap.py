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



class RecolourExactTests(unittest.TestCase):
    def texture(self):
        rng = np.random.default_rng(3)
        tex = np.zeros((64, 64, 4), np.float32)
        base = np.array([150, 110, 80], np.float32)               # a warm brown donor
        tex[..., :3] = np.clip(base + rng.normal(0, 25, (64, 64, 3)), 0, 255)
        tex[..., 3] = 255
        tex[:8, :, 3] = 0                                         # transparent rows are not measured
        tex[:8, :, :3] = (250, 250, 250)
        return tex

    def test_typical_colour_reaches_the_target_for_all_names(self):
        from faceforge import hairmatch
        tex = self.texture()
        for name, target in hairmatch.HAIR_COLOURS.items():
            out = hair_swap.recolour_exact(tex, target)
            median = np.median(out[..., :3][out[..., 3] > 128], axis=0)
            self.assertLess(float(np.abs(median - np.asarray(target)).max()), 3.0, name)

    def test_black_has_no_brown_cast_and_alpha_is_kept(self):
        tex = self.texture()
        out = hair_swap.recolour_exact(tex, (20, 18, 17))
        median = np.median(out[..., :3][out[..., 3] > 128], axis=0)
        self.assertLess(float(median.max() - median.min()), 6.0)
        self.assertTrue((out[..., 3] == tex[..., 3]).all())
        self.assertGreater(float(out[..., :3][out[..., 3] > 128].std()), 1.0)   # strands / shading survive

    def test_given_median_overrides_the_measurement(self):
        tex = self.texture()
        a = hair_swap.recolour_exact(tex, (80, 58, 40))
        b = hair_swap.recolour_exact(tex, (80, 58, 40), median=(60, 40, 30))
        self.assertGreater(float(np.abs(a - b).mean()), 1.0)

    def test_hairmatch_uses_the_exact_recolour_by_default(self):
        import tempfile
        from unittest import mock
        from faceforge import hairmatch
        tex = self.texture()
        calls = []
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch('os.path.exists', return_value=True), \
                mock.patch.object(hairmatch.Ftex, 'read', return_value=mock.Mock(image=lambda: tex)):
            feats = {'colour': (120, 90, 70), 'hair_textures': ['hair_x']}
            exact = hairmatch.recoloured_hair_textures(folder, feats, (20, 18, 17))['hair_x']
            old = hairmatch.recoloured_hair_textures(folder, feats, (20, 18, 17), exact=False)['hair_x']
        median = lambda a: np.median(a[..., :3][a[..., 3] > 128], axis=0)
        self.assertLess(float(np.abs(median(exact) - (20, 18, 17)).max()), 3.0)
        self.assertGreater(float(np.abs(median(old) - (20, 18, 17)).max()), 3.0)       # the old estimate misses it

    def test_beard_textures_use_the_exact_recolour_by_default(self):
        import tempfile
        from unittest import mock
        from faceforge import hairmatch
        tex = self.texture()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch('os.path.isfile', return_value=True), \
                mock.patch.object(hairmatch.Ftex, 'read', return_value=mock.Mock(image=lambda: tex)):
            feats = {'beard_colour': (120, 90, 70), 'beard_only_textures': ['beard_x']}
            exact = hairmatch.recoloured_beard_textures(folder, feats, (20, 18, 17))['beard_x']
            old = hairmatch.recoloured_beard_textures(folder, feats, (20, 18, 17), exact=False)['beard_x']
        median = lambda a: np.median(a[..., :3][a[..., 3] > 128], axis=0)
        self.assertLess(float(np.abs(median(exact) - (20, 18, 17)).max()), 3.0)
        self.assertGreater(float(np.abs(median(old) - (20, 18, 17)).max()), 3.0)
        self.assertTrue((exact[..., 3] == tex[..., 3]).all())

    def test_a_swap_also_hides_a_beard_that_hangs_together_with_the_hair(self):
        from unittest import mock
        from faceforge import hair
        mesh = mock.Mock(indices=np.zeros(3, np.uint16))
        model = mock.Mock(meshes=[mesh])
        model.material_of = lambda i: {'name': 'fox_hair_mat'}
        for connected, expected in ((False, False), (True, True)):
            with mock.patch.object(hair, 'ear_points', return_value=(None, None, None)), \
                    mock.patch.object(hair, 'beard_triangles', return_value=np.zeros(1, bool)) as found:
                hair.trim_beard(model, None, {}, connected=connected)
            self.assertEqual(found.call_args.kwargs['refine'], expected)
        with mock.patch.object(hair, 'trim_beard', return_value=0) as trim, \
                mock.patch.object(hair.FaceFpk, 'read', side_effect=RuntimeError('stop here')):
            with self.assertRaises(RuntimeError):
                hair.transplant_hair(mock.Mock(), '.', ref_uv={}, no_beard=True, connected_beard=True)
        self.assertFalse(trim.called)                                 # it stopped before the trim; the call itself is checked next
        import inspect
        self.assertIn('connected_beard=True', inspect.getsource(hair_swap.swap_hair))


class HairBelowSkinTests(unittest.TestCase):
    def test_stubble_on_dark_skin_is_darkened_to_the_ratio(self):
        from faceforge import hairmatch
        out = hairmatch.hair_below_skin((82, 68, 66), (110, 79, 72))
        y = lambda c: float(np.asarray(c) @ [0.299, 0.587, 0.114])
        self.assertAlmostEqual(y(out) / y((110, 79, 72)), hairmatch.HAIR_SKIN_RATIO, places=3)

    def test_clearly_dark_hair_and_hair_brighter_than_skin_stay(self):
        from faceforge import hairmatch
        for colour, skin in (((15, 16, 17), (114, 67, 57)), ((160, 160, 160), (110, 79, 72)), ((185, 155, 105), (110, 79, 72))):
            self.assertTrue((hairmatch.hair_below_skin(colour, skin) == np.asarray(colour, float)).all())


if __name__ == '__main__':
    unittest.main()
