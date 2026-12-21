import tempfile
import unittest

from tools.fix_faces import post_check


class PostCheckTests(unittest.TestCase):
    def test_a_missing_face_is_not_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(post_check(folder, '123456').get('checked'))


if __name__ == '__main__':
    unittest.main()
