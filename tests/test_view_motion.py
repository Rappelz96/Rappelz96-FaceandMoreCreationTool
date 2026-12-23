"""Camera flights and zoom to face of the 3D workspace."""
import unittest
from types import SimpleNamespace

import numpy as np

from faceforge.model_viewer import Camera
from faceforge.view_motion import between, face_camera


class ViewMotionTest(unittest.TestCase):
    def test_flight_turns_the_short_way_and_ends_on_the_target(self):
        start, end = Camera(yaw=350), Camera(yaw=10, zoom=3)
        middle = between(start, end, 0.5)
        self.assertAlmostEqual(middle.yaw % 360, 0)
        self.assertAlmostEqual(middle.zoom, 2)
        self.assertEqual(between(start, end, 1.5), end)

    def test_face_zoom_keeps_the_direction_and_needs_a_face_model(self):
        points = np.array([[x, y, 0.0] for x in (-1.0, 1.0) for y in (0.0, 4.0)])
        part = SimpleNamespace(model='face_high.fmdl', pos=points)
        scene = SimpleNamespace(head=SimpleNamespace(parts=[part]), center=np.zeros(3), span=8.0)
        camera = face_camera(scene, Camera(yaw=30))
        self.assertEqual((camera.yaw, camera.pitch), (30, 0))
        self.assertGreater(camera.zoom, 1)
        self.assertLess(camera.pan_y, 1)
        part.model = 'hair.fmdl'
        self.assertIsNone(face_camera(scene, Camera()))


if __name__ == '__main__':
    unittest.main()
