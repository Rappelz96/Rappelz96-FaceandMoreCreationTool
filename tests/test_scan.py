import os
import tempfile
import unittest

import numpy as np

from faceforge import scan_io, scan_register, scan_apply


def bumpy_sheet(n=40, size=0.2, bump=0.0):
    """A curved sheet of n*n points (a stand-in for the face skin) with triangles."""
    xs = np.linspace(-size / 2, size / 2, n)
    X, Y = np.meshgrid(xs, xs)
    Z = 0.05 * np.exp(-(X ** 2 + Y ** 2) / 0.003) + bump * np.exp(-((X - 0.03) ** 2 + (Y + 0.02) ** 2) / 0.001)
    v = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    f = []
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j
            f += [[a, a + 1, a + n], [a + 1, a + n + 1, a + n]]
    return v, np.array(f)


class ScanIoTests(unittest.TestCase):
    def write_obj(self, vertices, faces, scale=1.0):
        path = os.path.join(tempfile.mkdtemp(), 's.obj')
        with open(path, 'w') as f:
            for v in vertices * scale:
                f.write('v %f %f %f\n' % tuple(v))
            for t in faces:
                f.write('f %d/1/1 %d/2/2 %d/3/3\n' % tuple(t + 1))
        return path

    def test_obj_roundtrip_and_units(self):
        v, f = bumpy_sheet()
        mm = scan_io.load_scan(self.write_obj(v, f, 1000))
        self.assertAlmostEqual(mm.unit_scale, 0.001)
        self.assertLess(np.abs(mm.vertices - v).max(), 1e-4)
        self.assertEqual(len(mm.faces), len(f))

    def test_errors(self):
        with self.assertRaises(scan_io.ScanError):
            scan_io.load_scan('does-not-exist.obj')
        path = self.write_obj(np.zeros((10, 3)), np.zeros((0, 3), int))
        with self.assertRaises(scan_io.ScanError):
            scan_io.load_scan(path)                       # fewer than 100 points


@unittest.skipUnless(scan_register.available(), 'meshmonk not installed')
class RegisterTests(unittest.TestCase):
    def test_registration_finds_surface(self):
        tpl, faces = bumpy_sheet(bump=0.0)
        truth, _ = bumpy_sheet(bump=0.008)
        th = np.radians(6)
        R = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])
        scan = truth @ R.T + np.array([0.01, -0.01, 0.03])
        scan[:, 2] += 0.0
        scan = scan + np.array([0, 0, 0.0])
        out, report = scan_register.register(tpl, faces, np.vstack([scan]), faces)
        self.assertEqual(out.shape, tpl.shape)
        self.assertLess(report['final_distance_mm'], 1.5)
        self.assertLess(scan_register.mean_distance(out, truth) * 1000, 1.5)       # back in the template's frame

    def test_needs_triangles(self):
        tpl, faces = bumpy_sheet()
        with self.assertRaises(scan_register.RegistrationError):
            scan_register.register(tpl, faces, tpl, None)


class ApplyTests(unittest.TestCase):
    def test_limit_refuses_wrong_alignment(self):
        class Part:
            pos = np.zeros((5, 3))
            material = 'fox_skin_mat'
        class Head:
            parts = [Part()]
        from faceforge import shape_model
        orig = shape_model.face_part
        shape_model.face_part = lambda head: Part()
        try:
            with self.assertRaises(scan_apply.ScanApplyError):
                scan_apply.shape_field(Head(), np.full((5, 3), 0.5))
        finally:
            shape_model.face_part = orig

    def test_destination_inside_original_refused(self):
        base = tempfile.mkdtemp()
        with self.assertRaises(scan_apply.ScanApplyError):
            scan_apply.write_copy(base, None, os.path.join(base, 'inner'))


if __name__ == '__main__':
    unittest.main()
