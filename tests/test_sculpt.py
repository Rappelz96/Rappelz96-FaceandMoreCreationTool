import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

import numpy as np

from faceforge import sculpt
from faceforge.model_viewer import Camera
from pesfmt.fmdl import Mesh


def flat_scene(folder='.'):
    """A 5 x 5 grid in the XY plane, facing the camera."""
    xs, ys = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(-1, 1, 5))
    pos = np.stack([xs.ravel(), ys.ravel(), np.zeros(25)], 1).astype(np.float32)
    faces = []
    for r in range(4):
        for c in range(4):
            a = r * 5 + c
            faces += [(a, a + 1, a + 6), (a, a + 6, a + 5)]
    normal = np.tile(np.array([0, 0, 1, 1], np.float16), (25, 1))
    uv = ((pos[:, :2] + 1) / 2).astype(np.float16)
    mesh = Mesh(None, {'position': pos, 'normal': normal, 'uv0': uv},
                np.array(faces, np.uint16).ravel())
    model = SimpleNamespace(meshes=[mesh])
    face = SimpleNamespace(model_names=lambda: ['m'], model=lambda _: model)
    part = SimpleNamespace(model='m', mesh=0, pos=pos.astype(float), nrm=None)
    head = SimpleNamespace(face=face, parts=[part],
                           stacked=lambda: (part.pos, part.nrm, None, mesh.triangles, None))
    return SimpleNamespace(head=head, pos=part.pos, nrm=None, folder=Path(folder)), mesh


class SculptTests(TestCase):
    def test_pick_hits_the_pixel_and_misses_beside_the_mesh(self):
        scene, mesh = flat_scene()
        args = (scene.pos, mesh.triangles.astype(int), np.zeros(3), 4.0, Camera(), 400)
        point, normal, _ = sculpt.pick(*args, 250, 150)
        np.testing.assert_allclose(point, (0.5, 0.5, 0), atol=1e-9)
        np.testing.assert_allclose(normal, (0, 0, 1))
        self.assertIsNone(sculpt.pick(*args, 5, 5))
        np.testing.assert_allclose(sculpt.to_screen(point, np.zeros(3), 4.0, Camera(), 400), (250, 150))

    def test_move_is_local_keeps_uvs_and_updates_normals(self):
        scene, mesh = flat_scene()
        before = {k: v.copy() for k, v in mesh.vertices.items()}
        s = sculpt.Sculptor(scene)
        self.assertGreater(s.begin((0, 0, 0), 0.6), 0)
        self.assertEqual(s.drag((0, 0, 0.3)), 1.0)
        self.assertTrue(s.end())
        moved = mesh.vertices['position'] - before['position']
        self.assertAlmostEqual(float(moved[12, 2]), 0.3, places=6)
        self.assertEqual(float(np.abs(moved[0]).max()), 0)
        np.testing.assert_array_equal(mesh.vertices['uv0'], before['uv0'])
        self.assertLess(mesh.vertices['normal'][11, 2], 0.999)
        np.testing.assert_array_equal(mesh.vertices['normal'][0], before['normal'][0])
        np.testing.assert_allclose(scene.pos, mesh.vertices['position'])

    def test_cancel_undo_redo(self):
        scene, mesh = flat_scene()
        original = mesh.vertices['position'].copy()
        s = sculpt.Sculptor(scene)
        s.begin((0, 0, 0), 0.9)
        s.drag((0, 0, 0.3))
        s.cancel()
        np.testing.assert_array_equal(mesh.vertices['position'], original)
        self.assertFalse(s.undo())
        s.begin((0, 0, 0), 0.9)
        s.drag((0, 0, 0.3))
        s.end()
        changed = mesh.vertices['position'].copy()
        self.assertTrue(s.modified)
        self.assertTrue(s.undo())
        np.testing.assert_array_equal(mesh.vertices['position'], original)
        self.assertFalse(s.modified)
        self.assertTrue(s.redo())
        np.testing.assert_array_equal(mesh.vertices['position'], changed)

    def test_extreme_drag_cannot_fold_the_mesh(self):
        scene, mesh = flat_scene()
        s = sculpt.Sculptor(scene)
        s.begin((0, 0, 0), 0.9, falloff=1)
        self.assertLess(s.drag((50, 0, 0)), 1.0)
        cross = sculpt._cross(mesh.vertices['position'].astype(float), mesh.triangles.astype(int))
        self.assertTrue((cross[:, 2] > 0).all())

    def test_symmetry_mirrors_and_does_not_move_the_centre_twice(self):
        scene, mesh = flat_scene()
        start = mesh.vertices['position'].copy()
        s = sculpt.Sculptor(scene)
        s.begin((0.5, 0, 0), 0.4, symmetry=True)
        s.drag((0.1, 0, 0.1))
        moved = mesh.vertices['position'] - start
        np.testing.assert_allclose(moved[13], (0.1, 0, 0.1), atol=1e-6)      # x = +0.5
        np.testing.assert_allclose(moved[11], (-0.1, 0, 0.1), atol=1e-6)     # x = -0.5
        s.cancel()
        s.begin((0, 0, 0), 0.6, symmetry=True)
        s.drag((0.1, 0, 0.1))
        np.testing.assert_allclose((mesh.vertices['position'] - start)[12], (0, 0, 0.1), atol=1e-6)

    def test_inflate_smooth_and_flatten(self):
        scene, mesh = flat_scene()
        s = sculpt.Sculptor(scene)
        self.assertGreater(s.begin((0, 0, 0), 0.9, brush='inflate'), 0)
        for _ in range(4):
            s.dab((0, 0, 0))
        s.end()
        bump = float(mesh.vertices['position'][12, 2])
        self.assertGreater(bump, 0.05)
        self.assertLessEqual(bump, 0.45 + 1e-6)
        for brush in ('smooth', 'flatten'):
            border = mesh.vertices['position'][0].copy()
            height = float(np.ptp(mesh.vertices['position'][:, 2]))
            s.begin((0, 0, bump), 0.9, brush=brush)
            s.end()
            self.assertLess(float(np.ptp(mesh.vertices['position'][:, 2])), height, brush)
            np.testing.assert_array_equal(mesh.vertices['position'][0], border)
            self.assertTrue(s.undo())

    def test_saving_never_writes_over_or_into_the_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'face'
            source.mkdir()
            scene, _ = flat_scene(source)
            s = sculpt.Sculptor(scene)
            for target in (source, source / 'copy'):
                with self.assertRaises(FileExistsError):
                    s.save_copy(target)

    def test_every_language_has_the_sculpt_texts(self):
        root = Path(__file__).resolve().parents[1]
        for file in (root / 'lang').glob('*.json'):
            if file.stem in ('de', 'en'):
                continue
            texts = json.loads(file.read_text(encoding='utf-8'))
            self.assertEqual(sum(k.startswith('sculpt_') and bool(v) for k, v in texts.items()), 17, file.stem)
