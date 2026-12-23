import tempfile
import unittest
from pathlib import Path

from faceforge import tutorial


class TutorialTests(unittest.TestCase):
    def test_language_choice_and_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            for code in ('en', 'de'):
                (Path(folder) / f'TUTORIAL_{code}.md').write_text('# x', encoding='utf-8')
            self.assertEqual(tutorial.tutorial_path('de', folder).name, 'TUTORIAL_de.md')
            self.assertEqual(tutorial.tutorial_path('fr', folder).name, 'TUTORIAL_en.md')
        with tempfile.TemporaryDirectory() as empty:
            self.assertIsNone(tutorial.tutorial_path('de', empty))

    def test_parse(self):
        blocks = tutorial.parse('# T\n\n> note [a](http://x)\n## S\n1. one\n- two\n| a | b |\n|---|---|\n| c | d |\ntext')
        kinds = [k for k, _ in blocks if k != 'blank']
        self.assertEqual(kinds, ['h1', 'quote', 'h2', 'item', 'item', 'row', 'row', 'text'])
        self.assertEqual(blocks[2], ('quote', 'note a'))

    def test_inline_spans(self):
        self.assertEqual(tutorial.inline_spans('a **b** `c` d'),
                         [('a ', ''), ('b', 'bold'), (' ', ''), ('c', 'code'), (' d', '')])

    def test_every_language_file_present_and_named(self):
        from faceforge.update_installer import KNOWN_PROGRAM
        for path in tutorial.FOLDER.glob('TUTORIAL_*.md'):
            self.assertIn(f'docs/guide/{path.name}', set(KNOWN_PROGRAM), path.name)


class TourTests(unittest.TestCase):
    def test_every_tour_chapter_exists_in_every_language(self):
        import re
        from faceforge.tutorial_ui import TOUR
        for path in sorted(tutorial.FOLDER.glob('TUTORIAL_*.md')):
            numbers = {int(m.group(1)) for m in re.finditer(r'^## (\d+)\.', path.read_text(encoding='utf-8'), re.M)}
            for _page, chapter in TOUR:
                self.assertIn(chapter, numbers, path.name)
            self.assertIn(16, numbers, path.name)       # "New in version 0.69.1"
            self.assertIn(17, numbers, path.name)       # "New in version 0.70"
            self.assertIn(18, numbers, path.name)       # "New in version 0.71"
            self.assertIn(19, numbers, path.name)       # "New in version 0.72"
            self.assertIn(20, numbers, path.name)       # "New in version 0.73"
            self.assertIn(21, numbers, path.name)       # "New in version 0.74"
            self.assertIn(22, numbers, path.name)       # "New in version 0.75"


if __name__ == '__main__':
    unittest.main()
