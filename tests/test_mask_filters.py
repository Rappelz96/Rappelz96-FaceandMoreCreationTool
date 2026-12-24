import unittest

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from faceforge.raster import connected_part, max_filter, median_filter, min_filter


class MaskFilterTests(unittest.TestCase):
    def test_same_results_as_pillow(self):
        rng = np.random.default_rng(3)
        for shape in ((64, 48), (301, 257), (5, 90)):
            image = Image.fromarray(rng.integers(0, 256, shape, np.uint8))
            for size in (3, 5, 9, 13):
                for quick, pillow in ((min_filter, ImageFilter.MinFilter), (max_filter, ImageFilter.MaxFilter),
                                      (median_filter, ImageFilter.MedianFilter)):
                    if quick is median_filter and size > 5:
                        continue
                    np.testing.assert_array_equal(np.asarray(quick(image, size)), np.asarray(image.filter(pillow(size))))

    def test_connected_part_is_what_a_flood_fill_reaches(self):
        rng = np.random.default_rng(4)
        mask = (rng.random((120, 90)) < 0.62).astype(np.uint8) * 255
        y, x = (int(v) for v in np.argwhere(mask)[500])
        filled = Image.fromarray(mask).copy()          # fromarray alone is read-only
        ImageDraw.floodfill(filled, (x, y), 128)
        np.testing.assert_array_equal(connected_part(mask, (x, y)), np.asarray(filled) == 128)


if __name__ == '__main__':
    unittest.main()
