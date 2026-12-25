"""Choosing beards from the searched face stock."""
import os
import unittest

from faceforge import hair_beard


class SelectTest(unittest.TestCase):
    def test_kinds_one_per_id_inside_the_face_folders(self):
        root, other = os.path.abspath('faces'), os.path.abspath('elsewhere')
        data = {os.path.join(root, 'a', '1'): [100, 100, 0], os.path.join(root, 'b', '1'): [100, 100, 0],
                os.path.join(root, 'a', '2'): [0, 100, 0], os.path.join(root, 'a', '3'): [100, 100, 100],
                os.path.join(root, 'a', '4'): [5, 5, 5], os.path.join(root, 'a', '5'): 'unreadable',
                os.path.join(other, '6'): [100, 0, 0]}
        ids = {kind: [pid for pid, _ in hair_beard.select(data, kind, [root])] for kind in hair_beard.KINDS}
        self.assertEqual(ids, {'moustache': ['1'], 'chin': ['2'], 'full': ['3']})


if __name__ == '__main__':
    unittest.main()
