import tempfile
import unittest

from faceforge import hair_why


class Why(unittest.TestCase):
    def test_an_offered_hairstyle_has_no_reason(self):
        self.assertIsNone(hair_why.reason({'id': '1', 'compatible': True, 'models': ['hair_high.fmdl']}))

    def test_a_folder_that_cannot_be_read_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(hair_why.reason({'id': '1', 'compatible': False, 'models': [], 'path': tmp})[0],
                             'hair_why_unreadable')


if __name__ == '__main__':
    unittest.main()
