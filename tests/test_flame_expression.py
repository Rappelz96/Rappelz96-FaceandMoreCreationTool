import base64
import json
import unittest
import zlib
from unittest import mock

import numpy as np

from faceforge import flame_prior


class ExpressionOffsetTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        n = 120
        self.ids = np.arange(n)
        self.neutral = rng.uniform(-0.07, 0.07, (n, 3))
        self.identity = rng.normal(0, 0.0015, (n, 3, 4))
        self.expression = np.zeros((n, 3, 2))
        self.expression[:30, :2] = rng.normal(0, 0.003, (30, 2, 2))          # only the "mouth" moves

    def offsets(self, points, expression):
        model = (self.ids, self.neutral, self.identity, expression)
        with mock.patch.object(flame_prior, '_load', return_value=model):
            picture = np.stack([points[:, 0], -points[:, 1], -points[:, 2]], 1) * 2000 + 300
            return flame_prior.expression_offsets(picture)

    def test_a_smile_is_recognised_and_a_neutral_face_stays(self):
        for weight in (2.0, 0.0):
            move = self.expression @ np.array([weight, 0.0])
            _ids, pixels = self.offsets(self.neutral + move, self.expression)
            truth = np.stack([move[:, 0], -move[:, 1]], 1) * 2000
            self.assertLess(np.abs(pixels - truth).mean(), 1.0, weight)

    def test_an_old_import_without_expressions_changes_nothing(self):
        self.assertIsNone(self.offsets(self.neutral, None))


class ShippedDataTests(unittest.TestCase):
    def test_the_data_file_is_complete_and_only_used_for_its_own_mesh(self):
        doc = json.loads(flame_prior.EXPRESSION.read_text('utf-8'))
        self.assertEqual(doc['shape'], [flame_prior.SKIN_VERTICES, 3, 50])
        self.assertIn('CC BY 4.0', doc['source'])
        values = np.frombuffer(zlib.decompress(base64.b64decode(doc['data'])), '<f2')
        self.assertEqual(values.size, flame_prior.SKIN_VERTICES * 3 * 50)
        self.assertTrue(np.isfinite(values).all())
        self.assertIsNone(flame_prior.shipped_expression(np.zeros((5023, 3))))


if __name__ == '__main__':
    unittest.main()
