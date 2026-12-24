import unittest
import tkinter as tk
from types import SimpleNamespace
from unittest import mock

from faceforge import shutdown_after


class CountdownTest(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = SimpleNamespace(root=self.root, t=lambda key, **kw: key, log=lambda text: None)

    def test_shuts_down_only_when_the_time_is_up(self):
        with mock.patch.object(shutdown_after.subprocess, 'Popen') as run:
            window = shutdown_after.Countdown(self.app, seconds=1)
            run.assert_not_called()
            window.after_cancel(window.timer)
            window.tick()
        self.assertEqual(run.call_args.args[0], ['shutdown', '/s', '/t', '0'])

    def test_cancel_stops_the_timer(self):
        with mock.patch.object(shutdown_after.subprocess, 'Popen') as run:
            window = shutdown_after.Countdown(self.app, seconds=1)
            window.cancel()
            self.root.after(1200, self.root.quit)
            self.root.mainloop()
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
