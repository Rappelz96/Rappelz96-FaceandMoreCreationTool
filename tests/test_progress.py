import runpy
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from types import MethodType, SimpleNamespace

APP = runpy.run_path(str(Path(__file__).parents[1] / 'FaceForge.pyw'))['App']


class ProgressTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest('no display')
        self.addCleanup(self.root.destroy)
        self.logged = []
        app = SimpleNamespace(root=self.root, cfg={'lang': 'en', 'performance': {'animations': False}},
                              timed_tasks={}, activity_percent={}, _outcome=None, _progress_spinning=False,
                              _elapsed_after=1, _etas={}, _eta_key=None, run_started=None, export_page=None,
                              progress=ttk.Progressbar(self.root), status_lbl=ttk.Label(self.root),
                              log=self.logged.append, t=lambda key, **_: key)
        for name in ('begin_activity', 'end_activity', 'activity_progress', 'outcome_text', '_forget_outcome',
                     '_refresh_activity_state', 'track_eta'):
            setattr(app, name, MethodType(getattr(APP, name), app))
        self.app = app

    def status(self):
        return str(self.app.status_lbl.cget('text'))

    def test_real_percentage_and_success(self):
        self.app.begin_activity('manual_export', 'working')
        self.assertEqual(self.status(), 'working')
        self.app.activity_progress('manual_export', 1, 4)
        self.assertEqual(self.status(), 'working 25 %')
        self.assertEqual(float(self.app.progress.cget('value')), 250)
        self.app.end_activity('manual_export')
        self.assertIn('\u2713', self.status())
        self.assertEqual(float(self.app.progress.cget('value')), 0)
        self.app._forget_outcome(self.app._outcome)
        self.assertEqual(self.status(), 'idle')

    def test_failure_is_named_and_two_tasks_show_no_percentage(self):
        self.app.begin_activity('project', 'working')
        self.app.begin_activity('face_audit', 'working')
        self.app.activity_progress('face_audit', 1, 2)
        self.assertEqual(self.status(), 'working')
        self.app.end_activity('face_audit')
        self.app.end_activity('project', False)
        self.assertIn('\u2717', self.status())
        self.assertIn('\u2717', self.logged[-1])
        self.app.activity_progress('project', 1, 2)      # a late report of a finished task is ignored
        self.assertIn('\u2717', self.status())


if __name__ == '__main__':
    unittest.main()
