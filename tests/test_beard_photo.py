"""The beard list that matches the photo, and the beard part together with a removed headband."""
import os
import unittest
from unittest import mock

from faceforge import hair_beard, hair_swap


def photo(full=False, beard=0.4, stache=0.0, tuft=0.0):
    return {'full_beard': full, 'beard': beard, 'stache': stache, 'tuft': tuft}


class PhotoBeardTest(unittest.TestCase):
    def test_kind(self):
        for features, kind in ((photo(full=True), 'full'), (photo(beard=0.1, stache=0.3), None),
                               (photo(stache=0.8), 'moustache'), (photo(stache=0.8, tuft=0.9), 'moustache'),
                               (photo(stache=0.1, tuft=0.9), 'chin'), (photo(stache=0.4, tuft=0.3), 'moustache')):
            self.assertEqual(hair_beard.photo_beard(features)[0], kind, features)

    def test_same_parts_come_first(self):
        root = os.path.abspath('faces')
        data = {os.path.join(root, 'lip'): [100, 0, 0], os.path.join(root, 'both'): [100, 100, 0],
                os.path.join(root, 'chin'): [0, 100, 0], os.path.join(root, 'full'): [100, 100, 100],
                os.path.join(root, 'cheeks'): [0, 100, 100], os.path.join(root, 'broken'): 'unreadable'}

        def order(**features):
            kind, donors = hair_beard.select_for_photo(data, photo(**features), [root])
            return kind, [pid for pid, _ in donors]
        self.assertEqual(order(stache=0.8), ('moustache', ['lip', 'both']))
        self.assertEqual(order(stache=0.8, tuft=0.8), ('moustache', ['both', 'lip']))
        self.assertEqual(order(tuft=0.8), ('chin', ['chin']))
        self.assertEqual(order(full=True), ('full', ['full', 'cheeks']))
        self.assertEqual(order(beard=0.0), (None, []))


class BeardPartTest(unittest.TestCase):
    def test_part_survives_the_removed_headband_and_mirroring(self):
        for mirror in (False, True):
            seen = {}

            def stop(*_args, **options):
                seen.update(options)
                raise RuntimeError('far enough')
            with mock.patch('faceforge.hair_band.without_band', side_effect=lambda donor, _: donor) as band, \
                    mock.patch('faceforge.hair_mirror.mirrored_donor', side_effect=lambda donor, _: donor), \
                    mock.patch.object(hair_swap, 'check_destination'), \
                    mock.patch.object(hair_swap.os.path, 'isfile', return_value=True), \
                    mock.patch.object(hair_swap, 'Head'), \
                    mock.patch.object(hair_swap.hair, 'transplant_hair', side_effect=stop):
                with self.assertRaisesRegex(RuntimeError, 'far enough'):
                    hair_swap.swap_hair('face', 'donor', 'out', keep_beard=True, ref_uv=object(), mirror=mirror,
                                        no_band=True, beard_part='moustache')
            self.assertEqual(seen['beard_part'], 'moustache')
            self.assertEqual(band.call_count, 1)


if __name__ == '__main__':
    unittest.main()
