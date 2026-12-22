import unittest

from faceforge import next_step


class NextStepTests(unittest.TestCase):
    def test_order(self):
        cases = [((True, 0, 0, False), 'setup'), ((False, 0, 0, False), 'photos'), ((False, 3, 0, False), 'build'),
                 ((False, 3, 2, False), 'refine'), ((False, 3, 2, True), None)]
        for args, expected in cases:
            found = next_step.next_step(next_step.progress(*args))
            self.assertEqual(found[0] if found else None, expected, args)

    def test_pages_exist_in_sidebar(self):
        from faceforge.shell import SECTIONS
        pages = {key for key, _g, _l in SECTIONS}
        for _key, page in next_step.STEPS:
            self.assertIn(page, pages)


if __name__ == '__main__':
    unittest.main()
