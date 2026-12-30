"""Gap finder: reading player lists of any origin and telling who still needs a face."""
import tempfile
import unittest
from pathlib import Path

from faceforge import squad_list as sl
from faceforge.player_match import PlayerIndex


class ReadTest(unittest.TestCase):
    def test_headings_separators_and_encodings(self):
        want = {'id': '101', 'name': 'Jörg Müller', 'team': 'FSV Zwickau', 'rating': 71.0}
        for text, coding in (('ID;Name;Team;Overall\n101;Jörg Müller;FSV Zwickau;71\n', 'utf-8-sig'),
                             ('Verein,Stärke,Spieler-ID,Spielername\nFSV Zwickau,71,101,Jörg Müller\n', 'cp1252'),
                             ('player_id\tclub\tplayer name\trating\n00101\tFSV Zwickau\tJörg Müller\t71.0\n', 'utf-16'),
                             ('sep=;\nId;Name;Mannschaft;Gesamtstärke\n101;"Jörg Müller";FSV Zwickau;71,0\n', 'utf-8')):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / 'list.csv'
                path.write_bytes(text.encode(coding))
                self.assertEqual(sl.read(path), [want], text)

    def test_without_heading_and_with_names_only(self):
        self.assertEqual(sl.parse('101;Jo Doe;A\n102;Al Roe;A\n')[1], {'id': '102', 'name': 'Al Roe', 'team': 'A', 'rating': None})
        self.assertEqual([p['name'] for p in sl.parse('Name\nJo Doe\n\nAl Roe\nJo Doe\n')], ['Jo Doe', 'Al Roe'])

    def test_quoted_separator_and_bad_numbers(self):
        found = sl.parse('id,name,team,ovr\n5,"Doe, Jo",A,n/a\nx,,A,5\n6,B,A,-3\n')
        self.assertEqual([(p['id'], p['name'], p['rating']) for p in found], [('5', 'Doe, Jo', None), ('6', 'B', None)])

    def test_useless_files_are_refused(self):
        for text in ('', '\n\n', 'colour;size\n--;++\n', 'id;name\n'):
            with self.assertRaises(ValueError):
                sl.parse(text)

    def test_an_excel_or_game_file_is_refused(self):
        with self.assertRaises(ValueError):
            sl.decode(b'PK\x03\x04\x14\x00\x06\x00sheet1.xml')

    def test_ids_from_the_names(self):
        index = PlayerIndex({7: 'Jörg Müller', 8: 'Al Roe', 9: 'Al Roe'})
        found = sl.complete(sl.parse('name;id\nJoerg Mueller;\nAl Roe;\nNobody Known;\n;7\n'), index)
        self.assertEqual([p['id'] for p in found], ['7', '', '', '7'])          # two players called Al Roe: not guessed
        self.assertEqual(found[3]['name'], 'Jörg Müller')


class CompareTest(unittest.TestCase):
    def test_states_order_and_teams(self):
        players = sl.parse('id;name;team;ovr\n1;A;X;60\n2;B;X;80\n3;C;Y;70\n4;D;;\n5;E;Y;75\n')
        players.append({'id': '', 'name': 'F', 'team': 'Y', 'rating': None})
        found = sl.compare(players, {'1'}, {'1', '2', '5'}, {'3'})
        self.assertEqual([(p['name'], p['state']) for p in found],
                         [('B', 'photo'), ('E', 'photo'), ('C', 'pack'), ('A', 'built'), ('D', 'missing'), ('F', 'missing')])
        self.assertEqual(sl.teams(found), [('X', 1, 2), ('Y', 1, 3), ('', 0, 1)])

    def test_faces_are_found_in_team_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for place in ('1', 'Team/2', 'League/Team/3', 'a/b/c/4', '_original/5'):
                (root / place / '#Win').mkdir(parents=True)
                (root / place / '#Win' / 'face.fpk').write_bytes(b'x')
            (root / '6').mkdir()
            self.assertEqual(sl.face_ids(root), {'1'})
            self.assertEqual(sl.face_ids(root, 2), {'1', '2', '3'})
            self.assertEqual(sl.face_ids(root / 'none'), set())

    def test_saved_lists_can_be_read_again(self):
        players = [{'id': '1', 'name': 'Jörg; M', 'team': 'X', 'rating': 60.0}, {'id': '', 'name': '=HYPERLINK("a")', 'team': '', 'rating': None}]
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / 'out.csv')
            sl.write_csv(path, players)
            again = sl.read(path)
            self.assertEqual(again[0], players[0])
            self.assertEqual(again[1]['name'], '\'=HYPERLINK("a")')              # not run as a formula by Excel
            store = str(Path(folder) / 'Data' / 'l.json')
            sl.store(store, players)
            self.assertEqual(sl.load(store), players)
            Path(store).write_text('[{"id": 1}]', encoding='utf-8')
            self.assertEqual(sl.load(store), [])

    def test_teams_entered_in_the_program(self):
        self.assertEqual(sl.from_teams({'5': {'id': '9', 'name': ''}}, {5: 'E'}),
                         [{'id': '5', 'name': 'E', 'team': '9', 'rating': None}])


if __name__ == '__main__':
    unittest.main()
