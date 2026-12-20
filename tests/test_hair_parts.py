"""Hair groups: scalp / hair / beard are told apart without changing any model."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import numpy as np
from faceforge import hair_parts
from faceforge.head import Part
from faceforge.model_viewer import Scene

HAIR = 'hair_high.fmdl'


def part(material, faces, mesh=0, model=HAIR):
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]], float)
    return Part(model, mesh, 'm', material, 'tex', pos, np.tile([0, 0, 1.], (4, 1)), pos[:, :2].copy(),
                np.array(faces), 'hair' in material)


def fake_head(parts):
    face = SimpleNamespace(model_names=lambda: [HAIR, 'face_high.fmdl'],
                           model=lambda name: SimpleNamespace(meshes=['mesh0', 'mesh1', 'mesh2']))
    return SimpleNamespace(face=face, parts=parts)


class HairPartsTests(TestCase):
    def test_without_landmarks_hair_stays_whole(self):
        head = fake_head([part('fox_skin_mat', [[0, 1, 2]]), part('fox_hair_mat', [[0, 1, 2], [1, 2, 3]], 1)])
        groups = hair_parts.split(head, None)
        self.assertEqual([(g.name, len(g.faces)) for g in groups], [('scalp', 1), ('hair', 2)])

    def test_beard_cards_are_split_off_and_collapsed_triangles_ignored(self):
        faces = [[0, 1, 2], [1, 2, 3], [2, 2, 2]]                 # the last one is collapsed
        head = fake_head([part('fox_hair_mat', faces, 1)])
        with patch.object(hair_parts, 'ear_points', return_value=('l', 'r', 's')), \
                patch.object(hair_parts, 'beard_triangles', return_value=np.array([False, True, True])):
            groups = hair_parts.split(head, {'left': 0, 'right': 0})
        self.assertEqual([(g.name, len(g.faces)) for g in groups], [('hair', 1), ('beard', 1)])
        self.assertEqual(hair_parts.summary(groups), {'scalp': 0, 'hair': 1, 'beard': 1})

    def test_other_models_and_head_shell_are_left_out(self):
        head = fake_head([part('fox_hair_mat', [[0, 1, 2]], 1, model='face_high.fmdl')])
        self.assertEqual(hair_parts.split(head, None), [])

    def test_groups_are_reached_through_part_index(self):
        scene = Scene.__new__(Scene)
        scene.head = SimpleNamespace(parts=['a', 'b'])
        scene.groups = ['g0']
        self.assertEqual((scene.part(1), scene.part(2)), ('b', 'g0'))
        del scene.groups                                          # scenes built without groups still work
        self.assertEqual(scene.part(0), 'a')


class BeardRegionTests(TestCase):
    def test_beard_connected_to_sideburn_is_found_only_when_refined(self):
        from faceforge import hair
        # one card of 12 triangles: a strip down a "cheek"; its first triangle reaches above the ears
        pos = np.array([[x, y, 0] for y in range(8) for x in range(2)], float)
        tri = np.array([t for y in range(6) for t in ([2 * y, 2 * y + 1, 2 * y + 2], [2 * y + 1, 2 * y + 3, 2 * y + 2])])
        region = np.ones(len(tri), bool)
        region[:2] = False                                   # the top of the card is above the ear line
        seeds = region.copy()
        plain = hair._beard_cards(pos, tri, seeds, upper_y=3.5)
        self.assertFalse(plain.any())                        # whole card reaches above upper_y
        found = hair._beard_regions(tri, region, seeds, minimum=4)
        self.assertEqual(found.tolist(), region.tolist())
        self.assertFalse(hair._beard_regions(tri, region, seeds, minimum=99).any())


class GroupLinkTests(TestCase):
    def test_groups_know_their_mesh_and_triangles_and_follow_changed_arrays(self):
        head = fake_head([part('fox_hair_mat', [[0, 1, 2], [1, 2, 3], [2, 2, 2]], 1)])
        with patch.object(hair_parts, 'ear_points', return_value=('l', 'r', 's')), \
                patch.object(hair_parts, 'beard_triangles', return_value=np.array([False, True, False])):
            groups = hair_parts.split(head, {'left': 0, 'right': 0})
        hair, beard = groups
        self.assertEqual((hair.source, beard.source), (1, 1))
        self.assertEqual(hair.mask.tolist(), [True, False, False])
        self.assertEqual(beard.mask.tolist(), [False, True, False])
        scene = Scene.__new__(Scene)
        scene.head, scene.groups = head, groups
        head.parts[0].pos = head.parts[0].pos + 1               # what Sculptor._publish does
        scene.refresh_groups()
        self.assertIs(hair.pos, head.parts[0].pos)
        self.assertIs(beard.nrm, head.parts[0].nrm)
