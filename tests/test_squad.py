"""The squad overview, and that previews show the finished face."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from faceforge import squad

GOOD = {'skin': 2, 'hair': 4, 'hair_overlap': 0.75, 'shading': 0.95}


class SquadTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name)

    def row(self, pid, measures=None, text=None):
        if measures is not None or text is not None:
            (self.out / f'{pid}_info.json').write_text(text or json.dumps({'measures': measures}), encoding='utf-8')
        return {'id': pid, 'name': 'P' + pid, 'out': str(self.out)}

    def test_order_teams_and_filters(self):
        rows = [self.row('1', GOOD), self.row('2', {**GOOD, 'skin': 7}), self.row('3', {**GOOD, 'skin': 30, 'hair': 50}),
                self.row('4'), self.row('5', text='broken'), self.row('6', {'skin': 1})]
        found = squad.overview(rows, {'1': 'B', '2': 'a', '3': 'B'}.get)
        self.assertEqual([(e['row']['id'], e['level']) for e in found],
                         [('3', 'bad'), ('2', 'fair'), ('1', 'good'), ('4', 'unknown'), ('5', 'unknown'), ('6', 'unknown')])
        self.assertEqual(squad.teams(found), [('a', 1), ('B', 2), ('', 3)])
        self.assertEqual([e['row']['id'] for e in squad.pick(found, 'B')], ['3', '1'])
        self.assertEqual([e['row']['id'] for e in squad.pick(found, levels=('good', 'fair'))], ['2', '1'])
        self.assertEqual(squad.average(squad.pick(found, 'a')), found[1]['score'])
        self.assertIsNone(squad.average(found[3:]))

    def test_a_reported_difference_is_never_green(self):
        self.assertEqual(squad.level(90, []), 'good')
        self.assertEqual(squad.level(90, ['issue_skin']), 'fair')
        self.assertEqual(squad.level(49, []), 'bad')

    def test_preview_shows_the_built_face(self):
        """Strip of tools.photo2face.save_preview: base head, built face, turned, photo of any width."""
        for photo_width in (300, 512, 900):
            strip = Image.new('RGB', (512 * 3 + photo_width, 512), 'black')
            strip.paste('red', (0, 0, 512, 512))
            strip.paste('green', (512, 0, 1024, 512))
            view = squad.front_view(strip)
            self.assertEqual(view.size, (512, 512))
            self.assertEqual(view.getcolors(), [(512 * 512, (0, 128, 0))])
        single = Image.new('RGB', (100, 100))
        self.assertIs(squad.front_view(single), single)


if __name__ == '__main__':
    unittest.main()
