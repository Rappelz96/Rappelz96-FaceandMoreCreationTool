"""Only one part of the second donor's beard, and project drafts that hold it."""
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

from faceforge import hair_beard
from faceforge.hair import HairError
from faceforge.projects import validate_draft


class FakeMesh:
    """Four triangles: upper lip, chin, cheek and hair on top."""
    def __init__(self):
        middles = ((0.0, 0.02), (0.0, -0.03), (0.07, -0.02), (0.0, 0.2))
        self.points = np.array([(x + dx, y + dy, 0.0) for x, y in middles
                                for dx, dy in ((0, 0), (0.001, 0), (0, 0.001))])
        self.indices = np.arange(12, dtype=np.uint16)

    @property
    def triangles(self):
        return self.indices.reshape(-1, 3)

    def positions(self):
        return self.points

    def shown(self):
        return [i for i, (a, b, c) in enumerate(self.triangles.tolist()) if len({a, b, c}) == 3]


class AddPartTest(unittest.TestCase):
    def take(self, part, beard=(True, True, True, False)):
        mesh = FakeMesh()
        donor = SimpleNamespace(meshes=[mesh], textures=[], strings=[], material_of=lambda _: {'name': 'hair'})
        with tempfile.TemporaryDirectory() as work, mock.patch.multiple(
                hair_beard, transplant_hair=mock.DEFAULT, trim_beard=mock.DEFAULT, append_meshes=mock.DEFAULT,
                texture_stems=mock.Mock(return_value=[]), ear_points=mock.Mock(return_value=(None, None, None)),
                mouth_point=mock.Mock(return_value=np.zeros(3)),
                beard_triangles=mock.Mock(return_value=np.array(beard))) as used:
            head = mock.MagicMock(texture_dirs={})
            head.face.model.side_effect = [mock.MagicMock(), donor, mock.MagicMock()]
            hair_beard.add_beard(head, 'donor', {}, work, part)
            self.assertEqual(used['append_meshes'].call_args.args[2], [0])
        return mesh.shown()

    def test_parts(self):
        self.assertEqual(self.take(None), [0, 1, 2])
        self.assertEqual(self.take('moustache'), [0])
        self.assertEqual(self.take('chin'), [1, 2])

    def test_missing_part_is_reported(self):
        with self.assertRaisesRegex(HairError, 'no moustache'):
            self.take('moustache', beard=(False, True, True, False))


class DraftTest(unittest.TestCase):
    def test_drafts_of_every_version_are_valid(self):
        codes = ('auto', 'auto', True, True, False, False, 'auto', '', 'auto', '', '123', 'moustache')
        for length in (9, 10, 11, 12):
            validate_draft({'values': {}, 'build': codes[:length], 'build_codes': True})
        with self.assertRaises(ValueError):
            validate_draft({'values': {}, 'build': codes[:8], 'build_codes': True})


if __name__ == '__main__':
    unittest.main()
