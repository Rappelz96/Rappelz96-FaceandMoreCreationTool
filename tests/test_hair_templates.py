import tempfile
import unittest
from pathlib import Path

from faceforge import hair_presets, hair_templates


class HairTemplateTests(unittest.TestCase):
    def test_shipped_templates_load_and_hold_numbers_only(self):
        items = hair_templates.load()
        self.assertGreater(len(items), 10)
        for item in items:
            self.assertEqual(set(item), {'kind', 'donor', 'colour', 'shape'})
            self.assertIn(item['kind'], ('short', 'ponytail_bun', 'long'))
            self.assertTrue(item['donor'].isdecimal())
            self.assertEqual(hair_templates.distance(item['shape'], item['shape']), 0.0)

    def test_a_damaged_file_reads_as_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            broken = Path(folder) / 'x.json'
            broken.write_text('[', 'utf-8')
            self.assertEqual(hair_templates.load(broken), [])

    def test_nothing_is_found_without_hairstyles(self):
        with tempfile.TemporaryDirectory() as folder:
            template = hair_templates.load()[0]
            self.assertEqual(hair_templates.find(template, [], {}, Path(folder) / 'c.json'), (None, False))

    def test_presets_keep_the_new_choices(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'p.json'
            hair_presets.save('a', '1', beard=True, path=path, mirror=True, no_band=True, beard_part='chin')
            entry = hair_presets.load(path)['a']
            self.assertEqual((entry['mirror'], entry['no_band'], entry['beard_part']), (True, True, 'chin'))


if __name__ == '__main__':
    unittest.main()
