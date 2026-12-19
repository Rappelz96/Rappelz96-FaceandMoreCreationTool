import unittest
from unittest.mock import Mock, patch
import numpy as np
from faceforge import performance, hairmatch, hair


class PerformanceTests(unittest.TestCase):
    def test_cpu_median_matches_existing_photo_filter(self):
        from PIL import Image, ImageFilter
        image = np.random.default_rng(42).integers(0, 256, (128, 120, 3), dtype=np.uint8)
        result, backend = performance.photo_median(image, {'mode':'cpu'})
        self.assertIn('CPU', backend)
        np.testing.assert_array_equal(result, np.asarray(Image.fromarray(image).filter(ImageFilter.MedianFilter(3))))

    def test_gpu_fallback_and_energy_saving(self):
        image = np.zeros((8, 8, 3), np.uint8)
        cv = Mock()
        cv.ocl.useOpenCL.return_value = False
        cv.medianBlur.return_value = image
        self.assertEqual(performance.photo_median(image, {'mode':'gpu'}, cv)[1], 'OpenCV CPU')
        cv.UMat.assert_not_called()
        cfg = performance.options({'mode':'gpu','cpu_threads':16,'energy_saving':True,'cache_mb':-5})
        self.assertEqual(performance.threads(cfg),2)
        self.assertEqual(cfg['cache_mb'],32)
        self.assertEqual(performance.environment(cfg)['FACEFORGE_PERF_MODE'],'gpu')

    def test_onnx_gpu_initialization_fallback(self):
        ort = Mock()
        ort.SessionOptions.return_value = Mock()
        ort.get_available_providers.return_value = ['CUDAExecutionProvider','CPUExecutionProvider']
        ort.InferenceSession.side_effect = [RuntimeError('GPU unavailable'), 'cpu session']
        self.assertEqual(performance.onnx_session('model.onnx', {'mode':'gpu','gpu_memory_mb':128}, ort), 'cpu session')
        self.assertEqual(ort.InferenceSession.call_args.kwargs['providers'], ['CPUExecutionProvider'])

    def test_memory_limit_16_and_beard_protection(self):
        import os
        a = np.array([[0.,0.,0.],[1.,1.,1.]])
        b = a.copy()
        with patch.dict(os.environ, {'FACEFORGE_MEMORY_LIMIT_GB':'16'}), patch.object(hair,'_available_memory_bytes',return_value=64 * 1024**3):
            index, distance = hair._nearest(a,b)
        np.testing.assert_array_equal(index,[0,1])
        np.testing.assert_array_equal(distance,[0.,0.])
        with self.assertRaises(hairmatch.HairMatchError):
            hairmatch.recoloured_beard_textures('.', {'beard_colour':[80,70,60], 'beard_only_textures':[]}, (10,20,30))

    def test_window_resolution_validation_and_screen_bounds(self):
        from faceforge.ui_style import normalize_window_size, fit_window_size
        self.assertEqual(normalize_window_size('1600 × 900'), '1600x900')
        self.assertEqual(normalize_window_size('invalid'), 'auto')
        self.assertEqual(fit_window_size('auto', 1920, 1080), (1880, 990))
        self.assertEqual(fit_window_size('2560x1440', 1920, 1080), (1880, 990))
        self.assertEqual(fit_window_size('1100x720', 1920, 1080), (1100, 720))

    def test_monitor_reports_nonnegative_memory(self):
        used,total=performance.physical_memory()
        self.assertGreaterEqual(used,0)
        self.assertGreaterEqual(total,used)
        self.assertGreaterEqual(performance.process_memory(),0)
