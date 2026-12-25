import os
import tempfile
import unittest

from PIL import Image

from tests.test_faces_at_once import load_app


class Window:
    def __init__(self, app, rows):
        self.make_squad_overview = app.make_squad_overview.__get__(self)
        self.rows, self.lines = rows, []

    def log(self, text):
        self.lines.append(text)


class TeamScreenshotsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = load_app()

    def test_one_picture_per_player_and_one_of_all(self):
        with tempfile.TemporaryDirectory() as out:
            for pid in ('1', '2'):
                Image.new('RGB', (2048, 512), (10, 20, 30)).save(os.path.join(out, pid + '_vorschau.png'))
            rows = {'a': {'id': '1', 'name': 'Max Muster'}, 'b': {'id': '2', 'name': ''},
                    'c': {'id': '3', 'name': 'Failed'}}
            Window(self.app, rows).make_squad_overview(out, ['a', 'b', 'c'])
            folder = os.path.join(out, 'Screenshots')
            self.assertEqual(sorted(os.listdir(folder)), ['2.png', 'Max Muster_1.png', 'squad_overview.png'])
            with Image.open(os.path.join(folder, '2.png')) as picture:
                self.assertEqual(picture.size, (512, 512))

    def test_nothing_is_created_without_previews(self):
        with tempfile.TemporaryDirectory() as out:
            Window(self.app, {'a': {'id': '1'}}).make_squad_overview(out, ['a'])
            self.assertEqual(os.listdir(out), [])


if __name__ == '__main__':
    unittest.main()
