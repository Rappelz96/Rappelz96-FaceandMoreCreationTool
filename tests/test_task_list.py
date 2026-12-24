import unittest
from types import SimpleNamespace

from faceforge import task_list


class Bar(dict):
    def cget(self, key):
        return 'determinate'


class TaskRows(unittest.TestCase):
    def test_every_running_task_gets_one_row_and_only_building_can_be_stopped(self):
        stop = object()
        app = SimpleNamespace(t=lambda key: key, run_started=1.0, progress=Bar(value=250), stop=stop, _etas={},
                              timed_tasks={'manual_export': ('working', 0), 'photo_check:a': ('x', 0),
                                           'photo_check:b': ('x', 0)},
                              activity_percent={'manual_export': (2, 8)}, background={'zip': ('ZIP ...', 0, 0)})
        rows = task_list.rows(app)
        self.assertEqual([r[0] for r in rows], ['build', 'manual_export', 'photo_check', 'zip'])
        self.assertEqual([r[5] for r in rows], [stop, None, None, None])
        self.assertEqual(rows[0][2:4], (250.0, 1000))
        self.assertEqual(rows[1][1:4], ('tl_export', 2, 8))
        self.assertEqual(rows[2][1], 'tl_photo_check (2)')
        self.assertEqual(rows[3][1], 'ZIP')


if __name__ == '__main__':
    unittest.main()
