import os
import tempfile
import time
import unittest

from faceforge import player_match as pm

PLAYERS = {1001: 'Lionel Messi', 1002: 'Joaquín Messi', 1003: 'Thomas Müller', 1004: 'Łukasz Fabiański',
           1005: 'Virgil van Dijk', 1006: 'John Smith', 1007: 'John Smith', 1008: 'M. Smith', 1009: 'Mark Smith',
           1010: 'Silva', 1011: 'David Silva', 2022: 'Karl Example'}


class PlayerMatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = pm.PlayerIndex(PLAYERS)

    def check(self, name, status, pid='', score=None):
        found = self.index.match(name)
        self.assertEqual((found['status'], found['id']), (status, pid), name)
        if score is not None:
            self.assertEqual(found['score'], score, name)
        return found

    def test_id(self):
        self.check('1001.png', 'exact', '1001', 100)
        self.check('1001_Messi.jpg', 'exact', '1001')
        self.check('Müller - 1003.jpg', 'exact', '1003')
        self.check('900000_Nobody.jpg', 'none', '900000')           # own ID, no such player: kept

    def test_id_against_name(self):
        found = self.check('1003_Lionel_Messi.jpg', 'unsure', '1003')
        self.assertEqual([p for p, _ in found['candidates']], [1001, 1003])

    def test_year_is_not_an_id(self):
        self.check('Lionel Messi 2022.jpg', 'unsure', '1001')
        self.check('John Smith 2022.jpg', 'ambiguous')
        self.check('2022.jpg', 'exact', '2022')

    def test_spellings(self):
        self.check('LIONEL__MESSI.jpg', 'auto', '1001', 95)
        self.check('LionelMessi.png', 'auto', '1001', 90)
        self.check('Thomas Mueller.jpg', 'auto', '1003', 90)
        self.check('Thomas Muller.jpg', 'auto', '1003')
        self.check('Lukasz-Fabianski.jpg', 'auto', '1004')
        self.check('Messi Lionel.jpg', 'auto', '1001', 88)
        self.check('L. Messi.jpg', 'auto', '1001', 80)
        self.check('Lionel Messi face HD final.jpg', 'auto', '1001', 80)
        self.check('Virgil van Dijk (1).jpg', 'auto', '1005', 95)

    def test_incomplete_and_typing_errors(self):
        self.check('Fabianski.jpg', 'unsure', '1004', 65)
        found = self.check('Lionle Messi.jpg', 'ambiguous')         # offered, never assigned
        self.assertIn(1001, [p for p, _ in found['candidates']])
        self.check('Zzzz.jpg', 'none')
        self.check('IMG_1.jpg', 'none')

    def test_ambiguous(self):
        for name in ('Messi.jpg', 'John Smith.jpg', 'M Smith.jpg', 'Silva.jpg'):
            self.assertGreater(self.check(name, 'ambiguous')['total'], 1, name)

    def test_remembered_corrections(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'player-matches.json')
            pm.remember(path, 'C:/x/Messi.jpg', 1002)
            pm.remember(path, 'C:/x/Messi.jpg', 1002)
            memory = pm.load_memory(path)
            self.assertEqual(len(memory['files']), 1)
            self.assertEqual(self.index.match('D:/y/Messi.jpg', memory)['status'], 'manual')
            self.assertEqual(self.index.match('messi_face.png', memory)['id'], '1002')
            self.assertEqual(self.index.match('1001_Messi.jpg', memory)['id'], '1001')   # a written ID wins
            pm.remember(path, 'Messi.jpg', 1001)                     # corrected again: replaced, not added
            self.assertEqual(pm.load_memory(path)['names'], {'messi': '1001'})

    def test_camera_names_are_not_generalised(self):
        self.assertEqual(pm.memory_keys('IMG_0001.jpg')[1], '')

    def test_damaged_memory_is_kept_aside(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'player-matches.json')
            with open(path, 'w') as stream:
                stream.write('not json')
            self.assertEqual(pm.load_memory(path), {'files': {}, 'names': {}})
            pm.remember(path, 'Messi.jpg', 1001)
            self.assertTrue(os.path.isfile(path + '.bak'))

    def test_without_player_list(self):
        empty = pm.PlayerIndex({})
        self.assertEqual(empty.match('91048_Meiser.png')['id'], '91048')
        self.assertEqual(empty.match('Meiser.png')['name'], 'Meiser')

    def test_large_list_repeats_and_stays_fast(self):
        players = {i: 'Player%s Name%s' % (chr(97 + i % 26) * (1 + i % 5), 'x' * (i % 7)) for i in range(1, 20001)}
        players[30000] = 'Unique Surname'
        index = pm.PlayerIndex(players)
        start = time.perf_counter()
        results = {index.match('Unique_Surname.jpg')['id'] for _ in range(500)}
        self.assertEqual(results, {'30000'})
        self.assertLess(time.perf_counter() - start, 2.0)


if __name__ == '__main__':
    unittest.main()
