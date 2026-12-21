import unittest

from tools.fix_faces import hints


class HintTests(unittest.TestCase):
    def test_a_clean_face_has_no_hints(self):
        self.assertEqual(hints({'shape_fit': {'expression': 0.0, 'rigid_error_after_px': 1.2}}), [])

    def test_open_mouth_unsure_hair_patchy_skin_and_head_shape(self):
        info = {'shape_fit': {'expression': 1.0, 'rigid_error_after_px': 3.0}, 'hair_note': 'unsure',
                'skin_even': {'before': 7.0}}
        self.assertEqual(hints(info), ['mouth_open', 'hair_unsure', 'skin_patchy', 'head_shape'])


if __name__ == '__main__':
    unittest.main()
