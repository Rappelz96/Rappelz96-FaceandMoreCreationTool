"""Exports by team use the team's name as the game writes it."""
import unittest

from tests.test_faces_at_once import load_app


class Window:
    def __init__(self, app, entry):
        self.cfg = {'team_folders': True}
        self.face_teams = lambda: {'7': entry} if entry else {}
        self.team_folder = app.team_folder.__get__(self)


class ExportTeamNameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_app()

    def folder(self, entry):
        return Window(self.app, entry).team_folder(7)

    def test_the_name_stays_as_it_is(self):
        self.assertEqual(self.folder({'id': '12', 'name': '1. FC Lokomotive Leipzig'}), '1. FC Lokomotive Leipzig')
        self.assertEqual(self.folder({'id': '', 'name': 'Fortuna Düsseldorf 1895'}), 'Fortuna Düsseldorf 1895')

    def test_characters_windows_does_not_allow(self):
        self.assertEqual(self.folder({'id': '', 'name': 'A/B: C?.'}), 'A B  C')

    def test_without_name_or_team(self):
        self.assertEqual(self.folder({'id': '12', 'name': ''}), '12')
        self.assertEqual(self.folder(None), '')


if __name__ == '__main__':
    unittest.main()
