import os
import unittest

from tests.test_faces_at_once import load_app


class Window:
    def __init__(self, app, teams):
        self.team_out = app.team_out.__get__(self)
        self.face_teams = lambda: teams


class TeamOutputFolderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_app()

    def folder(self, entry, **row):
        window = Window(self.app, {'7': entry} if entry else {})
        return os.path.relpath(window.team_out(dict(row, id='7'), 'out'), 'out')

    def test_club_folder_from_id_and_name(self):
        self.assertEqual(self.folder({'id': '12', 'name': 'Lok Leipzig'}), '12_Lok_Leipzig')
        self.assertEqual(self.folder({'id': '', 'name': 'Lok Leipzig'}), 'Lok_Leipzig')
        self.assertEqual(self.folder({'id': '12', 'name': ''}), '12')

    def test_without_team_straight_into_the_output(self):
        self.assertEqual(self.folder(None), '.')

    def test_league_level_of_a_whole_team_build_stays(self):
        entry = {'id': '', 'name': 'Lok'}
        self.assertEqual(self.folder(entry, team='Liga/Lok'), os.path.join('Liga', 'Lok'))
        self.assertEqual(self.folder(entry, team='Liga/Other'), 'Lok')


if __name__ == '__main__':
    unittest.main()
