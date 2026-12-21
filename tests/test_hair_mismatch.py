import unittest

from tools.photo2face import hair_mismatch

PHOTO = {'top': 0.5, 'side': 0.17, 'colour': [90.0, 64.0, 51.0], 'skin': [181.0, 135.0, 119.0]}


def donor(**kw):
    f = {'top': 0.49, 'side': 0.15, 'tail': 0.05, 'colour': [90.0, 64.0, 51.0], 'skin': [181.0, 135.0, 119.0]}
    f.update(kw)
    return f


class HairMismatchTests(unittest.TestCase):
    def test_a_similar_donor_fits(self):
        self.assertIsNone(hair_mismatch(PHOTO, donor()))

    def test_hair_tied_back_is_rejected(self):
        self.assertIsNotNone(hair_mismatch(PHOTO, donor(tail=0.4)))

    def test_much_wider_or_higher_is_rejected(self):
        self.assertIsNotNone(hair_mismatch(PHOTO, donor(side=0.35)))
        self.assertIsNotNone(hair_mismatch(PHOTO, donor(top=0.8)))

    def test_poor_overlap_only_counts_when_others_match(self):
        self.assertIsNotNone(hair_mismatch(PHOTO, donor(), overlap=0.1, best_overlap=0.6))
        self.assertIsNone(hair_mismatch(PHOTO, donor(), overlap=0.1, best_overlap=0.2))


if __name__ == '__main__':
    unittest.main()
