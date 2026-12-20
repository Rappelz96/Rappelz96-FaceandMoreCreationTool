import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import tempfile
import runpy
import numpy as np
from PIL import Image
from faceforge.model_viewer import Camera, Scene, VIEWS
from faceforge.head import Head, Part
from faceforge.workspace import Workspace


class ViewerTests(TestCase):
    def test_camera_presets_are_orthogonal_and_distinct(self):
        rotations = [Camera(*view).rotation() for view in VIEWS]
        for rotation in rotations:
            np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-10)
            self.assertAlmostEqual(np.linalg.det(rotation), 1)
        self.assertEqual(len({tuple(np.round(r, 8).ravel()) for r in rotations}), 8)
        np.testing.assert_allclose(Camera(360).rotation(), Camera().rotation(), atol=1e-10)

    def test_model_error_and_modes_without_geometry_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises((ValueError, OSError)):
                Scene(tmp)
            scene = Scene.__new__(Scene)
            scene.pos = np.array([[-1,-1,0],[1,-1,0],[0,1,0]], dtype=float)
            scene.nrm = np.tile([0,0,1.], (3,1))
            scene.faces = np.array([[0,1,2]])
            scene.center = np.zeros(3)
            scene.span = 3
            original = scene.pos.copy()
            solid = np.asarray(scene.render(Camera(), 128, 'solid'))
            wire = np.asarray(scene.render(Camera(), 128, 'wireframe'))
            self.assertGreater(np.count_nonzero(solid != wire), 100)
            np.testing.assert_array_equal(scene.pos, original)
            with patch.object(scene, 'head', create=True) as head:
                head.parts = []
                head.render.return_value = {'image': np.zeros((128,128,3), np.uint8)}
                scene.render(Camera(45, 20), 128, 'material')
                self.assertIsNotNone(head.render.call_args.kwargs['light_dir'])
                scene.render(Camera(), 128, 'textured')
                self.assertIsNone(head.render.call_args.kwargs['light_dir'])

    def test_localization(self):
        root = Path(__file__).parents[1]
        app = runpy.run_path(str(root / 'FaceForge.pyw'))
        files = list((root / 'lang').glob('*.json'))
        self.assertEqual(len(files), 27)
        for file in files:
            language = json.loads(file.read_text(encoding='utf-8'))
            for key in ('textured','solid','wireframe','material','front','back','left','right','top','bottom',
                        'meshes', 'isolate', 'png', 'turntable', 'light'):
                self.assertTrue(language['3d_' + key], (file, key))
                # The workspace receives App.t, which uses the built-in DE/EN table.
                self.assertEqual(app['lang_text'](file.stem, '3d_' + key, app['T']),
                                 language['3d_' + key], (file, key))
            self.assertTrue(language['ok'], file)
            self.assertEqual(app['lang_text'](file.stem, 'ok', app['T']), language['ok'], file)

    def test_isolation_uv_and_png(self):
        normal = np.tile([0., 0., 1.], (3, 1))
        uv = np.array([[0., 0.], [1., 0.], [0.5, 1.]])
        faces = np.array([[0, 1, 2]])
        left = np.array([[-1., -1., 0.], [-0.1, -1., 0.], [-0.5, 1., 0.]])
        right = left + [1.1, 0, 0]
        head = Head.__new__(Head)
        head.parts = [Part('face', i, str(i), 'skin', 'base', pos, normal, uv, faces, False)
                      for i, pos in enumerate((left, right))]
        head._tex = {'base': np.full((32, 32, 4), 255, np.float32)}
        scene = Scene.__new__(Scene)
        scene.head = head
        scene.textures = head._tex
        scene.pos, scene.nrm, scene.uv, scene.faces, scene.owner = head.stacked()
        scene.center, scene.span = np.zeros(3), 3.
        for mode in ('solid', 'wireframe', 'textured', 'material'):
            first = np.asarray(scene.render(Camera(), 128, mode, 0))
            second = np.asarray(scene.render(Camera(), 128, mode, 1))
            self.assertFalse(np.array_equal(first, second))
            self.assertEqual(len(head.parts), 2)
        np.testing.assert_array_equal(head.parts[0].pos, left)
        self.assertTrue(np.any(np.all(np.asarray(scene.uv_preview(0)) == [71, 240, 218], axis=-1)))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'preview.png'
            with patch.object(scene, 'render', return_value=Image.new('RGB', (1024, 1024))):
                Workspace.capture_png(scene, Camera(), 'solid', 0, path)
                original = path.read_bytes()
                with self.assertRaises(FileExistsError):
                    Workspace.capture_png(scene, Camera(), 'solid', 1, path)
            self.assertEqual(path.read_bytes(), original)
            with Image.open(path) as image:
                self.assertEqual(image.size, (1024, 1024))

    def test_batched_raster_matches_reference_depth_and_barycentrics(self):
        from faceforge.raster import rasterize, rasterize_view
        rng = np.random.default_rng(42)
        for scale in (2, 8, 50):
            centers = rng.uniform(-15, 75, (700, 1, 2))
            triangles = centers + rng.normal(0, scale, (700, 3, 2))
            depth = rng.random((700, 3))
            original = rasterize(triangles, 64, 64, depth)
            for minimum in (None, original[2]):
                for expected, actual in zip(rasterize(triangles, 64, 64, depth, minimum),
                                            rasterize_view(triangles, 64, 64, depth, minimum)):
                    np.testing.assert_array_equal(actual, expected)

    def test_compare_renders_saved_original_with_same_camera(self):
        current, saved = unittest_mock_scene('current'), unittest_mock_scene('saved')
        camera = Camera()
        folder, scene, image, original = Workspace.render('f', current, camera, 64, 'solid', None,
                                                          compare=True, original=saved)
        self.assertEqual((scene, image, original), (current, 'saved', saved))
        saved.render.assert_called_once_with(camera, 64, 'solid', None, None)
        current.render.assert_not_called()
        folder, scene, image, original = Workspace.render('f', current, camera, 64, 'solid', None)
        self.assertEqual(image, 'current')
        self.assertIsNone(original)


def unittest_mock_scene(label):
    from unittest.mock import MagicMock
    scene = MagicMock()
    scene.render.return_value = label
    return scene
