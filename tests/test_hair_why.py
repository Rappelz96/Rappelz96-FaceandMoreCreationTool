import tempfile
import unittest

from faceforge import hair, hair_why


class Why(unittest.TestCase):
    def test_an_offered_hairstyle_has_no_reason(self):
        self.assertIsNone(hair_why.reason({'id': '1', 'compatible': True, 'models': ['hair_high.fmdl']}))

    def test_only_eye_materials_count_as_eyes(self):
        eye = {'name': 'eye_mat', 'textures': {'a': '/x/sourceimages/eye.dds', 'b': '/x/sourceimages/eye_nrm.dds'}}
        hair_cards = {'name': 'Material', 'textures': {'a': '/x/sourceimages/hair_parts_bsm_alp.dds'}}
        self.assertTrue(hair._is_eye(eye))
        self.assertFalse(hair._is_eye(hair_cards))
        self.assertFalse(hair._is_eye({'name': 'x', 'textures': {}}))

    def test_a_folder_that_cannot_be_read_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(hair_why.reason({'id': '1', 'compatible': False, 'models': [], 'path': tmp})[0],
                             'hair_why_unreadable')


if __name__ == '__main__':
    unittest.main()
