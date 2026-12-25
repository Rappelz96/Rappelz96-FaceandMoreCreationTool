"""Tidying a team folder: only the chosen extras, only after a complete build."""
import os
import tempfile
import unittest
from pathlib import Path

from faceforge import team_keep, texts

FILES = ('1/#Win/face.fpk', '1/sourceimages/x.ftex', '1_vorschau.png', '1_haar_vorschlaege.png', '1_info.json',
         'minifaces/player_1.dds', 'logs/a.log', '_varianten/1/x.png', 'Screenshots/squad_overview.png',
         '9_vorschau.png', 'notes.txt')


class TeamKeepTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name)
        self.team = self.out / 'Team'
        for name in FILES:
            (self.team / name).parent.mkdir(parents=True, exist_ok=True)
            (self.team / name).write_bytes(b'x')

    def left(self):
        return sorted(p.relative_to(self.team).as_posix() for p in self.team.rglob('*') if p.is_file())

    def test_everything_unticked_leaves_faces_screenshots_and_foreign_files(self):
        team_keep.clean(str(self.team), ['1'], team_keep.KINDS, str(self.out), screenshots=True)
        self.assertEqual(self.left(), sorted(['1/#Win/face.fpk', '1/sourceimages/x.ftex', '9_vorschau.png',
                                              'Screenshots/squad_overview.png', 'notes.txt']))

    def test_nothing_chosen_nothing_removed(self):
        self.assertEqual(team_keep.clean(str(self.team), ['1'], [], str(self.out)), 0)
        self.assertEqual(self.left(), sorted(FILES))

    def test_a_missing_face_keeps_the_whole_team(self):
        self.assertEqual(team_keep.clean(str(self.team), ['1', '2'], team_keep.KINDS, str(self.out)), 0)
        self.assertEqual(self.left(), sorted(FILES))

    def test_previews_stay_without_the_overview_and_logs_stay_in_the_output_folder(self):
        os.remove(self.team / 'Screenshots/squad_overview.png')
        team_keep.clean(str(self.team), ['1'], ['previews', 'logs'], str(self.team), screenshots=True)
        self.assertIn('1_vorschau.png', self.left())
        self.assertIn('logs/a.log', self.left())

    def test_window_texts_exist(self):
        for key in ('title', 'intro', 'done', *team_keep.KINDS):
            self.assertIn('tk_' + key, texts.T)


if __name__ == '__main__':
    unittest.main()
