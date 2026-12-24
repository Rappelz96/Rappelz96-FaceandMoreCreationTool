import ast
import collections
import os
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from faceforge import hair

ROOT = Path(__file__).resolve().parents[1]


class SkinLayoutTests(unittest.TestCase):
    def test_no_function_in_hair_py_replaces_another(self):
        tree = ast.parse((ROOT / 'faceforge' / 'hair.py').read_text('utf-8'))
        names = collections.Counter(node.name for node in tree.body if isinstance(node, ast.FunctionDef))
        self.assertEqual([name for name, count in names.items() if count > 1], [])

    def test_the_grid_search_answers_like_comparing_every_pair(self):
        rng = np.random.default_rng(1)
        ours, points = rng.random((3000, 2)) * 0.3 - 0.1, rng.random((4000, 2)) * 0.3 - 0.1
        every = (((points[:, None] - ours[None]) ** 2).sum(-1).min(1) < 0.004 ** 2)
        np.testing.assert_array_equal(hair._has_partner(points, ours, 0.004), every)


class MemoryLimitTests(unittest.TestCase):
    def test_a_small_memory_limit_only_changes_the_chunk_size(self):
        rng = np.random.default_rng(2)
        a, b = rng.random((500, 3)), rng.random((60000, 3))
        with mock.patch.dict(os.environ, {'FACEFORGE_MEMORY_LIMIT_GB': '0.25'}):
            small = hair._nearest(a, b)
        with mock.patch.dict(os.environ, {'FACEFORGE_MEMORY_LIMIT_GB': 'dynamic'}):
            usual = hair._nearest(a, b)
        np.testing.assert_array_equal(small[0], usual[0])


if __name__ == '__main__':
    unittest.main()
