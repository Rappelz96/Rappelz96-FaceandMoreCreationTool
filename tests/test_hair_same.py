import tempfile
import unittest
from pathlib import Path

from faceforge import hair_same as hs


def record(key, hair='', pid=None):
    return {'key': key, 'id': pid or key, 'hair_key': hair}


class Same(unittest.TestCase):
    def test_identical_ones_are_shown_once(self):
        rows = [record('1', 'a'), record('2'), record('3', 'a'), record('4')]
        shown, same = hs.collapse(rows)
        self.assertEqual([r['id'] for r in shown], ['1', '2', '4'])
        self.assertEqual(same, {'1': ['3']})

    def test_the_chosen_or_favourite_one_stays(self):
        rows = [record('1', 'a'), record('3', 'a')]
        self.assertEqual(hs.collapse(rows, {'3': {'favorite': True}})[0][0]['id'], '3')
        self.assertEqual(hs.collapse(rows, {'3': {'favorite': True}}, keep=('1',))[0][0]['id'], '1')

    def test_a_common_game_texture_does_not_make_faces_differ(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, '1'), Path(tmp, '2')
            common = '/Assets/pes16/model/character/common/sourceimages/haircube_cbm.dds'
            self.assertEqual(hs._texture(a, [tmp], 'common', 'haircube_cbm.ftex', common),
                             hs._texture(b, [tmp], 'common', 'haircube_cbm.ftex', common))
            self.assertNotEqual(hs._texture(a, [tmp], '1', 'hair.ftex', 'own'),
                                hs._texture(b, [tmp], '2', 'hair.ftex', 'own'))

    def test_a_missing_face_has_no_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(hs.hair_key(tmp), '')


if __name__ == '__main__':
    unittest.main()
