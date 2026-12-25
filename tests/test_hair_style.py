"""Head guards, hair bands and strand hairstyles are told apart from ordinary hair and not chosen by themselves."""
import unittest
from unittest import mock

import numpy as np

from faceforge import hairmatch


def tube(x, sides=6, length=8):
    """A long closed tube standing at x: what a dreadlock is made of."""
    angles = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    pos = [(x + 0.01 * np.cos(a), 0.02 * step, 0.01 * np.sin(a)) for step in range(length) for a in angles]
    tri = []
    for step in range(length - 1):
        for side in range(sides):
            a, b = step * sides + side, step * sides + (side + 1) % sides
            tri += [(a, b, a + sides), (b, b + sides, a + sides)]
    for side in range(1, sides - 1):                                  # both ends shut
        tri += [(0, side + 1, side), ((length - 1) * sides, (length - 1) * sides + side,
                                      (length - 1) * sides + side + 1)]
    return pos, tri


def card(x, length=8):
    """A flat strip with open edges all round: ordinary hair."""
    pos = [(x + dx, 0.02 * step, 0.0) for step in range(length) for dx in (0.0, 0.01)]
    tri = []
    for step in range(length - 1):
        a = 2 * step
        tri += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
    return pos, tri


class Mesh:
    def __init__(self, shapes):
        pos, tri = [], []
        for p, t in shapes:
            tri += [tuple(i + len(pos) for i in one) for one in t]
            pos += p
        self.triangles = np.array(tri)
        self._pos = np.array(pos)

    def positions(self):
        return self._pos


class Model:
    def __init__(self, shapes):
        self.meshes = [Mesh(shapes)]

    def material_of(self, _index):
        return {'name': 'fox_hair_mat'}


def style(shapes, drop=0.5):
    package = mock.Mock()
    package.model.return_value = Model(shapes)
    with mock.patch.object(hairmatch.FaceFpk, 'read', return_value=package):
        return hairmatch.hair_style('donor', {'drop': drop})


class HairStyleTest(unittest.TestCase):
    def test_many_closed_strands(self):
        self.assertEqual(style([tube(0.1 * n) for n in range(40)]), 'strands')

    def test_flat_cards_are_ordinary_hair(self):
        self.assertEqual(style([card(0.1 * n) for n in range(40)]), '')

    def test_a_few_closed_pieces_in_a_long_model_are_gear(self):
        self.assertEqual(style([tube(0.1 * n) for n in range(12)], drop=0.7), 'gear')
        self.assertEqual(style([tube(0.1 * n) for n in range(12)], drop=0.4), '')

    def test_order_of_the_suggestions(self):
        found = [(n, name, {}) for n, name in enumerate(['strands', 'plain', 'gear', 'own gear', 'other'])]
        styles = {'strands': 'strands', 'gear': 'gear', 'own gear': 'gear'}
        with mock.patch.object(hairmatch, 'hair_style', lambda folder, _f: styles.get(folder, '')):
            order = [folder for _, folder, _ in hairmatch.plain_hair_first(found, own=['own gear'])]
        self.assertEqual(order, ['plain', 'own gear', 'other', 'strands'])


if __name__ == '__main__':
    unittest.main()
