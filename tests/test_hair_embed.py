import os
import tempfile
import unittest

import numpy as np

from faceforge import hair_embed as he


class HairEmbedTests(unittest.TestCase):
    def test_index_roundtrip_and_resume(self):
        calls = []

        def render(folder):
            calls.append(folder)
            if folder == 'bad':
                raise RuntimeError
            return np.zeros((10, 10, 3), np.uint8)

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'x.npz')
            marks = np.zeros((478, 3))
            marks[he.SIDES[0]] = (80, 50, 0)
            marks[he.SIDES[1]] = (20, 50, 0)
            for i in he.BROW:
                marks[i] = (50, 40, 0)
            he.embed, original = (lambda image: np.ones(768, np.float32) / np.sqrt(768)), he.embed
            try:
                known = he.build_index(['a', 'b', 'bad'], path, render=render, detect=lambda rgb: marks)
                self.assertEqual(set(known), {'a', 'b', 'bad'})
                self.assertIsNone(known['bad'])
                again = he.build_index(['a', 'b', 'bad', 'c'], path, render=render, detect=lambda rgb: marks)
                self.assertEqual(calls.count('a'), 1)               # resumed: already embedded heads are not redone
                self.assertIn('c', again)
                loaded = he.load_index(path)
                self.assertAlmostEqual(float(np.linalg.norm(loaded['a'])), 1.0, places=5)
            finally:
                he.embed = original

    def test_rerank(self):
        v = np.array([1.0, 0.0])
        known = {'x': np.array([1.0, 0.0]), 'y': np.array([0.0, 1.0])}
        out = he.rerank([(0.50, 'y', {}), (0.55, 'x', {}), (0.60, 'z', {})], v, known)
        self.assertEqual([c[1] for c in out], ['x', 'y', 'z'])        # similar donor moves up; unknown stays put


if __name__ == '__main__':
    unittest.main()
