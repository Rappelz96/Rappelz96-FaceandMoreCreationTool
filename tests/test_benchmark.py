"""The measurement tool reports what it measured and never writes next to the face."""
import importlib.util
import json
import tempfile
from pathlib import Path
from unittest import TestCase
import numpy as np
from faceforge.model_viewer import Scene

SPEC = importlib.util.spec_from_file_location(
    'benchmark', Path(__file__).resolve().parent.parent / 'tools' / 'benchmark.py')
benchmark = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(benchmark)


def triangle_scene():
    scene = Scene.__new__(Scene)
    scene.pos = np.array([[-1, -1, 0], [1, -1, 0], [0, 1, 0]], dtype=float)
    scene.nrm = np.tile([0, 0, 1.], (3, 1))
    scene.faces = np.array([[0, 1, 2]])
    scene.center = np.zeros(3)
    scene.span = 3
    return scene


class BenchmarkTests(TestCase):
    def test_measure_reports_geometry_and_every_mode(self):
        report = benchmark.measure(triangle_scene, sizes=(64,), repeat=2, modes=('solid', 'wireframe'))
        self.assertEqual((report['vertices'], report['triangles']), (3, 1))
        self.assertEqual(set(report['render_ms']), {'solid@64', 'wireframe@64'})
        self.assertTrue(all(value >= 0 for value in report['render_ms'].values()))
        json.dumps(report)

    def test_json_output_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'out.json'
            target.write_text('keep', encoding='utf-8')
            from unittest.mock import patch
            with patch.object(benchmark, 'measure', return_value={}), \
                    patch('faceforge.model_viewer.Scene', side_effect=lambda *_: triangle_scene()):
                with self.assertRaises(FileExistsError):
                    benchmark.main(['x', '--json', str(target)])
            self.assertEqual(target.read_text(encoding='utf-8'), 'keep')
