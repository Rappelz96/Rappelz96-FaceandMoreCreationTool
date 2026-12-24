import tempfile
import unittest

from PIL import Image

from faceforge import photo_search as ps


class PhotoSearch(unittest.TestCase):
    def test_head_angle(self):
        def points(nose):
            p = [[0.0, 0.0, 0.0]] * 478
            p[1], p[234], p[454] = [nose, 0, 0], [0, 0, 0], [100, 0, 0]
            return p
        self.assertEqual([ps.head_angle(points(x)) for x in (50, 60, 20, 80)], ['front', 'front', 'left', 'right'])

    def test_save_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            image = Image.new('RGB', (4, 4))
            a, b = ps.save(image, tmp, 'A/..Player'), ps.save(image, tmp, 'A/..Player')
            self.assertNotEqual(a, b)
            self.assertTrue(a.endswith('.png') and '..' not in a[len(tmp):])

    def test_addresses_carry_the_name(self):
        self.assertTrue(all('Jan+Nov' in url for _, url in ps.searches('Jan Nov') + ps.tips('Jan Nov')))


if __name__ == '__main__':
    unittest.main()
