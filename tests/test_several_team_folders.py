import os
import unittest

from faceforge.team_folders import join_scans


def p(*parts):
    return os.path.join(*parts)


class JoinScansTest(unittest.TestCase):
    def test_one_folder_stays_as_scanned(self):
        self.assertEqual(join_scans([(p('x', 'Verein'), [('a.png', '')])]), [('a.png', '')])

    def test_folder_without_sub_folders_is_a_team_among_several(self):
        joined = join_scans([(p('x', 'Verein A'), [('a.png', '')]),
                             (p('y', 'Liga'), [('b.png', 'Team B'), ('loose.png', '')])])
        self.assertEqual(joined, [('a.png', 'Verein A'), ('b.png', 'Team B'), ('loose.png', '')])

    def test_a_photo_found_twice_counts_once_and_keeps_its_team(self):
        joined = join_scans([(p('x'), [('a.png', 'Team')]), (p('x', 'Team'), [('a.png', '')])])
        self.assertEqual(joined, [('a.png', 'Team')])


if __name__ == '__main__':
    unittest.main()
