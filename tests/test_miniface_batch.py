import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from faceforge import miniface_batch as mb
from faceforge import miniface_studio as ms


def fake_detect(photo):
    h, w = photo.shape[:2]
    landmarks = np.zeros((478, 3), np.float32)
    landmarks[1] = (w / 2, h / 2, 0)
    landmarks[10] = (w / 2, h * 0.2, 0)
    landmarks[152] = (w / 2, h * 0.8, 0)
    return landmarks, np.full((h, w), 255, np.uint8)


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        Image.new('RGB', (200, 200), (180, 140, 120)).save(self.root / 'a.png')
        self.out = self.root / 'out'

    def csv(self, text):
        path = self.root / 'list.csv'
        path.write_text(text, encoding='utf-8')
        return path

    def test_parse(self):
        path = self.csv('id;photo;zoom;dx;dy\n100;a.png;1,2;0;0\n101;missing.png\n100;a.png\nx;a.png\n# note\n102;a.png;9;0.9;-9\n')
        jobs, problems = mb.parse_csv(path)
        self.assertEqual([j['id'] for j in jobs], ['100', '102'])
        self.assertAlmostEqual(jobs[0]['zoom'], 1.2)
        self.assertEqual((jobs[1]['zoom'], jobs[1]['dx'], jobs[1]['dy']), (1.6, 0.3, -0.3))
        self.assertEqual([p[1] for p in problems], ['no_photo', 'duplicate', 'bad_line'])

    def test_comma_separated_without_header(self):
        jobs, problems = mb.parse_csv(self.csv('100,a.png\n'))
        self.assertEqual((len(jobs), problems), (1, []))

    def test_run_skip_replace_error(self):
        jobs, _ = mb.parse_csv(self.csv('100;a.png\n101;a.png\n'))
        first = mb.run(jobs, self.out, detect=fake_detect)
        self.assertEqual(mb.summary(first)['ok'], 2)
        self.assertEqual(ms.read_miniface(ms.miniface_path(self.out, '100')).size, (256, 256))
        again = mb.run(jobs, self.out, detect=fake_detect)
        self.assertEqual(mb.summary(again)['skipped'], 2)
        replaced = mb.run(jobs[:1], self.out, replace=True, detect=fake_detect)
        self.assertEqual(replaced[0]['status'], 'ok')
        self.assertTrue(list((self.out / 'minifaces').glob('*.backup-*')))
        broken = mb.run(jobs[:1], self.out, replace=True, detect=lambda p: (None, None))
        self.assertEqual((broken[0]['status'], broken[0]['detail']), ('error', 'no_face'))

    def test_cancel(self):
        jobs, _ = mb.parse_csv(self.csv('100;a.png\n'))
        self.assertEqual(mb.run(jobs, self.out, detect=fake_detect, cancelled=lambda: True)[0]['detail'], 'cancelled')


if __name__ == '__main__':
    unittest.main()
