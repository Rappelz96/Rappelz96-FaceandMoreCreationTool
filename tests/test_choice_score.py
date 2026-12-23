import unittest

from faceforge.measures import issues
from tools.photo2face import choice_score


class ChoiceTests(unittest.TestCase):
    def test_better_hair_wins_with_the_same_face(self):
        good = {'likeness': 0.8, 'measures': {'hair_overlap': 0.6, 'hair': 3.0}}
        bad = {'likeness': 0.8, 'measures': {'hair_overlap': 0.2, 'hair': 25.0}}
        self.assertGreater(choice_score(good), choice_score(bad))

    def test_without_dinov2_the_hair_decides(self):
        good = {'measures': {'hair_overlap': 0.6, 'hair': 3.0}}
        bad = {'measures': {'hair_overlap': 0.2, 'hair': 25.0}}
        self.assertGreater(choice_score(good), choice_score(bad))
        self.assertIsNone(choice_score({'measures': None}))

    def test_each_quality_is_reported_on_its_own(self):
        self.assertEqual(issues({'skin': 1, 'hair': 3, 'hair_overlap': 0.6, 'shading': 0.8}), [])
        self.assertEqual(issues({'skin': 1, 'hair': 30}), ['issue_hair_colour'])
        self.assertEqual(issues(None), [])


if __name__ == '__main__':
    unittest.main()
